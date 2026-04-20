from __future__ import annotations

import json
import unittest
from pathlib import Path

from review_pipeline.orchestrator import run_pipeline
from tests.highlight_runtime_test_helper import cleanup_highlight_runtime_fixture, create_highlight_runtime_fixture


class TestWorkbenchRunIndex(unittest.TestCase):
    def test_is_formal_pipeline_run_payload_excludes_tmp_and_archive_runs(self) -> None:
        from review_pipeline.workbench_api.run_index import is_formal_pipeline_run_payload

        self.assertTrue(
            is_formal_pipeline_run_payload(
                {
                    "run_id": "exp__deepseek__ma_h__run01",
                    "run_dir": "runs/topics/topic_001/multi_agent/exp__deepseek__ma_h__run01",
                }
            )
        )
        self.assertTrue(
            is_formal_pipeline_run_payload(
                {
                    "run_id": "exp__deepseek__ma_h__run01",
                    "run_dir": "runs/exp__deepseek__ma_h__run01",
                }
            )
        )
        self.assertFalse(
            is_formal_pipeline_run_payload(
                {
                    "run_id": "exp__deepseek__ma_h__run01__mock",
                    "run_dir": "runs/tmp/mock/topics/topic_001/multi_agent/exp__deepseek__ma_h__run01__mock",
                }
            )
        )
        self.assertFalse(
            is_formal_pipeline_run_payload(
                {
                    "run_id": "dev_topic001__ma_a__20260418_live",
                    "run_dir": "runs/archive/dev_topic001__ma_a__20260418_live",
                }
            )
        )
        self.assertFalse(
            is_formal_pipeline_run_payload(
                {
                    "run_id": "exp__deepseek__sa_h__run01__r1",
                    "run_dir": "runs/topics/topic_001/single_agent/exp__deepseek__sa_h__run01__r1",
                }
            )
        )

    def test_run_index_file_is_written_for_mock_run(self) -> None:
        root = Path(__file__).resolve().parents[1]
        fixture = create_highlight_runtime_fixture(root, name="test_workbench_run_index")
        self.addCleanup(lambda: cleanup_highlight_runtime_fixture(fixture))

        result = run_pipeline(config_path=fixture.config_path, use_mock=True)

        run_dir = Path(result["run_dir"])
        index_path = run_dir / "run_index.json"
        history_path = run_dir / "task_history.json"

        self.assertTrue(index_path.exists())
        self.assertTrue(history_path.exists())

        payload = json.loads(index_path.read_text(encoding="utf-8"))
        self.assertEqual(payload["run_id"], result["run_id"])
        self.assertEqual(payload["topic_id"], "topic_001")
        self.assertIn("/runs/tmp/mock/topics/topic_001/multi_agent/", payload["run_dir"])
        self.assertIn("artifacts", payload)
        self.assertIn("task_history", payload)
        self.assertEqual(payload["artifacts"]["final_review"], result["artifacts"]["final_review"])
        self.assertEqual(payload["artifacts"]["manifest"], result["artifacts"]["manifest"])


if __name__ == "__main__":
    unittest.main()
