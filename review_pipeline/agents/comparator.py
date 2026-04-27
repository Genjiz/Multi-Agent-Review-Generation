"""Comparator 独立运行模块。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from review_pipeline.artifacts import save_json
from review_pipeline.agent_contracts.comparator import ComparatorInput, ComparatorOutput
from review_pipeline.agents.runtime import (
    AgentRunRequest,
    AgentRunResult,
    artifact_path_for,
    build_agent_run_request,
    load_json_artifact,
)
from review_pipeline.contracts import (
    assert_strategy_equal,
    build_comparator_visible_payload,
    dedupe_string_list,
    extract_strategy,
    normalize_comparison_matrix_payload,
    runtime_generated_at_utc,
)
from review_pipeline.llm.profiles import PROFILE_ENV_MAP
from review_pipeline.validation.schema_runtime import validate_payload


def _normalize_dimension_names(raw_dimensions: Any) -> tuple[list[str], dict[str, str]]:
    """将模型可能返回的对象型维度收口为合同中的字符串列表。"""
    if not isinstance(raw_dimensions, list):
        return [], {}

    normalized_dimensions: list[str] = []
    dimension_key_map: dict[str, str] = {}
    for index, item in enumerate(raw_dimensions, start=1):
        if isinstance(item, str):
            token = item.strip()
            if token:
                normalized_dimensions.append(token)
            continue
        if not isinstance(item, dict):
            continue

        dimension_name = str(item.get("name") or item.get("dimension_id") or f"dimension_{index}").strip()
        if not dimension_name:
            continue
        normalized_dimensions.append(dimension_name)

        dimension_id = str(item.get("dimension_id") or "").strip()
        if dimension_id:
            dimension_key_map[dimension_id] = dimension_name
        dimension_key_map[dimension_name] = dimension_name
    return normalized_dimensions, dimension_key_map


def _normalize_section_matrix_raw_output(section_matrix: dict[str, Any]) -> dict[str, Any]:
    """在严格合同校验前，收口单个章节比较包内的宽松字段格式。"""
    prepared = dict(section_matrix)
    normalized_dimensions, dimension_key_map = _normalize_dimension_names(prepared.get("dimensions"))
    prepared["dimensions"] = normalized_dimensions

    items = prepared.get("items")
    if isinstance(items, list):
        for item in items:
            if not isinstance(item, dict):
                continue
            dimension_values = item.get("dimension_values")
            if isinstance(dimension_values, dict) and dimension_key_map:
                normalized_values: dict[str, str] = {}
                for key, value in dimension_values.items():
                    normalized_key = dimension_key_map.get(str(key), str(key))
                    normalized_values[normalized_key] = value
                item["dimension_values"] = normalized_values
            elif isinstance(dimension_values, list) and normalized_dimensions:
                item["dimension_values"] = {
                    dimension_name: str(value)
                    for dimension_name, value in zip(normalized_dimensions, dimension_values)
                    if value is not None
                }

            evidence_spans = item.get("evidence_spans")
            if isinstance(evidence_spans, list):
                item["evidence_spans"] = [str(span) for span in evidence_spans if span is not None]

    claim_bank = prepared.get("claim_bank")
    if isinstance(claim_bank, list):
        normalized_claim_bank: list[dict[str, Any]] = []
        for claim in claim_bank:
            if not isinstance(claim, dict):
                continue
            normalized_claim = dict(claim)
            normalized_claim["claim_id"] = str(normalized_claim.get("claim_id") or "").strip()
            normalized_claim["claim_text"] = str(
                normalized_claim.get("claim_text") or normalized_claim.get("text") or ""
            ).strip()
            normalized_claim["source_paper_ids"] = dedupe_string_list(normalized_claim.get("source_paper_ids"))
            normalized_claim_bank.append(normalized_claim)
        prepared["claim_bank"] = normalized_claim_bank
    return prepared


def _normalize_section_claim_seed_raw_output(section_claim_seed: dict[str, Any]) -> dict[str, Any]:
    """在严格合同校验前，收口单个章节 seed 的宽松字段格式。"""
    prepared = dict(section_claim_seed)
    prepared["section_id"] = str(prepared.get("section_id") or "").strip()
    prepared["claim_id"] = str(prepared.get("claim_id") or "").strip()
    prepared["claim_text"] = str(prepared.get("claim_text") or "").strip()
    prepared["source_paper_ids"] = dedupe_string_list(prepared.get("source_paper_ids"))
    prepared["evidence_ids"] = dedupe_string_list(prepared.get("evidence_ids"))
    raw_spans = prepared.get("evidence_spans")
    if isinstance(raw_spans, list):
        prepared["evidence_spans"] = [str(span) for span in raw_spans if span is not None]
    else:
        prepared["evidence_spans"] = []
    return prepared


def _compose_evidence_span(paper_id: str, span: str | None) -> str:
    """将 evidence_bank 的 paper/span 组合成可追溯的定位字符串。"""
    paper_token = str(paper_id or "").strip()
    span_token = str(span or "").strip()
    if not paper_token:
        return span_token
    if not span_token:
        return paper_token
    if span_token.startswith(f"{paper_token}:") or span_token == paper_token:
        return span_token
    return f"{paper_token}:{span_token}"


def _build_section_claim_seeds(comparison_out: dict[str, Any]) -> list[dict[str, Any]]:
    """从章节矩阵与 evidence_bank 回放生成 section_writer 可消费的 seed。"""
    evidence_bank = comparison_out.get("evidence_bank")
    evidence_items = evidence_bank if isinstance(evidence_bank, list) else []
    evidence_by_paper: dict[str, list[dict[str, Any]]] = {}
    for evidence in evidence_items:
        if not isinstance(evidence, dict):
            continue
        paper_id = str(evidence.get("paper_id") or "").strip()
        if not paper_id:
            continue
        evidence_by_paper.setdefault(paper_id, []).append(evidence)

    section_claim_seeds: list[dict[str, Any]] = []
    section_matrices = comparison_out.get("section_matrices")
    if not isinstance(section_matrices, list):
        return section_claim_seeds

    for section_matrix in section_matrices:
        if not isinstance(section_matrix, dict):
            continue
        section_id = str(section_matrix.get("section_id") or "").strip()
        if not section_id:
            continue
        claim_bank = section_matrix.get("claim_bank")
        if not isinstance(claim_bank, list):
            continue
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
            section_claim_seeds.append(
                {
                    "section_id": section_id,
                    "claim_id": str(claim.get("claim_id") or "").strip(),
                    "claim_text": str(claim.get("claim_text") or "").strip(),
                    "source_paper_ids": source_paper_ids,
                    "evidence_ids": evidence_ids,
                    "evidence_spans": evidence_spans,
                }
            )
    return section_claim_seeds


def _prepare_comparator_raw_output(raw_payload: dict[str, Any]) -> dict[str, Any]:
    """在严格合同校验前，收口真实模型常见的宽松返回格式。"""
    prepared = dict(raw_payload)
    prepared["version"] = 1

    section_matrices = prepared.get("section_matrices")
    if isinstance(section_matrices, list):
        prepared["section_matrices"] = [
            _normalize_section_matrix_raw_output(section_matrix)
            for section_matrix in section_matrices
            if isinstance(section_matrix, dict)
        ]
        return prepared

    return _normalize_section_matrix_raw_output(prepared)


def run_comparator_agent(request: AgentRunRequest) -> AgentRunResult:
    """运行 comparator，并写回 comparison_matrix 中间产物。"""
    planner_out = load_json_artifact(
        request,
        stage_key="planner_outline",
        artifact_key="planner_outline",
    )
    comparator_input = ComparatorInput(
        topic_id=request.topic_id,
        planner_outline=planner_out,
        papers=request.agent_papers,
        highlight_payload=request.highlight_payloads.get("comparator"),
    )
    comparator_payload = build_comparator_visible_payload(comparator_input.model_dump(mode="json", exclude_none=True))
    raw_output = request.invoke_stage("comparator", comparator_payload)
    comparator_candidate = normalize_comparison_matrix_payload(_prepare_comparator_raw_output(raw_output))
    section_claim_seeds = comparator_candidate.get("section_claim_seeds")
    if isinstance(section_claim_seeds, list) and section_claim_seeds:
        comparator_candidate["section_claim_seeds"] = [
            _normalize_section_claim_seed_raw_output(section_claim_seed)
            for section_claim_seed in section_claim_seeds
            if isinstance(section_claim_seed, dict)
        ]
    else:
        comparator_candidate["section_claim_seeds"] = _build_section_claim_seeds(comparator_candidate)
    comparator_candidate["generated_at_utc"] = str(
        comparator_candidate.get("generated_at_utc") or runtime_generated_at_utc()
    )
    comparator_candidate["highlight_strategy"] = request.highlight_strategy
    comparator_output = ComparatorOutput.model_validate(comparator_candidate)
    comparator_out = normalize_comparison_matrix_payload(comparator_output.model_dump(mode="json", exclude_none=True))
    assert_strategy_equal(extract_strategy(comparator_out), request.highlight_strategy, "comparator output")
    validate_payload(
        comparator_out,
        request.schemas["comparison_matrix"],
        schema_name=str(request.schema_paths["comparison_matrix"]),
    )

    comparison_path = artifact_path_for(request, "comparison_matrix")
    save_json(comparison_path, comparator_out)
    request.stage_outputs["comparison_matrix"] = comparator_out
    request.artifact_paths["comparison_matrix"] = comparison_path
    return AgentRunResult(
        agent_name="comparator",
        output=comparator_out,
        artifacts={"comparison_matrix": comparison_path},
    )


def parse_args() -> argparse.Namespace:
    """解析 comparator 独立运行命令行参数。"""
    parser = argparse.ArgumentParser(description="Run comparator agent only")
    parser.add_argument("--run-config", default="configs/run.yaml", help="Path to run.yaml")
    parser.add_argument("--run-dir", required=True, help="Existing run directory to read upstream planner output")
    parser.add_argument("--topic-id", default=None)
    parser.add_argument("--llm-profile", default=None, choices=sorted(PROFILE_ENV_MAP))
    parser.add_argument("--mock", action="store_true", help="Run with deterministic mock responder")
    return parser.parse_args()


def main() -> None:
    """CLI 入口：单独运行 comparator。"""
    args = parse_args()
    request = build_agent_run_request(
        config_path=Path(args.run_config).resolve(),
        use_mock=args.mock,
        run_dir_override=Path(args.run_dir).resolve(),
        topic_id_override=args.topic_id,
        llm_profile_override=args.llm_profile,
    )
    result = run_comparator_agent(request)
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
