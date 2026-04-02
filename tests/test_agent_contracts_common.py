from unittest import TestCase


class TestCommonContracts(TestCase):
    def test_highlight_strategy_requires_core_fields(self):
        from review_pipeline.agent_contracts.common import HighlightStrategy

        with self.assertRaises(Exception):
            HighlightStrategy(strategy_id="x")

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
