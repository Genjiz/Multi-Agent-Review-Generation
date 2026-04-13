from __future__ import annotations

import json
import unittest
from pathlib import Path

from review_pipeline.orchestrator import run_pipeline
from tests.highlight_runtime_test_helper import cleanup_highlight_runtime_fixture, create_highlight_runtime_fixture


class TestWorkbenchRunIndex(unittest.TestCase):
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
        self.assertIn("artifacts", payload)
        self.assertIn("task_history", payload)
        self.assertEqual(payload["artifacts"]["final_review"], result["artifacts"]["final_review"])
        self.assertEqual(payload["artifacts"]["manifest"], result["artifacts"]["manifest"])


if __name__ == "__main__":
    unittest.main()
