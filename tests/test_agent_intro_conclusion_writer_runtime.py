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
        self.assertTrue(result.artifacts["review_structured_draft"].exists())
        self.assertTrue(result.artifacts["final_review"].exists())
        self.assertIn("global_storyline", result.output)
        self.assertIn("intro_conclusion_claim_links", result.output)
        self.assertNotIn("review_markdown", result.output)
        self.assertNotIn("future_directions", result.output)
        review_text = result.artifacts["review_structured_draft"].read_text(encoding="utf-8")
        self.assertTrue(review_text.startswith("# "))
        self.assertIn("## 引言\n", review_text)
        self.assertIn("## 结论\n", review_text)
        self.assertEqual(
            result.artifacts["final_review"].read_text(encoding="utf-8"),
            review_text,
        )

    def test_run_intro_conclusion_writer_agent_uses_storyline_seed_and_body_sections_payload(self) -> None:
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
                "global_storyline": {
                    "scope_statement": "scope",
                    "organizing_principle": "principle",
                    "major_takeaways": ["takeaway"],
                    "open_tensions": ["tension"],
                },
                "intro_markdown": "引言正文。",
                "conclusion_markdown": "结论正文。",
                "intro_conclusion_claim_links": [
                    {
                        "link_id": "link_001",
                        "location": "conclusion",
                        "claim_text": "summary claim",
                        "source_claim_ids": [],
                    }
                ],
                "used_paper_ids": [request.papers[0]["paper_id"]],
            }

        captured_payload: dict[str, object] = {}

        def capture_invoke(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            captured_payload.update(payload)
            return invoke_stage(agent_name, payload)

        request.invoke_stage = capture_invoke
        result = run_intro_conclusion_writer_agent(request)
        review_text = result.artifacts["review_structured_draft"].read_text(encoding="utf-8")

        self.assertIn("storyline_seed", captured_payload)
        self.assertIn("body_sections", captured_payload)
        self.assertNotIn("planner_outline", captured_payload)
        self.assertNotIn("section_drafts", captured_payload)
        self.assertNotIn("claim_citation", captured_payload)
        self.assertTrue(review_text.startswith("# 面向主题的自动综述"))
        self.assertIn("## 引言\n引言正文。", review_text)
        self.assertIn("## 比较分析\n比较分析正文。", review_text)
        self.assertIn("## 结论\n结论正文。", review_text)
        self.assertEqual(result.artifacts["final_review"].read_text(encoding="utf-8"), review_text)

    def test_run_intro_conclusion_writer_agent_normalizes_storyline_and_claim_links(self) -> None:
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
                "global_storyline": {
                    "scope_statement": "scope",
                    "organizing_principle": "principle",
                    "major_takeaways": ["Direction one.", "Direction two."],
                    "open_tensions": ["tension"],
                },
                "intro_markdown": "Intro",
                "conclusion_markdown": "Conclusion",
                "intro_conclusion_claim_links": [
                    {
                        "link_id": "link_001",
                        "location": "intro",
                        "claim_text": "Intro claim",
                        "source_claim_ids": ["claim_1"],
                    }
                ],
                "used_paper_ids": [request.papers[0]["paper_id"]],
            }

        request.invoke_stage = invoke_stage

        result = run_intro_conclusion_writer_agent(request)

        self.assertEqual(result.output["global_storyline"]["major_takeaways"], ["Direction one.", "Direction two."])
        self.assertEqual(result.output["intro_conclusion_claim_links"][0]["source_claim_ids"], ["claim_1"])

    def test_run_intro_conclusion_writer_agent_coerces_storyline_strings_to_lists(self) -> None:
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
                "global_storyline": {
                    "scope_statement": "scope",
                    "organizing_principle": "principle",
                    "major_takeaways": "single takeaway",
                    "open_tensions": "single tension",
                },
                "intro_markdown": "Intro",
                "conclusion_markdown": "Conclusion",
                "intro_conclusion_claim_links": [],
                "used_paper_ids": [request.papers[0]["paper_id"]],
            }

        request.invoke_stage = invoke_stage

        result = run_intro_conclusion_writer_agent(request)

        self.assertEqual(result.output["global_storyline"]["major_takeaways"], ["single takeaway"])
        self.assertEqual(result.output["global_storyline"]["open_tensions"], ["single tension"])

    def test_run_intro_conclusion_writer_agent_normalizes_chinese_claim_link_locations(self) -> None:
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
                "global_storyline": {
                    "scope_statement": "scope",
                    "organizing_principle": "principle",
                    "major_takeaways": ["takeaway"],
                    "open_tensions": ["tension"],
                },
                "intro_markdown": "Intro",
                "conclusion_markdown": "Conclusion",
                "intro_conclusion_claim_links": [
                    {
                        "link_id": "link_001",
                        "location": "结论",
                        "claim_text": "Conclusion claim",
                        "source_claim_ids": ["claim_1"],
                    }
                ],
                "used_paper_ids": [request.papers[0]["paper_id"]],
            }

        request.invoke_stage = invoke_stage

        result = run_intro_conclusion_writer_agent(request)

        self.assertEqual(result.output["intro_conclusion_claim_links"][0]["location"], "conclusion")

    def test_run_intro_conclusion_writer_agent_normalizes_markdown_claim_link_locations(self) -> None:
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
                "global_storyline": {
                    "scope_statement": "scope",
                    "organizing_principle": "principle",
                    "major_takeaways": ["takeaway"],
                    "open_tensions": ["tension"],
                },
                "intro_markdown": "Intro",
                "conclusion_markdown": "Conclusion",
                "intro_conclusion_claim_links": [
                    {
                        "link_id": "link_001",
                        "location": "intro_markdown",
                        "claim_text": "Intro claim",
                        "source_claim_ids": ["claim_1"],
                    },
                    {
                        "link_id": "link_002",
                        "location": "conclusion_markdown",
                        "claim_text": "Conclusion claim",
                        "source_claim_ids": ["claim_2"],
                    },
                ],
                "used_paper_ids": [request.papers[0]["paper_id"]],
            }

        request.invoke_stage = invoke_stage

        result = run_intro_conclusion_writer_agent(request)

        self.assertEqual(
            [link["location"] for link in result.output["intro_conclusion_claim_links"]],
            ["intro", "conclusion"],
        )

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
                "global_storyline": {
                    "scope_statement": "scope",
                    "organizing_principle": "principle",
                    "major_takeaways": ["takeaway"],
                    "open_tensions": ["tension"],
                },
                "intro_markdown": "Intro",
                "conclusion_markdown": "Conclusion",
                "intro_conclusion_claim_links": [],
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
                "global_storyline": {
                    "scope_statement": "scope",
                    "organizing_principle": "principle",
                    "major_takeaways": ["takeaway"],
                    "open_tensions": ["tension"],
                },
                "intro_markdown": "Intro",
                "conclusion_markdown": "Conclusion",
                "intro_conclusion_claim_links": [],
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
        self.assertIn("storyline_seed", captured_payload)
        self.assertIn("body_sections", captured_payload)
        self.assertNotIn("planner_outline", captured_payload)
        self.assertNotIn("claim_citation", captured_payload)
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
