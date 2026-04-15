from __future__ import annotations

import shutil
import unittest
from pathlib import Path

from tests.highlight_runtime_test_helper import (
    cleanup_highlight_runtime_fixture,
    create_highlight_runtime_fixture,
)


class TestIntroConclusionWriterRuntime(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.fixture = create_highlight_runtime_fixture(
            self.root,
            name="test_agent_runtime_intro_conclusion_writer",
        )
        self.config_path = self.fixture.config_path
        self.run_dir = self.fixture.run_dir
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def tearDown(self) -> None:
        cleanup_highlight_runtime_fixture(self.fixture)
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def test_run_intro_conclusion_writer_agent_reuses_upstream_artifacts(self) -> None:
        from review_pipeline.agents.comparator import run_comparator_agent
        from review_pipeline.agents.planner import run_planner_agent
        from review_pipeline.agents.runtime import build_agent_run_request
        from review_pipeline.agents.section_writer import run_section_writer_agent
        from review_pipeline.agents.intro_conclusion_writer import run_intro_conclusion_writer_agent

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        run_planner_agent(request)
        run_comparator_agent(request)
        run_section_writer_agent(request)
        result = run_intro_conclusion_writer_agent(request)

        self.assertEqual(result.agent_name, "intro_conclusion_writer")
        self.assertTrue(result.artifacts["intro_conclusion_draft"].exists())
        self.assertTrue(result.artifacts["final_review"].exists())
        self.assertIn("review_markdown", result.output)
        review_text = result.artifacts["final_review"].read_text(encoding="utf-8")
        self.assertTrue(review_text.startswith("# "))
        self.assertIn("## 引言\n", review_text)
        self.assertIn("## 结论\n", review_text)

    def test_run_intro_conclusion_writer_agent_composes_structured_final_review(self) -> None:
        from review_pipeline.agents.intro_conclusion_writer import run_intro_conclusion_writer_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        request.stage_outputs["planner_outline"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": request.highlight_strategy,
            "sections": [
                {"section_id": "comparison", "title": "比较分析", "objective": "比较方法", "subsections": []}
            ],
            "coverage_plan": [{"section_id": "comparison", "paper_ids": [request.papers[0]["paper_id"]]}],
            "constraints": {
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_sections": ["引言", "比较分析", "研究空白", "未来方向", "结论"],
            },
        }
        request.stage_outputs["section_draft"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "section_drafts": [
                {
                    "section_id": "comparison",
                    "title": "比较分析",
                    "markdown": "比较分析正文。",
                    "used_paper_ids": [request.papers[0]["paper_id"]],
                }
            ],
            "claim_citation": {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "claims": [],
            },
        }
        request.stage_outputs["claim_citation"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "claims": [],
        }

        def invoke_stage(agent_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "intro_conclusion_writer")
            return {
                "version": "1.0",
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "review_title": "面向主题的自动综述",
                "intro_markdown": "引言正文。",
                "conclusion_markdown": "结论正文。",
                "future_directions": ["方向一。"],
                "review_markdown": "# 错误标题\n\n## 自由标题\n自由正文。",
                "used_paper_ids": [request.papers[0]["paper_id"]],
            }

        request.invoke_stage = invoke_stage
        result = run_intro_conclusion_writer_agent(request)
        review_text = result.artifacts["final_review"].read_text(encoding="utf-8")

        self.assertTrue(review_text.startswith("# 面向主题的自动综述"))
        self.assertIn("## 引言\n引言正文。", review_text)
        self.assertIn("## 比较分析\n比较分析正文。", review_text)
        self.assertIn("## 结论\n结论正文。", review_text)
        self.assertNotIn("## 自由标题", review_text)

    def test_run_intro_conclusion_writer_agent_normalizes_structured_future_directions(self) -> None:
        from review_pipeline.agents.intro_conclusion_writer import run_intro_conclusion_writer_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        request.stage_outputs["planner_outline"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": request.highlight_strategy,
            "sections": [
                {"section_id": "comparison", "title": "Comparison", "objective": "Compare methods", "subsections": []}
            ],
            "coverage_plan": [{"section_id": "comparison", "paper_ids": [request.papers[0]["paper_id"]]}],
            "constraints": {
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_sections": ["Comparison"],
            },
        }
        request.stage_outputs["section_draft"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "section_drafts": [
                {
                    "section_id": "comparison",
                    "title": "Comparison",
                    "markdown": "Comparison draft",
                    "used_paper_ids": [request.papers[0]["paper_id"]],
                }
            ],
            "claim_citation": {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "claims": [],
            },
        }
        request.stage_outputs["claim_citation"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "claims": [],
        }

        def invoke_stage(agent_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "intro_conclusion_writer")
            return {
                "version": "1.0",
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "review_title": "面向主题的自动综述",
                "intro_markdown": "Intro",
                "conclusion_markdown": "Conclusion",
                "future_directions": [
                    {
                        "direction_id": "fd_01",
                        "description": "Direction one.",
                        "supporting_claims": ["claim_1"],
                    },
                    {
                        "direction_id": "fd_02",
                        "text": "Direction two.",
                    },
                ],
                "review_markdown": "# Review\n\nBody",
                "used_paper_ids": [request.papers[0]["paper_id"]],
            }

        request.invoke_stage = invoke_stage

        result = run_intro_conclusion_writer_agent(request)

        self.assertEqual(result.output["future_directions"], ["Direction one.", "Direction two."])

    def test_run_intro_conclusion_writer_agent_hides_highlight_payload(self) -> None:
        from review_pipeline.agents.intro_conclusion_writer import run_intro_conclusion_writer_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        request.stage_outputs["planner_outline"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": request.highlight_strategy,
            "sections": [
                {"section_id": "comparison", "title": "Comparison", "objective": "Compare methods", "subsections": []}
            ],
            "coverage_plan": [{"section_id": "comparison", "paper_ids": [request.agent_papers[0]["paper_id"]]}],
            "constraints": {
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_sections": ["Comparison"],
            },
        }
        request.stage_outputs["section_draft"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "section_drafts": [
                {
                    "section_id": "comparison",
                    "title": "Comparison",
                    "markdown": "Comparison draft",
                    "used_paper_ids": [request.agent_papers[0]["paper_id"]],
                }
            ],
            "claim_citation": {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "claims": [],
            },
        }
        request.stage_outputs["claim_citation"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "claims": [],
        }

        captured_payload: dict[str, object] = {}

        def invoke_stage(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "intro_conclusion_writer")
            captured_payload.update(payload)
            return {
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "review_title": "面向主题的自动综述",
                "intro_markdown": "Intro",
                "conclusion_markdown": "Conclusion",
                "future_directions": ["Direction one."],
                "review_markdown": "# Review\n\nBody",
                "used_paper_ids": [request.agent_papers[0]["paper_id"]],
            }

        request.invoke_stage = invoke_stage
        run_intro_conclusion_writer_agent(request)

        self.assertNotIn("highlight_payload", captured_payload)
        self.assertNotIn("highlight_payload_meta", captured_payload)

    def test_run_intro_conclusion_writer_agent_scopes_visible_highlight_payload_and_reference_registry(self) -> None:
        from review_pipeline.agents.intro_conclusion_writer import run_intro_conclusion_writer_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        fixture = create_highlight_runtime_fixture(
            self.root,
            name="test_agent_runtime_intro_conclusion_writer_visible",
            injection_mode="all_highlight_consumers",
            paper_count=3,
        )
        self.addCleanup(lambda: cleanup_highlight_runtime_fixture(fixture))
        self.addCleanup(lambda: shutil.rmtree(fixture.run_dir, ignore_errors=True))

        request = build_agent_run_request(
            config_path=fixture.config_path,
            use_mock=True,
            run_dir_override=fixture.run_dir,
        )
        used_paper_id = request.agent_papers[0]["paper_id"]
        cited_only_paper_id = request.agent_papers[1]["paper_id"]
        unused_paper_id = request.agent_papers[2]["paper_id"]
        request.stage_outputs["planner_outline"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": request.highlight_strategy,
            "sections": [
                {"section_id": "comparison", "title": "Comparison", "objective": "Compare methods", "subsections": []}
            ],
            "coverage_plan": [{"section_id": "comparison", "paper_ids": [used_paper_id, cited_only_paper_id, unused_paper_id]}],
            "constraints": {
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_sections": ["Comparison"],
            },
        }
        request.stage_outputs["section_draft"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "section_drafts": [
                {
                    "section_id": "comparison",
                    "title": "Comparison",
                    "markdown": "Comparison draft",
                    "used_paper_ids": [used_paper_id],
                }
            ],
            "claim_citation": {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "claims": [
                    {
                        "claim_id": "comparison_claim_1",
                        "section_id": "comparison",
                        "claim_text": "Comparison claim",
                        "cited_paper_ids": [cited_only_paper_id],
                        "evidence_spans": [f"{cited_only_paper_id}:abstract:1"],
                        "support_level": "strong",
                        "status": "supported",
                        "evidence_source": "abstract",
                    }
                ],
            },
        }
        request.stage_outputs["claim_citation"] = request.stage_outputs["section_draft"]["claim_citation"]

        captured_payload: dict[str, object] = {}

        def invoke_stage(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "intro_conclusion_writer")
            captured_payload.update(payload)
            return {
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "review_title": "面向主题的自动综述",
                "intro_markdown": "Intro",
                "conclusion_markdown": "Conclusion",
                "future_directions": ["Direction one."],
                "review_markdown": "# Review\n\nBody",
                "used_paper_ids": [used_paper_id],
            }

        request.invoke_stage = invoke_stage
        run_intro_conclusion_writer_agent(request)

        self.assertIn("highlight_payload", captured_payload)
        self.assertNotIn("highlight_payload_meta", captured_payload)
        self.assertEqual(
            captured_payload["highlight_strategy"],
            {
                "representation": "r1",
                "source": "author_highlights",
            },
        )
        self.assertNotIn("schema_version", captured_payload["highlight_payload"])
        self.assertNotIn("version", captured_payload["planner_outline"])
        self.assertNotIn("generated_at_utc", captured_payload["planner_outline"])
        self.assertEqual(
            captured_payload["planner_outline"]["highlight_strategy"],
            {
                "representation": "r1",
                "source": "author_highlights",
            },
        )
        self.assertEqual(
            captured_payload["claim_citation"]["highlight_strategy"],
            {
                "representation": "r1",
                "source": "author_highlights",
            },
        )
        self.assertEqual(
            [paper["paper_id"] for paper in captured_payload["highlight_payload"]["papers"]],
            [used_paper_id, cited_only_paper_id],
        )
        self.assertEqual(captured_payload["reference_registry"]["count"], 2)
        self.assertEqual(
            captured_payload["reference_registry"]["ordered_paper_ids"],
            [used_paper_id, cited_only_paper_id],
        )
        self.assertEqual(
            sorted(captured_payload["reference_registry"]["entries"].keys()),
            sorted([used_paper_id, cited_only_paper_id]),
        )


if __name__ == "__main__":
    unittest.main()
