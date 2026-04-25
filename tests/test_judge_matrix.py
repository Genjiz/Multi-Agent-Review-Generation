from __future__ import annotations

import csv
import json
import shutil
import unittest
from pathlib import Path
from unittest.mock import patch


def make_candidate_rows(count: int) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    conditions = ["SA-A", "SA-H", "MA-A", "MA-H"]
    generators = ["deepseek", "minimax", "glm"]
    for index in range(count):
        generator = generators[index % len(generators)]
        condition = conditions[(index // len(generators)) % len(conditions)]
        rows.append(
            {
                "run_id": f"exp__{generator}__{condition.lower()}__run{index + 1:02d}",
                "generator_profile": generator,
                "condition_id": condition,
                "review_file": f"/tmp/{index}/review_final.md",
                "reference_registry_file": f"/tmp/{index}/reference_registry.json",
                "topic_id": "topic_001",
                "candidate_id": f"{condition}_run{index + 1:02d}",
            }
        )
    return rows


def make_three_runs_per_layer() -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    conditions = ["SA-A", "SA-H", "MA-A", "MA-H"]
    generators = ["deepseek", "minimax", "glm"]
    for generator in generators:
        for condition in conditions:
            rows.extend(
                [
                    {
                        "generator_profile": generator,
                        "condition_id": condition,
                        "run_id": f"exp__{generator}__{condition.lower()}__run01",
                        "overall_mean": 3.0,
                    },
                    {
                        "generator_profile": generator,
                        "condition_id": condition,
                        "run_id": f"exp__{generator}__{condition.lower()}__run02",
                        "overall_mean": 4.0,
                    },
                    {
                        "generator_profile": generator,
                        "condition_id": condition,
                        "run_id": f"exp__{generator}__{condition.lower()}__run03",
                        "overall_mean": 5.0,
                    },
                ]
            )
    return rows


def make_expert_sampling_rows() -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    conditions = ["SA-A", "SA-H", "MA-A", "MA-H"]
    generators = ["deepseek", "minimax", "glm"]
    judge_profiles = ["glm", "kimi", "qwen"]
    base_means = {
        "deepseek": [6.0, 7.0, 8.0],
        "minimax": [6.1, 7.1, 8.1],
        "glm": [6.2, 7.2, 8.2],
    }

    for condition in conditions:
        for generator in generators:
            for run_index, candidate_mean in enumerate(base_means[generator], start=1):
                candidate_id = f"{condition}_run{generator}_{run_index:02d}"
                run_id = f"exp__{generator}__{condition.lower().replace('-', '_')}__run{run_index:02d}"
                if generator == "glm" and run_index == 3:
                    judge_means = [candidate_mean - 1.2, candidate_mean, candidate_mean + 1.2]
                    grounding_scores = [4.0, 5.0, 4.0]
                    coverage_scores = [5.0, 6.0, 5.0]
                else:
                    judge_means = [candidate_mean, candidate_mean, candidate_mean]
                    grounding_scores = [8.0, 8.0, 8.0]
                    coverage_scores = [8.0, 8.0, 8.0]

                for judge_profile, overall_mean, grounding, coverage in zip(
                    judge_profiles,
                    judge_means,
                    grounding_scores,
                    coverage_scores,
                    strict=True,
                ):
                    rows.append(
                        {
                            "run_id": run_id,
                            "candidate_id": candidate_id,
                            "topic_id": "topic_001",
                            "generator_profile": generator,
                            "judge_profile": judge_profile,
                            "condition_id": condition,
                            "review_file": f"C:/tmp/{run_id}/review_final.md",
                            "overall_mean": overall_mean,
                            "grounding": grounding,
                            "coverage": coverage,
                        }
                    )
    return rows


class TestJudgeMatrix(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.tmp_dir = self.root / "runs" / "_tmp_tests" / "test_judge_matrix"
        shutil.rmtree(self.tmp_dir, ignore_errors=True)
        self.tmp_dir.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_judge_matrix_builds_108_jobs(self) -> None:
        from review_pipeline.experiments.judge_matrix import build_judge_jobs

        jobs = build_judge_jobs(
            candidate_rows=make_candidate_rows(36),
            judge_profiles=["deepseek", "minimax", "glm"],
        )

        self.assertEqual(len(jobs), 108)
        self.assertEqual({job["judge_profile"] for job in jobs}, {"deepseek", "minimax", "glm"})

    def test_select_representative_candidates_returns_8_median_and_4_high_risk(self) -> None:
        from review_pipeline.experiments.expert_simulation_matrix import select_representative_candidates

        selected = select_representative_candidates(make_expert_sampling_rows())

        self.assertEqual(len(selected), 12)
        self.assertEqual(
            {row["selection_reason"] for row in selected},
            {"condition_median", "high_risk"},
        )

        reason_counts: dict[str, int] = {}
        per_condition: dict[str, dict[str, list[dict[str, object]]]] = {}
        for row in selected:
            reason = str(row["selection_reason"])
            condition = str(row["condition_id"])
            reason_counts[reason] = reason_counts.get(reason, 0) + 1
            per_condition.setdefault(condition, {}).setdefault(reason, []).append(row)

        self.assertEqual(reason_counts["condition_median"], 8)
        self.assertEqual(reason_counts["high_risk"], 4)

        for condition in ["SA-A", "SA-H", "MA-A", "MA-H"]:
            self.assertEqual(len(per_condition[condition]["condition_median"]), 2)
            self.assertEqual(len(per_condition[condition]["high_risk"]), 1)
            self.assertEqual(
                len({str(row["generator_profile"]) for row in per_condition[condition]["condition_median"]}),
                2,
            )
            self.assertEqual(
                str(per_condition[condition]["high_risk"][0]["generator_profile"]),
                "glm",
            )

    def test_run_judge_matrix_writes_rows_without_legacy_dimension(self) -> None:
        from review_pipeline.evaluation.absolute_judge import DIMENSION_KEYS
        from review_pipeline.experiments.judge_matrix import run_judge_matrix

        run_registry = self.tmp_dir / "experiment_run_registry.csv"
        self._write_rows(
            run_registry,
            [
                {
                    "run_id": "exp__deepseek__ma_h__run01",
                    "candidate_id": "MA-H_run01",
                    "topic_id": "topic_001",
                    "generator_profile": "deepseek",
                    "judge_profile": "deepseek",
                    "condition_id": "MA-H",
                    "architecture": "multi_agent",
                    "representation": "r1",
                    "review_file": "C:/tmp/review_final.md",
                    "reference_registry_file": "C:/tmp/reference_registry.json",
                }
            ],
        )

        fake_aggregate = {
            "judge_model": "deepseek-reasoner",
            "confidence_mean": 0.8,
            "scores_mean": {
                "coverage": 8.0,
                "contribution_recognition": 8.0,
                "cross_paper_synthesis": 9.0,
                "structure_coherence": 8.0,
                "academic_writing": 7.0,
                "grounding": 6.0,
            },
        }

        with patch(
            "review_pipeline.experiments.judge_matrix.run_absolute_judge",
            return_value={"aggregate": fake_aggregate},
        ):
            result = run_judge_matrix(
                config_path=self.root / "configs" / "run.yaml",
                run_registry=run_registry,
                judge_profiles=["deepseek"],
                repeat_count=1,
                output_dir=self.tmp_dir,
            )

        self.assertEqual(len(result["rows"]), 1)
        row = result["rows"][0]
        self.assertNotIn("research_gap_quality", row)
        self.assertEqual(
            [key for key in DIMENSION_KEYS if key in row],
            list(DIMENSION_KEYS),
        )
        self.assertAlmostEqual(row["overall_mean"], sum(fake_aggregate["scores_mean"].values()) / len(DIMENSION_KEYS))

        with Path(result["csv_path"]).open("r", encoding="utf-8", newline="") as handle:
            header = csv.DictReader(handle).fieldnames
        self.assertIsNotNone(header)
        self.assertNotIn("research_gap_quality", header or [])

    def test_run_judge_matrix_defaults_to_topic_summaries_dir(self) -> None:
        from review_pipeline.experiments.judge_matrix import run_judge_matrix

        run_registry = self.tmp_dir / "experiment_run_registry.csv"
        self._write_rows(
            run_registry,
            [
                {
                    "run_id": "exp__deepseek__ma_h__run01",
                    "candidate_id": "MA-H_run01",
                    "topic_id": "topic_001",
                    "generator_profile": "deepseek",
                    "condition_id": "MA-H",
                    "architecture": "multi_agent",
                    "representation": "r1",
                    "review_file": "C:/tmp/review_final.md",
                    "reference_registry_file": "C:/tmp/reference_registry.json",
                }
            ],
        )

        fake_aggregate = {
            "judge_model": "deepseek-reasoner",
            "confidence_mean": 0.8,
            "scores_mean": {
                "coverage": 8.0,
                "contribution_recognition": 8.0,
                "cross_paper_synthesis": 9.0,
                "structure_coherence": 8.0,
                "academic_writing": 7.0,
                "grounding": 6.0,
            },
        }

        with patch(
            "review_pipeline.experiments.judge_matrix.run_absolute_judge",
            return_value={"aggregate": fake_aggregate},
        ):
            result = run_judge_matrix(
                config_path=self.root / "configs" / "run.yaml",
                run_registry=run_registry,
                judge_profiles=["deepseek"],
                repeat_count=1,
            )

        self.assertEqual(
            Path(result["csv_path"]),
            self.tmp_dir / "topics" / "topic_001" / "summaries" / "judge_absolute_scores.csv",
        )
        self.assertEqual(
            Path(result["json_path"]),
            self.tmp_dir / "topics" / "topic_001" / "summaries" / "judge_absolute_scores.json",
        )

    def test_run_expert_simulation_matrix_writes_rows_without_legacy_dimension(self) -> None:
        from review_pipeline.evaluation.expert_simulation import EXPERT_DIMENSION_KEYS
        from review_pipeline.experiments.expert_simulation_matrix import run_expert_simulation_matrix

        judge_scores = self.tmp_dir / "judge_absolute_scores.csv"
        self._write_rows(
            judge_scores,
            [
                {
                    "run_id": "exp__deepseek__ma_h__run01",
                    "candidate_id": "MA-H_run01",
                    "topic_id": "topic_001",
                    "generator_profile": "deepseek",
                    "judge_profile": "deepseek",
                    "condition_id": "MA-H",
                    "review_file": "C:/tmp/review_final.md",
                    "overall_mean": 7.0,
                },
                {
                    "run_id": "exp__deepseek__ma_h__run02",
                    "candidate_id": "MA-H_run02",
                    "topic_id": "topic_001",
                    "generator_profile": "deepseek",
                    "judge_profile": "deepseek",
                    "condition_id": "MA-H",
                    "review_file": "C:/tmp/review_final.md",
                    "overall_mean": 8.0,
                },
                {
                    "run_id": "exp__deepseek__ma_h__run03",
                    "candidate_id": "MA-H_run03",
                    "topic_id": "topic_001",
                    "generator_profile": "deepseek",
                    "judge_profile": "deepseek",
                    "condition_id": "MA-H",
                    "review_file": "C:/tmp/review_final.md",
                    "overall_mean": 9.0,
                },
            ],
        )

        fake_result = {
            "result": {
                "overall_mean": 8.0,
                "scores": {
                    "cross_paper_synthesis": 8.0,
                    "grounding": 7.0,
                    "scholarly_support_value": 9.0,
                },
            }
        }

        with patch(
            "review_pipeline.experiments.expert_simulation_matrix.run_expert_simulation",
            return_value=fake_result,
        ):
            result = run_expert_simulation_matrix(
                config_path=self.root / "configs" / "run.yaml",
                judge_scores=judge_scores,
                judge_profiles=["glm"],
                output_dir=self.tmp_dir,
            )

        self.assertEqual(len(result["rows"]), 3)
        for row in result["rows"]:
            self.assertNotIn("research_gap_quality", row)
            self.assertEqual(
                [key for key in EXPERT_DIMENSION_KEYS if key in row],
                list(EXPERT_DIMENSION_KEYS),
            )
            self.assertEqual(row["overall_mean"], 8.0)

        json_rows = json.loads(Path(result["json_path"]).read_text(encoding="utf-8"))
        self.assertEqual(len(json_rows), 3)
        self.assertTrue(all("research_gap_quality" not in row for row in json_rows))
        self.assertTrue(Path(result["selection_csv_path"]).exists())
        self.assertTrue(Path(result["selection_json_path"]).exists())

        with Path(result["selection_csv_path"]).open("r", encoding="utf-8", newline="") as handle:
            selection_rows = list(csv.DictReader(handle))
        self.assertEqual(len(selection_rows), 3)
        self.assertTrue(all("selection_reason" in row for row in selection_rows))

    def test_run_expert_simulation_matrix_defaults_to_topic_summaries_dir(self) -> None:
        from review_pipeline.experiments.expert_simulation_matrix import run_expert_simulation_matrix

        judge_scores = self.tmp_dir / "judge_absolute_scores.csv"
        self._write_rows(
            judge_scores,
            [
                {
                    "run_id": "exp__deepseek__ma_h__run01",
                    "candidate_id": "MA-H_run01",
                    "topic_id": "topic_001",
                    "generator_profile": "deepseek",
                    "judge_profile": "deepseek",
                    "condition_id": "MA-H",
                    "review_file": "C:/tmp/review_final.md",
                    "overall_mean": 8.0,
                }
            ],
        )

        fake_result = {
            "result": {
                "overall_mean": 8.0,
                "scores": {
                    "cross_paper_synthesis": 8.0,
                    "grounding": 7.0,
                    "scholarly_support_value": 9.0,
                },
            }
        }

        with patch(
            "review_pipeline.experiments.expert_simulation_matrix.run_expert_simulation",
            return_value=fake_result,
        ):
            result = run_expert_simulation_matrix(
                config_path=self.root / "configs" / "run.yaml",
                judge_scores=judge_scores,
                judge_profiles=["glm"],
            )

        self.assertEqual(
            Path(result["csv_path"]),
            self.tmp_dir / "topics" / "topic_001" / "summaries" / "llm_expert_simulation_scores.csv",
        )
        self.assertEqual(
            Path(result["json_path"]),
            self.tmp_dir / "topics" / "topic_001" / "summaries" / "llm_expert_simulation_scores.json",
        )
        self.assertEqual(
            Path(result["selection_csv_path"]),
            self.tmp_dir / "topics" / "topic_001" / "summaries" / "llm_expert_simulation_selected_candidates.csv",
        )
        self.assertEqual(
            Path(result["selection_json_path"]),
            self.tmp_dir / "topics" / "topic_001" / "summaries" / "llm_expert_simulation_selected_candidates.json",
        )

    def _write_rows(self, path: Path, rows: list[dict[str, object]]) -> None:
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    unittest.main()
