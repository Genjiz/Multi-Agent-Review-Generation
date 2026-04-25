from __future__ import annotations

import csv
import json
import shutil
import unittest
from pathlib import Path
from unittest.mock import patch


def make_summary_rows() -> list[dict[str, object]]:
    from review_pipeline.evaluation.absolute_judge import DIMENSION_KEYS

    rows: list[dict[str, object]] = []
    values = {
        "MA-H": [4.6, 4.7, 4.8, 4.5, 4.7, 4.8],
        "MA-A": [4.0, 4.1, 4.2, 4.0, 4.1, 4.2],
        "SA-H": [3.8, 3.9, 4.0, 3.8, 3.9, 4.0],
        "SA-A": [3.3, 3.4, 3.5, 3.3, 3.4, 3.5],
    }
    generators = ["deepseek", "minimax", "glm"]
    for condition_id, condition_values in values.items():
        for index, overall_mean in enumerate(condition_values, start=1):
            rows.append(
                {
                    "generator_profile": generators[(index - 1) % len(generators)],
                    "condition_id": condition_id,
                    "judge_profile": generators[(index - 1) % len(generators)],
                    "candidate_id": f"{condition_id}_run{index:02d}",
                    "overall_mean": overall_mean,
                    **{dimension: overall_mean for dimension in DIMENSION_KEYS},
                }
            )
    return rows


class TestExperimentAggregation(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.tmp_dir = self.root / "runs" / "_tmp_tests" / "test_experiment_aggregation"
        shutil.rmtree(self.tmp_dir, ignore_errors=True)
        self.tmp_dir.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_aggregate_outputs_condition_level_summary(self) -> None:
        from review_pipeline.experiments.aggregation import aggregate_experiment_results

        run_registry = self.tmp_dir / "experiment_run_registry.csv"
        judge_scores = self.tmp_dir / "judge_absolute_scores.csv"
        expert_scores = self.tmp_dir / "llm_expert_simulation_scores.csv"

        self._write_run_registry(run_registry)
        self._write_judge_scores(judge_scores)
        self._write_expert_scores(expert_scores)

        summary = aggregate_experiment_results(
            run_registry=run_registry,
            judge_scores=judge_scores,
            expert_scores=expert_scores,
            output_dir=self.tmp_dir / "aggregated",
        )

        self.assertIn("condition_summary", summary)
        self.assertIn("pairwise_tests", summary)
        self.assertIn("judge_icc", summary)
        self.assertIn("audit_summary", summary)
        self.assertIn("expert_simulation_summary", summary)
        self.assertTrue((self.tmp_dir / "aggregated" / "experiment_summary.json").exists())
        self.assertNotIn(
            "research_gap_quality",
            json.loads((self.tmp_dir / "aggregated" / "experiment_summary.json").read_text(encoding="utf-8")),
        )

    def test_pairwise_selection_keeps_mah_vs_maa(self) -> None:
        from review_pipeline.experiments.aggregation import compute_pairwise_tests

        stats = compute_pairwise_tests(make_summary_rows())

        self.assertIn(
            ("MA-H", "MA-A"),
            {(row["condition_a"], row["condition_b"]) for row in stats},
        )

    def test_pairwise_tests_use_welch_t_and_cohen_d(self) -> None:
        from review_pipeline.experiments.aggregation import compute_pairwise_tests

        stats = compute_pairwise_tests(make_summary_rows())

        self.assertTrue(stats)
        self.assertTrue(all(row["method"] == "welch_t_test" for row in stats))
        self.assertTrue(all(isinstance(row["effect_size"], float) for row in stats))
        self.assertGreater(
            next(
                row["effect_size"]
                for row in stats
                if row["condition_a"] == "MA-A" and row["condition_b"] == "SA-A"
            ),
            0.0,
        )

    def test_aggregate_script_defaults_to_topic_summaries_aggregated_dir(self) -> None:
        from scripts.aggregate_experiment_results import main

        captured: dict[str, object] = {}

        def fake_aggregate_experiment_results(**kwargs: object) -> dict[str, object]:
            captured.update(kwargs)
            return {
                "condition_summary": [],
                "pairwise_tests": [],
                "judge_icc": {},
                "judge_stability": [],
                "audit_summary": [],
                "expert_simulation_summary": [],
            }

        with patch(
            "scripts.aggregate_experiment_results.aggregate_experiment_results",
            side_effect=fake_aggregate_experiment_results,
        ):
            main(
                [
                    "--experiment-root",
                    str(self.tmp_dir),
                    "--topic-id",
                    "topic_001",
                ]
            )

        self.assertEqual(
            captured["run_registry"],
            self.tmp_dir / "topics" / "topic_001" / "summaries" / "experiment_run_registry.csv",
        )
        self.assertEqual(
            captured["judge_scores"],
            self.tmp_dir / "topics" / "topic_001" / "summaries" / "judge_absolute_scores.csv",
        )
        self.assertEqual(
            captured["expert_scores"],
            self.tmp_dir / "topics" / "topic_001" / "summaries" / "llm_expert_simulation_scores.csv",
        )
        self.assertEqual(
            captured["output_dir"],
            self.tmp_dir / "topics" / "topic_001" / "summaries" / "aggregated",
        )

    def _write_run_registry(self, path: Path) -> None:
        fieldnames = [
            "run_id",
            "generator_profile",
            "condition_id",
            "architecture",
            "representation",
            "audit_passed",
            "unsupported_claim_rate",
            "claim_level_citation_coverage",
        ]
        rows = [
            {
                "run_id": f"exp__{condition.lower()}__run01",
                "generator_profile": "deepseek",
                "condition_id": condition,
                "architecture": "multi_agent" if condition.startswith("MA") else "single_agent",
                "representation": "r1" if condition.endswith("H") else "none",
                "audit_passed": "true" if condition.startswith("MA") else "",
                "unsupported_claim_rate": "0.1" if condition == "MA-H" else "0.0",
                "claim_level_citation_coverage": "0.9" if condition.startswith("MA") else "",
            }
            for condition in ["SA-A", "SA-H", "MA-A", "MA-H"]
        ]
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    def _write_judge_scores(self, path: Path) -> None:
        rows = make_summary_rows()
        fieldnames = list(rows[0].keys())
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    def _write_expert_scores(self, path: Path) -> None:
        rows = [
            {
                "generator_profile": "deepseek",
                "condition_id": "MA-H",
                "judge_profile": "glm",
                "candidate_id": "MA-H_run02",
                "overall_mean": 4.5,
            },
            {
                "generator_profile": "deepseek",
                "condition_id": "MA-A",
                "judge_profile": "glm",
                "candidate_id": "MA-A_run02",
                "overall_mean": 4.1,
            },
        ]
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    unittest.main()
