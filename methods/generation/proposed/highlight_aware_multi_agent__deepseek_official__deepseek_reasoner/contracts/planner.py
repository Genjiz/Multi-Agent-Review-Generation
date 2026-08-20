"""Planner 输入、输出和交接合同。"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from .common import StageOutputModel


NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class StrictModel(BaseModel):
    """拒绝合同之外的字段。"""

    model_config = ConfigDict(extra="forbid")


class PlannerPaperMetadata(StrictModel):
    """仅保留主题规划需要的基础元数据。"""

    year: int
    journal: NonEmptyStr
    keywords: str = ""

    @field_validator("keywords")
    @classmethod
    def strip_keywords(cls, value: str) -> str:
        return value.strip()


class PlannerPaper(StrictModel):
    """Planner 可见的自包含论文记录。"""

    paper_id: NonEmptyStr
    title: NonEmptyStr
    abstract: NonEmptyStr
    metadata: PlannerPaperMetadata
    author_highlights: list[NonEmptyStr] = Field(min_length=1)


class PlannerInput(StrictModel):
    """Planner 调用前必须通过校验的输入。"""

    topic_id: NonEmptyStr
    topic_title: NonEmptyStr
    papers: list[PlannerPaper] = Field(min_length=1)

    @model_validator(mode="after")
    def paper_ids_are_unique(self) -> PlannerInput:
        paper_ids = [paper.paper_id for paper in self.papers]
        duplicates = sorted(
            paper_id for paper_id in set(paper_ids) if paper_ids.count(paper_id) > 1
        )
        if duplicates:
            raise ValueError(f"planner 输入包含重复 paper_id：{duplicates}")
        return self


class GlobalSectionPlan(StrictModel):
    """总体格局、跨主题综合或研究空白章节计划。"""

    title: NonEmptyStr
    purpose: NonEmptyStr
    core_questions: list[NonEmptyStr] = Field(min_length=1)


class SubthemePlan(StrictModel):
    """一个可供后续比较和写作使用的子主题。"""

    subtheme_id: NonEmptyStr
    title: NonEmptyStr
    definition: NonEmptyStr
    in_scope: list[NonEmptyStr] = Field(min_length=1)
    out_of_scope: list[NonEmptyStr] = Field(min_length=1)
    core_questions: list[NonEmptyStr] = Field(min_length=1)
    narrative_role: NonEmptyStr


class PlannerOutline(StrictModel):
    """固定宏观功能与有序子主题组成的提纲。"""

    landscape: GlobalSectionPlan
    subthemes: list[SubthemePlan] = Field(min_length=3, max_length=5)
    cross_theme_synthesis: GlobalSectionPlan
    gaps_and_future: GlobalSectionPlan

    @model_validator(mode="after")
    def subthemes_are_unique(self) -> PlannerOutline:
        subtheme_ids = [item.subtheme_id for item in self.subthemes]
        if len(subtheme_ids) != len(set(subtheme_ids)):
            raise ValueError("planner 输出包含重复 subtheme_id")
        titles = [item.title for item in self.subthemes]
        if len(titles) != len(set(titles)):
            raise ValueError("planner 输出包含重复子主题标题")
        return self


class IncludedPaperAssignment(StrictModel):
    """纳入综述综合的论文分配。"""

    paper_id: NonEmptyStr
    status: Literal["included"]
    primary_subtheme_id: NonEmptyStr
    secondary_subtheme_ids: list[NonEmptyStr] = Field(default_factory=list)
    assignment_reason: NonEmptyStr

    @model_validator(mode="after")
    def secondary_subthemes_are_valid(self) -> IncludedPaperAssignment:
        if len(self.secondary_subtheme_ids) != len(set(self.secondary_subtheme_ids)):
            raise ValueError("次要子主题不得重复")
        if self.primary_subtheme_id in self.secondary_subtheme_ids:
            raise ValueError("次要子主题不得与主要子主题相同")
        return self


class ExcludedPaperAssignment(StrictModel):
    """不进入综述综合但仍保留可追踪记录的论文。"""

    paper_id: NonEmptyStr
    status: Literal["excluded"]
    primary_subtheme_id: None = None
    secondary_subtheme_ids: list[NonEmptyStr] = Field(default_factory=list, max_length=0)
    assignment_reason: NonEmptyStr


PaperAssignment = Annotated[
    IncludedPaperAssignment | ExcludedPaperAssignment,
    Field(discriminator="status"),
]


class PlannerOutput(StageOutputModel):
    """Planner 的严格结构化输出。"""

    model_config = ConfigDict(extra="forbid")

    topic_id: NonEmptyStr
    topic_scope: NonEmptyStr
    organizing_logic: NonEmptyStr
    narrative_spine: NonEmptyStr
    outline: PlannerOutline
    paper_assignments: list[PaperAssignment] = Field(min_length=1)

    @model_validator(mode="after")
    def assignments_reference_valid_subthemes(self) -> PlannerOutput:
        paper_ids = [item.paper_id for item in self.paper_assignments]
        if len(paper_ids) != len(set(paper_ids)):
            raise ValueError("planner 输出包含重复 paper_id")

        subtheme_ids = {item.subtheme_id for item in self.outline.subthemes}
        primary_counts = {subtheme_id: 0 for subtheme_id in subtheme_ids}
        for assignment in self.paper_assignments:
            if not isinstance(assignment, IncludedPaperAssignment):
                continue
            referenced = {
                assignment.primary_subtheme_id,
                *assignment.secondary_subtheme_ids,
            }
            unknown = sorted(referenced - subtheme_ids)
            if unknown:
                raise ValueError(f"论文分配引用未知 subtheme_id：{unknown}")
            primary_counts[assignment.primary_subtheme_id] += 1

        empty_subthemes = sorted(
            subtheme_id for subtheme_id, count in primary_counts.items() if count == 0
        )
        if empty_subthemes:
            raise ValueError(f"子主题缺少主要归属论文：{empty_subthemes}")
        return self


def validate_planner_handoff(
    planner_input: PlannerInput,
    planner_output: PlannerOutput,
) -> None:
    """只核对当前仍由模型回显的主题身份。"""

    if planner_output.topic_id != planner_input.topic_id:
        raise ValueError(
            "planner 输出 topic_id 与输入不一致："
            f"{planner_output.topic_id} != {planner_input.topic_id}"
        )
