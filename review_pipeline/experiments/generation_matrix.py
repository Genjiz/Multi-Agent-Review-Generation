"""生成实验矩阵构造与批量调度。"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from review_pipeline.orchestrator import run_pipeline
from review_pipeline.run_paths import resolve_topic_summary_file_from_runs_root
from review_pipeline.single_agent_baseline import run_single_agent_baseline


CONDITIONS = [
    {
        "condition_id": "SA-A",
        "architecture": "single_agent",
        "representation": "none",
        "highlight_injection_mode": "none",
    },
    {
        "condition_id": "SA-H",
        "architecture": "single_agent",
        "representation": "r1",
        "highlight_injection_mode": "none",
    },
    {
        "condition_id": "MA-A",
        "architecture": "multi_agent",
        "representation": "none",
        "highlight_injection_mode": "none",
    },
    {
        "condition_id": "MA-H",
        "architecture": "multi_agent",
        "representation": "r1",
        "highlight_injection_mode": "all_highlight_consumers",
    },
]


def build_generation_jobs(
    *,
    generator_profiles: list[str],
    repeats: int,
    topic_title: str,
    topic_id: str = "topic_001",
) -> list[dict[str, Any]]:
    """构造稳定、可重放的生成任务列表。"""
    if repeats <= 0:
        raise ValueError("repeats must be >= 1")

    jobs: list[dict[str, Any]] = []
    for generator_profile in generator_profiles:
        normalized_profile = str(generator_profile).strip().lower()
        for condition in CONDITIONS:
            condition_token = str(condition["condition_id"]).lower().replace("-", "_")
            for run_index in range(1, repeats + 1):
                jobs.append(
                    {
                        **condition,
                        "topic_id": topic_id,
                        "topic_title": topic_title,
                        "generator_profile": normalized_profile,
                        "run_index": run_index,
                        "candidate_id": f"{condition['condition_id']}_run{run_index:02d}",
                        "run_id": f"exp__{normalized_profile}__{condition_token}__run{run_index:02d}",
                    }
                )
    return jobs


def run_generation_matrix(
    *,
    config_path: Path,
    generator_profiles: list[str],
    repeats: int,
    topic_title: str,
    topic_id: str = "topic_001",
    use_mock: bool = False,
    experiment_root: Path | None = None,
) -> dict[str, Any]:
    """按矩阵批量运行生成任务，并写统一登记表。"""
    project_root = Path(config_path).resolve().parent.parent
    root = (
        Path(experiment_root).resolve()
        if experiment_root is not None
        else (project_root / "runs").resolve()
    )
    root.mkdir(parents=True, exist_ok=True)

    jobs = build_generation_jobs(
        generator_profiles=generator_profiles,
        repeats=repeats,
        topic_title=topic_title,
        topic_id=topic_id,
    )
    rows: list[dict[str, Any]] = []
    for job in jobs:
        if job["architecture"] == "multi_agent":
            result = run_pipeline(
                config_path=Path(config_path).resolve(),
                use_mock=use_mock,
                llm_profile=str(job["generator_profile"]),
                run_id=str(job["run_id"]),
                highlight_representation_override=str(job["representation"]),
                highlight_injection_mode_override=str(job["highlight_injection_mode"]),
            )
            artifacts = result["artifacts"]
            run_id = str(result["run_id"])
            run_dir = str(result["run_dir"])
            review_file = str(artifacts["final_review"])
            reference_registry_file = str(artifacts["reference_registry"])
            claim_citation_file = str(artifacts.get("claim_citation", ""))
            audit_summary_file = str(artifacts.get("audit_summary", ""))
        else:
            result = run_single_agent_baseline(
                config_path=Path(config_path).resolve(),
                representation=str(job["representation"]),
                use_mock=use_mock,
                llm_profile=str(job["generator_profile"]),
                run_id=str(job["run_id"]),
                topic_title=str(job["topic_title"]),
            )
            artifacts = result.get("_artifacts", {})
            run_id = str(result.get("run_id") or job["run_id"])
            run_dir = str(result.get("run_dir") or Path(artifacts["review_final"]).resolve().parent)
            review_file = str(artifacts["review_final"])
            reference_registry_file = str(artifacts["reference_registry"])
            claim_citation_file = ""
            audit_summary_file = ""

        audit_metrics = _read_generation_audit_metrics(
            claim_citation_file=claim_citation_file,
            audit_summary_file=audit_summary_file,
        )
        rows.append(
            {
                "run_id": run_id,
                "candidate_id": str(job["candidate_id"]),
                "topic_id": str(job["topic_id"]),
                "topic_title": str(job["topic_title"]),
                "generator_profile": str(job["generator_profile"]),
                "condition_id": str(job["condition_id"]),
                "architecture": str(job["architecture"]),
                "representation": str(job["representation"]),
                "highlight_injection_mode": str(job["highlight_injection_mode"]),
                "run_index": int(job["run_index"]),
                "run_dir": run_dir,
                "review_file": review_file,
                "reference_registry_file": reference_registry_file,
                "claim_citation_file": claim_citation_file,
                "audit_summary_file": audit_summary_file,
                **audit_metrics,
            }
        )

    registry_path = resolve_topic_summary_file_from_runs_root(
        root,
        topic_id,
        "experiment_run_registry.csv",
    )
    _write_rows(registry_path, rows)
    return {"registry_path": registry_path, "rows": rows}


def _read_generation_audit_metrics(
    *,
    claim_citation_file: str,
    audit_summary_file: str,
) -> dict[str, str]:
    coverage = ""
    reference_consistency = ""
    unsupported_claim_rate = ""
    audit_passed = ""

    claim_path = Path(claim_citation_file) if claim_citation_file else None
    if claim_path and claim_path.exists():
        payload = json.loads(claim_path.read_text(encoding="utf-8"))
        coverage_block = payload.get("coverage") if isinstance(payload, dict) else {}
        if isinstance(coverage_block, dict):
            value = coverage_block.get("claim_level_citation_coverage") or coverage_block.get("coverage")
            if value is not None:
                coverage = str(value)
        consistency_block = payload.get("reference_registry_consistency") if isinstance(payload, dict) else None
        if consistency_block is not None:
            reference_consistency = str(consistency_block)

    audit_path = Path(audit_summary_file) if audit_summary_file else None
    if audit_path and audit_path.exists():
        payload = json.loads(audit_path.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            stats = payload.get("stats") if isinstance(payload.get("stats"), dict) else {}
            unsupported = payload.get("unsupported_claim_rate")
            if unsupported is None:
                unsupported = stats.get("unsupported_rate")
            if unsupported is not None:
                unsupported_claim_rate = str(unsupported)

            passed = payload.get("audit_passed")
            if passed is None:
                passed = payload.get("passed")
            if passed is not None:
                audit_passed = str(passed).lower()

            if not coverage:
                stats_coverage = stats.get("coverage")
                if stats_coverage is not None:
                    coverage = str(stats_coverage)

            if not reference_consistency:
                registry_consistent = payload.get("reference_registry_consistent")
                if registry_consistent is not None:
                    reference_consistency = str(registry_consistent).lower()

    return {
        "claim_level_citation_coverage": coverage,
        "unsupported_claim_rate": unsupported_claim_rate,
        "audit_passed": audit_passed,
        "reference_registry_consistency": reference_consistency,
    }


def _write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    fieldnames = [
        "run_id",
        "candidate_id",
        "topic_id",
        "topic_title",
        "generator_profile",
        "condition_id",
        "architecture",
        "representation",
        "highlight_injection_mode",
        "run_index",
        "run_dir",
        "review_file",
        "reference_registry_file",
        "claim_citation_file",
        "audit_summary_file",
        "claim_level_citation_coverage",
        "unsupported_claim_rate",
        "audit_passed",
        "reference_registry_consistency",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
