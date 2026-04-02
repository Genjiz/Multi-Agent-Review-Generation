from __future__ import annotations

import unittest

from review_pipeline.validation.reference_consistency import extract_ids_from_text
from scripts.validate_reference_consistency import _extract_ids_from_text


class TestValidateReferenceConsistency(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
