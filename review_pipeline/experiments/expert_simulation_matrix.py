"""LLM 专家角色模拟评价矩阵调度。"""

from __future__ import annotations

import csv
import json
from statistics import mean, stdev
from pathlib import Path
from typing import Any

from review_pipeline.evaluation.expert_simulation import EXPERT_DIMENSION_KEYS, run_expert_simulation
from review_pipeline.run_paths import infer_runs_root_from_summary_path, resolve_topic_summaries_dir_from_runs_root


def select_representative_candidates(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """按条件抽取 8 个中位样本与 4 个高风险样本。"""
    candidate_rows = _summarize_candidate_rows(rows)
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in candidate_rows:
        grouped.setdefault(str(row["condition_id"]), []).append(row)

    selected: list[dict[str, Any]] = []
    for condition_id in sorted(grouped.keys()):
        items = list(grouped[condition_id])
        median_rows = _select_condition_medians(items)
        selected.extend(median_rows)

        selected_keys = {
            (str(row["run_id"]), str(row["candidate_id"]))
            for row in median_rows
        }
        remaining = [
            row
            for row in items
            if (str(row["run_id"]), str(row["candidate_id"])) not in selected_keys
        ]
        if remaining:
            selected.append(_select_high_risk_candidate(remaining))
    return selected


def run_expert_simulation_matrix(
    *,
    config_path: Path,
    judge_scores: Path,
    judge_profiles: list[str],
    use_mock: bool = False,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    """选择代表样本并批量运行专家角色模拟评价。"""
    judge_rows = _read_csv_rows(judge_scores)
    selected_rows = select_representative_candidates(judge_rows)
    topic_id = _infer_single_topic_id(judge_rows)
    if output_dir is not None:
        root = Path(output_dir).resolve()
    else:
        # 过渡兼容：兼容旧 runs 根目录 summaries 输入，待迁移完成后删除。
        runs_root = infer_runs_root_from_summary_path(judge_scores, topic_id)
        root = resolve_topic_summaries_dir_from_runs_root(runs_root, topic_id)
    root.mkdir(parents=True, exist_ok=True)
    selection_csv_path = root / "llm_expert_simulation_selected_candidates.csv"
    selection_json_path = root / "llm_expert_simulation_selected_candidates.json"
    _write_rows(selection_csv_path, selected_rows)
    selection_json_path.write_text(json.dumps(selected_rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    rows: list[dict[str, Any]] = []
    for row in selected_rows:
        for judge_profile in judge_profiles:
            result = run_expert_simulation(
                config_path=Path(config_path).resolve(),
                review_file=Path(str(row["review_file"])),
                topic_id=str(row["topic_id"]),
                candidate_id=str(row["candidate_id"]),
                condition_id=str(row["condition_id"]),
                llm_profile=str(judge_profile),
                use_mock=use_mock,
            )
            payload = result["result"]
            rows.append(
                {
                    "run_id": str(row["run_id"]),
                    "candidate_id": str(row["candidate_id"]),
                    "topic_id": str(row["topic_id"]),
                    "generator_profile": str(row["generator_profile"]),
                    "condition_id": str(row["condition_id"]),
                    "judge_profile": str(judge_profile),
                    "selection_reason": str(row["selection_reason"]),
                    "overall_mean": float(payload["overall_mean"]),
                    **{key: float(payload["scores"][key]) for key in EXPERT_DIMENSION_KEYS},
                }
            )

    csv_path = root / "llm_expert_simulation_scores.csv"
    json_path = root / "llm_expert_simulation_scores.json"
    _write_rows(csv_path, rows)
    json_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "csv_path": csv_path,
        "json_path": json_path,
        "selection_csv_path": selection_csv_path,
        "selection_json_path": selection_json_path,
        "rows": rows,
        "selected_rows": selected_rows,
    }


def _read_csv_rows(path: Path) -> list[dict[str, str]]:
    with Path(path).open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _summarize_candidate_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in rows:
        key = (str(row.get("run_id") or ""), str(row.get("candidate_id") or ""))
        grouped.setdefault(key, []).append(dict(row))

    summaries: list[dict[str, Any]] = []
    for group_rows in grouped.values():
        first = group_rows[0]
        overall_values = [float(row["overall_mean"]) for row in group_rows]
        grounding_values = [_coerce_float(row.get("grounding")) for row in group_rows]
        coverage_values = [_coerce_float(row.get("coverage")) for row in group_rows]
        summary = {
            "run_id": str(first.get("run_id") or ""),
            "candidate_id": str(first.get("candidate_id") or ""),
            "topic_id": str(first.get("topic_id") or ""),
            "generator_profile": str(first.get("generator_profile") or ""),
            "condition_id": str(first.get("condition_id") or ""),
            "review_file": str(first.get("review_file") or ""),
            "overall_mean": mean(overall_values),
            "judge_std": stdev(overall_values) if len(overall_values) > 1 else 0.0,
            "grounding_mean": _mean_or_default(grounding_values, default=10.0),
            "coverage_mean": _mean_or_default(coverage_values, default=10.0),
        }
        summaries.append(summary)
    return summaries


def _select_condition_medians(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ordered = sorted(items, key=lambda item: (float(item["overall_mean"]), str(item["candidate_id"])))
    if not ordered:
        return []

    target_count = min(2, len(ordered))
    condition_median = float(ordered[len(ordered) // 2]["overall_mean"])
    ranked = sorted(
        ordered,
        key=lambda item: (
            abs(float(item["overall_mean"]) - condition_median),
            float(item["judge_std"]),
            str(item["candidate_id"]),
        ),
    )
    selected: list[dict[str, Any]] = []
    used_generators: set[str] = set()
    available_generators = {str(item["generator_profile"]) for item in ordered}
    for item in ranked:
        generator = str(item["generator_profile"])
        if generator in used_generators and (available_generators - used_generators):
            continue
        enriched = dict(item)
        enriched["selection_reason"] = "condition_median"
        selected.append(enriched)
        used_generators.add(generator)
        if len(selected) == target_count:
            break

    if len(selected) < target_count:
        selected_keys = {
            (str(row["run_id"]), str(row["candidate_id"]))
            for row in selected
        }
        for item in ranked:
            item_key = (str(item["run_id"]), str(item["candidate_id"]))
            if item_key in selected_keys:
                continue
            enriched = dict(item)
            enriched["selection_reason"] = "condition_median"
            selected.append(enriched)
            if len(selected) == target_count:
                break
    return selected


def _select_high_risk_candidate(items: list[dict[str, Any]]) -> dict[str, Any]:
    ranked = sorted(
        items,
        key=lambda item: (
            -_risk_score(item),
            float(item["grounding_mean"]),
            -float(item["judge_std"]),
            float(item["coverage_mean"]),
            str(item["candidate_id"]),
        ),
    )
    chosen = dict(ranked[0])
    chosen["selection_reason"] = "high_risk"
    chosen["risk_score"] = _risk_score(chosen)
    return chosen


def _risk_score(item: dict[str, Any]) -> float:
    return (
        (10.0 - float(item["grounding_mean"]))
        + float(item["judge_std"])
        + 0.5 * (10.0 - float(item["coverage_mean"]))
    )


def _coerce_float(value: object) -> float | None:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _mean_or_default(values: list[float | None], *, default: float) -> float:
    numeric_values = [value for value in values if value is not None]
    if not numeric_values:
        return default
    return mean(numeric_values)


def _infer_single_topic_id(rows: list[dict[str, Any]]) -> str:
    topic_ids = {
        str(row.get("topic_id") or "").strip()
        for row in rows
        if str(row.get("topic_id") or "").strip()
    }
    if not topic_ids:
        return "topic_001"
    if len(topic_ids) > 1:
        raise ValueError(f"expert simulation rows must share one topic_id, got: {sorted(topic_ids)}")
    return next(iter(topic_ids))


def _write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError("expert simulation rows cannot be empty")
    fieldnames = list(rows[0].keys())
    seen = set(fieldnames)
    for row in rows[1:]:
        for key in row.keys():
            if key in seen:
                continue
            fieldnames.append(key)
            seen.add(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
