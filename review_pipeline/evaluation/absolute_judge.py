"""绝对评分 judge 运行与聚合。"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from review_pipeline.artifacts import save_json
from review_pipeline.config import load_run_config
from review_pipeline.llm.adapter import create_model, invoke_json
from review_pipeline.llm.profiles import build_llm_runtime_config, resolve_runtime_llm_config
from review_pipeline.runtime_env import load_dotenv_if_exists


DIMENSION_KEYS = (
    "coverage",
    "contribution_recognition",
    "cross_paper_synthesis",
    "structure_coherence",
    "academic_writing",
    "grounding",
)
DIMENSION_LABEL_ALIASES = {
    "关键信息覆盖度": "coverage",
    "核心贡献识别准确性": "contribution_recognition",
    "跨文献综合与比较深度": "cross_paper_synthesis",
    "结构逻辑与篇章连贯性": "structure_coherence",
    "学术表达规范性": "academic_writing",
    "事实依据充分性": "grounding",
}
LEGACY_DIMENSION_KEYS = ("research_gap_quality",)
LEGACY_DIMENSION_LABEL_ALIASES = {
    "研究空白提炼质量": "research_gap_quality",
}
JUDGE_PROMPT_VERSION = "v2"
JUDGE_AGENT_NAME = "review_absolute_judge"
DEFAULT_JUDGE_MAX_RETRIES = 0
DEFAULT_JUDGE_TIMEOUT_SECONDS = 180.0


def resolve_absolute_judge_output_dir(review_file: Path, judge_profile: str = "deepseek") -> Path:
    normalized_review_file = Path(review_file).resolve()
    run_dir = (
        normalized_review_file.parent.parent
        if normalized_review_file.parent.name == "final"
        else normalized_review_file.parent
    )
    return (run_dir / "evaluation" / f"{judge_profile}_absolute").resolve()


def _resolve_dimension_key(raw_key: object) -> str | None:
    normalized = str(raw_key).strip().replace("（", "(").replace("）", ")")
    if normalized in DIMENSION_KEYS:
        return normalized
    if normalized in DIMENSION_LABEL_ALIASES:
        return DIMENSION_LABEL_ALIASES[normalized]
    if "(" in normalized and normalized.endswith(")"):
        prefix, suffix = normalized[:-1].split("(", 1)
        prefix = prefix.strip()
        suffix = suffix.strip()
        if suffix in DIMENSION_KEYS:
            return suffix
        if prefix in DIMENSION_LABEL_ALIASES:
            return DIMENSION_LABEL_ALIASES[prefix]
    return None


def _is_legacy_dimension_key(raw_key: object) -> bool:
    normalized = str(raw_key).strip().replace("（", "(").replace("）", ")")
    if normalized in LEGACY_DIMENSION_KEYS or normalized in LEGACY_DIMENSION_LABEL_ALIASES:
        return True
    if "(" in normalized and normalized.endswith(")"):
        prefix, suffix = normalized[:-1].split("(", 1)
        prefix = prefix.strip()
        suffix = suffix.strip()
        return suffix in LEGACY_DIMENSION_KEYS or prefix in LEGACY_DIMENSION_LABEL_ALIASES
    return False


def _normalize_dimension_mapping(raw_mapping: object, field_name: str) -> dict[str, Any]:
    if not isinstance(raw_mapping, dict):
        raise ValueError(f"Absolute judge output must contain {field_name} object")

    normalized: dict[str, Any] = {}
    for raw_key, value in raw_mapping.items():
        if _is_legacy_dimension_key(raw_key):
            raise ValueError(
                "Absolute judge output contains legacy dimension research_gap_quality; rerun with rubric v2"
            )
        canonical_key = _resolve_dimension_key(raw_key)
        if canonical_key is None:
            raise ValueError(f"Absolute judge {field_name} contains unexpected dimension: {raw_key}")
        if canonical_key in normalized:
            raise ValueError(f"Absolute judge {field_name} contains duplicate dimension: {raw_key}")
        normalized[canonical_key] = value
    return normalized


def parse_absolute_judge_output(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("Absolute judge output must be a JSON object")

    scores = _normalize_dimension_mapping(payload.get("scores"), "scores")
    reasons = _normalize_dimension_mapping(payload.get("dimension_reasons"), "dimension_reasons")

    missing_score_keys = [key for key in DIMENSION_KEYS if key not in scores]
    if missing_score_keys:
        raise ValueError(f"Absolute judge scores missing keys: {missing_score_keys}")

    missing_reason_keys = [key for key in DIMENSION_KEYS if key not in reasons]
    if missing_reason_keys:
        raise ValueError(f"Absolute judge dimension_reasons missing keys: {missing_reason_keys}")

    normalized_scores: dict[str, float] = {}
    normalized_reasons: dict[str, str] = {}
    for key in DIMENSION_KEYS:
        raw_score = scores[key]
        if not isinstance(raw_score, (int, float)):
            raise ValueError(f"Absolute judge score for {key} must be numeric")
        score = float(raw_score)
        if score < 1.0 or score > 10.0:
            raise ValueError(f"Absolute judge score for {key} must be within 1-10")
        normalized_scores[key] = score

        reason = str(reasons[key]).strip()
        if not reason:
            raise ValueError(f"Absolute judge reason for {key} must be non-empty")
        normalized_reasons[key] = reason

    candidate_id = str(payload.get("candidate_id", "")).strip()
    topic_id = str(payload.get("topic_id", "")).strip()
    overall_summary = str(payload.get("overall_summary", "")).strip()
    judge_model = str(payload.get("judge_model", "")).strip()
    if not candidate_id or not topic_id or not overall_summary or not judge_model:
        raise ValueError("Absolute judge output must include judge_model/topic_id/candidate_id/overall_summary")

    confidence_raw = payload.get("confidence")
    if not isinstance(confidence_raw, (int, float)):
        raise ValueError("Absolute judge confidence must be numeric")
    confidence = float(confidence_raw)
    if confidence < 0.0 or confidence > 1.0:
        raise ValueError("Absolute judge confidence must be within 0-1")

    return {
        "judge_family": str(payload.get("judge_family") or "deepseek"),
        "judge_model": judge_model,
        "judge_prompt_version": JUDGE_PROMPT_VERSION,
        "topic_id": topic_id,
        "candidate_id": candidate_id,
        "scores": normalized_scores,
        "dimension_reasons": normalized_reasons,
        "overall_summary": overall_summary,
        "confidence": confidence,
    }


def aggregate_absolute_judge_results(results: list[dict[str, Any]]) -> dict[str, Any]:
    if not results:
        raise ValueError("Cannot aggregate empty absolute judge results")

    normalized_results = [parse_absolute_judge_output(result) for result in results]
    first = normalized_results[0]
    repeat_count = len(results)
    scores_mean: dict[str, float] = {}
    scores_min: dict[str, float] = {}
    scores_max: dict[str, float] = {}

    for key in DIMENSION_KEYS:
        values = [float(result["scores"][key]) for result in normalized_results]
        scores_mean[key] = sum(values) / repeat_count
        scores_min[key] = min(values)
        scores_max[key] = max(values)

    confidence_values = [float(result["confidence"]) for result in normalized_results]
    return {
        "judge_family": str(first["judge_family"]),
        "judge_model": str(first["judge_model"]),
        "judge_prompt_version": str(first["judge_prompt_version"]),
        "topic_id": str(first["topic_id"]),
        "candidate_id": str(first["candidate_id"]),
        "repeat_count": repeat_count,
        "scores_mean": scores_mean,
        "scores_min": scores_min,
        "scores_max": scores_max,
        "confidence_mean": sum(confidence_values) / repeat_count,
        "overall_summaries": [str(result["overall_summary"]) for result in normalized_results],
    }


def _build_runtime_model(config_path: Path, llm_profile: str | None = None) -> Any:
    project_root = config_path.parent.parent
    load_dotenv_if_exists(project_root / ".env")
    resolved_config = load_run_config(config_path)
    llm_cfg = resolve_runtime_llm_config(
        resolved_config["runtime"].get("llm"),
        profile_override=llm_profile,
    )
    runtime_cfg, resolved_llm_cfg = build_llm_runtime_config(llm_cfg)
    if runtime_cfg.max_retries is None:
        runtime_cfg.max_retries = DEFAULT_JUDGE_MAX_RETRIES
    if runtime_cfg.timeout is None:
        runtime_cfg.timeout = DEFAULT_JUDGE_TIMEOUT_SECONDS
    return create_model(runtime_cfg), str(resolved_llm_cfg.get("model")), str(resolved_llm_cfg.get("profile") or "deepseek")


def _load_text(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")
    return path.read_text(encoding="utf-8")


def _build_judge_payload(
    *,
    topic_id: str,
    candidate_id: str,
    condition_id: str,
    review_markdown: str,
    reference_registry: dict[str, Any],
) -> dict[str, Any]:
    return {
        "topic_id": topic_id,
        "candidate_id": candidate_id,
        "condition_id": condition_id,
        "judge_prompt_version": JUDGE_PROMPT_VERSION,
        "review_markdown": review_markdown,
        "reference_registry": reference_registry,
        "dimensions": list(DIMENSION_KEYS),
    }


def _write_aggregate_csv(path: Path, aggregate: dict[str, Any], condition_id: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "judge_family",
        "judge_model",
        "judge_prompt_version",
        "topic_id",
        "candidate_id",
        "condition_id",
        *DIMENSION_KEYS,
        "confidence_mean",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerow(
            {
                "judge_family": aggregate["judge_family"],
                "judge_model": aggregate["judge_model"],
                "judge_prompt_version": aggregate["judge_prompt_version"],
                "topic_id": aggregate["topic_id"],
                "candidate_id": aggregate["candidate_id"],
                "condition_id": condition_id,
                **{key: aggregate["scores_mean"][key] for key in DIMENSION_KEYS},
                "confidence_mean": aggregate["confidence_mean"],
            }
        )


def _mock_absolute_judge_output(*, topic_id: str, candidate_id: str, judge_profile: str) -> dict[str, Any]:
    return {
        "judge_family": judge_profile,
        "judge_model": f"{judge_profile}-mock-model",
        "topic_id": topic_id,
        "candidate_id": candidate_id,
        "scores": {key: 8 for key in DIMENSION_KEYS},
        "dimension_reasons": {key: "mock absolute judge output." for key in DIMENSION_KEYS},
        "overall_summary": "mock absolute judge output.",
        "confidence": 0.7,
    }


def run_absolute_judge(
    *,
    config_path: Path,
    review_file: Path,
    reference_registry_file: Path,
    topic_id: str,
    candidate_id: str,
    condition_id: str,
    repeat_count: int = 3,
    llm_profile: str | None = None,
    use_mock: bool = False,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    if repeat_count <= 0:
        raise ValueError("repeat_count must be >= 1")

    review_file = Path(review_file).resolve()
    reference_registry_file = Path(reference_registry_file).resolve()
    judge_profile = str(llm_profile or "deepseek")
    judge_model_name = ""
    model = None
    if not use_mock:
        model, judge_model_name, judge_profile = _build_runtime_model(config_path, llm_profile=llm_profile)
    resolved_output_dir = (
        Path(output_dir).resolve()
        if output_dir is not None
        else resolve_absolute_judge_output_dir(review_file, judge_profile=judge_profile)
    )
    resolved_output_dir.mkdir(parents=True, exist_ok=True)

    review_markdown = _load_text(review_file)
    reference_registry = json.loads(_load_text(reference_registry_file))
    prompt_text = _load_text(config_path.parent.parent / "prompts" / "review_absolute_judge.md")
    payload = _build_judge_payload(
        topic_id=topic_id,
        candidate_id=candidate_id,
        condition_id=condition_id,
        review_markdown=review_markdown,
        reference_registry=reference_registry,
    )
    save_json(resolved_output_dir / "input_payload.json", payload)

    parsed_results: list[dict[str, Any]] = []
    for index in range(1, repeat_count + 1):
        request_dump_path = resolved_output_dir / f"judge_request_run{index:02d}.txt"
        response_dump_path = resolved_output_dir / f"judge_response_raw_run{index:02d}.txt"
        if use_mock:
            request_dump_path.write_text(prompt_text + "\n", encoding="utf-8")
            raw_result = _mock_absolute_judge_output(
                topic_id=topic_id,
                candidate_id=candidate_id,
                judge_profile=judge_profile,
            )
            response_dump_path.write_text(json.dumps(raw_result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        else:
            assert model is not None
            raw_result = invoke_json(
                model=model,
                agent_name=JUDGE_AGENT_NAME,
                prompt_text=prompt_text,
                payload=payload,
                format_instructions="Return ONLY one JSON object for absolute judging.",
                request_dump_path=request_dump_path,
                response_dump_path=response_dump_path,
            )
        raw_result["judge_family"] = judge_profile
        if use_mock:
            raw_result["judge_model"] = str(raw_result.get("judge_model") or judge_model_name)
        else:
            raw_result["judge_model"] = judge_model_name
        raw_result["topic_id"] = str(raw_result.get("topic_id") or topic_id)
        raw_result["candidate_id"] = str(raw_result.get("candidate_id") or candidate_id)
        parsed_result = parse_absolute_judge_output(raw_result)
        parsed_result["condition_id"] = condition_id
        parsed_result["run_index"] = index
        save_json(resolved_output_dir / f"judge_result_run{index:02d}.json", parsed_result)
        parsed_results.append(parsed_result)

    aggregate = aggregate_absolute_judge_results(parsed_results)
    aggregate["condition_id"] = condition_id
    save_json(resolved_output_dir / "aggregate.json", aggregate)
    _write_aggregate_csv(resolved_output_dir / "aggregate.csv", aggregate, condition_id)

    return {
        "output_dir": resolved_output_dir,
        "parsed_results": parsed_results,
        "aggregate": aggregate,
        "artifacts": {
            "input_payload": resolved_output_dir / "input_payload.json",
            "aggregate_json": resolved_output_dir / "aggregate.json",
            "aggregate_csv": resolved_output_dir / "aggregate.csv",
        },
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run absolute judge on one generated review")
    parser.add_argument("--run-config", required=True, type=Path)
    parser.add_argument("--review-file", required=True, type=Path)
    parser.add_argument("--reference-registry", required=True, type=Path)
    parser.add_argument("--topic-id", required=True)
    parser.add_argument("--candidate-id", required=True)
    parser.add_argument("--condition-id", required=True)
    parser.add_argument("--repeat-count", type=int, default=3)
    parser.add_argument("--llm-profile", default=None, choices=["deepseek", "minimax", "glm", "qwen", "kimi"])
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> dict[str, Any]:
    args = parse_args(argv)
    return run_absolute_judge(
        config_path=args.run_config.resolve(),
        review_file=args.review_file.resolve(),
        reference_registry_file=args.reference_registry.resolve(),
        topic_id=str(args.topic_id),
        candidate_id=str(args.candidate_id),
        condition_id=str(args.condition_id),
        repeat_count=int(args.repeat_count),
        llm_profile=args.llm_profile,
        use_mock=args.mock,
        output_dir=args.output_dir.resolve() if args.output_dir is not None else None,
    )
