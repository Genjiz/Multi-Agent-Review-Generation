from __future__ import annotations

import unittest
from copy import deepcopy

from pydantic import ValidationError

from methods.generation.proposed.controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.contracts.evidence_verifier import (
    EvidenceVerifierInitialOutput,
    derive_verification_report,
)
from methods.generation.proposed.controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.contracts.fulltext_revision import (
    FulltextCoordinatorRevisionInput,
    FulltextCoordinatorRevisionOutput,
    validate_fulltext_coordinator_revision_handoff,
)
from methods.generation.proposed.controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.contracts.planner import (
    PlannerOutput,
)
from tests.generation.proposed.controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.test_evidence_verifier_contract import (
    valid_evidence_papers,
    valid_issue,
    valid_review_document,
)
from tests.support.proposed_fixture import valid_responses


def valid_revision_input() -> dict[str, object]:
    planner = valid_responses()["planner"]
    assert isinstance(planner, dict)
    outline = planner["outline"]
    assert isinstance(outline, dict)
    report = derive_verification_report(
        EvidenceVerifierInitialOutput.model_validate(
            {"topic_id": "topic_001", "issues": [valid_issue()]}
        )
    )
    return {
        "topic_id": "topic_001",
        "planning_context": {
            "topic_scope": planner["topic_scope"],
            "organizing_logic": planner["organizing_logic"],
            "narrative_spine": planner["narrative_spine"],
            "landscape": outline["landscape"],
            "cross_theme_synthesis": outline["cross_theme_synthesis"],
            "gaps_and_future": outline["gaps_and_future"],
        },
        "current_review_document": valid_review_document(),
        "verification_report": report.model_dump(mode="json"),
        "evidence_papers": [valid_evidence_papers()[0]],
    }


def valid_revision_output() -> dict[str, object]:
    return {
        "topic_id": "topic_001",
        "revised_review_document": valid_review_document(),
        "issue_responses": [
            {
                "issue_id": "ISSUE_001",
                "status": "addressed",
                "explanation": "已根据问题降低总体判断的表述强度。",
            }
        ],
    }


class FulltextRevisionContractTests(unittest.TestCase):
    def test_revision_input_and_output_are_strict_and_minimal(self) -> None:
        revision_input = FulltextCoordinatorRevisionInput.model_validate(
            valid_revision_input()
        )
        revision_output = FulltextCoordinatorRevisionOutput.model_validate(
            valid_revision_output()
        )

        self.assertEqual(len(revision_input.evidence_papers), 1)
        self.assertEqual(revision_output.issue_responses[0].status, "addressed")
        invalid = valid_revision_output()
        invalid["edit_notes"] = []
        with self.assertRaises(ValidationError):
            FulltextCoordinatorRevisionOutput.model_validate(invalid)

    def test_revision_may_decline_an_unsafe_change(self) -> None:
        output = valid_revision_output()
        output["issue_responses"][0]["status"] = "not_addressed"
        output["issue_responses"][0]["explanation"] = (
            "该建议与现有证据冲突，因此保留原文并交由复核记录。"
        )
        model = FulltextCoordinatorRevisionOutput.model_validate(output)
        self.assertEqual(model.issue_responses[0].status, "not_addressed")

    def test_revision_input_evidence_must_exactly_match_report(self) -> None:
        missing = valid_revision_input()
        missing["evidence_papers"] = []
        with self.assertRaises(ValidationError):
            FulltextCoordinatorRevisionInput.model_validate(missing)

        extra = valid_revision_input()
        extra["evidence_papers"].append(valid_evidence_papers()[1])
        with self.assertRaises(ValidationError):
            FulltextCoordinatorRevisionInput.model_validate(extra)

    def test_revision_handoff_preserves_structure_citations_and_issue_ids(self) -> None:
        planner = PlannerOutput.model_validate(valid_responses()["planner"])
        revision_input = FulltextCoordinatorRevisionInput.model_validate(
            valid_revision_input()
        )
        output = FulltextCoordinatorRevisionOutput.model_validate(
            valid_revision_output()
        )
        validate_fulltext_coordinator_revision_handoff(
            planner,
            revision_input,
            output,
        )

        invalid_id = valid_revision_output()
        invalid_id["issue_responses"][0]["issue_id"] = "ISSUE_999"
        with self.assertRaisesRegex(ValueError, "issue_id"):
            validate_fulltext_coordinator_revision_handoff(
                planner,
                revision_input,
                FulltextCoordinatorRevisionOutput.model_validate(invalid_id),
            )

        lost_citation = valid_revision_output()
        lost_citation["revised_review_document"]["subtheme_sections"][0][
            "markdown"
        ] = "修订后错误地删除了该子主题的原有论文引用。"
        validate_fulltext_coordinator_revision_handoff(
            planner,
            revision_input,
            FulltextCoordinatorRevisionOutput.model_validate(lost_citation),
        )

        reordered = valid_revision_output()
        reordered["revised_review_document"]["subtheme_sections"].reverse()
        with self.assertRaisesRegex(ValueError, "顺序"):
            validate_fulltext_coordinator_revision_handoff(
                planner,
                revision_input,
                FulltextCoordinatorRevisionOutput.model_validate(reordered),
            )


if __name__ == "__main__":
    unittest.main()
