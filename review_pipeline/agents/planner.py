"""Planner 独立运行模块。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from review_pipeline.artifacts import save_json
from review_pipeline.agent_contracts.planner import PlannerInput, PlannerOutput
from review_pipeline.agents.runtime import (
    AgentRunRequest,
    AgentRunResult,
    _default_review_constraints,
    artifact_path_for,
    build_agent_run_request,
    normalize_planner_canonical_titles,
)
from review_pipeline.contracts import (
    assert_strategy_equal,
    build_model_visible_payload,
    extract_strategy,
    normalize_outline_payload,
    runtime_generated_at_utc,
)
from review_pipeline.validation.schema_runtime import validate_payload
from review_pipeline.llm.profiles import PROFILE_ENV_MAP


def run_planner_agent(request: AgentRunRequest) -> AgentRunResult:
    """运行 planner，并将结构化大纲结果写回 run_dir。"""
    planner_input = PlannerInput(
        topic_id=request.topic_id,
        highlight_strategy=request.highlight_strategy,
        papers=request.agent_papers,
        highlight_payload=request.highlight_payloads.get("planner"),
        constraints=_default_review_constraints(),
    )
    planner_payload = build_model_visible_payload(planner_input.model_dump(mode="json", exclude_none=True))
    planner_response = request.invoke_stage("planner", planner_payload)
    planner_candidate = dict(planner_response)
    # `version`、`generated_at_utc` 与完整策略对象由 runtime 固定注入，避免让大模型回显协议元数据。
    planner_candidate["version"] = 1
    planner_candidate["generated_at_utc"] = str(
        planner_candidate.get("generated_at_utc") or runtime_generated_at_utc()
    )
    planner_candidate["highlight_strategy"] = request.highlight_strategy
    planner_output = PlannerOutput.model_validate(planner_candidate)
    planner_out = normalize_outline_payload(planner_output.model_dump(mode="json", exclude_none=True))
    planner_out = normalize_planner_canonical_titles(planner_out)
    assert_strategy_equal(extract_strategy(planner_out), request.highlight_strategy, "planner output")
    validate_payload(planner_out, request.schemas["outline"], schema_name=str(request.schema_paths["outline"]))

    planner_path = artifact_path_for(request, "planner_outline")
    save_json(planner_path, planner_out)
    request.stage_outputs["planner_outline"] = planner_out
    request.artifact_paths["planner_outline"] = planner_path
    return AgentRunResult(
        agent_name="planner",
        output=planner_out,
        artifacts={"planner_outline": planner_path},
    )


def parse_args() -> argparse.Namespace:
    """解析 planner 独立运行命令行参数。"""
    parser = argparse.ArgumentParser(description="Run planner agent only")
    parser.add_argument("--run-config", default="configs/run.yaml", help="Path to run.yaml")
    parser.add_argument("--run-dir", default=None, help="Optional run directory override")
    parser.add_argument("--topic-id", default=None)
    parser.add_argument("--llm-profile", default=None, choices=sorted(PROFILE_ENV_MAP))
    parser.add_argument("--mock", action="store_true", help="Run with deterministic mock responder")
    return parser.parse_args()


def main() -> None:
    """CLI 入口：单独运行 planner。"""
    args = parse_args()
    request = build_agent_run_request(
        config_path=Path(args.run_config).resolve(),
        use_mock=args.mock,
        run_dir_override=Path(args.run_dir).resolve() if args.run_dir else None,
        topic_id_override=args.topic_id,
        llm_profile_override=args.llm_profile,
    )
    result = run_planner_agent(request)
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
