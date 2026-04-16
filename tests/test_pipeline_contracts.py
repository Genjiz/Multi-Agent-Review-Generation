from __future__ import annotations

import unittest

from review_pipeline.contracts import (
    assert_strategy_equal,
    dedupe_string_list,
    extract_strategy,
    normalize_comparison_matrix_payload,
    normalize_outline_payload,
    normalize_section_writer_payload,
)


class TestPipelineContracts(unittest.TestCase):
    def test_dedupe_string_list_trims_and_dedupes(self) -> None:
        self.assertEqual(dedupe_string_list(["a", " b ", "a", "", None, "b"]), ["a", "b"])

    def test_normalize_outline_payload_only_dedupes_paper_ids(self) -> None:
        payload = {
            "coverage_plan": [
                {
                    "section_id": "sec_1",
                    "paper_ids": ["p1", " p2 ", "p1"],
                }
            ]
        }
        out = normalize_outline_payload(payload)
        self.assertEqual(out["coverage_plan"][0]["paper_ids"], ["p1", "p2"])

    def test_normalize_comparison_matrix_payload_groups_flat_output_into_section_matrices(self) -> None:
        payload = {
            "dimensions": ["method_core", "method_core", "evidence_strength"],
            "items": [
                {
                    "section_id": "sec_1",
                    "supporting_paper_ids": ["p1", "p1", "p2"],
                }
            ],
            "claim_bank": [{"section_id": "sec_1", "source_paper_ids": ["p3", "p3", "p4"]}],
        }
        out = normalize_comparison_matrix_payload(payload)
        self.assertNotIn("dimensions", out)
        self.assertNotIn("items", out)
        self.assertNotIn("claim_bank", out)
        self.assertEqual(out["section_matrices"][0]["dimensions"], ["method_core", "evidence_strength"])
        self.assertEqual(out["section_matrices"][0]["items"][0]["supporting_paper_ids"], ["p1", "p2"])
        self.assertEqual(out["section_matrices"][0]["claim_bank"][0]["source_paper_ids"], ["p3", "p4"])
        self.assertNotIn("section_id", out["section_matrices"][0]["items"][0])
        self.assertNotIn("section_id", out["section_matrices"][0]["claim_bank"][0])

    def test_normalize_section_writer_payload_dedupes_inner_claim_citation(self) -> None:
        payload = {
            "section_drafts": [{"used_paper_ids": ["p1", "p1", "p2"]}],
            "claim_citation": {
                "claims": [{"claim_id": "c1", "cited_paper_ids": ["p9", "p9", "p8"]}]
            },
        }
        out = normalize_section_writer_payload(payload)
        self.assertEqual(out["section_drafts"][0]["used_paper_ids"], ["p1", "p2"])
        self.assertEqual(out["claim_citation"]["claims"][0]["cited_paper_ids"], ["p9", "p8"])

    def test_extract_strategy_requires_mapping(self) -> None:
        payload = {"highlight_strategy": {"strategy_id": "s1"}}
        self.assertEqual(extract_strategy(payload), {"strategy_id": "s1"})
        with self.assertRaises(ValueError):
            extract_strategy({})

    def test_assert_strategy_equal_detects_mismatch(self) -> None:
        assert_strategy_equal({"strategy_id": "s1"}, {"strategy_id": "s1"}, "contracts test")
        with self.assertRaises(ValueError):
            assert_strategy_equal({"strategy_id": "s2"}, {"strategy_id": "s1"}, "contracts test")


if __name__ == "__main__":
    unittest.main()
