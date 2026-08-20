from __future__ import annotations

import unittest
from copy import deepcopy

from pydantic import ValidationError

from methods.generation.proposed.controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.contracts.evidence_verifier import (
    EvidenceVerifierInitialInput,
    EvidenceVerifierInitialOutput,
    EvidenceVerifierRecheckInput,
    EvidenceVerifierRecheckOutput,
    derive_verification_report,
    validate_evidence_verifier_initial_handoff,
    validate_evidence_verifier_recheck_handoff,
)
from methods.generation.proposed.controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.contracts.fulltext_revision import (
    RevisionIssueResponse,
)
from tests.support.proposed_fixture import valid_responses


def valid_review_document() -> dict[str, object]:
    response = valid_responses()["fulltext_coordinator_initial"]
    assert isinstance(response, dict)
    document = response["review_document"]
    assert isinstance(document, dict)
    return deepcopy(document)


def valid_evidence_papers() -> list[dict[str, object]]:
    return [
        {
            "paper_id": f"paper_{index:03d}",
            "title": f"论文{index}",
            "abstract": f"摘要{index}提供可核验的研究证据。",
            "year": 2025 - index,
            "source_highlights": [
                {"highlight_id": "H001", "text": f"亮点{index}"}
            ],
        }
        for index in range(1, 4)
    ]


def valid_initial_input() -> dict[str, object]:
    controls = valid_responses()["comparator_control"]
    assert isinstance(controls, list)
    return {
        "topic_id": "topic_001",
        "topic_title": "测试主题",
        "review_scope": {
            "topic_scope": "测试主题的研究范围",
            "narrative_spine": "从总体格局推进到跨主题综合和研究空白",
        },
        "review_document": valid_review_document(),
        "evidence_papers": valid_evidence_papers(),
        "highlight_controls": [
            {
                "topic_id": "topic_001",
                "subtheme_id": f"ST{index:02d}",
                **deepcopy(control),
            }
            for index, control in enumerate(controls, start=1)
        ],
    }


def valid_issue() -> dict[str, object]:
    return {
        "issue_type": "overgeneralization",
        "section_id": "landscape",
        "target_text": "现有研究形成三个相互关联的方向。[@paper_001]",
        "evidence_paper_ids": ["paper_001"],
        "evidence_highlight_refs": [],
        "rationale": "现有证据只能支持局部关联，不能支持完整总体判断。",
    }


class EvidenceVerifierContractTests(unittest.TestCase):
    def test_initial_input_is_strict_and_contains_only_included_evidence(self) -> None:
        model = EvidenceVerifierInitialInput.model_validate(valid_initial_input())
        dumped = model.model_dump(mode="json")

        self.assertEqual(len(dumped["evidence_papers"]), 3)
        self.assertEqual(len(dumped["highlight_controls"]), 3)
        serialized = str(dumped)
        for forbidden in (
            "reference_entry",
            "journal",
            "keywords",
            "comparison_findings",
            "claims",
            "paper_assignments",
            "allowed_citation_ids",
        ):
            self.assertNotIn(forbidden, serialized)

        invalid = valid_initial_input()
        invalid["evidence_papers"][0]["reference_entry"] = "冗余参考文献"
        with self.assertRaises(ValidationError):
            EvidenceVerifierInitialInput.model_validate(invalid)

    def test_initial_output_is_minimal_and_allows_no_issues(self) -> None:
        passed = EvidenceVerifierInitialOutput.model_validate(
            {"topic_id": "topic_001", "issues": []}
        )
        self.assertEqual(passed.issues, [])

        issue_output = EvidenceVerifierInitialOutput.model_validate(
            {"topic_id": "topic_001", "issues": [valid_issue()]}
        )
        dumped = issue_output.model_dump(mode="json")
        self.assertNotIn("verdict", dumped)
        self.assertNotIn("severity", str(dumped))
        self.assertNotIn("recommended_action", str(dumped))
        self.assertNotIn("issue_id", str(dumped))

    def test_evidence_issue_requires_exact_location_and_valid_paper_ids(self) -> None:
        verifier_input = EvidenceVerifierInitialInput.model_validate(valid_initial_input())
        valid_output = EvidenceVerifierInitialOutput.model_validate(
            {"topic_id": "topic_001", "issues": [valid_issue()]}
        )
        validate_evidence_verifier_initial_handoff(verifier_input, valid_output)

        for field, value, error in (
            ("section_id", "unknown_section", "section_id"),
            ("target_text", "并不存在于正文中的句子。", "逐字子串"),
            ("evidence_paper_ids", ["missing_id"], "论文"),
        ):
            with self.subTest(field=field):
                invalid = valid_issue()
                invalid[field] = value
                output = EvidenceVerifierInitialOutput.model_validate(
                    {"topic_id": "topic_001", "issues": [invalid]}
                )
                with self.assertRaisesRegex(ValueError, error):
                    validate_evidence_verifier_initial_handoff(
                        verifier_input,
                        output,
                    )

    def test_evidence_papers_are_conditional_on_issue_type(self) -> None:
        required = valid_issue()
        required["evidence_paper_ids"] = []
        with self.assertRaises(ValidationError):
            EvidenceVerifierInitialOutput.model_validate(
                {"topic_id": "topic_001", "issues": [required]}
            )

        scope_issue = {
            "issue_type": "scope_deviation",
            "section_id": "conclusion",
            "target_text": "全文围绕既定主线形成了综合结论。",
            "evidence_paper_ids": [],
            "evidence_highlight_refs": [],
            "rationale": "该结论偏离既定主题范围。",
        }
        EvidenceVerifierInitialOutput.model_validate(
            {"topic_id": "topic_001", "issues": [scope_issue]}
        )

    def test_b_and_c_permission_issues_require_matching_highlight_classes(self) -> None:
        verifier_input = EvidenceVerifierInitialInput.model_validate(
            valid_initial_input()
        )
        b_issue = valid_issue()
        b_issue["issue_type"] = "b_highlight_overreach"
        b_issue["evidence_paper_ids"] = ["paper_002"]
        b_issue["evidence_highlight_refs"] = [
            {
                "paper_id": "paper_002",
                "highlight_id": "H001",
                "subtheme_id": "ST01",
            }
        ]
        b_output = EvidenceVerifierInitialOutput.model_validate(
            {"topic_id": "topic_001", "issues": [b_issue]}
        )
        validate_evidence_verifier_initial_handoff(verifier_input, b_output)

        wrong_class = deepcopy(b_issue)
        wrong_class["evidence_paper_ids"] = ["paper_001"]
        wrong_class["evidence_highlight_refs"][0]["paper_id"] = "paper_001"
        with self.assertRaisesRegex(ValueError, "B 类"):
            validate_evidence_verifier_initial_handoff(
                verifier_input,
                EvidenceVerifierInitialOutput.model_validate(
                    {"topic_id": "topic_001", "issues": [wrong_class]}
                ),
            )

    def test_report_ids_are_derived_in_output_order(self) -> None:
        second = valid_issue()
        second["issue_type"] = "misattribution"
        report = derive_verification_report(
            EvidenceVerifierInitialOutput.model_validate(
                {"topic_id": "topic_001", "issues": [valid_issue(), second]}
            )
        )

        self.assertEqual(
            [issue.issue_id for issue in report.issues],
            ["ISSUE_001", "ISSUE_002"],
        )

    def test_recheck_must_cover_previous_issue_ids_once(self) -> None:
        initial_input = EvidenceVerifierInitialInput.model_validate(
            valid_initial_input()
        )
        initial_output = EvidenceVerifierInitialOutput.model_validate(
            {"topic_id": "topic_001", "issues": [valid_issue()]}
        )
        report = derive_verification_report(initial_output)
        issue_responses = [
            RevisionIssueResponse.model_validate(
                {
                    "issue_id": "ISSUE_001",
                    "status": "addressed",
                    "explanation": "已降低表述强度。",
                }
            )
        ]
        recheck_input = EvidenceVerifierRecheckInput.model_validate(
            {
                "topic_id": "topic_001",
                "topic_title": "测试主题",
                "review_scope": initial_input.review_scope.model_dump(mode="json"),
                "review_document": initial_input.review_document.model_dump(mode="json"),
                "verification_report": report.model_dump(mode="json"),
                "issue_responses": [
                    response.model_dump(mode="json") for response in issue_responses
                ],
                "evidence_papers": valid_evidence_papers(),
                "highlight_controls": deepcopy(
                    valid_initial_input()["highlight_controls"]
                ),
            }
        )
        invalid_input = deepcopy(recheck_input.model_dump(mode="json"))
        invalid_input["issue_responses"][0]["issue_id"] = "ISSUE_999"
        with self.assertRaises(ValidationError):
            EvidenceVerifierRecheckInput.model_validate(invalid_input)

        valid_recheck = EvidenceVerifierRecheckOutput.model_validate(
            {
                "topic_id": "topic_001",
                "issue_reviews": [
                    {
                        "issue_id": "ISSUE_001",
                        "status": "resolved",
                        "rationale": "原表述已经得到收缩。",
                    }
                ],
                "new_issues": [],
            }
        )
        validate_evidence_verifier_recheck_handoff(recheck_input, valid_recheck)

        invalid = deepcopy(valid_recheck.model_dump(mode="json"))
        invalid["issue_reviews"] = []
        with self.assertRaisesRegex(ValueError, "issue_id"):
            validate_evidence_verifier_recheck_handoff(
                recheck_input,
                EvidenceVerifierRecheckOutput.model_validate(invalid),
            )


if __name__ == "__main__":
    unittest.main()
