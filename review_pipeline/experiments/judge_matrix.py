"""主 judge 矩阵调度。"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from review_pipeline.evaluation.absolute_judge import DIMENSION_KEYS, run_absolute_judge
from review_pipeline.run_paths import infer_runs_root_from_summary_path, resolve_topic_summaries_dir_from_runs_root


def build_judge_jobs(
    *,
    candidate_rows: list[dict[str, Any]],
    judge_profiles: list[str],
) -> list[dict[str, Any]]:
    """将候选综述登记表展开为 judge 任务列表。"""
    jobs: list[dict[str, Any]] = []
    for row in candidate_rows:
        for judge_profile in judge_profiles:
            jobs.append({**row, "judge_profile": str(judge_profile).strip().lower()})
    return jobs


def run_judge_matrix(
    *,
    config_path: Path,
    run_registry: Path,
    judge_profiles: list[str],
    repeat_count: int = 1,
    use_mock: bool = False,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    """批量执行主 judge，并输出扁平成绩表。"""
    candidate_rows = _read_csv_rows(run_registry)
    jobs = build_judge_jobs(candidate_rows=candidate_rows, judge_profiles=judge_profiles)
    topic_id = _infer_single_topic_id(candidate_rows)
    if output_dir is not None:
        root = Path(output_dir).resolve()
    else:
        # 过渡兼容：兼容旧 runs 根目录 summaries 输入，待迁移完成后删除。
        runs_root = infer_runs_root_from_summary_path(run_registry, topic_id)
        root = resolve_topic_summaries_dir_from_runs_root(runs_root, topic_id)
    root.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, Any]] = []
    for job in jobs:
        result = run_absolute_judge(
            config_path=Path(config_path).resolve(),
            review_file=Path(str(job["review_file"])),
            reference_registry_file=Path(str(job["reference_registry_file"])),
            topic_id=str(job["topic_id"]),
            candidate_id=str(job["candidate_id"]),
            condition_id=str(job["condition_id"]),
            repeat_count=repeat_count,
            llm_profile=str(job["judge_profile"]),
            use_mock=use_mock,
        )
        aggregate = result["aggregate"]
        score_map = dict(aggregate["scores_mean"])
        rows.append(
            {
                "run_id": str(job["run_id"]),
                "candidate_id": str(job["candidate_id"]),
                "topic_id": str(job["topic_id"]),
                "generator_profile": str(job["generator_profile"]),
                "judge_profile": str(job["judge_profile"]),
                "condition_id": str(job["condition_id"]),
                "architecture": str(job.get("architecture") or ""),
                "representation": str(job.get("representation") or ""),
                "review_file": str(job["review_file"]),
                "reference_registry_file": str(job["reference_registry_file"]),
                "judge_model": str(aggregate["judge_model"]),
                "overall_mean": sum(score_map.values()) / len(DIMENSION_KEYS),
                "confidence_mean": float(aggregate["confidence_mean"]),
                **{key: float(score_map[key]) for key in DIMENSION_KEYS},
            }
        )

    csv_path = root / "judge_absolute_scores.csv"
    json_path = root / "judge_absolute_scores.json"
    _write_rows(csv_path, rows)
    json_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"csv_path": csv_path, "json_path": json_path, "rows": rows}


def _read_csv_rows(path: Path) -> list[dict[str, str]]:
    with Path(path).open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _infer_single_topic_id(rows: list[dict[str, Any]]) -> str:
    topic_ids = {
        str(row.get("topic_id") or "").strip()
        for row in rows
        if str(row.get("topic_id") or "").strip()
    }
    if not topic_ids:
        return "topic_001"
    if len(topic_ids) > 1:
        raise ValueError(f"judge matrix rows must share one topic_id, got: {sorted(topic_ids)}")
    return next(iter(topic_ids))


def _write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError("judge matrix rows cannot be empty")
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
