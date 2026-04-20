from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path

from tests.highlight_runtime_test_helper import (
    cleanup_highlight_runtime_fixture,
    create_highlight_runtime_fixture,
)


def build_comparison_matrix(
    topic_id: str,
    highlight_strategy: dict[str, object],
    section_matrices: list[dict[str, object]],
    evidence_bank: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    return {
        "version": 1,
        "topic_id": topic_id,
        "generated_at_utc": "2026-01-01T00:00:00Z",
        "highlight_strategy": highlight_strategy,
        "section_matrices": section_matrices,
        "evidence_bank": evidence_bank or [],
    }


class TestSectionWriterRuntime(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.fixture = create_highlight_runtime_fixture(self.root, name="test_agent_runtime_section_writer")
        self.config_path = self.fixture.config_path
        self.run_dir = self.fixture.run_dir
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def tearDown(self) -> None:
        cleanup_highlight_runtime_fixture(self.fixture)
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def test_run_section_writer_agent_reuses_upstream_artifacts(self) -> None:
        from review_pipeline.agents.comparator import run_comparator_agent
        from review_pipeline.agents.planner import run_planner_agent
        from review_pipeline.agents.runtime import build_agent_run_request
        from review_pipeline.agents.section_writer import run_section_writer_agent

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        run_planner_agent(request)
        run_comparator_agent(request)
        result = run_section_writer_agent(request)

        self.assertEqual(result.agent_name, "section_writer")
        self.assertTrue(result.artifacts["section_draft"].exists())
        self.assertTrue(result.artifacts["claim_citation"].exists())
        self.assertIn("claim_citation", result.output)

    def test_run_section_writer_agent_keeps_section_draft_artifact_separate_from_claim_citation(self) -> None:
        from review_pipeline.agents.comparator import run_comparator_agent
        from review_pipeline.agents.planner import run_planner_agent
        from review_pipeline.agents.runtime import build_agent_run_request
        from review_pipeline.agents.section_writer import run_section_writer_agent

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        run_planner_agent(request)
        run_comparator_agent(request)
        result = run_section_writer_agent(request)

        section_stage_output = request.stage_outputs["section_draft"]
        final_claim_citation = request.stage_outputs["claim_citation"]
        saved_section = json.loads(result.artifacts["section_draft"].read_text(encoding="utf-8"))
        saved_claim_citation = json.loads(result.artifacts["claim_citation"].read_text(encoding="utf-8"))

        self.assertNotIn("claim_citation", section_stage_output)
        self.assertNotIn("claim_citation", saved_section)
        self.assertIn("claims", final_claim_citation)
        self.assertIn("claims", saved_claim_citation)
        self.assertNotEqual(section_stage_output, final_claim_citation)

    def test_run_section_writer_agent_prefers_comparator_section_claim_seeds(self) -> None:
        from review_pipeline.agents.runtime import build_agent_run_request
        from review_pipeline.agents.section_writer import run_section_writer_agent

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        paper_one = request.papers[0]
        request.stage_outputs["planner_outline"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": request.highlight_strategy,
            "sections": [
                {"section_id": "sec_1", "title": "Comparison", "objective": "Compare the methods", "subsections": []}
            ],
            "coverage_plan": [{"section_id": "sec_1", "paper_ids": [paper_one["paper_id"]]}],
            "constraints": {
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_body_sections": ["Comparison"],
            },
        }
        request.stage_outputs["comparison_matrix"] = build_comparison_matrix(
            request.topic_id,
            request.highlight_strategy,
            [
                {
                    "section_id": "sec_1",
                    "dimensions": ["method_core"],
                    "items": [
                        {
                            "item_id": "cmp_1",
                            "normalized_statement": "Section one statement.",
                            "dimension_values": {"method_core": "intro"},
                            "supporting_paper_ids": [paper_one["paper_id"]],
                            "evidence_spans": [f"{paper_one['paper_id']}:abstract:1"],
                        }
                    ],
                    "claim_bank": [
                        {
                            "claim_id": "cb_1",
                            "claim_text": "Legacy section claim.",
                            "source_paper_ids": [paper_one["paper_id"]],
                        }
                    ],
                }
            ],
            [
                {
                    "evidence_id": "ev_1",
                    "paper_id": paper_one["paper_id"],
                    "span": "abstract:1",
                    "text": "Evidence one.",
                }
            ],
        )
        request.stage_outputs["comparison_matrix"]["section_claim_seeds"] = [
            {
                "section_id": "sec_1",
                "claim_id": "seed_1",
                "claim_text": "Comparator seed claim.",
                "source_paper_ids": [paper_one["paper_id"]],
                "evidence_spans": [f"{paper_one['paper_id']}:abstract:9"],
            }
        ]

        captured_payloads: list[dict[str, object]] = []

        def invoke_stage(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "section_writer")
            captured_payloads.append(payload)
            target_section = payload["section_task"]
            return {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "section_draft": {
                    "section_id": target_section["section_id"],
                    "title": target_section["title"],
                    "markdown": "Comparison draft",
                    "used_paper_ids": [paper_one["paper_id"]],
                },
                "section_claim_trace": {
                    "version": 1,
                    "topic_id": request.topic_id,
                    "section_id": target_section["section_id"],
                    "highlight_strategy": request.highlight_strategy,
                    "claims": [
                        {
                            "claim_id": "comparison_claim_1",
                            "section_id": target_section["section_id"],
                            "claim_text": "Comparison claim.",
                            "source_claim_ids": ["seed_1"],
                            "cited_paper_ids": [paper_one["paper_id"]],
                            "evidence_spans": [f"{paper_one['paper_id']}:abstract:1"],
                            "support_level": "strong",
                            "status": "supported",
                            "evidence_source": "mixed",
                        }
                    ],
                },
            }

        request.invoke_stage = invoke_stage
        run_section_writer_agent(request)

        self.assertEqual(len(captured_payloads), 1)
        self.assertEqual(captured_payloads[0]["section_claim_seed"][0]["claim_id"], "seed_1")
        self.assertEqual(
            captured_payloads[0]["section_claim_seed"][0]["claim_text"],
            "Comparator seed claim.",
        )
        self.assertEqual(
            captured_payloads[0]["section_claim_seed"][0]["evidence_spans"],
            [f"{paper_one['paper_id']}:abstract:9"],
        )

    def test_run_section_writer_agent_synthesizes_section_claim_seeds_for_legacy_matrix(self) -> None:
        from review_pipeline.agents.runtime import build_agent_run_request
        from review_pipeline.agents.section_writer import run_section_writer_agent

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        paper_one = request.papers[0]
        request.stage_outputs["planner_outline"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": request.highlight_strategy,
            "sections": [
                {"section_id": "sec_1", "title": "Comparison", "objective": "Compare the methods", "subsections": []}
            ],
            "coverage_plan": [{"section_id": "sec_1", "paper_ids": [paper_one["paper_id"]]}],
            "constraints": {
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_body_sections": ["Comparison"],
            },
        }
        request.stage_outputs["comparison_matrix"] = build_comparison_matrix(
            request.topic_id,
            request.highlight_strategy,
            [
                {
                    "section_id": "sec_1",
                    "dimensions": ["method_core"],
                    "items": [],
                    "claim_bank": [
                        {
                            "claim_id": "cb_legacy_1",
                            "claim_text": "Legacy claim.",
                            "source_paper_ids": [paper_one["paper_id"]],
                        }
                    ],
                }
            ],
            [
                {
                    "evidence_id": "ev_legacy_1",
                    "paper_id": paper_one["paper_id"],
                    "span": "abstract:1",
                    "text": "Legacy evidence.",
                }
            ],
        )

        captured_payloads: list[dict[str, object]] = []

        def invoke_stage(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "section_writer")
            captured_payloads.append(payload)
            target_section = payload["section_task"]
            return {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "section_draft": {
                    "section_id": target_section["section_id"],
                    "title": target_section["title"],
                    "markdown": "Comparison draft",
                    "used_paper_ids": [paper_one["paper_id"]],
                },
                "section_claim_trace": {
                    "version": 1,
                    "topic_id": request.topic_id,
                    "section_id": target_section["section_id"],
                    "highlight_strategy": request.highlight_strategy,
                    "claims": [
                        {
                            "claim_id": "comparison_claim_1",
                            "section_id": target_section["section_id"],
                            "claim_text": "Comparison claim.",
                            "source_claim_ids": ["cb_legacy_1"],
                            "cited_paper_ids": [paper_one["paper_id"]],
                            "evidence_spans": [f"{paper_one['paper_id']}:abstract:1"],
                            "support_level": "strong",
                            "status": "supported",
                            "evidence_source": "mixed",
                        }
                    ],
                },
            }

        request.invoke_stage = invoke_stage
        run_section_writer_agent(request)

        self.assertEqual(len(captured_payloads), 1)
        self.assertEqual(captured_payloads[0]["section_claim_seed"][0]["claim_id"], "cb_legacy_1")
        self.assertEqual(
            captured_payloads[0]["section_claim_seed"][0]["evidence_spans"],
            [f"{paper_one['paper_id']}:abstract:1"],
        )

    def test_run_section_writer_agent_invokes_model_once_per_section_and_aggregates(self) -> None:
        from review_pipeline.agents.runtime import build_agent_run_request
        from review_pipeline.agents.section_writer import run_section_writer_agent

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )

        paper_one = request.papers[0]
        paper_two = request.papers[1]
        request.stage_outputs["planner_outline"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": request.highlight_strategy,
            "sections": [
                {"section_id": "sec_1", "title": "Comparison", "objective": "Compare the methods", "subsections": []},
                {"section_id": "sec_2", "title": "Research Gaps", "objective": "Summarize the gaps", "subsections": []},
            ],
            "coverage_plan": [
                {"section_id": "sec_1", "paper_ids": [paper_one["paper_id"]]},
                {"section_id": "sec_2", "paper_ids": [paper_two["paper_id"]]},
            ],
            "constraints": {
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_body_sections": ["Comparison", "Research Gaps"],
            },
        }
        request.stage_outputs["comparison_matrix"] = build_comparison_matrix(
            request.topic_id,
            request.highlight_strategy,
            [
                {
                    "section_id": "sec_1",
                    "dimensions": ["method_core"],
                    "items": [
                        {
                            "item_id": "cmp_1",
                            "normalized_statement": "Section one statement.",
                            "dimension_values": {"method_core": "intro"},
                            "supporting_paper_ids": [paper_one["paper_id"]],
                            "evidence_spans": [f"{paper_one['paper_id']}:abstract:1"],
                            "confidence": 0.7,
                        }
                    ],
                    "claim_bank": [
                        {
                            "claim_id": "cb_1",
                            "claim_text": "Section one claim.",
                            "source_paper_ids": [paper_one["paper_id"]],
                        }
                    ],
                },
                {
                    "section_id": "sec_2",
                    "dimensions": ["method_core"],
                    "items": [
                        {
                            "item_id": "cmp_2",
                            "normalized_statement": "Section two statement.",
                            "dimension_values": {"method_core": "comparison"},
                            "supporting_paper_ids": [paper_two["paper_id"]],
                            "evidence_spans": [f"{paper_two['paper_id']}:abstract:1"],
                            "confidence": 0.8,
                        }
                    ],
                    "claim_bank": [
                        {
                            "claim_id": "cb_2",
                            "claim_text": "Section two claim.",
                            "source_paper_ids": [paper_two["paper_id"]],
                        }
                    ],
                },
            ],
            [
                {
                    "evidence_id": "ev_1",
                    "paper_id": paper_one["paper_id"],
                    "span": "abstract:1",
                    "text": "Evidence one.",
                },
                {
                    "evidence_id": "ev_2",
                    "paper_id": paper_two["paper_id"],
                    "span": "abstract:1",
                    "text": "Evidence two.",
                },
            ],
        )

        captured_payloads: list[dict[str, object]] = []

        def invoke_stage(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "section_writer")
            captured_payloads.append(payload)
            target_section = payload["section_task"]
            section_id = target_section["section_id"]
            paper_id = payload["papers"][0]["paper_id"]
            return {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "section_drafts": [
                    {
                        "section_id": section_id,
                        "title": target_section["title"],
                        "markdown": f"{target_section['title']} draft [@{paper_id}]",
                        "used_paper_ids": [paper_id],
                    }
                ],
                "claim_citation": {
                    "version": 1,
                    "topic_id": request.topic_id,
                    "highlight_strategy": request.highlight_strategy,
                    "claims": [
                        {
                            "claim_id": f"{section_id}_claim_1",
                            "section_id": section_id,
                            "claim_text": f"{target_section['title']} claim",
                            "cited_paper_ids": [paper_id],
                            "evidence_spans": [f"{paper_id}:abstract:1"],
                            "support_level": "strong",
                            "status": "supported",
                            "evidence_source": "mixed",
                        }
                    ],
                },
            }

        request.invoke_stage = invoke_stage
        result = run_section_writer_agent(request)

        self.assertEqual(len(captured_payloads), 2)
        self.assertEqual(
            [payload["section_task"]["section_id"] for payload in captured_payloads],
            ["sec_1", "sec_2"],
        )
        self.assertEqual(
            [payload["papers"][0]["paper_id"] for payload in captured_payloads],
            [paper_one["paper_id"], paper_two["paper_id"]],
        )
        self.assertEqual(
            [payload["section_matrix"]["section_id"] for payload in captured_payloads],
            ["sec_1", "sec_2"],
        )
        self.assertEqual(
            [payload["section_claim_seed"][0]["claim_id"] for payload in captured_payloads],
            ["cb_1", "cb_2"],
        )
        self.assertEqual(len(result.output["section_drafts"]), 2)
        self.assertEqual(len(result.output["claim_citation"]["claims"]), 2)

        saved_section = json.loads(result.artifacts["section_draft"].read_text(encoding="utf-8"))
        saved_claim_citation = json.loads(result.artifacts["claim_citation"].read_text(encoding="utf-8"))
        self.assertEqual(len(saved_section["section_drafts"]), 2)
        self.assertEqual(len(saved_claim_citation["claims"]), 2)

    def test_run_section_writer_agent_normalizes_claim_citation_llm_variants(self) -> None:
        from review_pipeline.agents.runtime import build_agent_run_request
        from review_pipeline.agents.section_writer import run_section_writer_agent

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        paper_one = request.papers[0]
        request.stage_outputs["planner_outline"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": request.highlight_strategy,
            "sections": [
                {"section_id": "sec_1", "title": "Comparison", "objective": "Compare the topic", "subsections": []}
            ],
            "coverage_plan": [{"section_id": "sec_1", "paper_ids": [paper_one["paper_id"]]}],
            "constraints": {
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_body_sections": ["Comparison"],
            },
        }
        request.stage_outputs["comparison_matrix"] = build_comparison_matrix(
            request.topic_id,
            request.highlight_strategy,
            [
                {
                    "section_id": "sec_1",
                    "dimensions": ["method_core"],
                    "items": [
                        {
                            "item_id": "cmp_1",
                            "normalized_statement": "Section one statement.",
                            "dimension_values": {"method_core": "intro"},
                            "supporting_paper_ids": [paper_one["paper_id"]],
                        }
                    ],
                    "claim_bank": [],
                },
                {
                    "section_id": "sec_2",
                    "dimensions": ["future_direction"],
                    "items": [
                        {
                            "item_id": "cmp_2",
                            "normalized_statement": "Section two statement.",
                            "dimension_values": {"future_direction": "open_problem"},
                            "supporting_paper_ids": [paper_one["paper_id"]],
                            "evidence_spans": [f"{paper_one['paper_id']}:abstract:2"],
                        }
                    ],
                    "claim_bank": [
                        {
                            "claim_id": "cb_2",
                            "claim_text": "Section two claim.",
                            "source_paper_ids": [paper_one["paper_id"]],
                        }
                    ],
                }
            ],
            [
                {
                    "evidence_id": "ev_1",
                    "paper_id": paper_one["paper_id"],
                    "span": "abstract:1",
                    "text": "Evidence one.",
                }
            ],
        )

        def invoke_stage(agent_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "section_writer")
            return {
                "version": "1.0",
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "section_drafts": [
                    {
                        "section_id": "sec_1",
                        "title": "Comparison",
                        "markdown": "Comparison draft",
                        "used_paper_ids": [paper_one["paper_id"]],
                    }
                ],
                "claim_citation": {
                    "version": "1.0",
                    "topic_id": request.topic_id,
                    "highlight_strategy": request.highlight_strategy,
                    "claims": [
                        {
                            "claim_id": "sec_1_claim_1",
                            "section_id": "sec_1",
                            "claim_text": "Comparison claim",
                            "cited_paper_ids": [paper_one["paper_id"]],
                            "evidence_spans": [
                                {"paper_id": paper_one["paper_id"], "span_text": "Evidence sentence."}
                            ],
                            "support_level": "direct",
                            "status": "supported",
                            "evidence_source": "abstract_and_highlights",
                        }
                    ],
                },
            }

        request.invoke_stage = invoke_stage
        result = run_section_writer_agent(request)

        self.assertEqual(result.output["version"], 1)
        self.assertEqual(result.output["claim_citation"]["version"], 1)
        self.assertEqual(
            result.output["claim_citation"]["claims"][0]["evidence_spans"],
            [f"{paper_one['paper_id']}:Evidence sentence."],
        )
        self.assertEqual(result.output["claim_citation"]["claims"][0]["support_level"], "strong")
        self.assertEqual(result.output["claim_citation"]["claims"][0]["evidence_source"], "mixed")

    def test_normalize_and_validate_section_output_keeps_section_scoped_shape(self) -> None:
        from review_pipeline.agents.runtime import build_agent_run_request
        from review_pipeline.agents.section_writer import _normalize_and_validate_section_output

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        paper_one = request.papers[0]
        request.stage_outputs["planner_outline"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": request.highlight_strategy,
            "sections": [
                {"section_id": "sec_1", "title": "Comparison", "objective": "Compare the topic", "subsections": []}
            ],
            "coverage_plan": [{"section_id": "sec_1", "paper_ids": [paper_one["paper_id"]]}],
            "constraints": {
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_body_sections": ["Comparison"],
            },
        }
        request.stage_outputs["comparison_matrix"] = build_comparison_matrix(
            request.topic_id,
            request.highlight_strategy,
            [
                {
                    "section_id": "sec_1",
                    "dimensions": ["method_core"],
                    "items": [
                        {
                            "item_id": "cmp_1",
                            "normalized_statement": "Section one statement.",
                            "dimension_values": {"method_core": "intro"},
                            "supporting_paper_ids": [paper_one["paper_id"]],
                            "evidence_spans": [f"{paper_one['paper_id']}:abstract:1"],
                        }
                    ],
                    "claim_bank": [
                        {
                            "claim_id": "cb_1",
                            "claim_text": "Section one claim.",
                            "source_paper_ids": [paper_one["paper_id"]],
                        }
                    ],
                }
            ],
            [
                {
                    "evidence_id": "ev_1",
                    "paper_id": paper_one["paper_id"],
                    "span": "abstract:1",
                    "text": "Evidence one.",
                }
            ],
        )

        def invoke_stage(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "section_writer")
            self.assertIn("section_task", payload)
            return {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "section_draft": {
                    "section_id": "sec_1",
                    "title": "Comparison",
                    "markdown": "Comparison draft [@paper_001]",
                    "used_paper_ids": [paper_one["paper_id"]],
                },
                "section_claim_trace": {
                    "version": 1,
                    "topic_id": request.topic_id,
                    "section_id": "sec_1",
                    "highlight_strategy": request.highlight_strategy,
                    "claims": [
                        {
                            "claim_id": "sec_1_claim_1",
                            "section_id": "sec_1",
                            "claim_text": "Comparison claim",
                            "source_claim_ids": ["cb_1"],
                            "cited_paper_ids": [paper_one["paper_id"]],
                            "evidence_spans": [f"{paper_one['paper_id']}:abstract:1"],
                            "support_level": "strong",
                            "status": "supported",
                            "evidence_source": "mixed",
                        }
                    ],
                },
            }

        scoped_output = _normalize_and_validate_section_output(
            request,
            invoke_stage("section_writer", {"section_task": {"section_id": "sec_1"}}),
            "sec_1",
        )

        self.assertEqual(scoped_output["section_draft"]["section_id"], "sec_1")
        self.assertEqual(scoped_output["section_claim_trace"]["section_id"], "sec_1")
        self.assertNotIn("claim_citation", scoped_output)

    def test_run_section_writer_agent_realigns_single_section_id_when_title_matches(self) -> None:
        from review_pipeline.agents.runtime import build_agent_run_request
        from review_pipeline.agents.section_writer import run_section_writer_agent

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        paper_one = request.papers[0]
        request.stage_outputs["planner_outline"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": request.highlight_strategy,
            "sections": [
                {
                    "section_id": "sec_comparison_analysis",
                    "title": "比较分析",
                    "objective": "比较不同技术路径。",
                    "subsections": [],
                }
            ],
            "coverage_plan": [{"section_id": "sec_comparison_analysis", "paper_ids": [paper_one["paper_id"]]}],
            "constraints": {
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_body_sections": ["比较分析"],
            },
        }
        request.stage_outputs["comparison_matrix"] = build_comparison_matrix(
            request.topic_id,
            request.highlight_strategy,
            [
                {
                    "section_id": "sec_comparison_analysis",
                    "dimensions": ["method_core"],
                    "items": [
                        {
                            "item_id": "cmp_1",
                            "normalized_statement": "比较分析条目。",
                            "dimension_values": {"method_core": "comparison"},
                            "supporting_paper_ids": [paper_one["paper_id"]],
                            "evidence_spans": [f"{paper_one['paper_id']}:abstract:1"],
                        }
                    ],
                    "claim_bank": [
                        {
                            "claim_id": "cb_1",
                            "claim_text": "比较分析论断。",
                            "source_paper_ids": [paper_one["paper_id"]],
                        }
                    ],
                }
            ],
            [
                {
                    "evidence_id": "ev_1",
                    "paper_id": paper_one["paper_id"],
                    "span": "abstract:1",
                    "text": "Evidence one.",
                }
            ],
        )

        def invoke_stage(agent_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "section_writer")
            return {
                "version": "1.0",
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "section_drafts": [
                    {
                        "section_id": "sec_comparison_分析",
                        "title": "比较分析",
                        "markdown": "## 比较分析\n\n比较分析正文。",
                        "used_paper_ids": [paper_one["paper_id"]],
                    }
                ],
                "claim_citation": {
                    "version": "1.0",
                    "topic_id": request.topic_id,
                    "highlight_strategy": request.highlight_strategy,
                    "claims": [
                        {
                            "claim_id": "comp_claim_1",
                            "section_id": "sec_comparison_分析",
                            "claim_text": "比较分析论断。",
                            "cited_paper_ids": [paper_one["paper_id"]],
                            "evidence_spans": [f"{paper_one['paper_id']}:abstract:1"],
                            "support_level": "high",
                            "status": "supported",
                            "evidence_source": "highlight",
                        }
                    ],
                },
            }

        request.invoke_stage = invoke_stage

        result = run_section_writer_agent(request)

        self.assertEqual(result.output["section_drafts"][0]["section_id"], "sec_comparison_analysis")
        self.assertEqual(result.output["claim_citation"]["claims"][0]["section_id"], "sec_comparison_analysis")

    def test_run_section_writer_agent_normalizes_future_claim_status_llm_variants(self) -> None:
        from review_pipeline.agents.runtime import build_agent_run_request
        from review_pipeline.agents.section_writer import run_section_writer_agent

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        paper_one = request.papers[0]
        request.stage_outputs["planner_outline"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": request.highlight_strategy,
            "sections": [
                {"section_id": "future", "title": "Future Directions", "objective": "Summarize future directions", "subsections": []}
            ],
            "coverage_plan": [{"section_id": "future", "paper_ids": [paper_one["paper_id"]]}],
            "constraints": {
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_body_sections": ["Future Directions"],
            },
        }
        request.stage_outputs["comparison_matrix"] = build_comparison_matrix(
            request.topic_id,
            request.highlight_strategy,
            [{"section_id": "future", "dimensions": ["future_direction"], "items": [], "claim_bank": []}],
        )

        def invoke_stage(agent_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "section_writer")
            return {
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "section_drafts": [
                    {
                        "section_id": "future",
                        "title": "Future Directions",
                        "markdown": "Future draft",
                        "used_paper_ids": [paper_one["paper_id"]],
                    }
                ],
                "claim_citation": {
                    "topic_id": request.topic_id,
                    "highlight_strategy": request.highlight_strategy,
                    "claims": [
                        {
                            "claim_id": "future_claim_1",
                            "section_id": "future",
                            "claim_text": "Future trend claim",
                            "cited_paper_ids": [paper_one["paper_id"]],
                            "evidence_spans": [f"{paper_one['paper_id']}:abstract:1"],
                            "support_level": "medium",
                            "status": "extrapolated_trend",
                            "evidence_source": "abstract",
                        }
                    ],
                },
            }

        request.invoke_stage = invoke_stage

        result = run_section_writer_agent(request)

        self.assertEqual(result.output["claim_citation"]["claims"][0]["status"], "weak")

    def test_run_section_writer_agent_repairs_future_claim_grounding(self) -> None:
        from review_pipeline.agents.runtime import build_agent_run_request
        from review_pipeline.agents.section_writer import run_section_writer_agent

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        paper_one = request.papers[0]
        request.stage_outputs["planner_outline"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": request.highlight_strategy,
            "sections": [
                {
                    "section_id": "future",
                    "title": "Future Directions",
                    "objective": "Summarize future directions",
                    "subsections": [],
                }
            ],
            "coverage_plan": [{"section_id": "future", "paper_ids": [paper_one["paper_id"]]}],
            "constraints": {
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_body_sections": ["Future Directions"],
            },
        }
        request.stage_outputs["comparison_matrix"] = build_comparison_matrix(
            request.topic_id,
            request.highlight_strategy,
            [{"section_id": "future", "dimensions": ["future_direction"], "items": [], "claim_bank": []}],
        )

        captured_payloads: list[dict[str, object]] = []

        def invoke_stage(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "section_writer")
            captured_payloads.append(payload)
            if len(captured_payloads) == 1:
                return {
                    "topic_id": request.topic_id,
                    "highlight_strategy": request.highlight_strategy,
                    "section_drafts": [
                        {
                            "section_id": "future",
                            "title": "Future Directions",
                            "markdown": "Future draft without grounded evidence.",
                            "used_paper_ids": [paper_one["paper_id"]],
                        }
                    ],
                    "claim_citation": {
                        "topic_id": request.topic_id,
                        "highlight_strategy": request.highlight_strategy,
                        "claims": [
                            {
                                "claim_id": "future_claim_1",
                                "section_id": "future",
                                "claim_text": "Future claim",
                                "cited_paper_ids": [paper_one["paper_id"]],
                                "evidence_spans": [],
                                "support_level": "medium",
                                "status": "supported",
                                "evidence_source": "abstract",
                            }
                        ],
                    },
                }
            return {
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "section_drafts": [
                    {
                        "section_id": "future",
                        "title": "Future Directions",
                        "markdown": "Future draft with grounded evidence.",
                        "used_paper_ids": [paper_one["paper_id"]],
                    }
                ],
                "claim_citation": {
                    "topic_id": request.topic_id,
                    "highlight_strategy": request.highlight_strategy,
                    "claims": [
                        {
                            "claim_id": "future_claim_1",
                            "section_id": "future",
                            "claim_text": "Future claim",
                            "cited_paper_ids": [paper_one["paper_id"]],
                            "evidence_spans": [f"{paper_one['paper_id']}:abstract:1"],
                            "support_level": "medium",
                            "status": "supported",
                            "evidence_source": "abstract",
                        }
                    ],
                },
            }

        request.invoke_stage = invoke_stage

        result = run_section_writer_agent(request)

        self.assertEqual(len(captured_payloads), 2)
        self.assertIn("revision_request", captured_payloads[1])
        self.assertIn("previous_section_output", captured_payloads[1])
        self.assertNotIn("previous_output", captured_payloads[1])
        self.assertNotIn("version", captured_payloads[1]["previous_section_output"])
        self.assertEqual(
            sorted(captured_payloads[1]["previous_section_output"].keys()),
            ["section_claim_trace", "section_draft"],
        )
        self.assertEqual(
            captured_payloads[1]["previous_section_output"]["section_claim_trace"]["highlight_strategy"],
            {
                "representation": "r1",
                "source": "author_highlights",
            },
        )
        self.assertEqual(
            captured_payloads[1]["revision_request"]["issues"][0]["claim_id"],
            "future_claim_1",
        )
        self.assertEqual(
            result.output["claim_citation"]["claims"][0]["evidence_spans"],
            [f"{paper_one['paper_id']}:abstract:1"],
        )

    def test_run_section_writer_agent_passes_visible_highlight_payload_and_sanitized_papers(self) -> None:
        from review_pipeline.agents.runtime import build_agent_run_request
        from review_pipeline.agents.section_writer import run_section_writer_agent

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        paper_one = request.agent_papers[0]
        request.stage_outputs["planner_outline"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": request.highlight_strategy,
            "sections": [
                {"section_id": "sec_1", "title": "Comparison", "objective": "Compare the topic", "subsections": []}
            ],
            "coverage_plan": [{"section_id": "sec_1", "paper_ids": [paper_one["paper_id"]]}],
            "constraints": {
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_body_sections": ["Comparison"],
            },
        }
        request.stage_outputs["comparison_matrix"] = build_comparison_matrix(
            request.topic_id,
            request.highlight_strategy,
            [
                {
                    "section_id": "sec_1",
                    "dimensions": ["method_core"],
                    "items": [
                        {
                            "item_id": "cmp_1",
                            "normalized_statement": "Section one statement.",
                            "dimension_values": {"method_core": "intro"},
                            "supporting_paper_ids": [paper_one["paper_id"]],
                            "evidence_spans": [f"{paper_one['paper_id']}:abstract:1"],
                        }
                    ],
                    "claim_bank": [
                        {
                            "claim_id": "cb_1",
                            "claim_text": "Section one claim.",
                            "source_paper_ids": [paper_one["paper_id"]],
                        }
                    ],
                }
            ],
            [
                {
                    "evidence_id": "ev_1",
                    "paper_id": paper_one["paper_id"],
                    "span": "abstract:1",
                    "text": "Evidence one.",
                }
            ],
        )

        captured_payload: dict[str, object] = {}

        def invoke_stage(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "section_writer")
            captured_payload.update(payload)
            return {
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "section_drafts": [
                    {
                        "section_id": "sec_1",
                        "title": "Comparison",
                        "markdown": "Comparison draft",
                        "used_paper_ids": [paper_one["paper_id"]],
                    }
                ],
                "claim_citation": {
                    "topic_id": request.topic_id,
                    "highlight_strategy": request.highlight_strategy,
                    "claims": [
                        {
                            "claim_id": "sec_1_claim_1",
                            "section_id": "sec_1",
                            "claim_text": "Comparison claim",
                            "cited_paper_ids": [paper_one["paper_id"]],
                            "evidence_spans": [f"{paper_one['paper_id']}:abstract:1"],
                            "support_level": "strong",
                            "status": "supported",
                            "evidence_source": "mixed",
                        }
                    ],
                },
            }

        request.invoke_stage = invoke_stage
        run_section_writer_agent(request)

        self.assertIn("highlight_payload", captured_payload)
        self.assertNotIn("highlight_payload_meta", captured_payload)
        self.assertEqual(
            captured_payload["highlight_strategy"],
            {
                "representation": "r1",
                "source": "author_highlights",
            },
        )
        self.assertEqual(captured_payload["highlight_payload"]["representation"], "r1")
        self.assertNotIn("schema_version", captured_payload["highlight_payload"])
        self.assertEqual(
            captured_payload["section_task"]["section_id"],
            "sec_1",
        )
        self.assertEqual(
            captured_payload["section_task"]["planned_paper_ids"],
            [paper_one["paper_id"]],
        )
        self.assertEqual(
            captured_payload["section_matrix"]["section_id"],
            "sec_1",
        )
        self.assertEqual(
            captured_payload["section_claim_seed"][0]["claim_id"],
            "cb_1",
        )
        self.assertEqual(
            captured_payload["section_claim_seed"][0]["cited_paper_ids"],
            [paper_one["paper_id"]],
        )
        self.assertEqual(
            captured_payload["section_claim_seed"][0]["evidence_spans"],
            [f"{paper_one['paper_id']}:abstract:1"],
        )
        self.assertNotIn("planner_outline", captured_payload)
        self.assertNotIn("comparison_matrix", captured_payload)
        self.assertNotIn("highlight_strategy", captured_payload["section_task"])
        self.assertNotIn("highlight_strategy", captured_payload["section_matrix"])
        self.assertEqual(
            [paper["paper_id"] for paper in captured_payload["highlight_payload"]["papers"]],
            [paper_one["paper_id"]],
        )
        self.assertEqual(captured_payload["reference_registry"]["count"], 1)
        self.assertEqual(
            captured_payload["reference_registry"]["ordered_paper_ids"],
            [paper_one["paper_id"]],
        )
        self.assertEqual(
            sorted(captured_payload["reference_registry"]["entries"].keys()),
            [paper_one["paper_id"]],
        )
        self.assertNotIn("author_highlights", captured_payload["papers"][0])
        self.assertNotIn("auto_highlights", captured_payload["papers"][0])

    def test_run_section_writer_agent_keeps_comparator_papers_when_planner_coverage_is_incomplete(self) -> None:
        from review_pipeline.agents.runtime import build_agent_run_request
        from review_pipeline.agents.section_writer import run_section_writer_agent

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        paper_one = request.agent_papers[0]
        paper_two = request.agent_papers[1]
        request.stage_outputs["planner_outline"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": request.highlight_strategy,
            "sections": [
                {"section_id": "sec_1", "title": "Comparison", "objective": "Compare the topic", "subsections": []}
            ],
            "coverage_plan": [{"section_id": "sec_1", "paper_ids": [paper_one["paper_id"]]}],
            "constraints": {
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_body_sections": ["Comparison"],
            },
        }
        request.stage_outputs["comparison_matrix"] = build_comparison_matrix(
            request.topic_id,
            request.highlight_strategy,
            [
                {
                    "section_id": "sec_1",
                    "dimensions": ["method_core"],
                    "items": [
                        {
                            "item_id": "cmp_1",
                            "normalized_statement": "Section one statement.",
                            "dimension_values": {"method_core": "intro"},
                            "supporting_paper_ids": [paper_two["paper_id"]],
                            "evidence_spans": [f"{paper_two['paper_id']}:abstract:1"],
                        }
                    ],
                    "claim_bank": [
                        {
                            "claim_id": "cb_1",
                            "claim_text": "Section one claim.",
                            "source_paper_ids": [paper_two["paper_id"]],
                        }
                    ],
                }
            ],
            [
                {
                    "evidence_id": "ev_1",
                    "paper_id": paper_two["paper_id"],
                    "span": "abstract:1",
                    "text": "Evidence two.",
                }
            ],
        )

        captured_payload: dict[str, object] = {}

        def invoke_stage(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "section_writer")
            captured_payload.update(payload)
            return {
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "section_drafts": [
                    {
                        "section_id": "sec_1",
                        "title": "Comparison",
                        "markdown": "Comparison draft",
                        "used_paper_ids": [paper_one["paper_id"], paper_two["paper_id"]],
                    }
                ],
                "claim_citation": {
                    "topic_id": request.topic_id,
                    "highlight_strategy": request.highlight_strategy,
                    "claims": [
                        {
                            "claim_id": "sec_1_claim_1",
                            "section_id": "sec_1",
                            "claim_text": "Comparison claim",
                            "cited_paper_ids": [paper_one["paper_id"], paper_two["paper_id"]],
                            "evidence_spans": [f"{paper_two['paper_id']}:abstract:1"],
                            "support_level": "strong",
                            "status": "supported",
                            "evidence_source": "mixed",
                        }
                    ],
                },
            }

        request.invoke_stage = invoke_stage
        run_section_writer_agent(request)

        self.assertEqual(
            [paper["paper_id"] for paper in captured_payload["papers"]],
            [paper_one["paper_id"], paper_two["paper_id"]],
        )
        self.assertEqual(
            captured_payload["reference_registry"]["ordered_paper_ids"],
            [paper_one["paper_id"], paper_two["paper_id"]],
        )
        self.assertEqual(
            [paper["paper_id"] for paper in captured_payload["highlight_payload"]["papers"]],
            [paper_one["paper_id"], paper_two["paper_id"]],
        )

    def test_run_section_writer_agent_skips_intro_and_conclusion_sections(self) -> None:
        from review_pipeline.agents.runtime import build_agent_run_request
        from review_pipeline.agents.section_writer import run_section_writer_agent

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        paper_one = request.agent_papers[0]
        request.stage_outputs["planner_outline"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": request.highlight_strategy,
            "sections": [
                {"section_id": "intro", "title": "Introduction", "objective": "Introduce the topic", "subsections": []},
                {"section_id": "comparison", "title": "Comparison", "objective": "Compare methods", "subsections": []},
                {"section_id": "conclusion", "title": "Conclusion", "objective": "Summarize the topic", "subsections": []},
            ],
            "coverage_plan": [
                {"section_id": "intro", "paper_ids": [paper_one["paper_id"]]},
                {"section_id": "comparison", "paper_ids": [paper_one["paper_id"]]},
                {"section_id": "conclusion", "paper_ids": [paper_one["paper_id"]]},
            ],
            "constraints": {
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_body_sections": ["Comparison"],
            },
        }
        request.stage_outputs["comparison_matrix"] = build_comparison_matrix(
            request.topic_id,
            request.highlight_strategy,
            [
                {
                    "section_id": "comparison",
                    "dimensions": ["method_core"],
                    "items": [
                        {
                            "item_id": "cmp_1",
                            "normalized_statement": "Comparison statement.",
                            "dimension_values": {"method_core": "comparison"},
                            "supporting_paper_ids": [paper_one["paper_id"]],
                            "evidence_spans": [f"{paper_one['paper_id']}:abstract:1"],
                        }
                    ],
                    "claim_bank": [
                        {
                            "claim_id": "cb_1",
                            "claim_text": "Comparison claim.",
                            "source_paper_ids": [paper_one["paper_id"]],
                        }
                    ],
                }
            ],
        )

        captured_payloads: list[dict[str, object]] = []

        def invoke_stage(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "section_writer")
            captured_payloads.append(payload)
            target_section = payload["section_task"]
            return {
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "section_drafts": [
                    {
                        "section_id": target_section["section_id"],
                        "title": target_section["title"],
                        "markdown": "Comparison draft",
                        "used_paper_ids": [paper_one["paper_id"]],
                    }
                ],
                "claim_citation": {
                    "topic_id": request.topic_id,
                    "highlight_strategy": request.highlight_strategy,
                    "claims": [
                        {
                            "claim_id": "comparison_claim_1",
                            "section_id": target_section["section_id"],
                            "claim_text": "Comparison claim.",
                            "cited_paper_ids": [paper_one["paper_id"]],
                            "evidence_spans": [f"{paper_one['paper_id']}:abstract:1"],
                            "support_level": "strong",
                            "status": "supported",
                            "evidence_source": "mixed",
                        }
                    ],
                },
            }

        request.invoke_stage = invoke_stage
        result = run_section_writer_agent(request)

        self.assertEqual(len(captured_payloads), 1)
        self.assertEqual(captured_payloads[0]["section_task"]["section_id"], "comparison")
        self.assertEqual(
            [draft["section_id"] for draft in result.output["section_drafts"]],
            ["comparison"],
        )


if __name__ == "__main__":
    unittest.main()
