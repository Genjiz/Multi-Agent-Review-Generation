"""Section Writer 独立运行模块。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from review_pipeline.artifacts import save_json
from review_pipeline.agent_contracts.section_writer import (
    SectionWriterSectionInput,
    SectionWriterRevisionRequest,
    SectionWriterSectionOutput,
)
from review_pipeline.agents.context_pruning import scope_highlight_payload, scope_reference_registry
from review_pipeline.agents.runtime import (
    AgentRunRequest,
    AgentRunResult,
    artifact_path_for,
    build_agent_run_request,
    is_body_section_title,
    load_json_artifact,
)
from review_pipeline.contracts import (
    assert_strategy_equal,
    build_model_visible_payload,
    build_section_writer_section_view,
    dedupe_string_list,
    extract_strategy,
    normalize_section_writer_payload,
)
from review_pipeline.llm.profiles import PROFILE_ENV_MAP
from review_pipeline.validation.claim_citation import aggregate_section_claim_traces
from review_pipeline.validation.schema_runtime import validate_payload


FUTURE_SECTION_IDS = {"future"}


def _normalize_claim_evidence_spans(raw_spans: Any) -> list[str]:
    """将模型宽松返回的证据片段对象收口为合同要求的字符串列表。"""
    if not isinstance(raw_spans, list):
        return []

    normalized_spans: list[str] = []
    for item in raw_spans:
        if isinstance(item, str):
            token = item.strip()
            if token:
                normalized_spans.append(token)
            continue
        if isinstance(item, dict):
            paper_id = str(item.get("paper_id") or "").strip()
            span = str(item.get("span") or item.get("span_text") or item.get("text") or "").strip()
            if paper_id and span:
                normalized_spans.append(f"{paper_id}:{span}")
            elif span:
                normalized_spans.append(span)
            elif paper_id:
                normalized_spans.append(paper_id)
            continue
        if item is not None:
            normalized_spans.append(str(item))
    return normalized_spans


def _normalize_claim_evidence_source(raw_source: Any) -> str:
    """将模型返回的近义证据来源标签收口到合同枚举。"""
    source = str(raw_source or "").strip()
    if source in {"abstract", "auto_highlights", "author_highlights", "mixed"}:
        return source

    lowered = source.lower()
    if "abstract" in lowered and "highlight" in lowered:
        return "mixed"
    if "author" in lowered and "highlight" in lowered:
        return "author_highlights"
    if "highlight" in lowered:
        return "auto_highlights"
    return "mixed"


def _normalize_claim_support_level(raw_level: Any) -> str | None:
    """将模型返回的支持强度标签收口到合同枚举。"""
    level = str(raw_level or "").strip()
    if not level:
        return None
    if level in {"strong", "medium", "weak", "none"}:
        return level

    lowered = level.lower()
    if lowered in {"direct", "high", "full"}:
        return "strong"
    if lowered in {"moderate", "partial"}:
        return "medium"
    if lowered in {"indirect", "limited", "low"}:
        return "weak"
    return "none"


def _normalize_claim_status(raw_status: Any) -> str:
    """将模型返回的论断状态收口到 claim_citation 合同枚举。"""
    status = str(raw_status or "").strip()
    if status in {"supported", "weak", "unsupported"}:
        return status

    lowered = status.lower()
    if lowered in {"supported", "well_supported", "fully_supported", "strong_support"}:
        return "supported"
    if lowered in {
        "weakly_supported",
        "partially_supported",
        "limited_support",
        "tentative",
        "suggestive",
        "speculative",
        "uncertain",
        "extrapolated",
        "extrapolated_trend",
        "trend",
    }:
        return "weak"
    if lowered in {"not_supported", "unsupported", "refuted", "contradicted", "no_support"}:
        return "unsupported"
    if "trend" in lowered or "extrapolat" in lowered or "speculat" in lowered:
        return "weak"
    if "not" in lowered and "support" in lowered:
        return "unsupported"
    if "support" in lowered:
        return "supported"
    return "weak"


def _canonicalize_section_label(raw_value: Any) -> str:
    """将章节标识或标题收口为便于比较的规范文本。"""
    return "".join(str(raw_value or "").split()).casefold()


def _realign_section_scope_when_title_matches(
    prepared_output: dict[str, Any],
    section_id: str,
    expected_section_title: str,
) -> dict[str, Any]:
    """当模型只改写了单章节 section_id 时，按标题回收为请求作用域。"""
    if not expected_section_title:
        return prepared_output

    section_draft = prepared_output.get("section_draft")
    if not isinstance(section_draft, dict):
        return prepared_output

    actual_section_id = str(section_draft.get("section_id") or "").strip()
    if not actual_section_id or actual_section_id == section_id:
        return prepared_output

    actual_section_title = _canonicalize_section_label(section_draft.get("title"))
    if actual_section_title != _canonicalize_section_label(expected_section_title):
        return prepared_output

    section_claim_trace = prepared_output.get("section_claim_trace")
    if not isinstance(section_claim_trace, dict):
        return prepared_output

    trace_section_id = str(section_claim_trace.get("section_id") or "").strip()
    if trace_section_id and trace_section_id not in {actual_section_id, section_id}:
        return prepared_output

    claims = section_claim_trace.get("claims")
    if not isinstance(claims, list):
        return prepared_output

    claim_section_ids = {
        str(claim.get("section_id") or "").strip()
        for claim in claims
        if isinstance(claim, dict) and str(claim.get("section_id") or "").strip()
    }
    if len(claim_section_ids) > 1:
        return prepared_output
    if claim_section_ids and claim_section_ids != {actual_section_id}:
        return prepared_output

    # 仅在标题与 trace 作用域都一致时回收 section_id，避免放宽跨章节越界写作。
    section_draft["section_id"] = section_id
    section_claim_trace["section_id"] = section_id
    for claim in claims:
        if isinstance(claim, dict):
            claim["section_id"] = section_id
    return prepared_output


def _prepare_section_writer_raw_output(raw_payload: dict[str, Any]) -> dict[str, Any]:
    """在严格合同校验前，收口 section_writer 常见的宽松输出格式。"""
    prepared = _adapt_section_scoped_output_to_stage_shape(dict(raw_payload))
    prepared["version"] = 1

    section_claim_trace = prepared.get("section_claim_trace")
    if not isinstance(section_claim_trace, dict):
        return prepared

    prepared_section_claim_trace = dict(section_claim_trace)
    prepared_section_claim_trace["version"] = 1
    claims = prepared_section_claim_trace.get("claims")
    if isinstance(claims, list):
        for claim in claims:
            if not isinstance(claim, dict):
                continue
            claim["evidence_spans"] = _normalize_claim_evidence_spans(claim.get("evidence_spans"))
            claim["evidence_source"] = _normalize_claim_evidence_source(claim.get("evidence_source"))
            claim["support_level"] = _normalize_claim_support_level(claim.get("support_level"))
            claim["status"] = _normalize_claim_status(claim.get("status"))
            source_claim_ids = claim.get("source_claim_ids")
            if isinstance(source_claim_ids, list):
                claim["source_claim_ids"] = [str(item).strip() for item in source_claim_ids if str(item).strip()]
            else:
                claim["source_claim_ids"] = []
    prepared["section_claim_trace"] = prepared_section_claim_trace
    return prepared


def _collect_grounding_issues_for_section(section_out: dict[str, Any], section_id: str) -> list[dict[str, str]]:
    """收集当前章节中需要局部修复的 grounding 问题。"""
    if section_id not in FUTURE_SECTION_IDS:
        return []

    section_claim_trace = section_out.get("section_claim_trace")
    claims = section_claim_trace.get("claims") if isinstance(section_claim_trace, dict) else None
    if not isinstance(claims, list):
        return [{"claim_id": "", "problem": "section_claim_trace.claims 缺失", "requirement": "补齐 claim 列表并保证与正文一致"}]

    issues: list[dict[str, str]] = []
    for claim in claims:
        if not isinstance(claim, dict) or str(claim.get("section_id")) != section_id:
            continue
        claim_id = str(claim.get("claim_id", "")).strip()
        cited_paper_ids = claim.get("cited_paper_ids")
        evidence_spans = claim.get("evidence_spans")
        status = str(claim.get("status", "")).strip()

        if not isinstance(cited_paper_ids, list) or not any(str(item).strip() for item in cited_paper_ids):
            issues.append(
                {
                    "claim_id": claim_id,
                    "problem": "claim 缺少 cited_paper_ids",
                    "requirement": "为每条 future claim 绑定具体论文，无法绑定时删除或改写该 claim",
                }
            )

        if status == "supported" and (not isinstance(evidence_spans, list) or len(evidence_spans) == 0):
            issues.append(
                {
                    "claim_id": claim_id,
                    "problem": "supported claim 缺少 evidence_spans",
                    "requirement": "补齐可追溯 evidence_spans；若无法补齐，则重写或删除该 claim，避免保留 unsupported 的未来方向论断",
                }
            )
    return issues


def _build_revision_request(section_id: str, issues: list[dict[str, str]]) -> SectionWriterRevisionRequest:
    """将 grounding 问题列表转换为 section_writer 的局部修复请求。"""
    return SectionWriterRevisionRequest(
        target="grounding_repair",
        instructions=(
            "你正在修复当前章节 trace 的 grounding 问题。"
            "只修改当前章节中有问题的正文与 section_claim_trace。"
            "保留已经正确的内容，不要扩写其他章节。"
            "对于无法给出明确 evidence_spans 的 supported claim，必须删除或改写，不能原样保留。"
        ),
        issues=issues,
    )


def _build_previous_section_output(section_out: dict[str, Any], section_id: str) -> dict[str, Any]:
    """把阶段级输出收口成当前章节可见的上一轮结果。"""
    section_draft = section_out.get("section_draft")
    if not isinstance(section_draft, dict):
        section_draft = {"section_id": section_id, "title": "", "markdown": "", "used_paper_ids": []}

    section_claim_trace = section_out.get("section_claim_trace")
    claims = section_claim_trace.get("claims") if isinstance(section_claim_trace, dict) else []
    section_claims = [
        claim
        for claim in claims
        if isinstance(claim, dict) and str(claim.get("section_id")) == section_id
    ]

    return {
        "section_draft": dict(section_draft),
        "section_claim_trace": {
            "version": int(section_claim_trace.get("version", 1)) if isinstance(section_claim_trace, dict) else 1,
            "topic_id": str(section_out.get("topic_id") or ""),
            "section_id": section_id,
            "highlight_strategy": section_out.get("highlight_strategy"),
            "claims": section_claims,
        },
    }


def _adapt_section_scoped_output_to_stage_shape(raw_output: dict[str, Any]) -> dict[str, Any]:
    """把旧的阶段级输出临时收口为当前运行时需要的章节级形状。"""
    if "section_draft" in raw_output and "section_claim_trace" in raw_output:
        return raw_output
    if "section_drafts" not in raw_output and "claim_citation" not in raw_output:
        return raw_output

    adapted = dict(raw_output)

    section_drafts = adapted.pop("section_drafts", None)
    section_draft = None
    if isinstance(section_drafts, list):
        section_draft = next((draft for draft in section_drafts if isinstance(draft, dict)), None)
    if isinstance(section_draft, dict):
        adapted["section_draft"] = dict(section_draft)

    claim_citation = adapted.pop("claim_citation", None)
    if isinstance(claim_citation, dict):
        section_id = ""
        if isinstance(adapted.get("section_draft"), dict):
            section_id = str(adapted["section_draft"].get("section_id") or "").strip()
        if not section_id:
            section_id = str(claim_citation.get("section_id") or "").strip()

        claims = []
        claim_items = claim_citation.get("claims")
        if isinstance(claim_items, list):
            for claim in claim_items:
                if not isinstance(claim, dict):
                    continue
                claim_section_id = str(claim.get("section_id") or "").strip()
                if section_id and claim_section_id and claim_section_id != section_id:
                    continue
                adapted_claim = dict(claim)
                source_claim_ids = adapted_claim.get("source_claim_ids")
                if isinstance(source_claim_ids, list):
                    adapted_claim["source_claim_ids"] = [str(item).strip() for item in source_claim_ids if str(item).strip()]
                else:
                    adapted_claim["source_claim_ids"] = []
                claims.append(adapted_claim)

        adapted["section_claim_trace"] = {
            "version": claim_citation.get("version", 1),
            "topic_id": claim_citation.get("topic_id") or adapted.get("topic_id") or "",
            "section_id": section_id or str(adapted.get("section_draft", {}).get("section_id") or ""),
            "highlight_strategy": claim_citation.get("highlight_strategy") or adapted.get("highlight_strategy"),
            "claims": claims,
        }

    return adapted


def _validate_section_claim_trace(
    request: AgentRunRequest,
    scoped_section_out: dict[str, Any],
) -> None:
    """校验单个章节输出中的 section_claim_trace 结构与策略一致性。"""
    section_claim_trace = scoped_section_out.get("section_claim_trace")
    if not isinstance(section_claim_trace, dict):
        raise ValueError("section_writer output missing section_claim_trace object")
    assert_strategy_equal(extract_strategy(section_claim_trace), request.highlight_strategy, "section_claim_trace output")


def _normalize_and_validate_section_output(
    request: AgentRunRequest,
    raw_output: dict[str, Any],
    section_id: str,
    expected_section_title: str = "",
) -> dict[str, Any]:
    """规范化并校验一次 section_writer 单章输出。"""
    prepared_output = _prepare_section_writer_raw_output(
        _adapt_section_scoped_output_to_stage_shape(raw_output)
    )
    prepared_output = _realign_section_scope_when_title_matches(
        prepared_output,
        section_id,
        expected_section_title,
    )
    prepared_output["highlight_strategy"] = request.highlight_strategy
    section_claim_trace = prepared_output.get("section_claim_trace")
    if isinstance(section_claim_trace, dict):
        section_claim_trace["highlight_strategy"] = request.highlight_strategy
    section_writer_output = SectionWriterSectionOutput.model_validate(prepared_output)
    scoped_section_out = section_writer_output.model_dump(mode="json", exclude_none=True)
    scoped_section_out["version"] = int(prepared_output.get("version", 1) or 1)
    scoped_section_out["topic_id"] = str(prepared_output.get("topic_id") or request.topic_id)
    scoped_section_out["highlight_strategy"] = request.highlight_strategy
    assert_strategy_equal(extract_strategy(scoped_section_out), request.highlight_strategy, "section_writer output")
    _validate_section_scoped_output(scoped_section_out, section_id)
    _validate_section_claim_trace(request, scoped_section_out)
    return scoped_section_out


def _invoke_section_writer_with_optional_repair(
    request: AgentRunRequest,
    section_payload: dict[str, Any],
    section_id: str,
) -> dict[str, Any]:
    """执行单章写作；若 future grounding 不合格，则自动触发一次局部修复。"""
    section_task = section_payload.get("section_task")
    expected_section_title = str(section_task.get("title") or "").strip() if isinstance(section_task, dict) else ""
    first_output = _normalize_and_validate_section_output(
        request,
        request.invoke_stage("section_writer", build_model_visible_payload(section_payload)),
        section_id,
        expected_section_title=expected_section_title,
    )
    issues = _collect_grounding_issues_for_section(first_output, section_id)
    if not issues:
        return first_output

    repair_payload = dict(section_payload)
    repair_payload["revision_request"] = _build_revision_request(section_id, issues).model_dump(
        mode="json",
        exclude_none=True,
    )
    repair_payload["previous_section_output"] = _build_previous_section_output(first_output, section_id)
    repaired_output = _normalize_and_validate_section_output(
        request,
        request.invoke_stage("section_writer", build_model_visible_payload(repair_payload)),
        section_id,
        expected_section_title=expected_section_title,
    )
    remaining_issues = _collect_grounding_issues_for_section(repaired_output, section_id)
    if remaining_issues:
        raise ValueError(
            f"section_writer grounding repair failed for {section_id}: "
            f"{json.dumps(remaining_issues, ensure_ascii=False)}"
        )
    return repaired_output


def _filter_planner_outline_for_section(planner_out: dict[str, Any], section_id: str) -> dict[str, Any]:
    """按 section_id 裁剪当前章节需要的 planner 视图。"""
    sections = planner_out.get("sections")
    if not isinstance(sections, list):
        raise ValueError("planner_outline.sections must be a list")

    target_sections = [
        section
        for section in sections
        if isinstance(section, dict) and str(section.get("section_id")) == section_id
    ]
    if not target_sections:
        raise ValueError(f"planner_outline is missing target section: {section_id}")

    coverage_plan = planner_out.get("coverage_plan")
    target_coverage = [
        item
        for item in coverage_plan
        if isinstance(coverage_plan, list)
        and isinstance(item, dict)
        and str(item.get("section_id")) == section_id
    ]

    scoped_outline = dict(planner_out)
    scoped_outline["sections"] = target_sections
    scoped_outline["coverage_plan"] = target_coverage
    return scoped_outline


def _paper_ids_for_section(
    planner_out: dict[str, Any],
    comparison_out: dict[str, Any],
    section_id: str,
) -> list[str]:
    """收集某个章节相关的论文集合。"""
    paper_ids: list[str] = []

    coverage_plan = planner_out.get("coverage_plan")
    if isinstance(coverage_plan, list):
        for item in coverage_plan:
            if not isinstance(item, dict) or str(item.get("section_id")) != section_id:
                continue
            paper_ids.extend(item.get("paper_ids", []))

    section_claim_seeds = comparison_out.get("section_claim_seeds")
    if isinstance(section_claim_seeds, list):
        for seed in section_claim_seeds:
            if not isinstance(seed, dict) or str(seed.get("section_id")) != section_id:
                continue
            paper_ids.extend(seed.get("source_paper_ids", []))

    section_matrices = comparison_out.get("section_matrices")
    if not isinstance(section_matrices, list):
        return dedupe_string_list(paper_ids)

    target_section_matrix = next(
        (
            section_matrix
            for section_matrix in section_matrices
            if isinstance(section_matrix, dict) and str(section_matrix.get("section_id")) == section_id
        ),
        None,
    )
    if not isinstance(target_section_matrix, dict):
        return dedupe_string_list(paper_ids)

    items = target_section_matrix.get("items")
    if isinstance(items, list):
        for item in items:
            if not isinstance(item, dict):
                continue
            paper_ids.extend(item.get("supporting_paper_ids", []))

    claim_bank = target_section_matrix.get("claim_bank")
    if isinstance(claim_bank, list):
        for item in claim_bank:
            if not isinstance(item, dict):
                continue
            paper_ids.extend(item.get("source_paper_ids", []))

    return dedupe_string_list(paper_ids)


def _filter_comparison_matrix_for_section(
    comparison_out: dict[str, Any],
    section_id: str,
    section_paper_ids: list[str],
) -> dict[str, Any]:
    """按章节裁剪 comparison_matrix。"""
    allowed_paper_ids = set(section_paper_ids)
    section_matrices = comparison_out.get("section_matrices")
    target_section_matrix = next(
        (
            section_matrix
            for section_matrix in section_matrices
            if isinstance(section_matrices, list)
            and isinstance(section_matrix, dict)
            and str(section_matrix.get("section_id")) == section_id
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

    scoped_matrix = dict(comparison_out)
    scoped_matrix["section_matrices"] = [
        {
            "section_id": str(target_section_matrix.get("section_id") or section_id),
            "dimensions": list(target_section_matrix.get("dimensions") or []),
            "items": list(target_section_matrix.get("items") or []),
            "claim_bank": list(target_section_matrix.get("claim_bank") or []),
        }
    ]
    scoped_matrix.pop("dimensions", None)
    scoped_matrix.pop("items", None)
    scoped_matrix.pop("claim_bank", None)
    scoped_matrix["evidence_bank"] = [
        item
        for item in comparison_out.get("evidence_bank", [])
        if isinstance(item, dict) and str(item.get("paper_id")) in allowed_paper_ids
    ]
    return scoped_matrix


def _filter_papers_for_section(papers: list[dict[str, Any]], section_paper_ids: list[str]) -> list[dict[str, Any]]:
    """按章节裁剪论文列表；若没有可用 paper_id，则退回到原始 papers。"""
    if not section_paper_ids:
        return list(papers)

    allowed_ids = set(section_paper_ids)
    scoped_papers = [
        paper
        for paper in papers
        if isinstance(paper, dict) and str(paper.get("paper_id")) in allowed_ids
    ]
    return scoped_papers or list(papers)


def _validate_section_scoped_output(section_out: dict[str, Any], section_id: str) -> None:
    """检查单次 section_writer 调用没有越界写到其他章节。"""
    section_draft = section_out.get("section_draft")
    if not isinstance(section_draft, dict) or str(section_draft.get("section_id")) != section_id:
        raise ValueError(f"section_writer output missing section_draft for {section_id}")

    section_claim_trace = section_out.get("section_claim_trace")
    claims = section_claim_trace.get("claims") if isinstance(section_claim_trace, dict) else None
    if not isinstance(claims, list):
        raise ValueError(f"section_writer output missing section_claim_trace.claims for {section_id}")
    for claim in claims:
        if not isinstance(claim, dict) or str(claim.get("section_id")) != section_id:
            raise ValueError(f"section_claim_trace claim is not scoped to target section {section_id}")


def _merge_section_outputs(request: AgentRunRequest, section_outputs: list[dict[str, Any]]) -> dict[str, Any]:
    """将多次 section_writer 调用结果聚合回原有总产物结构。"""
    if not section_outputs:
        raise ValueError("section_writer produced no section outputs")

    first_output = section_outputs[0]
    first_section_draft = first_output.get("section_draft")
    if not isinstance(first_section_draft, dict):
        raise ValueError("section_writer output missing section_draft object")

    merged: dict[str, Any] = {
        "version": first_output.get("version", 1),
        "topic_id": request.topic_id,
        "highlight_strategy": request.highlight_strategy,
        "section_drafts": [],
        "claim_citation": aggregate_section_claim_traces(
            section_outputs,
            topic_id=request.topic_id,
            highlight_strategy=request.highlight_strategy,
        ),
    }

    merged_section_drafts = merged["section_drafts"]
    assert isinstance(merged_section_drafts, list)

    for section_out in section_outputs:
        section_draft = section_out.get("section_draft")
        if isinstance(section_draft, dict):
            merged_section_drafts.append(section_draft)

    return normalize_section_writer_payload(merged)


def run_section_writer_agent(request: AgentRunRequest) -> AgentRunResult:
    """运行 section_writer，并按章节多次调用后聚合产物。"""
    planner_out = load_json_artifact(
        request,
        stage_key="planner_outline",
        artifact_key="planner_outline",
    )
    comparator_out = load_json_artifact(
        request,
        stage_key="comparison_matrix",
        artifact_key="comparison_matrix",
    )

    planner_sections = planner_out.get("sections")
    if not isinstance(planner_sections, list):
        raise ValueError("planner_outline.sections must be a list")

    section_outputs: list[dict[str, Any]] = []
    for section in planner_sections:
        if not isinstance(section, dict):
            continue
        if not is_body_section_title(section.get("title")):
            continue
        section_id = str(section.get("section_id", "")).strip()
        if not section_id:
            continue

        section_view = build_section_writer_section_view(planner_out, comparator_out, section_id)
        # 运行时裁剪仍需要保留 comparator 显式整理出的论文，否则 planner 覆盖不完整时会误删可用上下文。
        section_paper_ids = _paper_ids_for_section(planner_out, comparator_out, section_id)
        scoped_papers = _filter_papers_for_section(request.agent_papers, section_paper_ids)
        scoped_reference_registry = scope_reference_registry(
            request.reference_registry,
            allowed_paper_ids=section_paper_ids,
        )
        scoped_highlight_payload = None
        if request.highlight_payloads.get("section_writer") is not None:
            scoped_highlight_payload = scope_highlight_payload(
                request.highlight_payloads["section_writer"],
                allowed_paper_ids=section_paper_ids,
            )

        section_input = SectionWriterSectionInput(
            topic_id=request.topic_id,
            highlight_strategy=request.highlight_strategy,
            section_task=section_view["section_task"],
            section_matrix=section_view["section_matrix"],
            section_claim_seed=section_view["section_claim_seed"],
            reference_registry=scoped_reference_registry,
            papers=scoped_papers,
            highlight_payload=scoped_highlight_payload,
        )
        section_payload = section_input.model_dump(mode="json", exclude_none=True)
        scoped_section_out = _invoke_section_writer_with_optional_repair(request, section_payload, section_id)
        section_outputs.append(scoped_section_out)

    section_out = _merge_section_outputs(request, section_outputs)
    assert_strategy_equal(extract_strategy(section_out), request.highlight_strategy, "section_writer output")

    claim_citation = section_out.get("claim_citation")
    if not isinstance(claim_citation, dict):
        raise ValueError("section_writer output missing claim_citation object")
    assert_strategy_equal(extract_strategy(claim_citation), request.highlight_strategy, "claim_citation output")
    validate_payload(
        claim_citation,
        request.schemas["claim_citation"],
        schema_name=str(request.schema_paths["claim_citation"]),
    )

    # 章节草稿工件只保留正文层数据，避免把最终全局 claim map 泄漏到 section_draft 边界。
    section_draft_out = normalize_section_writer_payload(
        {
            "version": section_out.get("version", 1),
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "section_drafts": list(section_out.get("section_drafts", [])),
        }
    )

    section_path = artifact_path_for(request, "section_draft")
    claim_path = artifact_path_for(request, "claim_citation")
    save_json(section_path, section_draft_out)
    save_json(claim_path, claim_citation)

    request.stage_outputs["section_draft"] = section_draft_out
    request.stage_outputs["claim_citation"] = claim_citation
    request.artifact_paths["section_draft"] = section_path
    request.artifact_paths["claim_citation"] = claim_path
    return AgentRunResult(
        agent_name="section_writer",
        output=section_out,
        artifacts={"section_draft": section_path, "claim_citation": claim_path},
    )


def parse_args() -> argparse.Namespace:
    """解析 section_writer 独立运行命令行参数。"""
    parser = argparse.ArgumentParser(description="Run section_writer agent only")
    parser.add_argument("--run-config", default="configs/run.yaml", help="Path to run.yaml")
    parser.add_argument("--run-dir", required=True, help="Existing run directory to read upstream artifacts")
    parser.add_argument("--topic-id", default=None)
    parser.add_argument("--llm-profile", default=None, choices=sorted(PROFILE_ENV_MAP))
    parser.add_argument("--mock", action="store_true", help="Run with deterministic mock responder")
    return parser.parse_args()


def main() -> None:
    """CLI 入口：单独运行 section_writer。"""
    args = parse_args()
    request = build_agent_run_request(
        config_path=Path(args.run_config).resolve(),
        use_mock=args.mock,
        run_dir_override=Path(args.run_dir).resolve(),
        topic_id_override=args.topic_id,
        llm_profile_override=args.llm_profile,
    )
    result = run_section_writer_agent(request)
    print(
        json.dumps(
            {
                "agent_name": result.agent_name,
                "run_dir": str(request.run_dir).replace("\\", "/"),
                "artifacts": {key: str(path).replace("\\", "/") for key, path in result.artifacts.items()},
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
