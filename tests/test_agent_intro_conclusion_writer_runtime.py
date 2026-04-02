from __future__ import annotations

import shutil
import unittest
from pathlib import Path


class TestIntroConclusionWriterRuntime(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.config_path = self.root / "configs" / "run.yaml"
        self.run_dir = self.root / "runs" / "_mock" / "test_agent_runtime_intro_conclusion_writer"
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def tearDown(self) -> None:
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


if __name__ == "__main__":
    unittest.main()
