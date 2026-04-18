from __future__ import annotations

import shutil
import unittest
from pathlib import Path

from tests.highlight_runtime_test_helper import (
    cleanup_highlight_runtime_fixture,
    create_highlight_runtime_fixture,
)


class TestAuditorRuntime(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.fixture = create_highlight_runtime_fixture(self.root, name="test_agent_runtime_auditor")
        self.config_path = self.fixture.config_path
        self.run_dir = self.fixture.run_dir
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def tearDown(self) -> None:
        cleanup_highlight_runtime_fixture(self.fixture)
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def test_run_auditor_agent_reuses_upstream_artifacts(self) -> None:
        from review_pipeline.agents.auditor import run_auditor_agent
        from review_pipeline.agents.comparator import run_comparator_agent
        from review_pipeline.agents.intro_conclusion_writer import run_intro_conclusion_writer_agent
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
        run_section_writer_agent(request)
        run_intro_conclusion_writer_agent(request)
        result = run_auditor_agent(request)

        self.assertEqual(result.agent_name, "auditor")
        self.assertTrue(result.artifacts["auditor_report"].exists())
        self.assertTrue(result.artifacts["audit_summary"].exists())
        self.assertIn("stats", result.output)

    def test_auditor_prompt_explicitly_states_review_only_behavior(self) -> None:
        prompt = (self.root / "prompts" / "auditor.md").read_text(encoding="utf-8")

        self.assertIn("只负责审核", prompt)
        self.assertIn("不要修改正文", prompt)

    def test_run_auditor_agent_accepts_structured_issues(self) -> None:
        from review_pipeline.agents.auditor import run_auditor_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        review_path = request.run_dir / "final" / "review_final.md"
        review_path.parent.mkdir(parents=True, exist_ok=True)
        review_path.write_text("# Review\n\nBody", encoding="utf-8")
        request.artifact_paths["final_review"] = review_path
        request.stage_outputs["intro_conclusion_draft"] = {
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "intro_markdown": "Intro",
            "conclusion_markdown": "Conclusion",
            "future_directions": [],
            "review_markdown": "# Review\n\nBody",
        }
        request.stage_outputs["claim_citation"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "claims": [],
        }

        def invoke_stage(agent_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "auditor")
            return {
                "ok": False,
                "review_file": str(review_path).replace("\\", "/"),
                "claim_citation_file": "runs/dev_topic001/final/claim_citation_final.json",
                "reference_registry": str(request.reference_registry_path).replace("\\", "/"),
                "highlight_strategy": request.highlight_strategy,
                "thresholds": {
                    "min_claim_level_citation_coverage": 0.9,
                    "max_unsupported_claim_rate": 0.1,
                },
                "stats": {
                    "total_claims": 1,
                    "covered_claims": 1,
                    "unsupported_claims": 0,
                    "coverage": 1.0,
                    "unsupported_rate": 0.0,
                    "unknown_cited_paper_ids": 0,
                    "strategy_mismatches": 0,
                },
                "errors": [
                    {
                        "type": "citation_mismatch",
                        "description": "Mismatch.",
                        "location": {"claim_id": "c1"},
                    }
                ],
                "warnings": [
                    {
                        "type": "coverage_threshold_warning",
                        "description": "Coverage is fine.",
                        "context": "stats.coverage = 1.0",
                    }
                ],
                "details": {
                    "strategy_mismatches": [],
                    "unknown_in_text_ids": [],
                    "missing_registry_for_claim_ids": [],
                    "claim_ids_missing_in_text": [],
                    "citation_mismatch_details": [{"claim_id": "c1"}],
                },
            }

        request.invoke_stage = invoke_stage
        result = run_auditor_agent(request)

        self.assertEqual(result.output["errors"][0]["type"], "citation_mismatch")
        self.assertEqual(result.output["warnings"][0]["context"], "stats.coverage = 1.0")

    def test_run_auditor_agent_accepts_string_issue_location(self) -> None:
        from review_pipeline.agents.auditor import run_auditor_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        review_path = request.run_dir / "final" / "review_final.md"
        review_path.parent.mkdir(parents=True, exist_ok=True)
        review_path.write_text("# Review\n\nBody", encoding="utf-8")
        request.artifact_paths["final_review"] = review_path
        request.stage_outputs["intro_conclusion_draft"] = {
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "intro_markdown": "Intro",
            "conclusion_markdown": "Conclusion",
            "future_directions": [],
            "review_markdown": "# Review\n\nBody",
        }
        request.stage_outputs["claim_citation"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "claims": [],
        }

        def invoke_stage(agent_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "auditor")
            return {
                "ok": False,
                "review_file": str(review_path).replace("\\", "/"),
                "claim_citation_file": "runs/dev_topic001/final/claim_citation_final.json",
                "reference_registry": str(request.reference_registry_path).replace("\\", "/"),
                "highlight_strategy": request.highlight_strategy,
                "thresholds": {
                    "min_claim_level_citation_coverage": 0.9,
                    "max_unsupported_claim_rate": 0.1,
                },
                "stats": {
                    "total_claims": 1,
                    "covered_claims": 1,
                    "unsupported_claims": 0,
                    "coverage": 1.0,
                    "unsupported_rate": 0.0,
                    "unknown_cited_paper_ids": 1,
                    "strategy_mismatches": 0,
                },
                "errors": [
                    {
                        "type": "unknown_paper_id",
                        "description": "Unknown paper id.",
                        "location": "claim_citation",
                    }
                ],
                "warnings": [],
            }

        request.invoke_stage = invoke_stage
        result = run_auditor_agent(request)

        self.assertEqual(result.output["errors"][0]["location"], "claim_citation")

    def test_run_auditor_agent_hides_highlight_payload(self) -> None:
        from review_pipeline.agents.auditor import run_auditor_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        review_path = request.run_dir / "final" / "review_final.md"
        review_path.parent.mkdir(parents=True, exist_ok=True)
        review_path.write_text("# Review\n\nBody", encoding="utf-8")
        request.artifact_paths["final_review"] = review_path
        request.stage_outputs["intro_conclusion_draft"] = {
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "intro_markdown": "Intro",
            "conclusion_markdown": "Conclusion",
            "future_directions": [],
            "review_markdown": "# Review\n\nBody",
        }
        request.stage_outputs["claim_citation"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "claims": [],
        }

        captured_payload: dict[str, object] = {}

        def invoke_stage(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "auditor")
            captured_payload.update(payload)
            return {
                "ok": True,
                "review_file": str(review_path).replace("\\", "/"),
                "claim_citation_file": "runs/dev_topic001/final/claim_citation_final.json",
                "reference_registry": str(request.reference_registry_path).replace("\\", "/"),
                "highlight_strategy": request.highlight_strategy,
                "thresholds": {
                    "min_claim_level_citation_coverage": 0.9,
                    "max_unsupported_claim_rate": 0.1,
                },
                "stats": {
                    "total_claims": 0,
                    "covered_claims": 0,
                    "unsupported_claims": 0,
                    "coverage": 1.0,
                    "unsupported_rate": 0.0,
                    "unknown_cited_paper_ids": 0,
                    "strategy_mismatches": 0,
                },
                "errors": [],
                "warnings": [],
                "details": {
                    "strategy_mismatches": [],
                    "unknown_in_text_ids": [],
                    "missing_registry_for_claim_ids": [],
                    "claim_ids_missing_in_text": [],
                },
            }

        request.invoke_stage = invoke_stage
        run_auditor_agent(request)

        self.assertNotIn("highlight_payload", captured_payload)
        self.assertNotIn("highlight_payload_meta", captured_payload)

    def test_run_auditor_agent_does_not_expose_or_persist_rewrite_channel(self) -> None:
        from review_pipeline.agents.auditor import run_auditor_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        review_path = request.run_dir / "final" / "review_final.md"
        review_path.parent.mkdir(parents=True, exist_ok=True)
        original_review = "# Review\n\nBody"
        review_path.write_text(original_review, encoding="utf-8")
        request.artifact_paths["final_review"] = review_path
        request.stage_outputs["intro_conclusion_draft"] = {
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "review_title": "面向主题的自动综述",
            "intro_markdown": "Intro",
            "conclusion_markdown": "Conclusion",
            "future_directions": [],
            "review_markdown": original_review,
        }
        request.stage_outputs["claim_citation"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "claims": [],
        }

        captured_payload: dict[str, object] = {}

        def invoke_stage(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "auditor")
            captured_payload.update(payload)
            return {
                "ok": False,
                "review_file": str(review_path).replace("\\", "/"),
                "claim_citation_file": "runs/dev_topic001/final/claim_citation_final.json",
                "reference_registry": str(request.reference_registry_path).replace("\\", "/"),
                "highlight_strategy": request.highlight_strategy,
                "thresholds": {
                    "min_claim_level_citation_coverage": 0.9,
                    "max_unsupported_claim_rate": 0.1,
                },
                "stats": {
                    "total_claims": 0,
                    "covered_claims": 0,
                    "unsupported_claims": 0,
                    "coverage": 1.0,
                    "unsupported_rate": 0.0,
                    "unknown_cited_paper_ids": 0,
                    "strategy_mismatches": 0,
                },
                "errors": [
                    {
                        "type": "structure_issue",
                        "description": "Need manual repair.",
                    }
                ],
                "warnings": [],
                "details": {
                    "strategy_mismatches": [],
                    "unknown_in_text_ids": [],
                    "missing_registry_for_claim_ids": [],
                    "claim_ids_missing_in_text": [],
                },
                "edited_review_markdown": "# Hacked",
            }

        request.invoke_stage = invoke_stage
        result = run_auditor_agent(request)

        self.assertIn("review_markdown", captured_payload)
        self.assertNotIn("edited_review_markdown", captured_payload)
        self.assertNotIn("edited_review_markdown", result.output)
        self.assertEqual(review_path.read_text(encoding="utf-8"), original_review)

    def test_run_auditor_agent_normalizes_threshold_error_when_stats_pass(self) -> None:
        from review_pipeline.agents.auditor import run_auditor_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        review_path = request.run_dir / "final" / "review_final.md"
        review_path.parent.mkdir(parents=True, exist_ok=True)
        review_path.write_text("# Review\n\nBody", encoding="utf-8")
        request.artifact_paths["final_review"] = review_path
        request.stage_outputs["intro_conclusion_draft"] = {
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "intro_markdown": "Intro",
            "conclusion_markdown": "Conclusion",
            "future_directions": [],
            "review_markdown": "# Review\n\nBody",
        }
        request.stage_outputs["claim_citation"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "claims": [],
        }

        def invoke_stage(agent_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "auditor")
            return {
                "ok": False,
                "review_file": str(review_path).replace("\\", "/"),
                "claim_citation_file": "runs/dev_topic001/final/claim_citation_final.json",
                "reference_registry": str(request.reference_registry_path).replace("\\", "/"),
                "highlight_strategy": request.highlight_strategy,
                "thresholds": {
                    "min_claim_level_citation_coverage": 0.9,
                    "max_unsupported_claim_rate": 0.1,
                },
                "stats": {
                    "total_claims": 31,
                    "covered_claims": 28,
                    "unsupported_claims": 3,
                    "coverage": 0.9032258064516129,
                    "unsupported_rate": 0.0967741935483871,
                    "unknown_cited_paper_ids": 0,
                    "strategy_mismatches": 0,
                },
                "errors": [
                    {
                        "type": "CLAIM_COVERAGE_BELOW_THRESHOLD",
                        "description": "论断级引用覆盖率 (90.32%) 低于阈值 (90.00%)。",
                        "location": "global",
                        "context": {
                            "calculated_coverage": 0.9032258064516129,
                            "threshold": 0.9,
                            "coverage_deficit": -0.0032258064516128786,
                        },
                    }
                ],
                "warnings": [
                    {
                        "type": "UNSUPPORTED_CLAIMS_PRESENT",
                        "description": "发现 3 个无支撑论断，虽未超过阈值，但需关注。",
                        "location": "claim_citation",
                    }
                ],
            }

        request.invoke_stage = invoke_stage
        result = run_auditor_agent(request)

        self.assertTrue(result.output["ok"])
        self.assertEqual(result.output["errors"], [])
        self.assertEqual(result.output["warnings"][0]["type"], "UNSUPPORTED_CLAIMS_PRESENT")

    def test_run_auditor_agent_adds_threshold_error_when_stats_fail(self) -> None:
        from review_pipeline.agents.auditor import run_auditor_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        review_path = request.run_dir / "final" / "review_final.md"
        review_path.parent.mkdir(parents=True, exist_ok=True)
        review_path.write_text("# Review\n\nBody", encoding="utf-8")
        request.artifact_paths["final_review"] = review_path
        request.stage_outputs["intro_conclusion_draft"] = {
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "intro_markdown": "Intro",
            "conclusion_markdown": "Conclusion",
            "future_directions": [],
            "review_markdown": "# Review\n\nBody",
        }
        request.stage_outputs["claim_citation"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "claims": [],
        }

        def invoke_stage(agent_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "auditor")
            return {
                "ok": True,
                "review_file": str(review_path).replace("\\", "/"),
                "claim_citation_file": "runs/dev_topic001/final/claim_citation_final.json",
                "reference_registry": str(request.reference_registry_path).replace("\\", "/"),
                "highlight_strategy": request.highlight_strategy,
                "thresholds": {
                    "min_claim_level_citation_coverage": 0.9,
                    "max_unsupported_claim_rate": 0.1,
                },
                "stats": {
                    "total_claims": 10,
                    "covered_claims": 8,
                    "unsupported_claims": 2,
                    "coverage": 0.8,
                    "unsupported_rate": 0.2,
                    "unknown_cited_paper_ids": 0,
                    "strategy_mismatches": 0,
                },
                "errors": [],
                "warnings": [],
            }

        request.invoke_stage = invoke_stage
        result = run_auditor_agent(request)

        self.assertFalse(result.output["ok"])
        self.assertEqual(
            [issue["type"] for issue in result.output["errors"]],
            [
                "CLAIM_COVERAGE_BELOW_THRESHOLD",
                "UNSUPPORTED_RATE_ABOVE_THRESHOLD",
            ],
        )


if __name__ == "__main__":
    unittest.main()
