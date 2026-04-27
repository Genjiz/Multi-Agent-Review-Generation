"""Auditor 独立运行模块。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from review_pipeline.artifacts import save_json
from review_pipeline.agent_contracts.auditor import AuditorInput, AuditorOutput
from review_pipeline.agents.runtime import (
    AgentRunRequest,
    AgentRunResult,
    artifact_path_for,
    build_agent_run_request,
    load_json_artifact,
)
from review_pipeline.contracts import assert_strategy_equal, extract_strategy
from review_pipeline.llm.profiles import PROFILE_ENV_MAP
from review_pipeline.validation.schema_runtime import validate_payload


def _compose_review_markdown(intro_out: dict[str, object]) -> str:
    """优先使用完整 review_markdown，否则退化为最小骨架。"""
    review_markdown = str(intro_out.get("review_markdown", ""))
    if review_markdown.strip():
        return review_markdown
    return (
        "# Auto Review Draft\n\n"
        f"## Introduction\n{intro_out.get('intro_markdown', '')}\n\n"
        f"## Conclusion\n{intro_out.get('conclusion_markdown', '')}\n"
    )


_THRESHOLD_ERROR_TYPES = {
    "CLAIM_COVERAGE_BELOW_THRESHOLD",
    "UNSUPPORTED_RATE_ABOVE_THRESHOLD",
}
_THRESHOLD_WARNING_TYPES = {
    "UNSUPPORTED_CLAIMS_PRESENT",
}


def _normalize_threshold_decision(auditor_out: dict[str, object]) -> dict[str, object]:
    """基于 stats 与 thresholds 本地收口放行结论，避免 LLM 在阈值判断上自相矛盾。"""
    thresholds = auditor_out.get("thresholds")
    stats = auditor_out.get("stats")
    if not isinstance(thresholds, dict) or not isinstance(stats, dict):
        return auditor_out

    min_coverage = float(thresholds.get("min_claim_level_citation_coverage", 0.90))
    max_unsupported_rate = float(thresholds.get("max_unsupported_claim_rate", 0.10))
    coverage = float(stats.get("coverage", 0.0))
    unsupported_rate = float(stats.get("unsupported_rate", 1.0))
    unsupported_claims = int(stats.get("unsupported_claims", 0))

    filtered_errors = [
        issue
        for issue in auditor_out.get("errors", [])
        if not isinstance(issue, dict) or str(issue.get("type")) not in _THRESHOLD_ERROR_TYPES
    ]
    filtered_warnings = [
        issue
        for issue in auditor_out.get("warnings", [])
        if not isinstance(issue, dict) or str(issue.get("type")) not in _THRESHOLD_WARNING_TYPES
    ]

    if coverage < min_coverage:
        filtered_errors.append(
            {
                "type": "CLAIM_COVERAGE_BELOW_THRESHOLD",
                "description": f"论断级引用覆盖率 ({coverage:.2%}) 低于阈值 ({min_coverage:.2%})。",
                "location": "global",
                "context": {
                    "calculated_coverage": coverage,
                    "threshold": min_coverage,
                    "coverage_deficit": round(min_coverage - coverage, 12),
                },
            }
        )
    if unsupported_rate > max_unsupported_rate:
        filtered_errors.append(
            {
                "type": "UNSUPPORTED_RATE_ABOVE_THRESHOLD",
                "description": f"无支撑论断比例 ({unsupported_rate:.2%}) 高于阈值 ({max_unsupported_rate:.2%})。",
                "location": "claim_citation",
                "context": {
                    "unsupported_rate": unsupported_rate,
                    "threshold": max_unsupported_rate,
                    "rate_excess": round(unsupported_rate - max_unsupported_rate, 12),
                    "unsupported_claims": unsupported_claims,
                },
            }
        )
    elif unsupported_claims > 0:
        filtered_warnings.append(
            {
                "type": "UNSUPPORTED_CLAIMS_PRESENT",
                "description": f"发现 {unsupported_claims} 个无支撑论断，虽未超过阈值，但需关注。",
                "location": "claim_citation",
                "context": {
                    "unsupported_claims": unsupported_claims,
                    "unsupported_rate": unsupported_rate,
                    "threshold": max_unsupported_rate,
                },
            }
        )

    auditor_out["errors"] = filtered_errors
    auditor_out["warnings"] = filtered_warnings
    auditor_out["ok"] = len(filtered_errors) == 0
    return auditor_out


def run_auditor_agent(request: AgentRunRequest) -> AgentRunResult:
    """运行 auditor，并写回审计产物。"""
    intro_out = load_json_artifact(
        request,
        stage_key="intro_conclusion_draft",
        artifact_key="intro_conclusion_draft",
    )
    claim_citation = load_json_artifact(
        request,
        stage_key="claim_citation",
        artifact_key="claim_citation",
    )

    final_review_path = request.artifact_paths.get("final_review") or artifact_path_for(request, "final_review")
    claim_output_path = request.artifact_paths.get("claim_citation") or artifact_path_for(request, "claim_citation")

    review_markdown = (
        final_review_path.read_text(encoding="utf-8")
        if final_review_path.exists()
        else _compose_review_markdown(intro_out)
    )

    auditor_input = AuditorInput(
        topic_id=request.topic_id,
        highlight_strategy=request.highlight_strategy,
        review_file=str(final_review_path).replace("\\", "/"),
        review_markdown=review_markdown,
        claim_citation_file=str(claim_output_path).replace("\\", "/"),
        claim_citation=claim_citation,
        reference_registry_file=str(request.reference_registry_path).replace("\\", "/"),
        reference_registry=request.reference_registry,
        thresholds={
            "min_claim_level_citation_coverage": float(
                request.validation_thresholds.get("min_claim_level_citation_coverage", 0.90)
            ),
            "max_unsupported_claim_rate": float(
                request.validation_thresholds.get("max_unsupported_claim_rate", 0.10)
            ),
        },
        highlight_payload=request.highlight_payloads.get("auditor"),
        highlight_payload_meta=request.highlight_payload_metas.get("auditor"),
    )
    auditor_payload = auditor_input.model_dump(mode="json", exclude_none=True)
    auditor_output = AuditorOutput.model_validate(request.invoke_stage("auditor", auditor_payload))
    auditor_out = auditor_output.model_dump(mode="json", exclude_none=True)
    auditor_out = _normalize_threshold_decision(auditor_out)
    assert_strategy_equal(extract_strategy(auditor_out), request.highlight_strategy, "auditor output")
    validate_payload(auditor_out, request.schemas["audit_report"], schema_name=str(request.schema_paths["audit_report"]))

    auditor_report_path = artifact_path_for(request, "auditor_report")
    audit_summary_path = artifact_path_for(request, "audit_summary")

    save_json(auditor_report_path, auditor_out)
    save_json(audit_summary_path, auditor_out)

    request.stage_outputs["auditor_report"] = auditor_out
    request.artifact_paths["auditor_report"] = auditor_report_path
    request.artifact_paths["audit_summary"] = audit_summary_path
    return AgentRunResult(
        agent_name="auditor",
        output=auditor_out,
        artifacts={"auditor_report": auditor_report_path, "audit_summary": audit_summary_path},
    )


def parse_args() -> argparse.Namespace:
    """解析 auditor 独立运行命令行参数。"""
    parser = argparse.ArgumentParser(description="Run auditor agent only")
    parser.add_argument("--run-config", default="configs/run.yaml", help="Path to run.yaml")
    parser.add_argument("--run-dir", required=True, help="Existing run directory to read upstream artifacts")
    parser.add_argument("--topic-id", default=None)
    parser.add_argument("--llm-profile", default=None, choices=sorted(PROFILE_ENV_MAP))
    parser.add_argument("--mock", action="store_true", help="Run with deterministic mock responder")
    return parser.parse_args()


def main() -> None:
    """CLI 入口：单独运行 auditor。"""
    args = parse_args()
    request = build_agent_run_request(
        config_path=Path(args.run_config).resolve(),
        use_mock=args.mock,
        run_dir_override=Path(args.run_dir).resolve(),
        topic_id_override=args.topic_id,
        llm_profile_override=args.llm_profile,
    )
    result = run_auditor_agent(request)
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
