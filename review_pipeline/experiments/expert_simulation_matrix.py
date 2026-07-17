"""LLM 专家角色模拟评价矩阵调度。"""

from __future__ import annotations

import csv
import json
from statistics import mean
from pathlib import Path
from typing import Any

from review_pipeline.evaluation.expert_simulation import EXPERT_DIMENSION_KEYS, run_expert_simulation
from review_pipeline.run_paths import infer_runs_root_from_summary_path, resolve_topic_summaries_dir_from_runs_root


def build_expert_simulation_candidates(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """从主 judge 分数表按候选综述去重，保留全量专家模拟评价清单。"""
    return _summarize_candidate_rows(rows)


def run_expert_simulation_matrix(
    *,
    config_path: Path,
    judge_scores: Path,
    judge_profiles: list[str],
    use_mock: bool = False,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    """对主 judge 分数表中的全量候选批量运行专家角色模拟评价。"""
    judge_rows = _read_csv_rows(judge_scores)
    candidate_rows = build_expert_simulation_candidates(judge_rows)
    topic_id = _infer_single_topic_id(judge_rows)
    if output_dir is not None:
        root = Path(output_dir).resolve()
    else:
        # 过渡兼容：兼容旧 runs 根目录 summaries 输入，待迁移完成后删除。
        runs_root = infer_runs_root_from_summary_path(judge_scores, topic_id)
        root = resolve_topic_summaries_dir_from_runs_root(runs_root, topic_id)
    root.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, Any]] = []
    for row in candidate_rows:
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
        "rows": rows,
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
        summary = {
            "run_id": str(first.get("run_id") or ""),
            "candidate_id": str(first.get("candidate_id") or ""),
            "topic_id": str(first.get("topic_id") or ""),
            "generator_profile": str(first.get("generator_profile") or ""),
            "condition_id": str(first.get("condition_id") or ""),
            "review_file": str(first.get("review_file") or ""),
            "overall_mean": mean(overall_values),
        }
        summaries.append(summary)
    return sorted(
        summaries,
        key=lambda item: (
            str(item["condition_id"]),
            str(item["generator_profile"]),
            str(item["run_id"]),
            str(item["candidate_id"]),
        ),
    )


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
