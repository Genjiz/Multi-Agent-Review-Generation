from __future__ import annotations

import unittest

from review_pipeline.validation.claim_citation import build_expected_strategy, compare_strategy, normalize_claim_payload
from scripts.validate_claim_citation import _build_expected_strategy, _compare_strategy, _normalize_claim_payload


class _Args:
    strategy_id = "hs_rb_paw_v1"
    highlight_representation = "raw_bullets"
    highlight_source = "auto_highlights"
    highlight_injection_mode = "planner_and_writer"
    highlight_planner_view = "abstract_plus_highlights"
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
        self.assertEqual(len(mismatches), 5)


if __name__ == "__main__":
    unittest.main()
