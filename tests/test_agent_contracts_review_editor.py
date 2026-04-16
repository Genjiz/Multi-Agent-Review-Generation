from unittest import TestCase


class TestReviewEditorContracts(TestCase):
    def test_review_editor_input_uses_guardrail_views(self):
        from review_pipeline.agent_contracts.review_editor import ReviewEditorInput

        self.assertIn("review_markdown", ReviewEditorInput.model_fields)
        self.assertIn("review_structure", ReviewEditorInput.model_fields)
        self.assertIn("claim_guardrails", ReviewEditorInput.model_fields)
        self.assertIn("allowed_citation_ids", ReviewEditorInput.model_fields)
        self.assertNotIn("highlight_payload", ReviewEditorInput.model_fields)
        self.assertNotIn("highlight_payload_meta", ReviewEditorInput.model_fields)
        self.assertNotIn("planner_outline", ReviewEditorInput.model_fields)
        self.assertNotIn("section_drafts", ReviewEditorInput.model_fields)
        self.assertNotIn("claim_citation", ReviewEditorInput.model_fields)
        self.assertNotIn("reference_registry", ReviewEditorInput.model_fields)

    def test_review_editor_output_stays_minimal(self):
        from review_pipeline.agent_contracts.review_editor import ReviewEditorOutput

        output = ReviewEditorOutput(
            version=1,
            topic_id="topic_001",
            highlight_strategy={
                "strategy_id": "hs",
                "representation": "r1",
                "source": "author_highlights",
                "injection_mode": "planner_and_section_writer",
            },
            edited_review_markdown="# Review",
            edit_notes=["统一术语"],
        )

        self.assertEqual(output.edited_review_markdown, "# Review")
        self.assertEqual(output.edit_notes, ["统一术语"])
