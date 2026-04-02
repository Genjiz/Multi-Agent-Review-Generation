from unittest import TestCase


class TestPlannerContracts(TestCase):
    def test_planner_output_accepts_sections_coverage_and_constraints(self):
        from review_pipeline.agent_contracts.planner import PlannerOutput

        output = PlannerOutput(
            version=1,
            topic_id="topic_001",
            generated_at_utc="2026-01-01T00:00:00Z",
            highlight_strategy={
                "strategy_id": "hs",
                "representation": "raw_bullets",
                "source": "auto_highlights",
                "injection_mode": "planner_and_writer",
            },
            sections=[],
            coverage_plan=[],
            constraints={
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_sections": [],
            },
        )

        self.assertEqual(output.version, 1)
        self.assertEqual(output.topic_id, "topic_001")

    def test_coverage_plan_item_only_tracks_section_and_papers(self):
        from review_pipeline.agent_contracts.planner import CoveragePlanItem

        item = CoveragePlanItem(section_id="sec_1", paper_ids=["paper_001", "paper_002"])

        self.assertEqual(item.section_id, "sec_1")
        self.assertEqual(item.paper_ids, ["paper_001", "paper_002"])
