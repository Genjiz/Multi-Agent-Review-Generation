from __future__ import annotations

import shutil
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from review_pipeline.workbench_api.app import create_app


class TestWorkbenchConfigApi(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.temp_dir = self.root / "runs" / "_tmp_tests" / "workbench_config_api"
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        self.config_path = self.temp_dir / "run.yaml"
        shutil.copyfile(self.root / "configs" / "run.yaml", self.config_path)

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_config_api_reads_and_updates_effective_config(self) -> None:
        client = TestClient(create_app(config_path=self.config_path))

        effective_response = client.get("/api/config/effective")
        diagnostics_response = client.get("/api/config/diagnostics")
        self.assertEqual(effective_response.status_code, 200)
        self.assertEqual(diagnostics_response.status_code, 200)

        update_response = client.put(
            "/api/config/effective",
            json={
                "effective": {
                    "project": {"run_id": "config_api_test_run"},
                }
            },
        )
        self.assertEqual(update_response.status_code, 200)
        self.assertIn("config_api_test_run", self.config_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
