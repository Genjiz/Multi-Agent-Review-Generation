"""证据核验智能体首次核验、报告派生和简化复核合同。"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from .fulltext_coordinator import ReviewDocument
from .highlight_control import HighlightControlSubthemeResult, SourceHighlight
from .planner import NonEmptyStr, StrictModel


EvidenceIssueType = Literal[
    "unsupported_claim",
    "overgeneralization",
    "misattribution",
    "source_contradiction",
    "scope_deviation",
    "internal_contradiction",
    "b_highlight_overreach",
    "c_highlight_reintroduction",
]
_PAPER_EVIDENCE_REQUIRED_TYPES = {
    "unsupported_claim",
    "overgeneralization",
    "misattribution",
    "source_contradiction",
    "b_highlight_overreach",
    "c_highlight_reintroduction",
}
_HIGHLIGHT_REF_REQUIRED_TYPES = {
    "b_highlight_overreach",
    "c_highlight_reintroduction",
}


class EvidenceReviewScope(StrictModel):
    """核验全文主题边界所需的最小规划上下文。"""

    topic_scope: NonEmptyStr
    narrative_spine: NonEmptyStr


class EvidencePaper(StrictModel):
    """一篇 Planner included 论文的精简原始证据。"""

    paper_id: NonEmptyStr
    title: NonEmptyStr
    abstract: NonEmptyStr
    year: int
    source_highlights: list[SourceHighlight] = Field(min_length=1)

    @model_validator(mode="after")
    def highlight_ids_are_unique(self) -> EvidencePaper:
        highlight_ids = [item.highlight_id for item in self.source_highlights]
        if len(highlight_ids) != len(set(highlight_ids)):
            raise ValueError(
                f"证据论文 {self.paper_id} 包含重复 highlight_id"
            )
        return self


class EvidenceVerifierInitialInput(StrictModel):
    """首次全文证据核验的最小充分输入。"""

    topic_id: NonEmptyStr
    topic_title: NonEmptyStr
    review_scope: EvidenceReviewScope
    review_document: ReviewDocument
    evidence_papers: list[EvidencePaper] = Field(min_length=1)
    highlight_controls: list[HighlightControlSubthemeResult] = Field(
        min_length=3,
        max_length=5,
    )

    @model_validator(mode="after")
    def paper_ids_are_unique(self) -> EvidenceVerifierInitialInput:
        paper_ids = [paper.paper_id for paper in self.evidence_papers]
        if len(paper_ids) != len(set(paper_ids)):
            raise ValueError("证据核验输入包含重复 paper_id")
        subtheme_ids = [item.subtheme_id for item in self.highlight_controls]
        if len(subtheme_ids) != len(set(subtheme_ids)):
            raise ValueError("证据核验输入包含重复亮点控制 subtheme_id")
        _validate_control_references(self.evidence_papers, self.highlight_controls)
        return self


class EvidenceHighlightRef(StrictModel):
    """证据问题引用的一条子主题级亮点分类。"""

    paper_id: NonEmptyStr
    highlight_id: NonEmptyStr
    subtheme_id: NonEmptyStr


class EvidenceIssueDraft(StrictModel):
    """模型定位的一条实质性证据问题。"""

    issue_type: EvidenceIssueType
    section_id: NonEmptyStr
    target_text: NonEmptyStr
    evidence_paper_ids: list[NonEmptyStr] = Field(max_length=50)
    evidence_highlight_refs: list[EvidenceHighlightRef] = Field(max_length=50)
    rationale: NonEmptyStr

    @model_validator(mode="after")
    def evidence_ids_match_issue_type(self) -> EvidenceIssueDraft:
        if len(self.evidence_paper_ids) != len(set(self.evidence_paper_ids)):
            raise ValueError("evidence_paper_ids 不得重复")
        if (
            self.issue_type in _PAPER_EVIDENCE_REQUIRED_TYPES
            and not self.evidence_paper_ids
        ):
            raise ValueError(f"{self.issue_type} 必须关联至少一篇证据论文")
        highlight_identities = [
            (item.subtheme_id, item.paper_id, item.highlight_id)
            for item in self.evidence_highlight_refs
        ]
        if len(highlight_identities) != len(set(highlight_identities)):
            raise ValueError("evidence_highlight_refs 不得重复")
        if (
            self.issue_type in _HIGHLIGHT_REF_REQUIRED_TYPES
            and not self.evidence_highlight_refs
        ):
            raise ValueError(f"{self.issue_type} 必须关联至少一条受控亮点")
        unknown_papers = sorted(
            {item.paper_id for item in self.evidence_highlight_refs}
            - set(self.evidence_paper_ids)
        )
        if unknown_papers:
            raise ValueError(
                "亮点引用的论文必须同时出现在 evidence_paper_ids："
                f"{unknown_papers}"
            )
        return self


class EvidenceVerifierInitialOutput(StrictModel):
    """首次核验的严格最小输出；空问题列表即通过。"""

    topic_id: NonEmptyStr
    issues: list[EvidenceIssueDraft] = Field(max_length=10)


class EvidenceIssue(EvidenceIssueDraft):
    """由工作流补齐稳定问题编号后的核验问题。"""

    issue_id: NonEmptyStr


class EvidenceVerificationReport(StrictModel):
    """供受约束修订消费的稳定核验报告。"""

    topic_id: NonEmptyStr
    issues: list[EvidenceIssue] = Field(max_length=10)


class RevisionIssueResponse(StrictModel):
    """全文统筹对一条核验问题的处理声明。"""

    issue_id: NonEmptyStr
    status: Literal["addressed", "not_addressed"]
    explanation: NonEmptyStr


class EvidenceVerifierRecheckInput(StrictModel):
    """单轮修订后的简化复核输入。"""

    topic_id: NonEmptyStr
    topic_title: NonEmptyStr
    review_scope: EvidenceReviewScope
    review_document: ReviewDocument
    verification_report: EvidenceVerificationReport
    issue_responses: list[RevisionIssueResponse] = Field(min_length=1, max_length=10)
    evidence_papers: list[EvidencePaper] = Field(min_length=1)
    highlight_controls: list[HighlightControlSubthemeResult] = Field(
        min_length=3,
        max_length=5,
    )

    @model_validator(mode="after")
    def collections_are_unique(self) -> EvidenceVerifierRecheckInput:
        paper_ids = [paper.paper_id for paper in self.evidence_papers]
        if len(paper_ids) != len(set(paper_ids)):
            raise ValueError("证据复核输入包含重复 paper_id")
        _validate_control_references(self.evidence_papers, self.highlight_controls)
        response_ids = [response.issue_id for response in self.issue_responses]
        if len(response_ids) != len(set(response_ids)):
            raise ValueError("证据复核输入包含重复 issue_id")
        if self.verification_report.topic_id != self.topic_id:
            raise ValueError("证据复核输入的核验报告 topic_id 不一致")
        expected_ids = [
            issue.issue_id for issue in self.verification_report.issues
        ]
        if not expected_ids:
            raise ValueError("证据复核输入必须包含至少一条原核验问题")
        if response_ids != expected_ids:
            raise ValueError(
                "证据复核输入的 issue_responses 与核验报告不一致"
            )
        return self


class EvidenceIssueReview(StrictModel):
    """简化复核对原问题的最终判断。"""

    issue_id: NonEmptyStr
    status: Literal["resolved", "unresolved"]
    rationale: NonEmptyStr


class EvidenceVerifierRecheckOutput(StrictModel):
    """简化复核的最终问题状态。"""

    topic_id: NonEmptyStr
    issue_reviews: list[EvidenceIssueReview] = Field(max_length=10)
    new_issues: list[EvidenceIssueDraft] = Field(max_length=3)

    @model_validator(mode="after")
    def issue_review_ids_are_unique(self) -> EvidenceVerifierRecheckOutput:
        issue_ids = [review.issue_id for review in self.issue_reviews]
        if len(issue_ids) != len(set(issue_ids)):
            raise ValueError("简化复核输出包含重复 issue_id")
        return self


def derive_verification_report(
    output: EvidenceVerifierInitialOutput,
) -> EvidenceVerificationReport:
    """按模型输出顺序确定性派生稳定问题编号。"""

    return EvidenceVerificationReport.model_validate(
        {
            "topic_id": output.topic_id,
            "issues": [
                {
                    "issue_id": f"ISSUE_{index:03d}",
                    **issue.model_dump(mode="json"),
                }
                for index, issue in enumerate(output.issues, start=1)
            ],
        }
    )


def validate_evidence_verifier_initial_handoff(
    verifier_input: EvidenceVerifierInitialInput,
    verifier_output: EvidenceVerifierInitialOutput,
) -> None:
    """校验首次核验问题可定位且只关联输入论文。"""

    if verifier_output.topic_id != verifier_input.topic_id:
        raise ValueError("证据核验输出 topic_id 与输入不一致")
    _validate_issue_drafts(
        verifier_input.review_document,
        verifier_input.evidence_papers,
        verifier_input.highlight_controls,
        verifier_output.issues,
    )


def validate_evidence_verifier_recheck_handoff(
    verifier_input: EvidenceVerifierRecheckInput,
    verifier_output: EvidenceVerifierRecheckOutput,
) -> None:
    """校验简化复核完整覆盖原问题且新问题可定位。"""

    if verifier_output.topic_id != verifier_input.topic_id:
        raise ValueError("证据复核输出 topic_id 与输入不一致")
    expected_ids = [
        issue.issue_id for issue in verifier_input.verification_report.issues
    ]
    actual_ids = [review.issue_id for review in verifier_output.issue_reviews]
    if actual_ids != expected_ids:
        raise ValueError(
            "证据复核 issue_id 集合或顺序与原报告不一致："
            f"{actual_ids} != {expected_ids}"
        )
    _validate_issue_drafts(
        verifier_input.review_document,
        verifier_input.evidence_papers,
        verifier_input.highlight_controls,
        verifier_output.new_issues,
    )


def review_document_sections(document: ReviewDocument) -> dict[str, str]:
    """把结构化全文转换为核验使用的稳定章节映射。"""

    sections = {
        "intro": document.intro_markdown,
        "landscape": document.landscape_markdown,
        "cross_theme_synthesis": document.cross_theme_synthesis_markdown,
        "gaps_and_future": document.gaps_and_future_markdown,
        "conclusion": document.conclusion_markdown,
    }
    sections.update(
        {section.subtheme_id: section.markdown for section in document.subtheme_sections}
    )
    return sections


def _validate_issue_drafts(
    document: ReviewDocument,
    evidence_papers: list[EvidencePaper],
    highlight_controls: list[HighlightControlSubthemeResult],
    issues: list[EvidenceIssueDraft],
) -> None:
    sections = review_document_sections(document)
    evidence_ids = {paper.paper_id for paper in evidence_papers}
    control_classes = {
        (control.subtheme_id, item.paper_id, item.highlight_id): item.classification
        for control in highlight_controls
        for item in control.classifications
    }
    seen: set[tuple[str, str, str]] = set()
    for index, issue in enumerate(issues, start=1):
        section = sections.get(issue.section_id)
        if section is None:
            raise ValueError(
                f"证据问题 {index} 使用未知 section_id：{issue.section_id}"
            )
        if issue.target_text not in section:
            raise ValueError(
                f"证据问题 {index} 的 target_text 不是对应章节的逐字子串"
            )
        unknown_ids = sorted(set(issue.evidence_paper_ids) - evidence_ids)
        if unknown_ids:
            raise ValueError(
                f"证据问题 {index} 关联当前输入之外的论文：{unknown_ids}"
            )
        for highlight_ref in issue.evidence_highlight_refs:
            identity = (
                highlight_ref.subtheme_id,
                highlight_ref.paper_id,
                highlight_ref.highlight_id,
            )
            classification = control_classes.get(identity)
            if classification is None:
                raise ValueError(
                    f"证据问题 {index} 关联未知受控亮点：{identity}"
                )
            if issue.issue_type == "b_highlight_overreach" and classification != "B":
                raise ValueError(
                    f"证据问题 {index} 的 B 类越级引用了 {classification} 类亮点"
                )
            if (
                issue.issue_type == "c_highlight_reintroduction"
                and classification != "C"
            ):
                raise ValueError(
                    f"证据问题 {index} 的 C 类重现引用了 {classification} 类亮点"
                )
        identity = (issue.section_id, issue.target_text, issue.issue_type)
        if identity in seen:
            raise ValueError(f"证据问题 {index} 与前序问题重复")
        seen.add(identity)


def _validate_control_references(
    evidence_papers: list[EvidencePaper],
    highlight_controls: list[HighlightControlSubthemeResult],
) -> None:
    source_identities = {
        (paper.paper_id, highlight.highlight_id)
        for paper in evidence_papers
        for highlight in paper.source_highlights
    }
    unknown = sorted(
        {
            (item.paper_id, item.highlight_id)
            for control in highlight_controls
            for item in control.classifications
        }
        - source_identities
    )
    if unknown:
        raise ValueError(f"亮点控制记录引用未知证据论文亮点：{unknown}")


__all__ = [
    "EvidenceIssue",
    "EvidenceIssueDraft",
    "EvidenceIssueReview",
    "EvidenceHighlightRef",
    "EvidencePaper",
    "EvidenceReviewScope",
    "EvidenceVerificationReport",
    "EvidenceVerifierInitialInput",
    "EvidenceVerifierInitialOutput",
    "EvidenceVerifierRecheckInput",
    "EvidenceVerifierRecheckOutput",
    "RevisionIssueResponse",
    "derive_verification_report",
    "review_document_sections",
    "validate_evidence_verifier_initial_handoff",
    "validate_evidence_verifier_recheck_handoff",
]
