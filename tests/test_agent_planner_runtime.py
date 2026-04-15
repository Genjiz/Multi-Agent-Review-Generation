from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path

from tests.highlight_runtime_test_helper import (
    cleanup_highlight_runtime_fixture,
    create_highlight_runtime_fixture,
)


class TestPlannerRuntime(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.fixture = create_highlight_runtime_fixture(self.root, name="test_agent_runtime_planner")
        self.config_path = self.fixture.config_path
        self.run_dir = self.fixture.run_dir
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def tearDown(self) -> None:
        cleanup_highlight_runtime_fixture(self.fixture)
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
        self.assertTrue(all(section["title"] != "Comparison" for section in result.output["sections"]))
        self.assertEqual(
            result.output["constraints"]["required_body_sections"],
            ["比较分析", "研究空白", "未来方向"],
        )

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

    def test_run_planner_agent_passes_visible_highlight_payload_and_sanitized_papers(self) -> None:
        from review_pipeline.agents.planner import run_planner_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )

        captured_payload: dict[str, object] = {}

        def invoke_stage(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "planner")
            captured_payload.update(payload)
            return {
                "topic_id": request.topic_id,
                "generated_at_utc": "2026-01-01T00:00:00Z",
                "highlight_strategy": request.highlight_strategy,
                "sections": [
                    {
                        "section_id": "sec_1",
                        "title": "Comparison",
                        "objective": "Compare the methods",
                        "subsections": [],
                    }
                ],
                "coverage_plan": [{"section_id": "sec_1", "paper_ids": [payload["papers"][0]["paper_id"]]}],
                "constraints": {
                    "target_words_min": 3000,
                    "target_words_max": 5000,
                    "required_body_sections": ["Comparison"],
                },
            }

        request.invoke_stage = invoke_stage
        run_planner_agent(request)

        self.assertIn("highlight_payload", captured_payload)
        self.assertNotIn("highlight_payload_meta", captured_payload)
        self.assertEqual(captured_payload["highlight_payload"]["representation"], "r1")
        self.assertNotIn("schema_version", captured_payload["highlight_payload"])
        self.assertEqual(
            captured_payload["highlight_strategy"],
            {
                "representation": "r1",
                "source": "author_highlights",
            },
        )
        self.assertEqual(
            captured_payload["constraints"]["required_body_sections"],
            ["比较分析", "研究空白", "未来方向"],
        )
        self.assertNotIn("required_sections", captured_payload["constraints"])
        self.assertNotIn("author_highlights", captured_payload["papers"][0])
        self.assertNotIn("auto_highlights", captured_payload["papers"][0])

    def test_run_planner_agent_uses_chinese_required_body_sections_by_default(self) -> None:
        from review_pipeline.agents.planner import run_planner_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )

        captured_payload: dict[str, object] = {}

        def invoke_stage(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "planner")
            captured_payload.update(payload)
            return {
                "topic_id": request.topic_id,
                "generated_at_utc": "2026-01-01T00:00:00Z",
                "highlight_strategy": request.highlight_strategy,
                "sections": [
                    {
                        "section_id": "sec_comp",
                        "title": "比较分析",
                        "objective": "比较不同方法",
                        "subsections": [],
                    }
                ],
                "coverage_plan": [{"section_id": "sec_comp", "paper_ids": [payload["papers"][0]["paper_id"]]}],
                "constraints": {
                    "target_words_min": 3000,
                    "target_words_max": 5000,
                    "required_body_sections": ["比较分析", "研究空白", "未来方向"],
                },
            }

        request.invoke_stage = invoke_stage
        run_planner_agent(request)

        self.assertEqual(
            captured_payload["constraints"]["required_body_sections"],
            ["比较分析", "研究空白", "未来方向"],
        )
        self.assertNotIn("required_sections", captured_payload["constraints"])

    def test_run_planner_agent_filters_intro_and_conclusion_from_body_plan(self) -> None:
        from review_pipeline.agents.planner import run_planner_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )

        def invoke_stage(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "planner")
            return {
                "topic_id": request.topic_id,
                "generated_at_utc": "2026-01-01T00:00:00Z",
                "highlight_strategy": request.highlight_strategy,
                "sections": [
                    {
                        "section_id": "sec_intro",
                        "title": "Introduction",
                        "objective": "Introduce the topic",
                        "subsections": [],
                    },
                    {
                        "section_id": "sec_comp",
                        "title": "Comparison",
                        "objective": "Compare methods",
                        "subsections": [],
                    },
                    {
                        "section_id": "sec_conclusion",
                        "title": "Conclusion",
                        "objective": "Summarize the topic",
                        "subsections": [],
                    },
                ],
                "coverage_plan": [
                    {"section_id": "sec_intro", "paper_ids": [payload["papers"][0]["paper_id"]]},
                    {"section_id": "sec_comp", "paper_ids": [payload["papers"][0]["paper_id"]]},
                    {"section_id": "sec_conclusion", "paper_ids": [payload["papers"][0]["paper_id"]]},
                ],
                "constraints": {
                    "target_words_min": 3000,
                    "target_words_max": 5000,
                    "required_sections": [
                        "Introduction",
                        "Comparison",
                        "Research Gaps",
                        "Future Directions",
                        "Conclusion",
                    ],
                },
            }

        request.invoke_stage = invoke_stage
        result = run_planner_agent(request)

        self.assertEqual(
            [section["title"] for section in result.output["sections"]],
            ["比较分析"],
        )
        self.assertEqual(
            [item["section_id"] for item in result.output["coverage_plan"]],
            ["sec_comp"],
        )
        self.assertEqual(
            result.output["constraints"]["required_body_sections"],
            ["比较分析", "研究空白", "未来方向"],
        )
        self.assertNotIn("required_sections", result.output["constraints"])


if __name__ == "__main__":
    unittest.main()
