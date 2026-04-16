"""Section Writer 独立运行模块。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from review_pipeline.artifacts import save_json
from review_pipeline.agent_contracts.section_writer import (
    SectionWriterInput,
    SectionWriterOutput,
    SectionWriterRevisionRequest,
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
    dedupe_string_list,
    extract_strategy,
    normalize_section_writer_payload,
)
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


def _prepare_section_writer_raw_output(raw_payload: dict[str, Any]) -> dict[str, Any]:
    """在严格合同校验前，收口 section_writer 常见的宽松输出格式。"""
    prepared = dict(raw_payload)
    prepared["version"] = 1

    claim_citation = prepared.get("claim_citation")
    if not isinstance(claim_citation, dict):
        return prepared

    prepared_claim_citation = dict(claim_citation)
    prepared_claim_citation["version"] = 1
    claims = prepared_claim_citation.get("claims")
    if isinstance(claims, list):
        for claim in claims:
            if not isinstance(claim, dict):
                continue
            claim["evidence_spans"] = _normalize_claim_evidence_spans(claim.get("evidence_spans"))
            claim["evidence_source"] = _normalize_claim_evidence_source(claim.get("evidence_source"))
            claim["support_level"] = _normalize_claim_support_level(claim.get("support_level"))
            claim["status"] = _normalize_claim_status(claim.get("status"))
    prepared["claim_citation"] = prepared_claim_citation
    return prepared


def _collect_grounding_issues_for_section(section_out: dict[str, Any], section_id: str) -> list[dict[str, str]]:
    """收集 future 章节中需要局部修复的 grounding 问题。"""
    if section_id not in FUTURE_SECTION_IDS:
        return []

    claim_citation = section_out.get("claim_citation")
    claims = claim_citation.get("claims") if isinstance(claim_citation, dict) else None
    if not isinstance(claims, list):
        return [{"claim_id": "", "problem": "claim_citation.claims 缺失", "requirement": "补齐 claim 列表并保证与正文一致"}]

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
            "你正在修复 future section 的 grounding 问题。"
            "只修改当前章节中有问题的正文与 claim_citation。"
            "保留已经正确的内容，不要扩写其他章节。"
            "对于无法给出明确 evidence_spans 的 supported claim，必须删除或改写，不能原样保留。"
        ),
        issues=issues,
    )


def _validate_section_claim_citation(
    request: AgentRunRequest,
    scoped_section_out: dict[str, Any],
) -> None:
    """校验单个章节输出中的 claim_citation 结构与策略一致性。"""
    claim_citation = scoped_section_out.get("claim_citation")
    if not isinstance(claim_citation, dict):
        raise ValueError("section_writer output missing claim_citation object")
    assert_strategy_equal(extract_strategy(claim_citation), request.highlight_strategy, "claim_citation output")
    validate_payload(
        claim_citation,
        request.schemas["claim_citation"],
        schema_name=str(request.schema_paths["claim_citation"]),
    )


def _normalize_and_validate_section_output(
    request: AgentRunRequest,
    raw_output: dict[str, Any],
    section_id: str,
) -> dict[str, Any]:
    """规范化并校验一次 section_writer 单章输出。"""
    prepared_output = _prepare_section_writer_raw_output(raw_output)
    prepared_output["highlight_strategy"] = request.highlight_strategy
    claim_citation = prepared_output.get("claim_citation")
    if isinstance(claim_citation, dict):
        claim_citation["highlight_strategy"] = request.highlight_strategy
    section_writer_output = SectionWriterOutput.model_validate(prepared_output)
    scoped_section_out = normalize_section_writer_payload(
        section_writer_output.model_dump(mode="json", exclude_none=True)
    )
    assert_strategy_equal(extract_strategy(scoped_section_out), request.highlight_strategy, "section_writer output")
    _validate_section_scoped_output(scoped_section_out, section_id)
    _validate_section_claim_citation(request, scoped_section_out)
    return scoped_section_out


def _invoke_section_writer_with_optional_repair(
    request: AgentRunRequest,
    section_payload: dict[str, Any],
    section_id: str,
) -> dict[str, Any]:
    """执行单章写作；若 future grounding 不合格，则自动触发一次局部修复。"""
    first_output = _normalize_and_validate_section_output(
        request,
        request.invoke_stage("section_writer", build_model_visible_payload(section_payload)),
        section_id,
    )
    issues = _collect_grounding_issues_for_section(first_output, section_id)
    if not issues:
        return first_output

    repair_payload = dict(section_payload)
    repair_payload["revision_request"] = _build_revision_request(section_id, issues).model_dump(
        mode="json",
        exclude_none=True,
    )
    repair_payload["previous_output"] = first_output
    repaired_output = _normalize_and_validate_section_output(
        request,
        request.invoke_stage("section_writer", build_model_visible_payload(repair_payload)),
        section_id,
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


def _compose_evidence_span(paper_id: str, span: Any) -> str:
    """将 evidence_bank 的纸面定位收口成可追溯字符串。"""
    paper_token = str(paper_id or "").strip()
    span_token = str(span or "").strip()
    if not paper_token:
        return span_token
    if not span_token:
        return paper_token
    if span_token.startswith(f"{paper_token}:") or span_token == paper_token:
        return span_token
    return f"{paper_token}:{span_token}"


def _normalize_section_claim_seed(raw_seed: dict[str, Any]) -> dict[str, Any]:
    """收口 comparator 产出的章节级 claim seed。"""
    return {
        "section_id": str(raw_seed.get("section_id") or "").strip(),
        "claim_id": str(raw_seed.get("claim_id") or "").strip(),
        "claim_text": str(raw_seed.get("claim_text") or "").strip(),
        "source_paper_ids": dedupe_string_list(raw_seed.get("source_paper_ids")),
        "evidence_ids": dedupe_string_list(raw_seed.get("evidence_ids")),
        "evidence_spans": _normalize_claim_evidence_spans(raw_seed.get("evidence_spans")),
    }


def _section_claim_seeds_from_legacy_matrix(
    target_section_matrix: dict[str, Any],
    evidence_bank: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """将旧式 comparison_matrix 中的 claim_bank / evidence_bank 临时拼成 seed。"""
    claim_bank = target_section_matrix.get("claim_bank")
    evidence_by_paper: dict[str, list[dict[str, Any]]] = {}
    for evidence in evidence_bank:
        paper_id = str(evidence.get("paper_id") or "").strip()
        if not paper_id:
            continue
        evidence_by_paper.setdefault(paper_id, []).append(evidence)

    if not isinstance(claim_bank, list):
        return []

    section_id = str(target_section_matrix.get("section_id") or "").strip()
    seeds: list[dict[str, Any]] = []
    for claim in claim_bank:
        if not isinstance(claim, dict):
            continue
        source_paper_ids = dedupe_string_list(claim.get("source_paper_ids"))
        evidence_ids: list[str] = []
        evidence_spans: list[str] = []
        for paper_id in source_paper_ids:
            for evidence in evidence_by_paper.get(paper_id, []):
                evidence_id = str(evidence.get("evidence_id") or "").strip()
                if evidence_id and evidence_id not in evidence_ids:
                    evidence_ids.append(evidence_id)
                evidence_span = _compose_evidence_span(paper_id, evidence.get("span"))
                if evidence_span and evidence_span not in evidence_spans:
                    evidence_spans.append(evidence_span)
        seeds.append(
            {
                "section_id": section_id,
                "claim_id": str(claim.get("claim_id") or "").strip(),
                "claim_text": str(claim.get("claim_text") or "").strip(),
                "source_paper_ids": source_paper_ids,
                "evidence_ids": evidence_ids,
                "evidence_spans": evidence_spans,
            }
        )
    return seeds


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
    section_claim_seeds = comparison_out.get("section_claim_seeds")
    if isinstance(section_claim_seeds, list):
        scoped_matrix["section_claim_seeds"] = [
            _normalize_section_claim_seed(seed)
            for seed in section_claim_seeds
            if isinstance(seed, dict) and str(seed.get("section_id")) == section_id
        ]
    else:
        scoped_matrix["section_claim_seeds"] = []

    if not scoped_matrix["section_claim_seeds"]:
        scoped_matrix["section_claim_seeds"] = _section_claim_seeds_from_legacy_matrix(
            target_section_matrix,
            scoped_matrix["evidence_bank"],
        )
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
    section_drafts = section_out.get("section_drafts")
    if not isinstance(section_drafts, list) or not section_drafts:
        raise ValueError(f"section_writer output missing section_drafts for {section_id}")
    for draft in section_drafts:
        if not isinstance(draft, dict) or str(draft.get("section_id")) != section_id:
            raise ValueError(f"section_writer draft is not scoped to target section {section_id}")

    claim_citation = section_out.get("claim_citation")
    claims = claim_citation.get("claims") if isinstance(claim_citation, dict) else None
    if not isinstance(claims, list):
        raise ValueError(f"section_writer output missing claim_citation.claims for {section_id}")
    for claim in claims:
        if not isinstance(claim, dict) or str(claim.get("section_id")) != section_id:
            raise ValueError(f"claim_citation claim is not scoped to target section {section_id}")


def _merge_section_outputs(request: AgentRunRequest, section_outputs: list[dict[str, Any]]) -> dict[str, Any]:
    """将多次 section_writer 调用结果聚合回原有总产物结构。"""
    if not section_outputs:
        raise ValueError("section_writer produced no section outputs")

    first_output = section_outputs[0]
    first_claim_citation = first_output.get("claim_citation")
    if not isinstance(first_claim_citation, dict):
        raise ValueError("section_writer output missing claim_citation object")

    merged: dict[str, Any] = {
        "version": first_output.get("version", 1),
        "topic_id": request.topic_id,
        "highlight_strategy": request.highlight_strategy,
        "section_drafts": [],
        "claim_citation": {
            "version": first_claim_citation.get("version", 1),
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "claims": [],
        },
    }

    merged_section_drafts = merged["section_drafts"]
    merged_claims = merged["claim_citation"]["claims"]
    assert isinstance(merged_section_drafts, list)
    assert isinstance(merged_claims, list)

    for section_out in section_outputs:
        merged_section_drafts.extend(section_out.get("section_drafts", []))
        claim_citation = section_out.get("claim_citation")
        if isinstance(claim_citation, dict):
            merged_claims.extend(claim_citation.get("claims", []))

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

        scoped_planner_outline = _filter_planner_outline_for_section(planner_out, section_id)
        section_paper_ids = _paper_ids_for_section(planner_out, comparator_out, section_id)
        scoped_comparison_matrix = _filter_comparison_matrix_for_section(
            comparator_out,
            section_id,
            section_paper_ids,
        )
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

        section_input = SectionWriterInput(
            topic_id=request.topic_id,
            highlight_strategy=request.highlight_strategy,
            planner_outline=scoped_planner_outline,
            comparison_matrix=scoped_comparison_matrix,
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

    section_path = artifact_path_for(request, "section_draft")
    claim_path = artifact_path_for(request, "claim_citation")
    save_json(section_path, section_out)
    save_json(claim_path, claim_citation)

    request.stage_outputs["section_draft"] = section_out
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
    parser.add_argument("--mock", action="store_true", help="Run with deterministic mock responder")
    return parser.parse_args()


def main() -> None:
    """CLI 入口：单独运行 section_writer。"""
    args = parse_args()
    request = build_agent_run_request(
        config_path=Path(args.run_config).resolve(),
        use_mock=args.mock,
        run_dir_override=Path(args.run_dir).resolve(),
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
