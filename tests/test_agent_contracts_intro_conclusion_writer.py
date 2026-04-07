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
                future_directions=["direction"],
                review_markdown="# Review",
                used_paper_ids=["paper_001"],
            )

    def test_intro_conclusion_output_accepts_complete_review_fields(self):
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
            intro_markdown="intro",
            conclusion_markdown="conclusion",
            future_directions=["direction"],
            review_markdown="# Review",
            used_paper_ids=["paper_001"],
        )

        self.assertEqual(output.review_title, "面向主题的自动综述")
        self.assertEqual(output.review_markdown, "# Review")
        self.assertEqual(output.used_paper_ids, ["paper_001"])
