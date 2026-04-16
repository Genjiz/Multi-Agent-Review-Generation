from __future__ import annotations

from typing import get_args, get_origin
from unittest import TestCase


def build_strategy() -> dict[str, str]:
    return {
        "strategy_id": "hs_r1_planner",
        "representation": "r1",
        "source": "author_highlights",
        "injection_mode": "planner_only",
    }


class TestHighlightRepresentationContracts(TestCase):
    def test_highlight_strategy_accepts_new_experiment_axes(self) -> None:
        from review_pipeline.agent_contracts.common import HighlightStrategy

        strategy = HighlightStrategy(**build_strategy())

        self.assertEqual(strategy.representation, "r1")
        self.assertEqual(strategy.source, "author_highlights")
        self.assertEqual(strategy.injection_mode, "planner_only")

    def test_agent_paper_context_excludes_raw_highlight_fields(self) -> None:
        from review_pipeline.agent_contracts.common import AgentPaperContext

        context = AgentPaperContext(
            paper_id="paper_001",
            title="Example",
            abstract="Abstract",
            metadata={"year": 2024},
            reference_entry="Example entry.",
            auto_highlights=["h1"],
            author_highlights=["h2"],
        )

        dumped = context.model_dump()
        self.assertEqual(dumped["paper_id"], "paper_001")
        self.assertNotIn("auto_highlights", dumped)
        self.assertNotIn("author_highlights", dumped)

    def test_highlight_payload_accepts_r5_claim_cards_with_evidence_refs(self) -> None:
        from review_pipeline.agent_contracts.common import HighlightPayload

        payload = HighlightPayload(
            topic_id="topic_001",
            representation="r5",
            source="author_highlights",
            schema_version="1",
            papers=[
                {
                    "paper_id": "paper_001",
                    "claim_cards": [
                        {
                            "claim_id": "paper_001_c1",
                            "claim_text": "Uses cross-modal attention to fuse text and image features.",
                            "claim_type": "technical_key",
                            "evidence_refs": [
                                {
                                    "source": "author_highlights",
                                    "ref": "author_highlights[0]",
                                    "text": "Uses cross-modal attention to fuse text and image features.",
                                },
                                {
                                    "source": "abstract",
                                    "ref": "abstract.sentences[2]",
                                    "text": "The method fuses text and image features with cross-modal attention.",
                                },
                            ],
                        }
                    ],
                }
            ],
        )

        self.assertEqual(payload.representation, "r5")
        self.assertEqual(payload.papers[0]["claim_cards"][0].claim_type, "technical_key")
        self.assertEqual(payload.papers[0]["claim_cards"][0].evidence_refs[0].source, "author_highlights")

    def test_agent_inputs_use_agent_paper_context_and_optional_highlight_fields(self) -> None:
        from review_pipeline.agent_contracts.auditor import AuditorInput
        from review_pipeline.agent_contracts.common import AgentPaperContext
        from review_pipeline.agent_contracts.comparator import ComparatorInput
        from review_pipeline.agent_contracts.intro_conclusion_writer import IntroConclusionWriterInput
        from review_pipeline.agent_contracts.planner import PlannerInput
        from review_pipeline.agent_contracts.review_editor import ReviewEditorInput
        from review_pipeline.agent_contracts.section_writer import SectionWriterInput

        for model_cls in (
            PlannerInput,
            ComparatorInput,
            SectionWriterInput,
            IntroConclusionWriterInput,
        ):
            self.assertIn("highlight_payload", model_cls.model_fields)
            self.assertFalse(model_cls.model_fields["highlight_payload"].is_required())
            self.assertNotIn("highlight_payload_meta", model_cls.model_fields)

        self.assertNotIn("highlight_payload", ReviewEditorInput.model_fields)
        self.assertNotIn("highlight_payload_meta", ReviewEditorInput.model_fields)

        for model_cls in (AuditorInput,):
            self.assertIn("highlight_payload", model_cls.model_fields)
            self.assertIn("highlight_payload_meta", model_cls.model_fields)
            self.assertFalse(model_cls.model_fields["highlight_payload"].is_required())
            self.assertFalse(model_cls.model_fields["highlight_payload_meta"].is_required())

        for model_cls in (PlannerInput, ComparatorInput, SectionWriterInput):
            annotation = model_cls.model_fields["papers"].annotation
            self.assertIs(get_origin(annotation), list)
            self.assertIs(get_args(annotation)[0], AgentPaperContext)
