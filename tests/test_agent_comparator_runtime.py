from __future__ import annotations

import shutil
import unittest
from pathlib import Path

from tests.highlight_runtime_test_helper import (
    cleanup_highlight_runtime_fixture,
    create_highlight_runtime_fixture,
)


class TestComparatorRuntime(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.fixture = create_highlight_runtime_fixture(self.root, name="test_agent_runtime_comparator")
        self.config_path = self.fixture.config_path
        self.run_dir = self.fixture.run_dir
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def tearDown(self) -> None:
        cleanup_highlight_runtime_fixture(self.fixture)
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def test_run_comparator_agent_reads_planner_output_and_writes_artifact(self) -> None:
        from review_pipeline.agents.comparator import run_comparator_agent
        from review_pipeline.agents.planner import run_planner_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        run_planner_agent(request)
        result = run_comparator_agent(request)

        self.assertEqual(result.agent_name, "comparator")
        self.assertTrue(result.artifacts["comparison_matrix"].exists())
        self.assertNotIn("items", result.output)
        self.assertEqual(result.output["section_matrices"][0]["section_id"], "sec_1")
        self.assertEqual(result.output["section_claim_seeds"][0]["section_id"], "sec_1")
        self.assertEqual(
            result.output["section_claim_seeds"][0]["source_paper_ids"],
            [request.agent_papers[0]["paper_id"], request.agent_papers[1]["paper_id"]],
        )
        self.assertEqual(
            result.output["section_claim_seeds"][0]["evidence_spans"],
            [f"{request.agent_papers[0]['paper_id']}:abstract:1"],
        )

    def test_run_comparator_agent_normalizes_dimension_objects_and_runtime_version(self) -> None:
        from review_pipeline.agents.comparator import run_comparator_agent
        from review_pipeline.agents.planner import run_planner_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        run_planner_agent(request)
        first_paper_id = str(request.papers[0]["paper_id"])

        def _invoke(stage_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(stage_name, "comparator")
            return {
                "version": "1.0",
                "topic_id": request.topic_id,
                "generated_at_utc": "2026-01-01T00:00:00Z",
                "highlight_strategy": request.highlight_strategy,
                "dimensions": [
                    {
                        "dimension_id": "D1",
                        "name": "method_core",
                        "description": "主要方法",
                        "values": ["different"],
                    }
                ],
                "items": [
                    {
                        "item_id": "cmp_1",
                        "section_id": "sec_1",
                        "normalized_statement": "A differs from B.",
                        "dimension_values": {"D1": "different"},
                        "supporting_paper_ids": [first_paper_id, first_paper_id],
                        "evidence_spans": [0, 1],
                    }
                ],
                "claim_bank": [
                    {
                        "claim_id": "cb_1",
                        "section_id": "sec_1",
                        "claim_text": "A differs from B.",
                        "source_paper_ids": [first_paper_id, first_paper_id],
                    }
                ],
                "section_claim_seeds": [
                    {
                        "section_id": "sec_1",
                        "claim_id": "cb_1",
                        "claim_text": "A differs from B.",
                        "source_paper_ids": [first_paper_id, first_paper_id],
                        "evidence_spans": [0, 1],
                    }
                ],
                "evidence_bank": [
                    {
                        "evidence_id": "ev_1",
                        "paper_id": first_paper_id,
                        "span": "auto_highlights[0]",
                        "text": "Evidence.",
                    }
                ],
            }

        request.invoke_stage = _invoke
        result = run_comparator_agent(request)

        self.assertEqual(result.output["version"], 1)
        self.assertNotIn("dimensions", result.output)
        self.assertEqual(result.output["section_matrices"][0]["dimensions"], ["method_core"])
        self.assertEqual(
            result.output["section_matrices"][0]["items"][0]["dimension_values"],
            {"method_core": "different"},
        )
        self.assertEqual(
            result.output["section_matrices"][0]["items"][0]["supporting_paper_ids"],
            [first_paper_id],
        )
        self.assertEqual(
            result.output["section_matrices"][0]["items"][0]["evidence_spans"],
            ["0", "1"],
        )
        self.assertNotIn("section_id", result.output["section_matrices"][0]["items"][0])
        self.assertEqual(
            result.output["section_matrices"][0]["claim_bank"][0]["source_paper_ids"],
            [first_paper_id],
        )
        self.assertNotIn("section_id", result.output["section_matrices"][0]["claim_bank"][0])
        self.assertEqual(
            result.output["section_claim_seeds"][0]["source_paper_ids"],
            [first_paper_id],
        )
        self.assertEqual(
            result.output["section_claim_seeds"][0]["evidence_spans"],
            ["0", "1"],
        )

    def test_run_comparator_agent_normalizes_dimension_value_lists_by_dimension_order(self) -> None:
        from review_pipeline.agents.comparator import run_comparator_agent
        from review_pipeline.agents.planner import run_planner_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        run_planner_agent(request)
        first_paper_id = str(request.papers[0]["paper_id"])

        def _invoke(stage_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(stage_name, "comparator")
            return {
                "version": "1.0",
                "topic_id": request.topic_id,
                "generated_at_utc": "2026-01-01T00:00:00Z",
                "section_matrices": [
                    {
                        "section_id": "sec_1",
                        "dimensions": ["method_core", "evaluation_focus"],
                        "items": [
                            {
                                "item_id": "cmp_1",
                                "normalized_statement": "A differs from B.",
                                "dimension_values": ["different", "accuracy"],
                                "supporting_paper_ids": [first_paper_id],
                            }
                        ],
                        "claim_bank": [
                            {
                                "claim_id": "cb_1",
                                "claim_text": "A differs from B.",
                                "source_paper_ids": [first_paper_id],
                            }
                        ],
                    }
                ],
            }

        request.invoke_stage = _invoke
        result = run_comparator_agent(request)

        self.assertEqual(
            result.output["section_matrices"][0]["items"][0]["dimension_values"],
            {
                "method_core": "different",
                "evaluation_focus": "accuracy",
            },
        )

    def test_run_comparator_agent_hides_highlight_payload_and_uses_agent_papers(self) -> None:
        from review_pipeline.agents.comparator import run_comparator_agent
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
                {"section_id": "sec_1", "title": "Introduction", "objective": "Introduce the topic", "subsections": []}
            ],
            "coverage_plan": [{"section_id": "sec_1", "paper_ids": [request.agent_papers[0]["paper_id"]]}],
            "constraints": {
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_sections": ["Introduction"],
            },
        }

        captured_payload: dict[str, object] = {}

        def invoke_stage(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "comparator")
            captured_payload.update(payload)
            paper_id = payload["papers"][0]["paper_id"]
            return {
                "topic_id": request.topic_id,
                "generated_at_utc": "2026-01-01T00:00:00Z",
                "dimensions": ["method_core"],
                "items": [
                    {
                        "item_id": "cmp_1",
                        "section_id": "sec_1",
                        "normalized_statement": "A differs from B.",
                        "dimension_values": {"method_core": "different"},
                        "supporting_paper_ids": [paper_id],
                        "evidence_spans": [f"{paper_id}:abstract:1"],
                    }
                ],
                "claim_bank": [
                    {
                        "claim_id": "cb_1",
                        "section_id": "sec_1",
                        "claim_text": "A differs from B.",
                        "source_paper_ids": [paper_id],
                    }
                ],
                "evidence_bank": [
                    {
                        "evidence_id": "ev_1",
                        "paper_id": paper_id,
                        "span": "abstract:1",
                        "text": "Evidence.",
                    }
                ],
            }

        request.invoke_stage = invoke_stage
        result = run_comparator_agent(request)

        self.assertNotIn("highlight_payload", captured_payload)
        self.assertNotIn("highlight_payload_meta", captured_payload)
        self.assertNotIn("highlight_strategy", captured_payload)
        self.assertNotIn("version", captured_payload["planner_outline"])
        self.assertNotIn("generated_at_utc", captured_payload["planner_outline"])
        self.assertNotIn("highlight_strategy", captured_payload["planner_outline"])
        self.assertNotIn("author_highlights", captured_payload["papers"][0])
        self.assertNotIn("auto_highlights", captured_payload["papers"][0])
        self.assertEqual(result.output["highlight_strategy"], request.highlight_strategy)
        self.assertIn("section_matrices", result.output)

    def test_run_comparator_agent_normalizes_claim_bank_text_alias(self) -> None:
        from review_pipeline.agents.comparator import run_comparator_agent
        from review_pipeline.agents.planner import run_planner_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        run_planner_agent(request)
        first_paper_id = str(request.papers[0]["paper_id"])

        def _invoke(stage_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(stage_name, "comparator")
            return {
                "topic_id": request.topic_id,
                "generated_at_utc": "2026-01-01T00:00:00Z",
                "section_matrices": [
                    {
                        "section_id": "sec_1",
                        "dimensions": ["method_core"],
                        "items": [
                            {
                                "item_id": "cmp_1",
                                "normalized_statement": "A differs from B.",
                                "dimension_values": {"method_core": "different"},
                                "supporting_paper_ids": [first_paper_id],
                            }
                        ],
                        "claim_bank": [
                            {
                                "claim_id": "cb_1",
                                "text": "A differs from B.",
                                "source_paper_ids": [first_paper_id],
                            }
                        ],
                    }
                ],
            }

        request.invoke_stage = _invoke
        result = run_comparator_agent(request)

        self.assertEqual(
            result.output["section_matrices"][0]["claim_bank"][0]["claim_text"],
            "A differs from B.",
        )


if __name__ == "__main__":
    unittest.main()
