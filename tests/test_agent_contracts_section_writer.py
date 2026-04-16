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

    def test_section_writer_section_input_uses_explicit_section_views(self):
        from review_pipeline.agent_contracts.section_writer import SectionWriterSectionInput

        payload = SectionWriterSectionInput(
            topic_id="topic_001",
            highlight_strategy={
                "strategy_id": "hs",
                "representation": "r1",
                "source": "author_highlights",
                "injection_mode": "planner_and_section_writer",
            },
            section_task={
                "section_id": "future",
                "title": "Future Directions",
                "objective": "Summarize future directions",
                "subsections": [],
                "planned_paper_ids": ["paper_001"],
            },
            section_matrix={
                "section_id": "future",
                "dimensions": ["future_direction"],
                "items": [],
                "claim_bank": [],
            },
            section_claim_seed=[
                {
                    "claim_id": "future_seed_1",
                    "section_id": "future",
                    "claim_text": "Future work remains open.",
                    "cited_paper_ids": ["paper_001"],
                    "evidence_spans": ["Abstract"],
                    "support_level": "medium",
                    "status": "supported",
                    "evidence_source": "abstract",
                }
            ],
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
            previous_section_output={
                "section_draft": {
                    "section_id": "future",
                    "title": "Future Directions",
                    "markdown": "Future draft",
                    "used_paper_ids": ["paper_001"],
                },
                "section_claim_trace": {
                    "version": 1,
                    "topic_id": "topic_001",
                    "section_id": "future",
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
                            "source_claim_ids": ["future_seed_1"],
                            "cited_paper_ids": ["paper_001"],
                            "evidence_spans": [],
                            "support_level": "medium",
                            "status": "supported",
                            "evidence_source": "abstract",
                        }
                    ],
                },
            },
        )

        self.assertEqual(payload.section_task.section_id, "future")
        self.assertEqual(payload.section_matrix.section_id, "future")
        self.assertEqual(payload.section_claim_seed[0].claim_id, "future_seed_1")
        self.assertEqual(payload.previous_section_output.section_draft.section_id, "future")

    def test_section_writer_section_output_uses_single_draft_and_trace(self):
        from review_pipeline.agent_contracts.section_writer import SectionWriterSectionOutput

        output = SectionWriterSectionOutput(
            section_draft={
                "section_id": "sec_1",
                "title": "Comparison",
                "markdown": "Representative methods differ [@paper_001].",
                "used_paper_ids": ["paper_001"],
            },
            section_claim_trace={
                "version": 1,
                "topic_id": "topic_001",
                "section_id": "sec_1",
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
                        "source_claim_ids": ["sec_1_seed_1"],
                        "cited_paper_ids": ["paper_001"],
                        "evidence_source": "mixed",
                        "status": "supported",
                    }
                ],
            },
        )

        self.assertEqual(output.section_draft.section_id, "sec_1")
        self.assertEqual(output.section_claim_trace.claims[0].claim_id, "sec_1_claim_1")

    def test_section_writer_stage_output_remains_explicitly_separate(self):
        from review_pipeline.agent_contracts.section_writer import SectionWriterOutput, SectionWriterStageOutput

        self.assertIsNot(SectionWriterStageOutput, SectionWriterOutput)

        output = SectionWriterStageOutput(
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
