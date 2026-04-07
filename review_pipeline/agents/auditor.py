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
    artifact_path_from_output_key,
    build_agent_run_request,
    load_json_artifact,
)
from review_pipeline.contracts import assert_strategy_equal, extract_strategy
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


def run_auditor_agent(request: AgentRunRequest) -> AgentRunResult:
    """运行 auditor，并写回审计产物。"""
    intro_out = load_json_artifact(
        request,
        stage_key="intro_conclusion_draft",
        output_cfg_key="intro_conclusion_draft_file",
        default_relative_path="intermediate/intro_conclusion_draft.json",
    )
    claim_citation = load_json_artifact(
        request,
        stage_key="claim_citation",
        output_cfg_key="claim_citation_file",
        default_relative_path="final/claim_citation_final.json",
    )

    final_review_path = request.artifact_paths.get("final_review") or artifact_path_from_output_key(
        request,
        output_cfg_key="final_review_file",
        default_relative_path="final/review_final.md",
    )
    claim_output_path = request.artifact_paths.get("claim_citation") or artifact_path_from_output_key(
        request,
        output_cfg_key="claim_citation_file",
        default_relative_path="final/claim_citation_final.json",
    )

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
    assert_strategy_equal(extract_strategy(auditor_out), request.highlight_strategy, "auditor output")
    validate_payload(auditor_out, request.schemas["audit_report"], schema_name=str(request.schema_paths["audit_report"]))

    auditor_report_path = artifact_path_from_output_key(
        request,
        output_cfg_key="auditor_report_file",
        default_relative_path="intermediate/auditor_report.json",
    )
    audit_summary_path = artifact_path_from_output_key(
        request,
        output_cfg_key="audit_summary_file",
        default_relative_path="final/audit_summary.json",
    )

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
    parser.add_argument("--mock", action="store_true", help="Run with deterministic mock responder")
    return parser.parse_args()


def main() -> None:
    """CLI 入口：单独运行 auditor。"""
    args = parse_args()
    request = build_agent_run_request(
        config_path=Path(args.run_config).resolve(),
        use_mock=args.mock,
        run_dir_override=Path(args.run_dir).resolve(),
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
