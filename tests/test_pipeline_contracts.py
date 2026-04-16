from __future__ import annotations

import unittest

from review_pipeline.contracts import (
    assert_strategy_equal,
    build_section_writer_section_view,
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

    def test_build_section_writer_section_view_extracts_section_scoped_inputs(self) -> None:
        planner_outline = {
            "version": 1,
            "topic_id": "topic_001",
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": {"strategy_id": "hs", "representation": "r1", "source": "author_highlights", "injection_mode": "planner_and_section_writer"},
            "sections": [
                {
                    "section_id": "sec_1",
                    "title": "Comparison",
                    "objective": "Compare methods",
                    "subsections": [
                        {
                            "subsection_id": "sec_1_1",
                            "title": "Methods",
                            "objective": "Explain method differences",
                        }
                    ],
                },
                {
                    "section_id": "sec_2",
                    "title": "Future Directions",
                    "objective": "Summarize open problems",
                    "subsections": [],
                },
            ],
            "coverage_plan": [
                {"section_id": "sec_1", "paper_ids": ["p1", "p1", "p2"]},
                {"section_id": "sec_2", "paper_ids": ["p3"]},
            ],
            "constraints": {"target_words_min": 3000, "target_words_max": 5000, "required_body_sections": ["Comparison"]},
        }
        comparison_matrix = {
            "version": 1,
            "topic_id": "topic_001",
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": {"strategy_id": "hs", "representation": "r1", "source": "author_highlights", "injection_mode": "planner_and_section_writer"},
            "section_matrices": [
                {
                    "section_id": "sec_1",
                    "dimensions": ["method_core"],
                    "items": [{"item_id": "cmp_1", "normalized_statement": "Statement", "dimension_values": {"method_core": "intro"}, "supporting_paper_ids": ["p1"], "evidence_spans": ["p1:abstract:1"], "confidence": 0.7}],
                    "claim_bank": [{"claim_id": "cb_1", "claim_text": "Section claim.", "source_paper_ids": ["p1", "p2"]}],
                },
                {
                    "section_id": "sec_2",
                    "dimensions": ["future_direction"],
                    "items": [],
                    "claim_bank": [{"claim_id": "cb_2", "claim_text": "Other section claim.", "source_paper_ids": ["p3"]}],
                },
            ],
            "evidence_bank": [
                {"evidence_id": "ev_1", "paper_id": "p1", "span": "abstract:1", "text": "Evidence one."},
                {"evidence_id": "ev_2", "paper_id": "p2", "span": "abstract:2", "text": "Evidence two."},
                {"evidence_id": "ev_3", "paper_id": "p3", "span": "abstract:3", "text": "Evidence three."},
            ],
        }

        view = build_section_writer_section_view(planner_outline, comparison_matrix, "sec_1")

        self.assertEqual(view["section_task"]["section_id"], "sec_1")
        self.assertEqual(view["section_task"]["planned_paper_ids"], ["p1", "p2"])
        self.assertEqual(view["section_matrix"]["section_id"], "sec_1")
        self.assertEqual(view["section_matrix"]["claim_bank"][0]["claim_id"], "cb_1")
        self.assertEqual(view["section_claim_seed"][0]["claim_id"], "cb_1")
        self.assertEqual(view["section_claim_seed"][0]["cited_paper_ids"], ["p1", "p2"])
        self.assertEqual(view["section_claim_seed"][0]["evidence_spans"], ["p1:abstract:1", "p2:abstract:2"])
        self.assertNotIn("planner_outline", view)
        self.assertNotIn("comparison_matrix", view)

    def test_build_section_writer_section_view_prefers_explicit_comparator_section_claim_seeds(self) -> None:
        planner_outline = {
            "version": 1,
            "topic_id": "topic_001",
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": {"strategy_id": "hs", "representation": "r1", "source": "author_highlights", "injection_mode": "planner_and_section_writer"},
            "sections": [
                {"section_id": "sec_1", "title": "Comparison", "objective": "Compare methods", "subsections": []}
            ],
            "coverage_plan": [{"section_id": "sec_1", "paper_ids": ["p1"]}],
            "constraints": {"target_words_min": 3000, "target_words_max": 5000, "required_body_sections": ["Comparison"]},
        }
        comparison_matrix = {
            "version": 1,
            "topic_id": "topic_001",
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": {"strategy_id": "hs", "representation": "r1", "source": "author_highlights", "injection_mode": "planner_and_section_writer"},
            "section_matrices": [
                {
                    "section_id": "sec_1",
                    "dimensions": ["method_core"],
                    "items": [],
                    "claim_bank": [{"claim_id": "cb_1", "claim_text": "Legacy claim.", "source_paper_ids": ["p1"]}],
                }
            ],
            "section_claim_seeds": [
                {
                    "section_id": "sec_1",
                    "claim_id": "seed_1",
                    "claim_text": "Explicit comparator seed.",
                    "source_paper_ids": ["p1"],
                    "evidence_spans": ["p1:abstract:9"],
                }
            ],
            "evidence_bank": [{"evidence_id": "ev_1", "paper_id": "p1", "span": "abstract:1", "text": "Evidence one."}],
        }

        view = build_section_writer_section_view(planner_outline, comparison_matrix, "sec_1")

        self.assertEqual(view["section_claim_seed"][0]["claim_id"], "seed_1")
        self.assertEqual(view["section_claim_seed"][0]["claim_text"], "Explicit comparator seed.")
        self.assertEqual(view["section_claim_seed"][0]["cited_paper_ids"], ["p1"])
        self.assertEqual(view["section_claim_seed"][0]["evidence_spans"], ["p1:abstract:9"])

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
