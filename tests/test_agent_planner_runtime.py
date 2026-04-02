from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path


class TestPlannerRuntime(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.config_path = self.root / "configs" / "run.yaml"
        self.run_dir = self.root / "runs" / "_mock" / "test_agent_runtime_planner"
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def tearDown(self) -> None:
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def test_run_planner_agent_returns_output_and_writes_artifact(self) -> None:
        from review_pipeline.agents.planner import run_planner_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        result = run_planner_agent(request)

        self.assertEqual(result.agent_name, "planner")
        self.assertTrue(result.artifacts["planner_outline"].exists())
        self.assertIn("coverage_plan", result.output)
        self.assertNotIn("claim_slots", result.output)

    def test_run_planner_agent_injects_version_when_model_omits_it(self) -> None:
        from review_pipeline.agents.planner import run_planner_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        original_invoke_stage = request.invoke_stage

        def invoke_stage_without_version(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            response = original_invoke_stage(agent_name, payload)
            if agent_name != "planner":
                return response
            response = dict(response)
            response.pop("version", None)
            return response

        request.invoke_stage = invoke_stage_without_version
        result = run_planner_agent(request)

        self.assertEqual(result.output["version"], 1)
        saved_payload = json.loads(result.artifacts["planner_outline"].read_text(encoding="utf-8"))
        self.assertEqual(saved_payload["version"], 1)

    def test_run_planner_agent_writes_request_and_raw_response_logs(self) -> None:
        from review_pipeline.agents.planner import run_planner_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        result = run_planner_agent(request)

        logs_dir = self.run_dir / "logs"
        request_logs = sorted(logs_dir.glob("*_planner_request.txt"))
        response_logs = sorted(logs_dir.glob("*_planner_response_raw.txt"))

        self.assertEqual(result.agent_name, "planner")
        self.assertEqual(len(request_logs), 1)
        self.assertEqual(len(response_logs), 1)
        self.assertIn("# Runtime Input (planner)", request_logs[0].read_text(encoding="utf-8"))
        response_payload = json.loads(response_logs[0].read_text(encoding="utf-8"))
        self.assertEqual(response_payload["topic_id"], result.output["topic_id"])


if __name__ == "__main__":
    unittest.main()
