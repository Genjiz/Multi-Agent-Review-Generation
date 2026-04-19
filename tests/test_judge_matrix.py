from __future__ import annotations

import unittest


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


class TestJudgeMatrix(unittest.TestCase):
    def test_judge_matrix_builds_108_jobs(self) -> None:
        from review_pipeline.experiments.judge_matrix import build_judge_jobs

        jobs = build_judge_jobs(
            candidate_rows=make_candidate_rows(36),
            judge_profiles=["deepseek", "minimax", "glm"],
        )

        self.assertEqual(len(jobs), 108)
        self.assertEqual({job["judge_profile"] for job in jobs}, {"deepseek", "minimax", "glm"})

    def test_select_median_candidate_per_generator_condition(self) -> None:
        from review_pipeline.experiments.expert_simulation_matrix import select_representative_candidates

        selected = select_representative_candidates(make_three_runs_per_layer())

        self.assertEqual(len(selected), 12)
        self.assertTrue(all(row["selection_reason"] == "median_overall" for row in selected))
        self.assertTrue(all(str(row["run_id"]).endswith("run02") for row in selected))


if __name__ == "__main__":
    unittest.main()
