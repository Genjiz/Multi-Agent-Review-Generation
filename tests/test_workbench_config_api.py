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
        llm_block = effective_response.json()["effective"]["runtime"]["llm"]
        self.assertEqual(llm_block["base_url"], "https://api.deepseek.com")
        self.assertEqual(llm_block["api_key_env"], "DEEPSEEK_API_KEY")
        self.assertNotIn("provider", llm_block)
        self.assertNotIn("graph", effective_response.json()["effective"])

        update_response = client.put(
            "/api/config/effective",
            json={
                "effective": {
                    "project": {"run_id": "config_api_test_run"},
                    "runtime": {
                        "llm": {
                            "model": "gpt-5.4",
                            "base_url": "https://api.openai.com/v1",
                            "api_key_env": "OPENAI_API_KEY",
                        }
                    },
                    "experiment": {
                        "highlight_strategy": {
                            "representation": "r5",
                            "injection_mode": "all_highlight_consumers",
                        }
                    },
                }
            },
        )
        self.assertEqual(update_response.status_code, 200)
        config_text = self.config_path.read_text(encoding="utf-8")
        self.assertIn("config_api_test_run", config_text)
        self.assertIn("model: gpt-5.4", config_text)
        self.assertIn('base_url: "https://api.openai.com/v1"', config_text)
        self.assertIn("api_key_env: OPENAI_API_KEY", config_text)
        self.assertNotIn("representation: r5", config_text)
        self.assertNotIn("injection_mode: all_highlight_consumers", config_text)
        self.assertNotIn("strategy_id: hs_r5_ahc_v1", config_text)
        self.assertIn("representation: r1", config_text)
        self.assertIn("injection_mode: planner_and_section_writer", config_text)
        self.assertIn("strategy_id: hs_r1_psw_v1", config_text)


if __name__ == "__main__":
    unittest.main()
