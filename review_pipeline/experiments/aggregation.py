"""实验结果聚合、统计分析与论文表导出。"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from statistics import mean, stdev
from typing import Any

import numpy as np
from scipy import stats

from review_pipeline.run_paths import infer_runs_root_from_summary_path, resolve_topic_summaries_dir_from_runs_root


PAIRWISE_COMPARISONS = [
    ("MA-H", "MA-A"),
    ("SA-H", "SA-A"),
    ("MA-H", "SA-H"),
    ("MA-A", "SA-A"),
]


def aggregate_experiment_results(
    *,
    run_registry: Path,
    judge_scores: Path,
    expert_scores: Path | None = None,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    run_rows = _read_csv_rows(run_registry)
    judge_rows = _coerce_numeric_rows(_read_csv_rows(judge_scores))
    expert_rows = _coerce_numeric_rows(_read_csv_rows(expert_scores)) if expert_scores and Path(expert_scores).exists() else []

    summary = {
        "condition_summary": compute_condition_summary(judge_rows),
        "pairwise_tests": compute_pairwise_tests(judge_rows),
        "judge_icc": compute_judge_icc(judge_rows),
        "judge_stability": compute_judge_stability(judge_rows),
        "audit_summary": summarize_audit_metrics(run_rows),
        "expert_simulation_summary": summarize_expert_scores(expert_rows),
    }
    if output_dir is not None:
        _write_aggregate_outputs(Path(output_dir).resolve(), summary)
    return summary


def resolve_default_aggregate_output_dir(
    *,
    run_registry: Path,
    run_rows: list[dict[str, Any]],
) -> Path:
    """解析聚合结果默认输出目录。"""
    topic_id = _infer_single_topic_id(run_rows)
    # 过渡兼容：兼容旧 runs 根目录 summaries 输入，待迁移完成后删除。
    runs_root = infer_runs_root_from_summary_path(run_registry, topic_id)
    return (resolve_topic_summaries_dir_from_runs_root(runs_root, topic_id) / "aggregated").resolve()


def compute_condition_summary(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[float]] = {}
    for row in rows:
        grouped.setdefault(str(row["condition_id"]), []).append(float(row["overall_mean"]))

    summary_rows: list[dict[str, Any]] = []
    for condition_id in sorted(grouped.keys()):
        values = grouped[condition_id]
        stats_row = _descriptive_stats(values)
        summary_rows.append(
            {
                "condition_id": condition_id,
                "n": len(values),
                "mean": stats_row["mean"],
                "std": stats_row["std"],
                "ci95_low": stats_row["ci95_low"],
                "ci95_high": stats_row["ci95_high"],
            }
        )
    return summary_rows


def compute_pairwise_tests(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[float]] = {}
    for row in rows:
        grouped.setdefault(str(row["condition_id"]), []).append(float(row["overall_mean"]))

    results: list[dict[str, Any]] = []
    for condition_a, condition_b in PAIRWISE_COMPARISONS:
        values_a = grouped.get(condition_a)
        values_b = grouped.get(condition_b)
        if not values_a or not values_b:
            continue
        normal_a = _is_normal(values_a)
        normal_b = _is_normal(values_b)
        if normal_a and normal_b:
            statistic, p_value = stats.ttest_ind(values_a, values_b, equal_var=False)
            method = "welch_t_test"
            effect_size = _cohen_d(values_a, values_b)
        else:
            statistic, p_value = stats.mannwhitneyu(values_a, values_b, alternative="two-sided")
            method = "mann_whitney_u"
            effect_size = _rank_biserial(values_a, values_b)

        results.append(
            {
                "condition_a": condition_a,
                "condition_b": condition_b,
                "n_a": len(values_a),
                "n_b": len(values_b),
                "mean_a": mean(values_a),
                "mean_b": mean(values_b),
                "method": method,
                "statistic": float(statistic),
                "p_value": float(p_value),
                "effect_size": float(effect_size),
            }
        )
    return results


def compute_judge_icc(rows: list[dict[str, Any]]) -> dict[str, Any]:
    candidate_ids = sorted({str(row["candidate_id"]) for row in rows})
    judge_profiles = sorted({str(row["judge_profile"]) for row in rows})
    if len(candidate_ids) < 2 or len(judge_profiles) < 2:
        return {"method": "ICC(2,1)", "icc": None, "reason": "insufficient_data"}

    matrix: list[list[float]] = []
    for candidate_id in candidate_ids:
        row_values: list[float] = []
        for judge_profile in judge_profiles:
            matches = [
                float(item["overall_mean"])
                for item in rows
                if str(item["candidate_id"]) == candidate_id and str(item["judge_profile"]) == judge_profile
            ]
            if not matches:
                return {"method": "ICC(2,1)", "icc": None, "reason": "incomplete_matrix"}
            row_values.append(mean(matches))
        matrix.append(row_values)

    data = np.array(matrix, dtype=float)
    n, k = data.shape
    grand_mean = float(data.mean())
    row_means = data.mean(axis=1)
    col_means = data.mean(axis=0)
    msr = k * float(((row_means - grand_mean) ** 2).sum()) / (n - 1)
    msc = n * float(((col_means - grand_mean) ** 2).sum()) / (k - 1)
    residual = data - row_means[:, None] - col_means[None, :] + grand_mean
    mse = float((residual**2).sum()) / ((n - 1) * (k - 1))
    denominator = msr + (k - 1) * mse + (k * (msc - mse) / n)
    icc = None if denominator == 0 else (msr - mse) / denominator
    return {
        "method": "ICC(2,1)",
        "metric": "overall_mean",
        "n_candidates": n,
        "n_judges": k,
        "judge_profiles": judge_profiles,
        "icc": icc,
    }


def compute_judge_stability(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[float]] = {}
    for row in rows:
        key = (str(row["judge_profile"]), str(row["candidate_id"]))
        grouped.setdefault(key, []).append(float(row["overall_mean"]))

    summary: dict[str, list[float]] = {}
    for (judge_profile, _candidate_id), values in grouped.items():
        if len(values) > 1:
            summary.setdefault(judge_profile, []).append(stdev(values))

    if not summary:
        return [{"judge_profile": "", "available": False, "reason": "no_repeated_scores"}]

    return [
        {
            "judge_profile": judge_profile,
            "available": True,
            "mean_std": mean(values),
            "n_repeated_candidates": len(values),
        }
        for judge_profile, values in sorted(summary.items())
    ]


def summarize_audit_metrics(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, list[float]]] = {}
    for row in rows:
        condition_id = str(row.get("condition_id") or "")
        if not condition_id:
            continue
        bucket = grouped.setdefault(condition_id, {"coverage": [], "unsupported": [], "passed": []})
        coverage = _safe_float(row.get("claim_level_citation_coverage"))
        unsupported = _safe_float(row.get("unsupported_claim_rate"))
        if coverage is not None:
            bucket["coverage"].append(coverage)
        if unsupported is not None:
            bucket["unsupported"].append(unsupported)
        audit_passed = str(row.get("audit_passed") or "").strip().lower()
        if audit_passed in {"true", "false"}:
            bucket["passed"].append(1.0 if audit_passed == "true" else 0.0)

    summary_rows: list[dict[str, Any]] = []
    for condition_id in sorted(grouped.keys()):
        bucket = grouped[condition_id]
        summary_rows.append(
            {
                "condition_id": condition_id,
                "n": max(len(bucket["coverage"]), len(bucket["unsupported"]), len(bucket["passed"])),
                "claim_level_citation_coverage_mean": mean(bucket["coverage"]) if bucket["coverage"] else None,
                "unsupported_claim_rate_mean": mean(bucket["unsupported"]) if bucket["unsupported"] else None,
                "audit_pass_rate": mean(bucket["passed"]) if bucket["passed"] else None,
            }
        )
    return summary_rows


def summarize_expert_scores(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[float]] = {}
    for row in rows:
        grouped.setdefault(str(row["condition_id"]), []).append(float(row["overall_mean"]))
    return [
        {"condition_id": condition_id, "n": len(values), "overall_mean": mean(values)}
        for condition_id, values in sorted(grouped.items())
    ]


def _write_aggregate_outputs(output_dir: Path, summary: dict[str, Any]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    paper_tables_dir = output_dir / "paper_tables"
    paper_tables_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "experiment_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    _write_table(paper_tables_dir / "condition_summary.csv", summary["condition_summary"])
    _write_table(paper_tables_dir / "pairwise_tests.csv", summary["pairwise_tests"])
    _write_table(paper_tables_dir / "audit_summary.csv", summary["audit_summary"])
    _write_table(paper_tables_dir / "expert_simulation_summary.csv", summary["expert_simulation_summary"])


def _write_table(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _read_csv_rows(path: Path | None) -> list[dict[str, str]]:
    if path is None:
        return []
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
        raise ValueError(f"aggregate rows must share one topic_id, got: {sorted(topic_ids)}")
    return next(iter(topic_ids))


def _coerce_numeric_rows(rows: list[dict[str, str]]) -> list[dict[str, Any]]:
    coerced_rows: list[dict[str, Any]] = []
    for row in rows:
        coerced: dict[str, Any] = {}
        for key, value in row.items():
            maybe_number = _safe_float(value)
            coerced[key] = maybe_number if maybe_number is not None else value
        coerced_rows.append(coerced)
    return coerced_rows


def _safe_float(value: object) -> float | None:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _descriptive_stats(values: list[float]) -> dict[str, float]:
    mean_value = mean(values)
    std_value = stdev(values) if len(values) > 1 else 0.0
    if len(values) <= 1:
        return {"mean": mean_value, "std": std_value, "ci95_low": mean_value, "ci95_high": mean_value}
    margin = stats.t.ppf(0.975, df=len(values) - 1) * (std_value / math.sqrt(len(values)))
    return {
        "mean": mean_value,
        "std": std_value,
        "ci95_low": mean_value - margin,
        "ci95_high": mean_value + margin,
    }


def _is_normal(values: list[float]) -> bool:
    if len(values) < 3:
        return False
    if len(set(values)) == 1:
        return True
    _statistic, p_value = stats.shapiro(values)
    return bool(p_value >= 0.05)


def _cohen_d(values_a: list[float], values_b: list[float]) -> float:
    if len(values_a) < 2 or len(values_b) < 2:
        return 0.0
    variance_a = np.var(values_a, ddof=1)
    variance_b = np.var(values_b, ddof=1)
    pooled = math.sqrt(
        ((len(values_a) - 1) * variance_a + (len(values_b) - 1) * variance_b)
        / (len(values_a) + len(values_b) - 2)
    )
    if pooled == 0:
        return 0.0
    return (mean(values_a) - mean(values_b)) / pooled


def _rank_biserial(values_a: list[float], values_b: list[float]) -> float:
    statistic, _ = stats.mannwhitneyu(values_a, values_b, alternative="two-sided")
    return 1.0 - (2.0 * float(statistic) / (len(values_a) * len(values_b)))
