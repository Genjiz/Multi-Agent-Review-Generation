from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import patch


class TestExperimentCliPaths(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.config_path = self.root / "configs" / "run.yaml"
        self.mock_runs_root = self.root / "runs" / "tmp" / "mock"

    def test_generation_cli_routes_mock_runs_to_tmp_mock_root(self) -> None:
        from scripts.run_generation_matrix import main

        captured: dict[str, object] = {}

        def fake_run_generation_matrix(**kwargs: object) -> dict[str, object]:
            captured.update(kwargs)
            return {"registry_path": self.mock_runs_root / "topics" / "topic_001" / "summaries" / "experiment_run_registry.csv", "rows": []}

        with patch("scripts.run_generation_matrix.run_generation_matrix", side_effect=fake_run_generation_matrix):
            main(
                [
                    "--run-config",
                    str(self.config_path),
                    "--generator-profiles",
                    "deepseek",
                    "--topic-title",
                    "自然语言处理关键任务与方法研究",
                    "--mock",
                ]
            )

        self.assertEqual(captured["experiment_root"], self.mock_runs_root)

    def test_judge_cli_routes_mock_inputs_and_outputs_to_tmp_mock_root(self) -> None:
        from scripts.run_judge_matrix import main

        captured: dict[str, object] = {}

        def fake_run_judge_matrix(**kwargs: object) -> dict[str, object]:
            captured.update(kwargs)
            return {"csv_path": self.mock_runs_root / "topics" / "topic_001" / "summaries" / "judge_absolute_scores.csv", "rows": []}

        with patch("scripts.run_judge_matrix.run_judge_matrix", side_effect=fake_run_judge_matrix):
            main(
                [
                    "--run-config",
                    str(self.config_path),
                    "--judge-profiles",
                    "glm",
                    "--mock",
                ]
            )

        self.assertEqual(
            captured["run_registry"],
            self.mock_runs_root / "topics" / "topic_001" / "summaries" / "experiment_run_registry.csv",
        )
        self.assertEqual(
            captured["output_dir"],
            self.mock_runs_root / "topics" / "topic_001" / "summaries",
        )

    def test_expert_cli_routes_mock_inputs_and_outputs_to_tmp_mock_root(self) -> None:
        from scripts.run_llm_expert_simulation import main

        captured: dict[str, object] = {}

        def fake_run_expert_simulation_matrix(**kwargs: object) -> dict[str, object]:
            captured.update(kwargs)
            return {"csv_path": self.mock_runs_root / "topics" / "topic_001" / "summaries" / "llm_expert_simulation_scores.csv", "rows": []}

        with patch(
            "scripts.run_llm_expert_simulation.run_expert_simulation_matrix",
            side_effect=fake_run_expert_simulation_matrix,
        ):
            main(
                [
                    "--run-config",
                    str(self.config_path),
                    "--judge-profiles",
                    "glm",
                    "--mock",
                ]
            )

        self.assertEqual(
            captured["judge_scores"],
            self.mock_runs_root / "topics" / "topic_001" / "summaries" / "judge_absolute_scores.csv",
        )
        self.assertEqual(
            captured["output_dir"],
            self.mock_runs_root / "topics" / "topic_001" / "summaries",
        )


if __name__ == "__main__":
    unittest.main()
