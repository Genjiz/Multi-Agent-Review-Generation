from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class TestReorganizeRunsLayout(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.runs_root = self.root / "runs"
        self.runs_root.mkdir(parents=True, exist_ok=True)

    def test_reorganize_runs_layout_moves_and_cleans_expected_paths(self) -> None:
        from scripts.reorganize_runs_layout import reorganize_runs_layout

        multi_agent_dir = self.runs_root / "exp__deepseek__ma_a__run01"
        single_agent_dir = self.runs_root / "single_agent" / "exp__deepseek__sa_h__run01__r1"
        archived_multi_agent_dir = self.runs_root / "dev_topic001__ma-a__20260418_live"
        archived_single_agent_dir = self.runs_root / "single_agent" / "dev_topic001__sa-a__20260418_live"
        single_agent_mock_dir = self.runs_root / "single_agent" / "exp__deepseek__sa_h__run01__r1__mock"
        mock_dir = self.runs_root / "_mock" / "exp__deepseek__ma_a__run01__mock"
        tmp_artifacts_dir = self.runs_root / "tmp_artifacts"
        tmp_tests_dir = self.runs_root / "_tmp_tests"
        tmp_schema_dir = self.runs_root / "_tmp_schema_runtime"
        aggregated_dir = self.runs_root / "aggregated"
        root_log = self.runs_root / "generation_matrix_20260420.log"
        registry_csv = self.runs_root / "experiment_run_registry.csv"
        judge_csv = self.runs_root / "judge_absolute_scores.csv"
        judge_json = self.runs_root / "judge_absolute_scores.json"
        expert_csv = self.runs_root / "llm_expert_simulation_scores.csv"
        expert_json = self.runs_root / "llm_expert_simulation_scores.json"

        self._write_text(multi_agent_dir / "final" / "review_final.md", "# review\n")
        self._write_text(single_agent_dir / "review_final.md", "# single\n")
        self._write_text(archived_multi_agent_dir / "final" / "review_final.md", "# archived\n")
        self._write_text(archived_single_agent_dir / "review_final.md", "# archived single\n")
        self._write_text(single_agent_mock_dir / "review_final.md", "# single mock\n")
        self._write_text(mock_dir / "final" / "review_final.md", "# mock\n")
        self._write_text(tmp_artifacts_dir / "sample.txt", "artifact\n")
        self._write_text(tmp_tests_dir / "case.txt", "test\n")
        self._write_text(tmp_schema_dir / "schema.json", "{}\n")
        self._write_text(aggregated_dir / "experiment_summary.json", "{}\n")
        self._write_text(root_log, "log\n")
        self._write_text(registry_csv, "run_id\n")
        self._write_text(judge_csv, "run_id\n")
        self._write_text(judge_json, "[]\n")
        self._write_text(expert_csv, "run_id\n")
        self._write_text(expert_json, "[]\n")
        self._write_text(multi_agent_dir / "evaluation" / "deepseek_absolute" / "aggregate.json", "{}\n")
        self._write_text(single_agent_dir / "evaluation" / "glm_expert_simulation" / "aggregate.json", "{}\n")

        old_run_index_path = multi_agent_dir / "run_index.json"
        old_task_history_path = multi_agent_dir / "task_history.json"
        old_final_review_path = multi_agent_dir / "final" / "review_final.md"
        old_run_dir = multi_agent_dir.resolve()
        self._write_json(
            old_task_history_path,
            {
                "run_id": "exp__deepseek__ma_a__run01",
                "updated_at_utc": "2026-04-20T00:00:00+00:00",
                "tasks": [],
            },
        )
        self._write_json(
            old_run_index_path,
            {
                "run_id": "exp__deepseek__ma_a__run01",
                "topic_id": "topic_001",
                "run_dir": str(old_run_dir).replace("\\", "/"),
                "generated_at_utc": "2026-04-20T00:00:00+00:00",
                "artifacts": {
                    "final_review": str(old_final_review_path.resolve()).replace("\\", "/"),
                },
                "task_history": {
                    "path": str(old_task_history_path.resolve()).replace("\\", "/"),
                    "tasks": [],
                },
            },
        )

        result = reorganize_runs_layout(repo_root=self.root, topic_id="topic_001")

        migrated_multi_agent_dir = (
            self.runs_root / "topics" / "topic_001" / "multi_agent" / "exp__deepseek__ma_a__run01"
        )
        migrated_single_agent_dir = (
            self.runs_root / "topics" / "topic_001" / "single_agent" / "exp__deepseek__sa_h__run01__r1"
        )
        archived_multi_agent_target = self.runs_root / "archive" / "dev_topic001__ma-a__20260418_live"
        archived_single_agent_target = self.runs_root / "archive" / "dev_topic001__sa-a__20260418_live"
        migrated_log_path = (
            self.runs_root / "topics" / "topic_001" / "summaries" / "logs" / "generation_matrix_20260420.log"
        )

        self.assertTrue(migrated_multi_agent_dir.exists())
        self.assertTrue(migrated_single_agent_dir.exists())
        self.assertTrue(archived_multi_agent_target.exists())
        self.assertTrue(archived_single_agent_target.exists())
        self.assertTrue(migrated_log_path.exists())
        self.assertFalse(multi_agent_dir.exists())
        self.assertFalse(single_agent_dir.exists())
        self.assertFalse(archived_multi_agent_dir.exists())
        self.assertFalse(archived_single_agent_dir.exists())
        self.assertFalse(single_agent_mock_dir.exists())
        self.assertFalse(mock_dir.exists())
        self.assertFalse(tmp_artifacts_dir.exists())
        self.assertFalse(tmp_tests_dir.exists())
        self.assertFalse(tmp_schema_dir.exists())
        self.assertFalse(aggregated_dir.exists())
        self.assertFalse(registry_csv.exists())
        self.assertFalse(judge_csv.exists())
        self.assertFalse(judge_json.exists())
        self.assertFalse(expert_csv.exists())
        self.assertFalse(expert_json.exists())
        self.assertFalse((migrated_multi_agent_dir / "evaluation" / "deepseek_absolute").exists())
        self.assertFalse((migrated_single_agent_dir / "evaluation" / "glm_expert_simulation").exists())

        migrated_run_index = json.loads(
            (migrated_multi_agent_dir / "run_index.json").read_text(encoding="utf-8")
        )
        self.assertEqual(
            migrated_run_index["run_dir"],
            str(migrated_multi_agent_dir.resolve()).replace("\\", "/"),
        )
        self.assertEqual(
            migrated_run_index["artifacts"]["final_review"],
            str((migrated_multi_agent_dir / "final" / "review_final.md").resolve()).replace("\\", "/"),
        )
        self.assertEqual(
            migrated_run_index["task_history"]["path"],
            str((migrated_multi_agent_dir / "task_history.json").resolve()).replace("\\", "/"),
        )
        self.assertEqual(result["moved_multi_agent_runs"], ["exp__deepseek__ma_a__run01"])
        self.assertEqual(result["moved_single_agent_runs"], ["exp__deepseek__sa_h__run01__r1"])

    def test_reorganize_runs_layout_rehomes_blocked_temp_dirs_under_tmp(self) -> None:
        from scripts import reorganize_runs_layout as module

        blocked_dir = self.runs_root / "_tmp_tests"
        self._write_text(blocked_dir / "blocked.txt", "x\n")

        original_rmtree = module.shutil.rmtree

        def fake_rmtree(path: str, *args: object, **kwargs: object) -> None:
            if Path(path).name == "_tmp_tests":
                raise PermissionError("blocked")
            original_rmtree(path, *args, **kwargs)

        with patch("scripts.reorganize_runs_layout.shutil.rmtree", side_effect=fake_rmtree):
            result = module.reorganize_runs_layout(repo_root=self.root, topic_id="topic_001")

        self.assertIn("_tmp_tests", result["rehome_blocked_paths"])
        self.assertFalse(blocked_dir.exists())
        self.assertTrue((self.runs_root / "tmp" / "blocked__tmp_tests").exists())

    def _write_text(self, path: Path, content: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def _write_json(self, path: Path, payload: dict[str, object]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
