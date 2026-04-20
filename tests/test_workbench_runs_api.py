from __future__ import annotations

import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from review_pipeline.orchestrator import run_pipeline
from review_pipeline.workbench_api.app import create_app
from tests.highlight_runtime_test_helper import cleanup_highlight_runtime_fixture, create_highlight_runtime_fixture


class TestWorkbenchRunsApi(unittest.TestCase):
    def test_runs_endpoint_lists_run_index_records(self) -> None:
        root = Path(__file__).resolve().parents[1]
        fixture = create_highlight_runtime_fixture(root, name="test_workbench_runs_api")
        self.addCleanup(lambda: cleanup_highlight_runtime_fixture(fixture))
        result = run_pipeline(config_path=fixture.config_path, use_mock=True)

        client = TestClient(create_app())
        response = client.get("/api/runs")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        matched = next(item for item in payload["runs"] if item["run_id"] == result["run_id"])
        self.assertIn("/runs/tmp/mock/topics/topic_001/multi_agent/", matched["run_dir"])


if __name__ == "__main__":
    unittest.main()
