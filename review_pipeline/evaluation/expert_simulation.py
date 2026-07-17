"""LLM 专家角色模拟评价运行与落盘。"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from review_pipeline.artifacts import save_json
from review_pipeline.config import load_run_config
from review_pipeline.llm.adapter import create_model, invoke_json
from review_pipeline.llm.profiles import (
    apply_runtime_llm_profile_override,
    build_llm_runtime_config,
    resolve_runtime_llm_config,
)
from review_pipeline.runtime_env import load_dotenv_if_exists


EXPERT_DIMENSION_KEYS = (
    "research_inspiration_value",
    "reading_efficiency_gain",
    "scholarly_support_value",
)
EXPERT_DIMENSION_LABEL_ALIASES = {
    "研究启发价值": "research_inspiration_value",
    "阅读效率增益": "reading_efficiency_gain",
    "科研辅助价值": "scholarly_support_value",
}
LEGACY_EXPERT_DIMENSION_KEYS = (
    "research_gap_quality",
    "cross_paper_synthesis",
    "grounding",
)
LEGACY_EXPERT_DIMENSION_LABEL_ALIASES = {
    "研究空白提炼质量": "research_gap_quality",
    "跨文献综合质量": "cross_paper_synthesis",
    "事实依据充分性": "grounding",
}
EXPERT_PROMPT_VERSION = "v3"
EXPERT_AGENT_NAME = "review_expert_simulation"
DEFAULT_EXPERT_MAX_RETRIES = 0
DEFAULT_EXPERT_TIMEOUT_SECONDS = 180.0


def resolve_expert_simulation_output_dir(review_file: Path, judge_profile: str = "deepseek") -> Path:
    normalized_review_file = Path(review_file).resolve()
    run_dir = (
        normalized_review_file.parent.parent
        if normalized_review_file.parent.name == "final"
        else normalized_review_file.parent
    )
    return (run_dir / "evaluation" / f"{judge_profile}_expert_simulation").resolve()


def parse_expert_simulation_output(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("Expert simulation output must be a JSON object")

    scores = _normalize_dimension_mapping(payload.get("scores"), "scores")
    reasons = _normalize_dimension_mapping(payload.get("dimension_reasons"), "dimension_reasons")
    missing_scores = [key for key in EXPERT_DIMENSION_KEYS if key not in scores]
    if missing_scores:
        raise ValueError(f"Expert simulation scores missing keys: {missing_scores}")
    missing_reasons = [key for key in EXPERT_DIMENSION_KEYS if key not in reasons]
    if missing_reasons:
        raise ValueError(f"Expert simulation dimension_reasons missing keys: {missing_reasons}")

    normalized_scores: dict[str, float] = {}
    normalized_reasons: dict[str, str] = {}
    for key in EXPERT_DIMENSION_KEYS:
        raw_score = scores[key]
        if not isinstance(raw_score, (int, float)):
            raise ValueError(f"Expert simulation score for {key} must be numeric")
        score = float(raw_score)
        if score < 1.0 or score > 10.0:
            raise ValueError(f"Expert simulation score for {key} must be within 1-10")
        normalized_scores[key] = score

        reason = str(reasons[key]).strip()
        if not reason:
            raise ValueError(f"Expert simulation reason for {key} must be non-empty")
        normalized_reasons[key] = reason

    topic_id = str(payload.get("topic_id", "")).strip()
    candidate_id = str(payload.get("candidate_id", "")).strip()
    overall_summary = str(payload.get("overall_summary", "")).strip()
    judge_model = str(payload.get("judge_model", "")).strip()
    if not topic_id or not candidate_id or not overall_summary or not judge_model:
        raise ValueError("Expert simulation output must include judge_model/topic_id/candidate_id/overall_summary")

    confidence_raw = payload.get("confidence")
    if not isinstance(confidence_raw, (int, float)):
        raise ValueError("Expert simulation confidence must be numeric")
    confidence = float(confidence_raw)
    if confidence < 0.0 or confidence > 1.0:
        raise ValueError("Expert simulation confidence must be within 0-1")

    return {
        "judge_family": str(payload.get("judge_family") or "deepseek"),
        "judge_model": judge_model,
        "judge_prompt_version": EXPERT_PROMPT_VERSION,
        "topic_id": topic_id,
        "candidate_id": candidate_id,
        "scores": normalized_scores,
        "dimension_reasons": normalized_reasons,
        "overall_summary": overall_summary,
        "confidence": confidence,
    }


def run_expert_simulation(
    *,
    config_path: Path,
    review_file: Path,
    topic_id: str,
    candidate_id: str,
    condition_id: str,
    llm_profile: str | None = None,
    output_dir: Path | None = None,
    use_mock: bool = False,
) -> dict[str, Any]:
    review_file = Path(review_file).resolve()
    project_root = Path(config_path).resolve().parent.parent
    load_dotenv_if_exists(project_root / ".env")
    resolved_config = load_run_config(config_path)
    if use_mock:
        resolved_llm_cfg = apply_runtime_llm_profile_override(
            resolved_config["runtime"].get("llm"),
            profile_override=llm_profile,
        )
        runtime_cfg = None
        judge_profile = str(resolved_llm_cfg.get("profile") or "deepseek")
    else:
        llm_cfg = resolve_runtime_llm_config(
            resolved_config["runtime"].get("llm"),
            profile_override=llm_profile,
        )
        runtime_cfg, resolved_llm_cfg = build_llm_runtime_config(llm_cfg)
        if runtime_cfg.max_retries is None:
            runtime_cfg.max_retries = DEFAULT_EXPERT_MAX_RETRIES
        if runtime_cfg.timeout is None:
            runtime_cfg.timeout = DEFAULT_EXPERT_TIMEOUT_SECONDS
        judge_profile = str(resolved_llm_cfg.get("profile") or "deepseek")

    resolved_output_dir = (
        Path(output_dir).resolve()
        if output_dir is not None
        else resolve_expert_simulation_output_dir(review_file, judge_profile=judge_profile)
    )
    resolved_output_dir.mkdir(parents=True, exist_ok=True)

    review_markdown = review_file.read_text(encoding="utf-8")
    prompt_text = (project_root / "prompts" / "review_expert_simulation.md").read_text(encoding="utf-8")
    payload = {
        "topic_id": topic_id,
        "candidate_id": candidate_id,
        "condition_id": condition_id,
        "judge_prompt_version": EXPERT_PROMPT_VERSION,
        "review_markdown": review_markdown,
        "dimensions": list(EXPERT_DIMENSION_KEYS),
    }
    save_json(resolved_output_dir / "input_payload.json", payload)

    if use_mock:
        raw_result = _mock_expert_simulation_output(
            topic_id=topic_id,
            candidate_id=candidate_id,
            judge_profile=judge_profile,
        )
        (resolved_output_dir / "expert_request.txt").write_text(prompt_text + "\n", encoding="utf-8")
        (resolved_output_dir / "expert_response_raw.txt").write_text(
            json.dumps(raw_result, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    else:
        assert runtime_cfg is not None
        model = create_model(runtime_cfg)
        raw_result = invoke_json(
            model=model,
            agent_name=EXPERT_AGENT_NAME,
            prompt_text=prompt_text,
            payload=payload,
            format_instructions="Return ONLY one JSON object for llm expert simulation.",
            request_dump_path=resolved_output_dir / "expert_request.txt",
            response_dump_path=resolved_output_dir / "expert_response_raw.txt",
        )

    raw_result["judge_family"] = judge_profile
    if use_mock:
        raw_result["judge_model"] = str(raw_result.get("judge_model") or resolved_llm_cfg.get("model"))
    else:
        raw_result["judge_model"] = str(resolved_llm_cfg.get("model"))
    raw_result["topic_id"] = str(raw_result.get("topic_id") or topic_id)
    raw_result["candidate_id"] = str(raw_result.get("candidate_id") or candidate_id)

    parsed = parse_expert_simulation_output(raw_result)
    parsed["condition_id"] = condition_id
    parsed["overall_mean"] = sum(parsed["scores"].values()) / len(EXPERT_DIMENSION_KEYS)
    result_json = resolved_output_dir / "llm_expert_simulation_result.json"
    result_csv = resolved_output_dir / "llm_expert_simulation_scores.csv"
    save_json(result_json, parsed)
    _write_result_csv(result_csv, parsed)
    return {
        "output_dir": resolved_output_dir,
        "result": parsed,
        "artifacts": {
            "input_payload": resolved_output_dir / "input_payload.json",
            "result_json": result_json,
            "result_csv": result_csv,
        },
    }


def _normalize_dimension_mapping(raw_mapping: object, field_name: str) -> dict[str, Any]:
    if not isinstance(raw_mapping, dict):
        raise ValueError(f"Expert simulation output must contain {field_name} object")

    normalized: dict[str, Any] = {}
    for raw_key, value in raw_mapping.items():
        if _is_legacy_dimension_key(raw_key):
            raise ValueError(
                "Expert simulation output contains legacy or absolute-judge dimension; rerun with rubric v3"
            )
        key = _resolve_dimension_key(raw_key)
        if key is None:
            raise ValueError(f"Expert simulation {field_name} contains unexpected dimension: {raw_key}")
        if key in normalized:
            raise ValueError(f"Expert simulation {field_name} contains duplicate dimension: {raw_key}")
        normalized[key] = value
    return normalized


def _resolve_dimension_key(raw_key: object) -> str | None:
    normalized = str(raw_key).strip().replace("（", "(").replace("）", ")")
    if normalized in EXPERT_DIMENSION_KEYS:
        return normalized
    if normalized in EXPERT_DIMENSION_LABEL_ALIASES:
        return EXPERT_DIMENSION_LABEL_ALIASES[normalized]
    if "(" in normalized and normalized.endswith(")"):
        prefix, suffix = normalized[:-1].split("(", 1)
        prefix = prefix.strip()
        suffix = suffix.strip()
        if suffix in EXPERT_DIMENSION_KEYS:
            return suffix
        if prefix in EXPERT_DIMENSION_LABEL_ALIASES:
            return EXPERT_DIMENSION_LABEL_ALIASES[prefix]
    return None


def _is_legacy_dimension_key(raw_key: object) -> bool:
    normalized = str(raw_key).strip().replace("（", "(").replace("）", ")")
    if normalized in LEGACY_EXPERT_DIMENSION_KEYS or normalized in LEGACY_EXPERT_DIMENSION_LABEL_ALIASES:
        return True
    if "(" in normalized and normalized.endswith(")"):
        prefix, suffix = normalized[:-1].split("(", 1)
        prefix = prefix.strip()
        suffix = suffix.strip()
        return suffix in LEGACY_EXPERT_DIMENSION_KEYS or prefix in LEGACY_EXPERT_DIMENSION_LABEL_ALIASES
    return False


def _write_result_csv(path: Path, result: dict[str, Any]) -> None:
    fieldnames = [
        "judge_family",
        "judge_model",
        "judge_prompt_version",
        "topic_id",
        "candidate_id",
        "condition_id",
        *EXPERT_DIMENSION_KEYS,
        "overall_mean",
        "confidence",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerow(
            {
                "judge_family": result["judge_family"],
                "judge_model": result["judge_model"],
                "judge_prompt_version": result["judge_prompt_version"],
                "topic_id": result["topic_id"],
                "candidate_id": result["candidate_id"],
                "condition_id": result["condition_id"],
                **{key: result["scores"][key] for key in EXPERT_DIMENSION_KEYS},
                "overall_mean": result["overall_mean"],
                "confidence": result["confidence"],
            }
        )


def _mock_expert_simulation_output(*, topic_id: str, candidate_id: str, judge_profile: str) -> dict[str, Any]:
    return {
        "judge_family": judge_profile,
        "judge_model": f"{judge_profile}-mock-model",
        "topic_id": topic_id,
        "candidate_id": candidate_id,
        "scores": {
            "research_inspiration_value": 8,
            "reading_efficiency_gain": 8,
            "scholarly_support_value": 8,
        },
        "dimension_reasons": {
            "research_inspiration_value": "mock 研究启发价值评价。",
            "reading_efficiency_gain": "mock 阅读效率增益评价。",
            "scholarly_support_value": "mock 科研辅助价值评价。",
        },
        "overall_summary": "mock expert simulation output.",
        "confidence": 0.7,
    }
