from unittest import TestCase


class TestCommonContracts(TestCase):
    def test_highlight_strategy_requires_core_fields(self):
        from review_pipeline.agent_contracts.common import HighlightStrategy

        with self.assertRaises(Exception):
            HighlightStrategy(strategy_id="x")

    def test_highlight_strategy_accepts_explicit_no_highlight_baseline(self):
        from review_pipeline.agent_contracts.common import HighlightStrategy

        strategy = HighlightStrategy(
            strategy_id="hs_none_none_v1",
            representation="none",
            source="author_highlights",
            injection_mode="none",
        )

        self.assertEqual(strategy.representation, "none")
        self.assertEqual(strategy.injection_mode, "none")

    def test_paper_record_accepts_basic_topic_input(self):
        from review_pipeline.agent_contracts.common import PaperRecord

        record = PaperRecord(
            paper_id="paper_001",
            title="Example",
            abstract="Abstract",
            auto_highlights=["a", "b"],
        )

        self.assertEqual(record.paper_id, "paper_001")
        self.assertEqual(record.auto_highlights, ["a", "b"])
