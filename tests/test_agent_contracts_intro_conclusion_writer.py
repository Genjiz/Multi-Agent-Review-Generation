from unittest import TestCase


class TestIntroConclusionWriterContracts(TestCase):
    def test_intro_conclusion_output_requires_review_title(self):
        from review_pipeline.agent_contracts.intro_conclusion_writer import IntroConclusionWriterOutput

        with self.assertRaises(Exception):
            IntroConclusionWriterOutput(
                version=1,
                topic_id="topic_001",
                highlight_strategy={
                    "strategy_id": "hs",
                    "representation": "r1",
                    "source": "author_highlights",
                    "injection_mode": "planner_and_section_writer",
                },
                intro_markdown="intro",
                conclusion_markdown="conclusion",
                global_storyline={
                    "scope_statement": "scope",
                    "organizing_principle": "principle",
                    "major_takeaways": ["takeaway"],
                    "open_tensions": ["tension"],
                },
                intro_conclusion_claim_links=[],
                used_paper_ids=["paper_001"],
            )

    def test_intro_conclusion_input_uses_storyline_seed_and_body_sections(self):
        from review_pipeline.agent_contracts.intro_conclusion_writer import IntroConclusionWriterInput

        self.assertIn("storyline_seed", IntroConclusionWriterInput.model_fields)
        self.assertIn("body_sections", IntroConclusionWriterInput.model_fields)
        self.assertIn("reference_registry", IntroConclusionWriterInput.model_fields)
        self.assertNotIn("planner_outline", IntroConclusionWriterInput.model_fields)
        self.assertNotIn("section_drafts", IntroConclusionWriterInput.model_fields)
        self.assertNotIn("claim_citation", IntroConclusionWriterInput.model_fields)

    def test_intro_conclusion_output_accepts_storyline_and_claim_links(self):
        from review_pipeline.agent_contracts.intro_conclusion_writer import IntroConclusionWriterOutput

        output = IntroConclusionWriterOutput(
            version=1,
            topic_id="topic_001",
            highlight_strategy={
                "strategy_id": "hs",
                "representation": "r1",
                "source": "author_highlights",
                "injection_mode": "planner_and_section_writer",
            },
            review_title="面向主题的自动综述",
            global_storyline={
                "scope_statement": "scope",
                "organizing_principle": "principle",
                "major_takeaways": ["takeaway"],
                "open_tensions": ["tension"],
            },
            intro_markdown="intro",
            conclusion_markdown="conclusion",
            intro_conclusion_claim_links=[
                {
                    "link_id": "link_001",
                    "location": "intro",
                    "claim_text": "summary claim",
                    "source_claim_ids": ["claim_001"],
                }
            ],
            used_paper_ids=["paper_001"],
        )

        self.assertEqual(output.review_title, "面向主题的自动综述")
        self.assertEqual(output.global_storyline.scope_statement, "scope")
        self.assertEqual(output.intro_conclusion_claim_links[0].location, "intro")
        self.assertEqual(output.used_paper_ids, ["paper_001"])
        self.assertNotIn("future_directions", output.model_dump())
        self.assertNotIn("review_markdown", output.model_dump())
