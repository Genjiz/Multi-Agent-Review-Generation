"""流水线共享的 payload 规范化与策略一致性辅助函数。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


MODEL_VISIBLE_STRATEGY_KEYS = ("representation", "source")
MODEL_HIDDEN_KEYS = {
    "artifact_path",
    "generated_at_utc",
    "highlight_payload_meta",
    "notes",
    "schema_version",
    "strategy_id",
    "version",
}


def dedupe_string_list(values: Any) -> list[str]:
    """对字符串列表去重、去空白，并忽略非字符串项。"""
    if not isinstance(values, list):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for item in values:
        if not isinstance(item, str):
            continue
        token = item.strip()
        if not token or token in seen:
            continue
        seen.add(token)
        out.append(token)
    return out


def normalize_outline_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """规范化 planner 输出中的列表字段，减少重复 paper_id。"""
    coverage_plan = payload.get("coverage_plan")
    if isinstance(coverage_plan, list):
        for item in coverage_plan:
            if not isinstance(item, dict):
                continue
            item["paper_ids"] = dedupe_string_list(item.get("paper_ids"))
    return payload


def _normalize_section_matrix_payload(section_matrix: dict[str, Any]) -> dict[str, Any]:
    """规范化单个 section_matrix 内部的列表字段。"""
    section_matrix["dimensions"] = dedupe_string_list(section_matrix.get("dimensions"))

    items = section_matrix.get("items")
    if isinstance(items, list):
        for item in items:
            if not isinstance(item, dict):
                continue
            item.pop("section_id", None)
            item["supporting_paper_ids"] = dedupe_string_list(item.get("supporting_paper_ids"))

    claim_bank = section_matrix.get("claim_bank")
    if isinstance(claim_bank, list):
        for claim in claim_bank:
            if not isinstance(claim, dict):
                continue
            claim.pop("section_id", None)
            if "source_paper_ids" in claim:
                claim["source_paper_ids"] = dedupe_string_list(claim.get("source_paper_ids"))
    return section_matrix


def _build_section_matrices_from_flat_payload(flat_payload: dict[str, Any]) -> list[dict[str, Any]]:
    """把旧的扁平 comparison_matrix 输出归一化为 section-scoped 结构。"""
    base_dimensions = dedupe_string_list(flat_payload.get("dimensions"))
    grouped: dict[str, dict[str, Any]] = {}
    ordered_section_ids: list[str] = []

    def _ensure_section(section_id: str) -> dict[str, Any]:
        if section_id not in grouped:
            grouped[section_id] = {
                "section_id": section_id,
                "dimensions": list(base_dimensions),
                "items": [],
                "claim_bank": [],
            }
            ordered_section_ids.append(section_id)
        return grouped[section_id]

    items = flat_payload.get("items")
    if isinstance(items, list):
        for item in items:
            if not isinstance(item, dict):
                continue
            section_id = str(item.get("section_id") or "").strip()
            if not section_id:
                continue
            scoped_item = dict(item)
            scoped_item.pop("section_id", None)
            _ensure_section(section_id)["items"].append(scoped_item)

    claim_bank = flat_payload.get("claim_bank")
    if isinstance(claim_bank, list):
        for claim in claim_bank:
            if not isinstance(claim, dict):
                continue
            section_id = str(claim.get("section_id") or "").strip()
            if not section_id:
                continue
            scoped_claim = dict(claim)
            scoped_claim.pop("section_id", None)
            _ensure_section(section_id)["claim_bank"].append(scoped_claim)

    return [_normalize_section_matrix_payload(grouped[section_id]) for section_id in ordered_section_ids]


def normalize_comparison_matrix_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """规范化 comparator 输出，并兼容旧的扁平 comparison_matrix 结构。"""
    section_matrices = payload.get("section_matrices")
    if isinstance(section_matrices, list):
        payload["section_matrices"] = [
            _normalize_section_matrix_payload(section_matrix)
            for section_matrix in section_matrices
            if isinstance(section_matrix, dict)
        ]
    else:
        payload["section_matrices"] = _build_section_matrices_from_flat_payload(payload)

    payload.pop("dimensions", None)
    payload.pop("items", None)
    payload.pop("claim_bank", None)
    return payload


def normalize_claim_citation_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """规范化 claim_citation 中每条 claim 的引用论文列表。"""
    claims = payload.get("claims")
    if isinstance(claims, list):
        for claim in claims:
            if not isinstance(claim, dict):
                continue
            claim["cited_paper_ids"] = dedupe_string_list(claim.get("cited_paper_ids"))
    return payload


def normalize_section_writer_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """规范化章节草稿与嵌套的 claim_citation 结构。"""
    section_drafts = payload.get("section_drafts")
    if isinstance(section_drafts, list):
        for section in section_drafts:
            if not isinstance(section, dict):
                continue
            if "used_paper_ids" in section:
                section["used_paper_ids"] = dedupe_string_list(section.get("used_paper_ids"))

    claim_citation = payload.get("claim_citation")
    if isinstance(claim_citation, dict):
        payload["claim_citation"] = normalize_claim_citation_payload(claim_citation)
    return payload


def normalize_intro_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """规范化引言/结论阶段产物中的论文集合字段。"""
    if "used_paper_ids" in payload:
        payload["used_paper_ids"] = dedupe_string_list(payload.get("used_paper_ids"))

    claim_links = payload.get("intro_conclusion_claim_links")
    if isinstance(claim_links, list):
        for link in claim_links:
            if not isinstance(link, dict):
                continue
            link["source_claim_ids"] = dedupe_string_list(link.get("source_claim_ids"))
    return payload


def _build_claims_by_section(claim_citation: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """按 section_id 对全局 claim_citation 做分组。"""
    claims_by_section: dict[str, list[dict[str, Any]]] = {}
    claims = claim_citation.get("claims")
    if not isinstance(claims, list):
        return claims_by_section

    for claim in claims:
        if not isinstance(claim, dict):
            continue
        section_id = str(claim.get("section_id") or "").strip()
        if not section_id:
            continue
        claims_by_section.setdefault(section_id, []).append(claim)
    return claims_by_section


def build_intro_conclusion_body_sections(
    planner_out: dict[str, Any],
    section_drafts: list[dict[str, Any]],
    claim_citation: dict[str, Any],
) -> list[dict[str, Any]]:
    """为 intro_conclusion_writer 构造按正文顺序组织的章节语义包。"""
    planner_sections = planner_out.get("sections")
    planner_by_section_id = (
        {
            str(section.get("section_id") or "").strip(): section
            for section in planner_sections
            if isinstance(section, dict)
        }
        if isinstance(planner_sections, list)
        else {}
    )
    draft_by_section_id = {
        str(section.get("section_id") or "").strip(): section
        for section in section_drafts
        if isinstance(section, dict) and str(section.get("section_id") or "").strip()
    }
    claims_by_section = _build_claims_by_section(claim_citation)

    ordered_sections: list[dict[str, Any]] = []
    if isinstance(planner_sections, list):
        for planner_section in planner_sections:
            if not isinstance(planner_section, dict):
                continue
            section_id = str(planner_section.get("section_id") or "").strip()
            if not section_id or section_id not in draft_by_section_id:
                continue
            ordered_sections.append(draft_by_section_id[section_id])
    else:
        ordered_sections = [section for section in section_drafts if isinstance(section, dict)]

    body_sections: list[dict[str, Any]] = []
    for section in ordered_sections:
        section_id = str(section.get("section_id") or "").strip()
        planner_section = planner_by_section_id.get(section_id, {})
        key_claims = [
            {
                "claim_id": str(claim.get("claim_id") or "").strip(),
                "claim_text": str(claim.get("claim_text") or "").strip(),
            }
            for claim in claims_by_section.get(section_id, [])
            if isinstance(claim, dict)
        ]
        body_sections.append(
            {
                "section_id": section_id,
                "title": str(section.get("title") or planner_section.get("title") or "").strip(),
                "objective": str(planner_section.get("objective") or "").strip(),
                "markdown": str(section.get("markdown") or "").strip(),
                "used_paper_ids": dedupe_string_list(section.get("used_paper_ids")),
                "key_claims": key_claims,
            }
        )
    return body_sections


def build_intro_conclusion_storyline_seed(
    planner_out: dict[str, Any],
    section_drafts: list[dict[str, Any]],
    claim_citation: dict[str, Any],
) -> dict[str, Any]:
    """为 intro_conclusion_writer 构造全局叙事种子。"""
    body_sections = build_intro_conclusion_body_sections(planner_out, section_drafts, claim_citation)
    claim_texts: list[str] = []
    for section in body_sections:
        for claim in section.get("key_claims", []):
            if not isinstance(claim, dict):
                continue
            token = str(claim.get("claim_text") or "").strip()
            if token:
                claim_texts.append(token)

    body_section_summaries = []
    for section in body_sections:
        markdown = str(section.get("markdown") or "").strip()
        summary = markdown.replace("\n", " ")[:160].strip()
        body_section_summaries.append(
            {
                "section_id": section["section_id"],
                "title": section["title"],
                "summary": summary or section["objective"],
            }
        )

    return {
        "review_scope": f"围绕 {len(body_sections)} 个正文章节组织综述。",
        "organizing_principle": "围绕正文既有章节主线组织标题、引言与结论。",
        "body_section_summaries": body_section_summaries,
        "shared_consensus": claim_texts[:3],
        "major_tensions": [],
        "gap_signals": [
            str(section.get("title") or "").strip()
            for section in body_sections
            if "空白" in str(section.get("title") or "") or "未来" in str(section.get("title") or "")
        ],
    }


def build_review_editor_structure(review_markdown: str) -> dict[str, Any]:
    """从完整综述草稿中提取最小结构护栏。"""
    review_title = ""
    section_order: list[str] = []

    for raw_line in str(review_markdown or "").splitlines():
        line = raw_line.strip()
        if line.startswith("# ") and not review_title:
            review_title = line[2:].strip()
            continue
        if line.startswith("##"):
            heading_level = len(line) - len(line.lstrip("#"))
            if heading_level >= 2 and line[heading_level:heading_level + 1] == " ":
                section_title = line[heading_level + 1 :].strip()
                if section_title:
                    section_order.append(section_title)

    return {
        "review_title": review_title,
        "section_order": section_order,
        "required_headings": list(section_order),
    }


def build_review_editor_claim_guardrails(
    claim_citation: dict[str, Any],
    intro_conclusion_draft: dict[str, Any],
    section_drafts: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """从正文 claim 与首尾回链对象构造编辑阶段护栏。"""
    guardrails: list[dict[str, Any]] = []
    claims_by_id: dict[str, dict[str, Any]] = {}
    section_title_by_id = {
        str(section.get("section_id") or "").strip(): str(section.get("title") or "").strip()
        for section in (section_drafts or [])
        if isinstance(section, dict) and str(section.get("section_id") or "").strip()
    }

    claims = claim_citation.get("claims")
    if isinstance(claims, list):
        for claim in claims:
            if not isinstance(claim, dict):
                continue
            claim_id = str(claim.get("claim_id") or "").strip()
            section_id = str(claim.get("section_id") or "").strip()
            if not claim_id:
                continue
            claims_by_id[claim_id] = claim
            guardrails.append(
                {
                    "claim_id": claim_id,
                    "location": section_title_by_id.get(section_id, section_id),
                    "claim_text": str(claim.get("claim_text") or "").strip(),
                    "cited_paper_ids": dedupe_string_list(claim.get("cited_paper_ids")),
                    "source_claim_ids": [],
                    "status": str(claim.get("status") or "").strip(),
                }
            )

    claim_links = intro_conclusion_draft.get("intro_conclusion_claim_links")
    if isinstance(claim_links, list):
        for link in claim_links:
            if not isinstance(link, dict):
                continue
            source_claim_ids = dedupe_string_list(link.get("source_claim_ids"))
            cited_paper_ids: list[str] = []
            for source_claim_id in source_claim_ids:
                source_claim = claims_by_id.get(source_claim_id)
                if not isinstance(source_claim, dict):
                    continue
                cited_paper_ids.extend(source_claim.get("cited_paper_ids", []))

            guardrails.append(
                {
                    "claim_id": str(link.get("link_id") or "").strip(),
                    "location": str(link.get("location") or "").strip(),
                    "claim_text": str(link.get("claim_text") or "").strip(),
                    "cited_paper_ids": dedupe_string_list(cited_paper_ids),
                    "source_claim_ids": source_claim_ids,
                    "status": "linked",
                }
            )
    return guardrails


def build_allowed_citation_ids(reference_registry: dict[str, Any]) -> list[str]:
    """从引用注册表派生编辑阶段允许使用的 citation id 列表。"""
    ordered_paper_ids = reference_registry.get("ordered_paper_ids")
    if isinstance(ordered_paper_ids, list):
        return dedupe_string_list(ordered_paper_ids)

    entries = reference_registry.get("entries")
    if isinstance(entries, dict):
        return dedupe_string_list(list(entries.keys()))
    return []


def _build_section_task_view(planner_out: dict[str, Any], section_id: str) -> dict[str, Any]:
    """从 planner_outline 中提取单章写作任务视图。"""
    sections = planner_out.get("sections")
    if not isinstance(sections, list):
        raise ValueError("planner_outline.sections must be a list")

    target_section = next(
        (
            section
            for section in sections
            if isinstance(section, dict) and str(section.get("section_id")) == section_id
        ),
        None,
    )
    if not isinstance(target_section, dict):
        raise ValueError(f"planner_outline is missing target section: {section_id}")

    coverage_plan = planner_out.get("coverage_plan")
    planned_paper_ids: list[str] = []
    if isinstance(coverage_plan, list):
        for item in coverage_plan:
            if not isinstance(item, dict) or str(item.get("section_id")) != section_id:
                continue
            planned_paper_ids.extend(item.get("paper_ids", []))

    subsections = target_section.get("subsections")
    scoped_subsections: list[dict[str, Any]] = []
    if isinstance(subsections, list):
        for subsection in subsections:
            if not isinstance(subsection, dict):
                continue
            scoped_subsections.append(
                {
                    "subsection_id": str(subsection.get("subsection_id") or "").strip(),
                    "title": str(subsection.get("title") or "").strip(),
                    "objective": str(subsection.get("objective") or "").strip(),
                }
            )

    return {
        "section_id": str(target_section.get("section_id") or section_id),
        "title": str(target_section.get("title") or "").strip(),
        "objective": str(target_section.get("objective") or "").strip(),
        "subsections": scoped_subsections,
        "planned_paper_ids": dedupe_string_list(planned_paper_ids),
    }


def _build_section_matrix_view(comparison_out: dict[str, Any], section_id: str) -> dict[str, Any]:
    """从 comparison_matrix 中提取当前章节的比较矩阵视图。"""
    section_matrices = comparison_out.get("section_matrices")
    target_section_matrix = None
    if isinstance(section_matrices, list):
        target_section_matrix = next(
            (
                section_matrix
                for section_matrix in section_matrices
                if isinstance(section_matrix, dict) and str(section_matrix.get("section_id")) == section_id
            ),
            None,
        )

    if not isinstance(target_section_matrix, dict):
        target_section_matrix = {
            "section_id": section_id,
            "dimensions": [],
            "items": [],
            "claim_bank": [],
        }

    scoped_matrix = {
        "section_id": str(target_section_matrix.get("section_id") or section_id),
        "dimensions": list(target_section_matrix.get("dimensions") or []),
        "items": list(target_section_matrix.get("items") or []),
        "claim_bank": list(target_section_matrix.get("claim_bank") or []),
    }
    _normalize_section_matrix_payload(scoped_matrix)
    return scoped_matrix


def _build_section_claim_seed_view(
    comparison_out: dict[str, Any],
    section_matrix: dict[str, Any],
    section_id: str,
    evidence_bank: Any,
) -> list[dict[str, Any]]:
    """优先使用 comparator 显式 seed；缺失时再回放旧式 claim_bank。"""
    explicit_seeds = comparison_out.get("section_claim_seeds")
    if isinstance(explicit_seeds, list):
        scoped_explicit_seeds: list[dict[str, Any]] = []
        for seed in explicit_seeds:
            if not isinstance(seed, dict) or str(seed.get("section_id")) != section_id:
                continue
            cited_paper_ids = dedupe_string_list(seed.get("source_paper_ids") or seed.get("cited_paper_ids"))
            raw_spans = seed.get("evidence_spans")
            evidence_spans = dedupe_string_list(
                [str(span) for span in raw_spans if span is not None]
            ) if isinstance(raw_spans, list) else []
            scoped_explicit_seeds.append(
                {
                    "claim_id": str(seed.get("claim_id") or "").strip(),
                    "section_id": section_id,
                    "claim_text": str(seed.get("claim_text") or "").strip(),
                    "cited_paper_ids": cited_paper_ids,
                    "evidence_spans": evidence_spans,
                    "support_level": "medium" if evidence_spans else "weak",
                    "status": "supported" if evidence_spans else "weak",
                    "evidence_source": "mixed",
                }
            )
        if scoped_explicit_seeds:
            return scoped_explicit_seeds

    return _build_legacy_section_claim_seed_view(section_matrix, evidence_bank)


def _build_legacy_section_claim_seed_view(
    section_matrix: dict[str, Any],
    evidence_bank: Any,
) -> list[dict[str, Any]]:
    """从章节比较矩阵和证据库临时组装旧式 section_claim_seed。"""
    evidence_items = evidence_bank if isinstance(evidence_bank, list) else []
    evidence_by_paper_id: dict[str, list[str]] = {}
    for evidence in evidence_items:
        if not isinstance(evidence, dict):
            continue
        paper_id = str(evidence.get("paper_id") or "").strip()
        if not paper_id:
            continue
        span = str(evidence.get("span") or "").strip()
        if span:
            evidence_by_paper_id.setdefault(paper_id, []).append(f"{paper_id}:{span}")

    section_id = str(section_matrix.get("section_id") or "").strip()
    claim_bank = section_matrix.get("claim_bank")
    if not isinstance(claim_bank, list):
        return []

    section_claim_seed: list[dict[str, Any]] = []
    for claim in claim_bank:
        if not isinstance(claim, dict):
            continue
        cited_paper_ids = dedupe_string_list(claim.get("source_paper_ids"))
        evidence_spans: list[str] = []
        for paper_id in cited_paper_ids:
            evidence_spans.extend(evidence_by_paper_id.get(paper_id, []))

        section_claim_seed.append(
            {
                "claim_id": str(claim.get("claim_id") or "").strip(),
                "section_id": section_id,
                "claim_text": str(claim.get("claim_text") or "").strip(),
                "cited_paper_ids": cited_paper_ids,
                "evidence_spans": dedupe_string_list(evidence_spans),
                "support_level": "medium" if evidence_spans else "weak",
                "status": "supported" if evidence_spans else "weak",
                "evidence_source": "mixed",
            }
        )
    return section_claim_seed


def build_section_writer_section_view(
    planner_out: dict[str, Any],
    comparison_out: dict[str, Any],
    section_id: str,
) -> dict[str, Any]:
    """为 section_writer 运行时构造章节级输入视图。"""
    section_matrix = _build_section_matrix_view(comparison_out, section_id)
    return {
        "section_task": _build_section_task_view(planner_out, section_id),
        "section_matrix": section_matrix,
        "section_claim_seed": _build_section_claim_seed_view(
            comparison_out,
            section_matrix,
            section_id,
            comparison_out.get("evidence_bank"),
        ),
    }


def build_model_visible_payload(payload: Any) -> Any:
    """递归裁剪模型可见输入，剥离 runtime 追踪元数据。"""

    if isinstance(payload, list):
        return [build_model_visible_payload(item) for item in payload]

    if not isinstance(payload, dict):
        return payload

    visible: dict[str, Any] = {}
    for key, value in payload.items():
        if key in MODEL_HIDDEN_KEYS:
            continue
        if key == "highlight_strategy" and isinstance(value, dict):
            visible_strategy = {
                strategy_key: value[strategy_key]
                for strategy_key in MODEL_VISIBLE_STRATEGY_KEYS
                if value.get(strategy_key) is not None
            }
            if visible_strategy:
                visible[key] = visible_strategy
            continue
        visible[key] = build_model_visible_payload(value)
    return visible


def build_comparator_visible_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """在 comparator 的模型可见视图中移除策略噪声字段。"""

    visible = build_model_visible_payload(payload)
    if not isinstance(visible, dict):
        return {}

    visible.pop("highlight_strategy", None)
    planner_outline = visible.get("planner_outline")
    if isinstance(planner_outline, dict):
        planner_outline.pop("highlight_strategy", None)
    return visible


def runtime_generated_at_utc() -> str:
    """生成 runtime 注入的 UTC 时间戳。"""

    return datetime.now(timezone.utc).isoformat()


def extract_strategy(payload: dict[str, Any], field_name: str = "highlight_strategy") -> dict[str, Any]:
    """提取并校验 payload 中的 highlight_strategy 对象。"""
    value = payload.get(field_name)
    if not isinstance(value, dict):
        raise ValueError(f"Missing or invalid {field_name}")
    return value


def assert_strategy_equal(actual: dict[str, Any], expected: dict[str, Any], where: str) -> None:
    """检查当前阶段透传出的 highlight_strategy 是否与运行配置一致。"""
    mismatches: list[str] = []
    for key, value in expected.items():
        if actual.get(key) != value:
            mismatches.append(f"{key} expected={value!r} actual={actual.get(key)!r}")
    if mismatches:
        raise ValueError(f"{where} highlight_strategy mismatch: {mismatches}")
