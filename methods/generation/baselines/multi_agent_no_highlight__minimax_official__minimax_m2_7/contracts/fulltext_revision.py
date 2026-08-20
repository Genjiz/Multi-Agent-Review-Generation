"""全文统筹智能体单轮受约束修订的输入、输出和交接合同。"""

from __future__ import annotations

from pydantic import Field, model_validator

from .evidence_verifier import (
    EvidencePaper,
    EvidenceVerificationReport,
    RevisionIssueResponse,
)
from .fulltext_coordinator import FulltextPlanningContext, ReviewDocument
from .planner import NonEmptyStr, PlannerOutput, StrictModel


class FulltextCoordinatorRevisionInput(StrictModel):
    """全文统筹单轮修订的最小充分输入。"""

    topic_id: NonEmptyStr
    planning_context: FulltextPlanningContext
    current_review_document: ReviewDocument
    verification_report: EvidenceVerificationReport
    evidence_papers: list[EvidencePaper]

    @model_validator(mode="after")
    def evidence_paper_ids_are_unique(self) -> FulltextCoordinatorRevisionInput:
        paper_ids = [paper.paper_id for paper in self.evidence_papers]
        if len(paper_ids) != len(set(paper_ids)):
            raise ValueError("全文修订输入包含重复 paper_id")
        if self.verification_report.topic_id != self.topic_id:
            raise ValueError("全文修订输入的核验报告 topic_id 不一致")
        if not self.verification_report.issues:
            raise ValueError("全文修订输入必须包含至少一条核验问题")
        expected_ids = {
            paper_id
            for issue in self.verification_report.issues
            for paper_id in issue.evidence_paper_ids
        }
        if set(paper_ids) != expected_ids:
            raise ValueError(
                "全文修订 evidence_papers 与核验报告关联论文集合不一致"
            )
        return self


class FulltextCoordinatorRevisionOutput(StrictModel):
    """全文统筹单轮修订的严格输出。"""

    topic_id: NonEmptyStr
    revised_review_document: ReviewDocument
    issue_responses: list[RevisionIssueResponse] = Field(min_length=1, max_length=10)

    @model_validator(mode="after")
    def issue_response_ids_are_unique(self) -> FulltextCoordinatorRevisionOutput:
        issue_ids = [response.issue_id for response in self.issue_responses]
        if len(issue_ids) != len(set(issue_ids)):
            raise ValueError("全文修订输出包含重复 issue_id")
        return self


def validate_fulltext_coordinator_revision_handoff(
    planner_output: PlannerOutput,
    revision_input: FulltextCoordinatorRevisionInput,
    revision_output: FulltextCoordinatorRevisionOutput,
) -> None:
    """校验单轮修订完整回应问题且保持结构和引用边界。"""

    if revision_output.topic_id != revision_input.topic_id:
        raise ValueError("全文修订输出 topic_id 与输入不一致")
    expected_issue_ids = [
        issue.issue_id for issue in revision_input.verification_report.issues
    ]
    actual_issue_ids = [response.issue_id for response in revision_output.issue_responses]
    if actual_issue_ids != expected_issue_ids:
        raise ValueError(
            "全文修订 issue_id 集合或顺序与核验报告不一致："
            f"{actual_issue_ids} != {expected_issue_ids}"
        )

    current_sections = revision_input.current_review_document.subtheme_sections
    revised_sections = revision_output.revised_review_document.subtheme_sections
    expected_subtheme_ids = [section.subtheme_id for section in current_sections]
    actual_subtheme_ids = [section.subtheme_id for section in revised_sections]
    if actual_subtheme_ids != expected_subtheme_ids:
        raise ValueError("全文修订后的子主题集合或顺序发生变化")


__all__ = [
    "FulltextCoordinatorRevisionInput",
    "FulltextCoordinatorRevisionOutput",
    "RevisionIssueResponse",
    "validate_fulltext_coordinator_revision_handoff",
]
