from unittest import TestCase


class TestAuditorContracts(TestCase):
    def test_auditor_output_requires_stats(self):
        from review_pipeline.agent_contracts.auditor import AuditorOutput

        with self.assertRaises(Exception):
            AuditorOutput(
                ok=True,
                highlight_strategy={
                    "strategy_id": "hs",
                    "representation": "r1",
                    "source": "author_highlights",
                    "injection_mode": "planner_and_section_writer",
                },
                errors=[],
                warnings=[],
            )

    def test_auditor_output_accepts_thresholds_stats_and_details(self):
        from review_pipeline.agent_contracts.auditor import AuditorOutput

        output = AuditorOutput(
            ok=True,
            review_file="runs/dev_topic001/final/review_final.md",
            claim_citation_file="runs/dev_topic001/final/claim_citation_final.json",
            reference_registry="runs/dev_topic001/final/reference_registry_final.json",
            highlight_strategy={
                "strategy_id": "hs",
                "representation": "r1",
                "source": "author_highlights",
                "injection_mode": "planner_and_section_writer",
            },
            thresholds={
                "min_claim_level_citation_coverage": 0.9,
                "max_unsupported_claim_rate": 0.1,
            },
            stats={
                "total_claims": 1,
                "covered_claims": 1,
                "unsupported_claims": 0,
                "coverage": 1.0,
                "unsupported_rate": 0.0,
                "unknown_cited_paper_ids": 0,
                "strategy_mismatches": 0,
            },
            errors=[],
            warnings=[],
            details={
                "strategy_mismatches": [],
                "unknown_in_text_ids": [],
                "missing_registry_for_claim_ids": [],
                "claim_ids_missing_in_text": [],
            },
        )

        self.assertTrue(output.ok)
        self.assertEqual(output.stats.total_claims, 1)

    def test_auditor_output_accepts_structured_errors_warnings_and_detail_buckets(self):
        from review_pipeline.agent_contracts.auditor import AuditorOutput

        output = AuditorOutput(
            ok=False,
            review_file="runs/dev_topic001/final/review_final.md",
            claim_citation_file="runs/dev_topic001/final/claim_citation_final.json",
            reference_registry="runs/dev_topic001/final/reference_registry_final.json",
            highlight_strategy={
                "strategy_id": "hs",
                "representation": "r1",
                "source": "author_highlights",
                "injection_mode": "planner_and_section_writer",
            },
            thresholds={
                "min_claim_level_citation_coverage": 0.9,
                "max_unsupported_claim_rate": 0.1,
            },
            stats={
                "total_claims": 1,
                "covered_claims": 1,
                "unsupported_claims": 0,
                "coverage": 1.0,
                "unsupported_rate": 0.0,
                "unknown_cited_paper_ids": 0,
                "strategy_mismatches": 0,
            },
            errors=[
                {
                    "type": "citation_mismatch",
                    "description": "Mismatch.",
                    "location": {"claim_id": "c1"},
                }
            ],
            warnings=[
                {
                    "type": "coverage_threshold_warning",
                    "description": "Coverage is fine.",
                    "context": "stats.coverage = 1.0",
                }
            ],
            details={
                "strategy_mismatches": [],
                "unknown_in_text_ids": [],
                "missing_registry_for_claim_ids": [],
                "claim_ids_missing_in_text": [],
                "citation_mismatch_details": [{"claim_id": "c1"}],
            },
        )

        self.assertEqual(output.errors[0].type, "citation_mismatch")
        self.assertEqual(output.warnings[0].context, "stats.coverage = 1.0")

    def test_auditor_output_accepts_string_issue_location(self):
        from review_pipeline.agent_contracts.auditor import AuditorOutput

        output = AuditorOutput(
            ok=False,
            review_file="runs/dev_topic001/final/review_final.md",
            claim_citation_file="runs/dev_topic001/final/claim_citation_final.json",
            reference_registry="runs/dev_topic001/final/reference_registry_final.json",
            highlight_strategy={
                "strategy_id": "hs",
                "representation": "r1",
                "source": "author_highlights",
                "injection_mode": "planner_and_section_writer",
            },
            thresholds={
                "min_claim_level_citation_coverage": 0.9,
                "max_unsupported_claim_rate": 0.1,
            },
            stats={
                "total_claims": 1,
                "covered_claims": 1,
                "unsupported_claims": 0,
                "coverage": 1.0,
                "unsupported_rate": 0.0,
                "unknown_cited_paper_ids": 1,
                "strategy_mismatches": 0,
            },
            errors=[
                {
                    "type": "unknown_paper_id",
                    "description": "Unknown paper id.",
                    "location": "claim_citation",
                }
            ],
            warnings=[],
        )

        self.assertEqual(output.errors[0].location, "claim_citation")
