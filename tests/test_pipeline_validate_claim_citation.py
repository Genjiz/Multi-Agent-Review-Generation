from __future__ import annotations

import unittest
from unittest.mock import patch

from review_pipeline.validation.claim_citation import (
    build_expected_strategy,
    compare_strategy,
    normalize_claim_payload,
    parse_args as parse_claim_args,
)
from review_pipeline.validation.reference_consistency import parse_args as parse_reference_args
from scripts.validate_claim_citation import _build_expected_strategy, _compare_strategy, _normalize_claim_payload


class _Args:
    strategy_id = "hs_r1_psw_v1"
    highlight_representation = "r1"
    highlight_source = "author_highlights"
    highlight_injection_mode = "planner_and_section_writer"
    highlight_planner_view = None
    highlight_notes = ""


class TestPipelineValidateClaimCitation(unittest.TestCase):
    def test_script_wrapper_reexports_package_helpers(self) -> None:
        self.assertIs(_build_expected_strategy, build_expected_strategy)
        self.assertIs(_compare_strategy, compare_strategy)
        self.assertIs(_normalize_claim_payload, normalize_claim_payload)

    def test_normalize_claim_payload_returns_claim_list(self) -> None:
        payload = {"version": 1, "topic_id": "t1", "highlight_strategy": {}, "claims": [{"claim_id": "c1"}]}
        doc, claims = normalize_claim_payload(payload)
        self.assertIs(doc, payload)
        self.assertEqual(claims[0]["claim_id"], "c1")

    def test_compare_strategy_detects_mismatch(self) -> None:
        expected = build_expected_strategy(_Args())
        self.assertEqual(compare_strategy(expected, expected), [])
        mismatches = compare_strategy({"strategy_id": "other"}, expected)
        self.assertEqual(len(mismatches), 4)

    def test_claim_citation_validator_cli_no_longer_accepts_highlight_planner_view(self) -> None:
        with patch(
            "sys.argv",
            [
                "validate_claim_citation.py",
                "--highlight-planner-view",
                "highlights_only",
            ],
        ):
            with self.assertRaises(SystemExit):
                parse_claim_args()

    def test_reference_consistency_validator_cli_no_longer_accepts_highlight_planner_view(self) -> None:
        with patch(
            "sys.argv",
            [
                "validate_reference_consistency.py",
                "--review-file",
                "dummy.md",
                "--highlight-planner-view",
                "highlights_only",
            ],
        ):
            with self.assertRaises(SystemExit):
                parse_reference_args()


if __name__ == "__main__":
    unittest.main()
