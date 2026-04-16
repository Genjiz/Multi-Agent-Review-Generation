from unittest import TestCase


class TestComparatorContracts(TestCase):
    def test_comparator_input_exposes_only_runtime_visible_boundary_fields(self):
        from review_pipeline.agent_contracts.comparator import ComparatorInput

        self.assertEqual(
            set(ComparatorInput.model_fields),
            {"topic_id", "planner_outline", "papers", "highlight_payload"},
        )
        self.assertNotIn("highlight_strategy", ComparatorInput.model_fields)
        self.assertNotIn("claim_bank_seed", ComparatorInput.model_fields)

    def test_comparison_matrix_item_requires_supporting_paper_ids(self):
        from review_pipeline.agent_contracts.comparator import ComparisonMatrixItem

        with self.assertRaises(Exception):
            ComparisonMatrixItem(
                item_id="cmp_1",
                normalized_statement="A differs from B.",
                dimension_values={"method_core": "different"},
            )

    def test_comparator_output_accepts_section_scoped_matrices_and_evidence_bank(self):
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
            section_matrices=[
                {
                    "section_id": "sec_1",
                    "dimensions": ["method_core"],
                    "items": [
                        {
                            "item_id": "cmp_1",
                            "normalized_statement": "A differs from B.",
                            "dimension_values": {"method_core": "different"},
                            "supporting_paper_ids": ["paper_001", "paper_002"],
                        }
                    ],
                    "claim_bank": [
                        {
                            "claim_id": "cb_1",
                            "claim_text": "A differs from B.",
                            "source_paper_ids": ["paper_001", "paper_002"],
                        }
                    ],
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
        self.assertEqual(output.section_matrices[0].section_id, "sec_1")
        self.assertEqual(
            output.section_matrices[0].items[0].supporting_paper_ids,
            ["paper_001", "paper_002"],
        )
        self.assertNotIn("section_id", output.section_matrices[0].items[0].model_dump())
        self.assertNotIn("section_id", output.section_matrices[0].claim_bank[0].model_dump())
