from __future__ import annotations

import unittest

from review_pipeline.validation.reference_consistency import extract_ids_from_text
from scripts.validate_reference_consistency import _extract_ids_from_text


class TestValidateReferenceConsistency(unittest.TestCase):
    def _sample_registry(self) -> dict[str, object]:
        return {
            "ordered_paper_ids": ["S0268401222000780", "S0000000000000001"],
            "entries": {
                "S0268401222000780": {
                    "paper_id": "S0268401222000780",
                    "citation_index": 1,
                    "citation_tag_numeric": "[1]",
                    "citation_tag_id": "[@S0268401222000780]",
                },
                "S0000000000000001": {
                    "paper_id": "S0000000000000001",
                    "citation_index": 2,
                    "citation_tag_numeric": "[2]",
                    "citation_tag_id": "[@S0000000000000001]",
                },
            },
        }

    def test_script_wrapper_reexports_package_extractor(self) -> None:
        self.assertIs(_extract_ids_from_text, extract_ids_from_text)

    def test_acronyms_are_not_treated_as_unknown_ids(self) -> None:
        valid_ids = {"S0268401222000780"}
        text = (
            "AI and IS are discussed in the TOE framework. "
            "The claim is supported by [@S0268401222000780]."
        )
        used, unknown = extract_ids_from_text(text, valid_ids)
        self.assertEqual(used, {"S0268401222000780"})
        self.assertEqual(unknown, set())

    def test_unknown_citation_like_tokens_are_reported(self) -> None:
        valid_ids = {"S0268401222000780"}
        text = "Findings are compared [S0268401222000780; S0000000000000000]."
        used, unknown = extract_ids_from_text(text, valid_ids)
        self.assertEqual(used, {"S0268401222000780"})
        self.assertEqual(unknown, {"S0000000000000000"})

    def test_explicit_at_unknown_is_reported(self) -> None:
        valid_ids = {"S0268401222000780"}
        text = "This statement cites [@UNKNOWN_PAPER_001]."
        used, unknown = extract_ids_from_text(text, valid_ids)
        self.assertEqual(used, set())
        self.assertEqual(unknown, {"UNKNOWN_PAPER_001"})

    def test_numeric_citations_are_mapped_back_to_paper_ids(self) -> None:
        valid_ids = {"S0268401222000780", "S0000000000000001"}
        text = "The review cites [1,2] in numeric form."
        used, unknown = extract_ids_from_text(text, valid_ids, reference_registry=self._sample_registry())
        self.assertEqual(used, {"S0268401222000780", "S0000000000000001"})
        self.assertEqual(unknown, set())

    def test_parenthesized_years_are_not_treated_as_numeric_citations(self) -> None:
        valid_ids = {"S0268401222000780", "S0000000000000001"}
        text = "Xiang (2022) and Liu (2024) discuss this issue without numeric citation tags."
        used, unknown = extract_ids_from_text(text, valid_ids, reference_registry=self._sample_registry())
        self.assertEqual(used, set())
        self.assertEqual(unknown, set())

    def test_highlight_anchor_ids_are_normalized_to_base_paper_ids(self) -> None:
        valid_ids = {"S0268401222000780"}
        text = "The claim is supported by [@S0268401222000780_h3]."
        used, unknown = extract_ids_from_text(text, valid_ids, reference_registry=self._sample_registry())
        self.assertEqual(used, {"S0268401222000780"})
        self.assertEqual(unknown, set())

    def test_close_paper_id_typos_are_normalized_when_unique(self) -> None:
        valid_ids = {"S0306457322000681"}
        text = "Graph contrastive learning improves robustness [@S0306457316300681]."
        used, unknown = extract_ids_from_text(text, valid_ids)
        self.assertEqual(used, {"S0306457322000681"})
        self.assertEqual(unknown, set())

    def test_metric_names_with_at_sign_digits_are_not_treated_as_citations(self) -> None:
        valid_ids = {"S0306457324001122"}
        text = (
            "RGAI improves Hits@10 from 0.548 to 0.562 and Hits@3 from 0.561 to 0.582 "
            "[@S0306457324001122]."
        )
        used, unknown = extract_ids_from_text(text, valid_ids)
        self.assertEqual(used, {"S0306457324001122"})
        self.assertEqual(unknown, set())


if __name__ == "__main__":
    unittest.main()
