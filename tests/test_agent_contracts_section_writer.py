from unittest import TestCase


class TestSectionWriterContracts(TestCase):
    def test_section_draft_requires_markdown(self):
        from review_pipeline.agent_contracts.section_writer import SectionDraft

        with self.assertRaises(Exception):
            SectionDraft(
                section_id="sec_1",
                title="Comparison",
                used_paper_ids=["paper_001"],
            )

    def test_section_writer_output_accepts_section_drafts_and_claim_citation(self):
        from review_pipeline.agent_contracts.section_writer import SectionWriterOutput

        output = SectionWriterOutput(
            version=1,
            topic_id="topic_001",
            highlight_strategy={
                "strategy_id": "hs",
                "representation": "r1",
                "source": "author_highlights",
                "injection_mode": "planner_and_section_writer",
            },
            section_drafts=[
                {
                    "section_id": "sec_1",
                    "title": "Comparison",
                    "markdown": "Representative methods differ [@paper_001].",
                    "used_paper_ids": ["paper_001"],
                }
            ],
            claim_citation={
                "version": 1,
                "topic_id": "topic_001",
                "highlight_strategy": {
                    "strategy_id": "hs",
                    "representation": "r1",
                    "source": "author_highlights",
                    "injection_mode": "planner_and_section_writer",
                },
                "claims": [
                    {
                        "claim_id": "sec_1_claim_1",
                        "section_id": "sec_1",
                        "claim_text": "Representative methods differ.",
                        "cited_paper_ids": ["paper_001"],
                        "evidence_source": "mixed",
                        "status": "supported",
                    }
                ],
            },
        )

        self.assertEqual(output.version, 1)
        self.assertEqual(output.section_drafts[0].section_id, "sec_1")

    def test_section_writer_input_accepts_revision_request_and_previous_output(self):
        from review_pipeline.agent_contracts.section_writer import SectionWriterInput

        payload = SectionWriterInput(
            topic_id="topic_001",
            highlight_strategy={
                "strategy_id": "hs",
                "representation": "r1",
                "source": "author_highlights",
                "injection_mode": "planner_and_section_writer",
            },
            planner_outline={
                "version": 1,
                "topic_id": "topic_001",
                "generated_at_utc": "2026-01-01T00:00:00Z",
                "highlight_strategy": {
                    "strategy_id": "hs",
                    "representation": "r1",
                    "source": "author_highlights",
                    "injection_mode": "planner_and_section_writer",
                },
                "sections": [
                    {
                        "section_id": "future",
                        "title": "Future Directions",
                        "objective": "Summarize future directions",
                        "subsections": [],
                    }
                ],
                "coverage_plan": [{"section_id": "future", "paper_ids": ["paper_001"]}],
                "constraints": {
                    "target_words_min": 3000,
                    "target_words_max": 5000,
                    "required_sections": ["Future Directions"],
                },
            },
            comparison_matrix={
                "version": 1,
                "topic_id": "topic_001",
                "generated_at_utc": "2026-01-01T00:00:00Z",
                "highlight_strategy": {
                    "strategy_id": "hs",
                    "representation": "r1",
                    "source": "author_highlights",
                    "injection_mode": "planner_and_section_writer",
                },
                "section_matrices": [
                    {
                        "section_id": "future",
                        "dimensions": ["future_direction"],
                        "items": [],
                        "claim_bank": [],
                    }
                ],
                "evidence_bank": [],
            },
            reference_registry={
                "registry_version": 1,
                "source_papers_jsonl": "papers.jsonl",
                "count": 1,
                "ordered_paper_ids": ["paper_001"],
                "entries": {
                    "paper_001": {
                        "paper_id": "paper_001",
                        "citation_index": 1,
                        "citation_tag_numeric": "[1]",
                        "citation_tag_id": "[@paper_001]",
                        "reference_entry": "Paper 001.",
                        "title": "Paper 001",
                        "metadata": {},
                    }
                },
            },
            papers=[
                {
                    "paper_id": "paper_001",
                    "title": "Paper 001",
                    "abstract": "Abstract",
                    "reference_entry": "Paper 001.",
                }
            ],
            revision_request={
                "target": "grounding_repair",
                "instructions": "Only repair unsupported future claims.",
                "issues": [
                    {
                        "claim_id": "future_claim_1",
                        "problem": "supported claim is missing evidence_spans",
                    }
                ],
            },
            previous_output={
                "version": 1,
                "topic_id": "topic_001",
                "highlight_strategy": {
                    "strategy_id": "hs",
                    "representation": "r1",
                    "source": "author_highlights",
                    "injection_mode": "planner_and_section_writer",
                },
                "section_drafts": [
                    {
                        "section_id": "future",
                        "title": "Future Directions",
                        "markdown": "Future draft",
                        "used_paper_ids": ["paper_001"],
                    }
                ],
                "claim_citation": {
                    "version": 1,
                    "topic_id": "topic_001",
                    "highlight_strategy": {
                        "strategy_id": "hs",
                        "representation": "r1",
                        "source": "author_highlights",
                        "injection_mode": "planner_and_section_writer",
                    },
                    "claims": [
                        {
                            "claim_id": "future_claim_1",
                            "section_id": "future",
                            "claim_text": "Future claim",
                            "cited_paper_ids": ["paper_001"],
                            "evidence_spans": [],
                            "evidence_source": "abstract",
                            "status": "supported",
                        }
                    ],
                },
            },
        )

        self.assertEqual(payload.revision_request.target, "grounding_repair")
        self.assertEqual(payload.previous_output.section_drafts[0].section_id, "future")
        self.assertEqual(payload.comparison_matrix.section_matrices[0].section_id, "future")
