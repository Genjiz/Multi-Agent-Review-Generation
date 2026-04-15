from unittest import TestCase


class TestPlannerContracts(TestCase):
    def test_planner_output_uses_chinese_canonical_required_body_sections_by_default(self):
        from review_pipeline.agent_contracts.planner import PlannerOutput

        output = PlannerOutput(
            version=1,
            topic_id="topic_001",
            generated_at_utc="2026-01-01T00:00:00Z",
            highlight_strategy={
                "strategy_id": "hs",
                "representation": "r1",
                "source": "author_highlights",
                "injection_mode": "planner_and_section_writer",
            },
            sections=[],
            coverage_plan=[],
            constraints={
                "target_words_min": 3000,
                "target_words_max": 5000,
            },
        )

        self.assertEqual(output.version, 1)
        self.assertEqual(output.topic_id, "topic_001")
        self.assertEqual(output.constraints.required_body_sections, ["比较分析", "研究空白", "未来方向"])
        self.assertNotIn("Introduction", output.constraints.required_body_sections)
        self.assertNotIn("Conclusion", output.constraints.required_body_sections)

    def test_planner_constraints_accept_legacy_required_sections_input(self):
        from review_pipeline.agent_contracts.planner import PlannerConstraints

        constraints = PlannerConstraints.model_validate(
            {
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_sections": ["Comparison"],
            }
        )

        self.assertEqual(constraints.required_body_sections, ["Comparison"])

    def test_coverage_plan_item_only_tracks_section_and_papers(self):
        from review_pipeline.agent_contracts.planner import CoveragePlanItem

        item = CoveragePlanItem(section_id="sec_1", paper_ids=["paper_001", "paper_002"])

        self.assertEqual(item.section_id, "sec_1")
        self.assertEqual(item.paper_ids, ["paper_001", "paper_002"])
