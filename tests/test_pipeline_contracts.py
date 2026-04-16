from __future__ import annotations

import unittest

from review_pipeline.contracts import (
    assert_strategy_equal,
    build_allowed_citation_ids,
    build_intro_conclusion_body_sections,
    build_intro_conclusion_storyline_seed,
    build_review_editor_claim_guardrails,
    build_review_editor_structure,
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

    def test_build_intro_conclusion_storyline_seed_and_body_sections(self) -> None:
        planner_outline = {
            "sections": [
                {"section_id": "sec_1", "title": "比较分析", "objective": "比较方法", "subsections": []},
                {"section_id": "sec_2", "title": "研究空白", "objective": "识别空白", "subsections": []},
            ]
        }
        section_drafts = [
            {
                "section_id": "sec_1",
                "title": "比较分析",
                "markdown": "比较分析正文。",
                "used_paper_ids": ["p1", "p1", "p2"],
            }
        ]
        claim_citation = {
            "claims": [
                {
                    "claim_id": "claim_1",
                    "section_id": "sec_1",
                    "claim_text": "比较分析的关键结论。",
                    "cited_paper_ids": ["p1", "p2"],
                }
            ]
        }

        storyline_seed = build_intro_conclusion_storyline_seed(planner_outline, section_drafts, claim_citation)
        body_sections = build_intro_conclusion_body_sections(planner_outline, section_drafts, claim_citation)

        self.assertIn("review_scope", storyline_seed)
        self.assertIn("body_section_summaries", storyline_seed)
        self.assertEqual(body_sections[0]["section_id"], "sec_1")
        self.assertEqual(body_sections[0]["used_paper_ids"], ["p1", "p2"])
        self.assertEqual(body_sections[0]["key_claims"][0]["claim_id"], "claim_1")

    def test_build_review_editor_guardrails(self) -> None:
        review_markdown = "# 面向主题的自动综述\n\n## 引言\n引言正文。\n\n## 比较分析\n比较分析正文。[@paper_001]\n\n## 结论\n结论正文。\n"
        claim_citation = {
            "claims": [
                {
                    "claim_id": "claim_1",
                    "section_id": "sec_comp",
                    "claim_text": "比较分析正文。",
                    "cited_paper_ids": ["paper_001", "paper_001"],
                    "status": "supported",
                }
            ]
        }
        intro_conclusion_draft = {
            "review_title": "面向主题的自动综述",
            "intro_conclusion_claim_links": [
                {
                    "link_id": "link_001",
                    "location": "conclusion",
                    "claim_text": "结论正文。",
                    "source_claim_ids": ["claim_1"],
                }
            ],
        }
        reference_registry = {
            "ordered_paper_ids": ["paper_001", "paper_002"],
            "entries": {"paper_001": {}, "paper_002": {}},
        }

        review_structure = build_review_editor_structure(review_markdown)
        claim_guardrails = build_review_editor_claim_guardrails(claim_citation, intro_conclusion_draft)
        allowed_citation_ids = build_allowed_citation_ids(reference_registry)

        self.assertEqual(review_structure["review_title"], "面向主题的自动综述")
        self.assertIn("比较分析", review_structure["section_order"])
        self.assertEqual(claim_guardrails[0]["claim_id"], "claim_1")
        self.assertEqual(claim_guardrails[1]["source_claim_ids"], ["claim_1"])
        self.assertEqual(allowed_citation_ids, ["paper_001", "paper_002"])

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
