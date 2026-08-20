"""Comparator 子主题调用、聚合输出和跨阶段交接合同。"""

from __future__ import annotations

from typing import Literal

from pydantic import ConfigDict, Field, field_validator, model_validator

from .highlight_control import ControlledHighlight
from .planner import (
    IncludedPaperAssignment,
    NonEmptyStr,
    PlannerOutput,
    StrictModel,
    SubthemePlan,
)


class ComparatorPaperMetadata(StrictModel):
    """仅保留当前子主题比较需要的基础元数据。"""

    year: int
    journal: NonEmptyStr
    keywords: str = ""

    @field_validator("keywords")
    @classmethod
    def strip_keywords(cls, value: str) -> str:
        return value.strip()


class ComparatorPaper(StrictModel):
    """Comparator 当前子主题可见的 included 论文。"""

    paper_id: NonEmptyStr
    title: NonEmptyStr
    abstract: NonEmptyStr
    metadata: ComparatorPaperMetadata
    controlled_highlights: list[ControlledHighlight]
    assignment_role: Literal["primary", "secondary"]


class ComparatorPlanningContext(StrictModel):
    """从 Planner 输出裁剪出的单个子主题上下文。"""

    topic_scope: NonEmptyStr
    organizing_logic: NonEmptyStr
    narrative_spine: NonEmptyStr
    subtheme: SubthemePlan


class ComparatorSubthemeInput(StrictModel):
    """一次 Comparator 子主题调用的最小充分输入。"""

    topic_id: NonEmptyStr
    topic_title: NonEmptyStr
    planning_context: ComparatorPlanningContext
    papers: list[ComparatorPaper] = Field(min_length=1)

    @model_validator(mode="after")
    def paper_ids_are_unique(self) -> ComparatorSubthemeInput:
        paper_ids = [paper.paper_id for paper in self.papers]
        if len(paper_ids) != len(set(paper_ids)):
            raise ValueError("Comparator 子主题输入包含重复 paper_id")
        return self


RelationType = Literal[
    "commonality",
    "difference",
    "theoretical_continuity",
    "theoretical_extension",
    "methodological_improvement",
    "methodological_alternative",
    "contextual_transfer",
    "result_support",
    "result_complement",
    "result_conflict",
    "research_evolution",
]


class FindingEvidence(StrictModel):
    """一篇论文对当前比较性结论的具体支持。"""

    paper_id: NonEmptyStr
    basis: NonEmptyStr


class ComparisonFinding(StrictModel):
    """当前子主题内的一条跨文献比较发现。"""

    relation_type: RelationType
    statement: NonEmptyStr
    evidence: list[FindingEvidence] = Field(min_length=2)

    @model_validator(mode="after")
    def evidence_paper_ids_are_unique(self) -> ComparisonFinding:
        paper_ids = [item.paper_id for item in self.evidence]
        if len(paper_ids) != len(set(paper_ids)):
            raise ValueError("comparison finding 必须关联至少两篇不同论文")
        return self


class ResearchGap(StrictModel):
    """由当前子主题论文集合支持的潜在研究空白。"""

    statement: NonEmptyStr
    basis: NonEmptyStr
    related_paper_ids: list[NonEmptyStr] = Field(min_length=1)

    @model_validator(mode="after")
    def related_paper_ids_are_unique(self) -> ResearchGap:
        if len(self.related_paper_ids) != len(set(self.related_paper_ids)):
            raise ValueError("research gap 的 related_paper_ids 不得重复")
        return self


class ComparatorSubthemeOutput(StrictModel):
    """一次 Comparator 子主题调用的严格结构化输出。"""

    model_config = ConfigDict(extra="forbid")

    comparison_findings: list[ComparisonFinding]
    research_gaps: list[ResearchGap]


class ComparatorSubthemeResult(StrictModel):
    """由代码绑定当前主题与子主题身份后的比较结果。"""

    topic_id: NonEmptyStr
    subtheme_id: NonEmptyStr
    comparison_findings: list[ComparisonFinding]
    research_gaps: list[ResearchGap]


class ComparatorOutput(StrictModel):
    """工作流按 Planner 顺序聚合的 Comparator 阶段结果。"""

    topic_id: NonEmptyStr
    subtheme_comparisons: list[ComparatorSubthemeResult] = Field(
        min_length=3,
        max_length=5,
    )

    @model_validator(mode="after")
    def subtheme_ids_are_unique(self) -> ComparatorOutput:
        subtheme_ids = [item.subtheme_id for item in self.subtheme_comparisons]
        if len(subtheme_ids) != len(set(subtheme_ids)):
            raise ValueError("Comparator 聚合输出包含重复 subtheme_id")
        return self


def validate_comparator_input_against_planner(
    planner_output: PlannerOutput,
    comparator_input: ComparatorSubthemeInput,
) -> None:
    """核对一次 Comparator 输入是否准确对应 Planner 的当前子主题。"""

    if comparator_input.topic_id != planner_output.topic_id:
        raise ValueError(
            "Comparator 输入 topic_id 与 Planner 输出不一致："
            f"{comparator_input.topic_id} != {planner_output.topic_id}"
        )

    subtheme_id = comparator_input.planning_context.subtheme.subtheme_id
    planner_subthemes = {
        subtheme.subtheme_id: subtheme for subtheme in planner_output.outline.subthemes
    }
    expected_subtheme = planner_subthemes.get(subtheme_id)
    if expected_subtheme is None:
        raise ValueError(f"Comparator 输入引用未知 subtheme_id：{subtheme_id}")

    expected_context = {
        "topic_scope": planner_output.topic_scope,
        "organizing_logic": planner_output.organizing_logic,
        "narrative_spine": planner_output.narrative_spine,
        "subtheme": expected_subtheme.model_dump(mode="json"),
    }
    if comparator_input.planning_context.model_dump(mode="json") != expected_context:
        raise ValueError("Comparator planning_context 与 Planner 当前子主题不一致")

    expected_roles: dict[str, Literal["primary", "secondary"]] = {}
    for assignment in planner_output.paper_assignments:
        if not isinstance(assignment, IncludedPaperAssignment):
            continue
        if assignment.primary_subtheme_id == subtheme_id:
            expected_roles[assignment.paper_id] = "primary"
        elif subtheme_id in assignment.secondary_subtheme_ids:
            expected_roles[assignment.paper_id] = "secondary"

    input_by_id = {paper.paper_id: paper for paper in comparator_input.papers}
    missing = sorted(set(expected_roles) - set(input_by_id))
    extra = sorted(set(input_by_id) - set(expected_roles))
    if missing or extra:
        details: list[str] = []
        if missing:
            details.append(f"遗漏当前子主题 paper_id：{missing}")
        if extra:
            details.append(f"包含当前子主题之外的多余 paper_id：{extra}")
        raise ValueError("；".join(details))

    for paper_id, paper in input_by_id.items():
        if paper.assignment_role != expected_roles[paper_id]:
            raise ValueError(
                f"Comparator 论文 {paper_id} 的当前子主题归属角色不一致："
                f"{paper.assignment_role} != {expected_roles[paper_id]}"
            )


def validate_comparator_subtheme_handoff(
    comparator_input: ComparatorSubthemeInput,
    comparator_output: ComparatorSubthemeOutput,
) -> None:
    """Schema 已保证比较结果可消费；证据质量留给后生成评价。"""



def validate_comparator_aggregate_handoff(
    planner_output: PlannerOutput,
    comparator_output: ComparatorOutput,
) -> None:
    """核对聚合结果是否完整保持 Planner 的有序子主题。"""

    if comparator_output.topic_id != planner_output.topic_id:
        raise ValueError(
            "Comparator 聚合输出 topic_id 与 Planner 输出不一致："
            f"{comparator_output.topic_id} != {planner_output.topic_id}"
        )
    expected_ids = [
        subtheme.subtheme_id for subtheme in planner_output.outline.subthemes
    ]
    actual_ids = [
        output.subtheme_id for output in comparator_output.subtheme_comparisons
    ]
    if actual_ids != expected_ids:
        raise ValueError(
            "Comparator 聚合输出的子主题集合或顺序与 Planner 不一致："
            f"{actual_ids} != {expected_ids}"
        )
    mismatched_topics = [
        output.subtheme_id
        for output in comparator_output.subtheme_comparisons
        if output.topic_id != comparator_output.topic_id
    ]
    if mismatched_topics:
        raise ValueError(
            f"Comparator 子主题输出 topic_id 不一致：{mismatched_topics}"
        )
