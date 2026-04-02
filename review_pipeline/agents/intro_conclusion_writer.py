"""Intro / Conclusion Writer 独立运行模块。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from review_pipeline.artifacts import save_json, save_markdown
from review_pipeline.agent_contracts.intro_conclusion_writer import (
    IntroConclusionWriterInput,
    IntroConclusionWriterOutput,
)
from review_pipeline.agents.runtime import (
    AgentRunRequest,
    AgentRunResult,
    artifact_path_from_output_key,
    build_agent_run_request,
    load_json_artifact,
)
from review_pipeline.contracts import assert_strategy_equal, extract_strategy, normalize_intro_payload


def _normalize_future_directions(raw_future_directions: object) -> list[str]:
    """将模型返回的未来方向对象列表收口为合同要求的字符串列表。"""
    if not isinstance(raw_future_directions, list):
        return []

    normalized: list[str] = []
    for item in raw_future_directions:
        if isinstance(item, str):
            token = item.strip()
            if token:
                normalized.append(token)
            continue
        if isinstance(item, dict):
            token = str(item.get("description") or item.get("text") or item.get("title") or "").strip()
            if token:
                normalized.append(token)
            continue
        if item is not None:
            token = str(item).strip()
            if token:
                normalized.append(token)
    return normalized


def _prepare_intro_conclusion_raw_output(raw_payload: dict[str, object]) -> dict[str, object]:
    """在严格合同校验前，收口 intro_conclusion_writer 常见的宽松输出格式。"""
    prepared = dict(raw_payload)
    prepared["version"] = 1
    prepared["future_directions"] = _normalize_future_directions(prepared.get("future_directions"))
    return prepared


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


def run_intro_conclusion_writer_agent(request: AgentRunRequest) -> AgentRunResult:
    """运行 intro_conclusion_writer，并写回引言/结论产物。"""
    planner_out = load_json_artifact(
        request,
        stage_key="planner_outline",
        output_cfg_key="planner_outline_file",
        default_relative_path="intermediate/planner_outline.json",
    )
    section_out = load_json_artifact(
        request,
        stage_key="section_draft",
        output_cfg_key="section_draft_file",
        default_relative_path="intermediate/section_draft.json",
    )
    claim_citation = load_json_artifact(
        request,
        stage_key="claim_citation",
        output_cfg_key="claim_citation_file",
        default_relative_path="final/claim_citation_final.json",
    )

    intro_input = IntroConclusionWriterInput(
        topic_id=request.topic_id,
        highlight_strategy=request.highlight_strategy,
        planner_outline=planner_out,
        section_drafts=section_out.get("section_drafts", []),
        claim_citation=claim_citation,
        reference_registry=request.reference_registry,
    )
    intro_payload = intro_input.model_dump(mode="json", exclude_none=True)
    intro_output = IntroConclusionWriterOutput.model_validate(
        _prepare_intro_conclusion_raw_output(request.invoke_stage("intro_conclusion_writer", intro_payload))
    )
    intro_out = normalize_intro_payload(intro_output.model_dump(mode="json", exclude_none=True))
    assert_strategy_equal(extract_strategy(intro_out), request.highlight_strategy, "intro_conclusion_writer output")

    intro_path = artifact_path_from_output_key(
        request,
        output_cfg_key="intro_conclusion_draft_file",
        default_relative_path="intermediate/intro_conclusion_draft.json",
    )
    final_review_path = artifact_path_from_output_key(
        request,
        output_cfg_key="final_review_file",
        default_relative_path="final/review_final.md",
    )
    review_markdown = _compose_review_markdown(intro_out)

    save_json(intro_path, intro_out)
    save_markdown(final_review_path, review_markdown)

    request.stage_outputs["intro_conclusion_draft"] = intro_out
    request.artifact_paths["intro_conclusion_draft"] = intro_path
    request.artifact_paths["final_review"] = final_review_path
    return AgentRunResult(
        agent_name="intro_conclusion_writer",
        output=intro_out,
        artifacts={"intro_conclusion_draft": intro_path, "final_review": final_review_path},
    )


def parse_args() -> argparse.Namespace:
    """解析 intro_conclusion_writer 独立运行命令行参数。"""
    parser = argparse.ArgumentParser(description="Run intro_conclusion_writer agent only")
    parser.add_argument("--run-config", default="configs/run.yaml", help="Path to run.yaml")
    parser.add_argument("--run-dir", required=True, help="Existing run directory to read upstream artifacts")
    parser.add_argument("--mock", action="store_true", help="Run with deterministic mock responder")
    return parser.parse_args()


def main() -> None:
    """CLI 入口：单独运行 intro_conclusion_writer。"""
    args = parse_args()
    request = build_agent_run_request(
        config_path=Path(args.run_config).resolve(),
        use_mock=args.mock,
        run_dir_override=Path(args.run_dir).resolve(),
    )
    result = run_intro_conclusion_writer_agent(request)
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
