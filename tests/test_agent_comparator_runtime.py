from __future__ import annotations

import shutil
import unittest
from pathlib import Path


class TestComparatorRuntime(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.config_path = self.root / "configs" / "run.yaml"
        self.run_dir = self.root / "runs" / "_mock" / "test_agent_runtime_comparator"
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def tearDown(self) -> None:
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
        self.assertEqual(result.output["items"][0]["section_id"], "sec_1")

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
        self.assertEqual(result.output["dimensions"], ["method_core"])
        self.assertEqual(result.output["items"][0]["dimension_values"], {"method_core": "different"})
        self.assertEqual(result.output["items"][0]["supporting_paper_ids"], [first_paper_id])
        self.assertEqual(result.output["items"][0]["evidence_spans"], ["0", "1"])
        self.assertEqual(result.output["claim_bank"][0]["source_paper_ids"], [first_paper_id])


if __name__ == "__main__":
    unittest.main()
