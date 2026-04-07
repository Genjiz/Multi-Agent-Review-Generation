from unittest import TestCase


class TestComparatorContracts(TestCase):
    def test_comparison_matrix_item_requires_section_and_supporting_paper_ids(self):
        from review_pipeline.agent_contracts.comparator import ComparisonMatrixItem

        with self.assertRaises(Exception):
            ComparisonMatrixItem(
                item_id="cmp_1",
                normalized_statement="A differs from B.",
                dimension_values={"method_core": "different"},
            )

    def test_comparator_output_accepts_items_claim_bank_and_evidence_bank(self):
        from review_pipeline.agent_contracts.comparator import ComparatorOutput

        output = ComparatorOutput(
            version=1,
            topic_id="topic_001",
            generated_at_utc="2026-01-01T00:00:00Z",
            highlight_strategy={
                "strategy_id": "hs",
                "representation": "r1",
                "source": "author_highlights",
                "injection_mode": "planner_and_section_writer",
            },
            dimensions=["method_core"],
            items=[
                {
                    "item_id": "cmp_1",
                    "section_id": "sec_1",
                    "normalized_statement": "A differs from B.",
                    "dimension_values": {"method_core": "different"},
                    "supporting_paper_ids": ["paper_001", "paper_002"],
                }
            ],
            claim_bank=[
                {
                    "claim_id": "cb_1",
                    "section_id": "sec_1",
                    "claim_text": "A differs from B.",
                    "source_paper_ids": ["paper_001", "paper_002"],
                }
            ],
            evidence_bank=[
                {
                    "evidence_id": "ev_1",
                    "paper_id": "paper_001",
                    "span": "abstract:1",
                    "text": "Evidence.",
                }
            ],
        )

        self.assertEqual(output.version, 1)
        self.assertEqual(output.items[0].section_id, "sec_1")
        self.assertEqual(output.items[0].supporting_paper_ids, ["paper_001", "paper_002"])
