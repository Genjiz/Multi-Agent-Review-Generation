"""Section Writer 子主题调用、聚合输出和跨阶段交接合同。"""

from __future__ import annotations

import re
from typing import Annotated, Literal

from pydantic import ConfigDict, Field, StringConstraints, model_validator

from .comparator import ComparisonFinding, ComparatorSubthemeResult, ResearchGap
from .highlight_control import ControlledHighlight
from .planner import (
    IncludedPaperAssignment,
    NonEmptyStr,
    PlannerOutput,
    StrictModel,
    SubthemePlan,
)


_CITATION_BLOCK_PATTERN = re.compile(r"\[([^\[\]\r\n]+)\]")
_CITATION_TOKEN_PATTERN = re.compile(r"@([A-Za-z0-9_.:-]+)")
SectionMarkdown = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=10),
]


def extract_citation_ids(markdown: str) -> list[str]:
    """只提取方括号引用块中的稳定论文标识。"""

    citation_ids: list[str] = []
    for match in _CITATION_BLOCK_PATTERN.finditer(markdown):
        inner = match.group(1)
        if inner.lstrip().startswith("@"):
            citation_ids.extend(_CITATION_TOKEN_PATTERN.findall(inner))
    return citation_ids


class SectionWriterPaper(StrictModel):
    """当前子主题写作可见的一篇 included 论文。"""

    paper_id: NonEmptyStr
    title: NonEmptyStr
    abstract: NonEmptyStr
    year: int
    controlled_highlights: list[ControlledHighlight]
    assignment_role: Literal["primary", "secondary"]


class SectionWriterPlanningContext(StrictModel):
    """从 Planner 输出裁剪出的当前子主题写作上下文。"""

    topic_scope: NonEmptyStr
    narrative_spine: NonEmptyStr
    subtheme: SubthemePlan


class SectionWriterSubthemeInput(StrictModel):
    """一次 Section Writer 子主题调用的最小充分输入。"""

    topic_id: NonEmptyStr
    topic_title: NonEmptyStr
    planning_context: SectionWriterPlanningContext
    papers: list[SectionWriterPaper] = Field(min_length=1)
    comparison_findings: list[ComparisonFinding]
    research_gaps: list[ResearchGap]

    @model_validator(mode="after")
    def paper_ids_are_unique(self) -> SectionWriterSubthemeInput:
        paper_ids = [paper.paper_id for paper in self.papers]
        if len(paper_ids) != len(set(paper_ids)):
            raise ValueError("Section Writer 子主题输入包含重复 paper_id")
        return self


class SectionWriterSubthemeOutput(StrictModel):
    """一次 Section Writer 子主题调用的严格模型输出。"""

    model_config = ConfigDict(extra="forbid")

    markdown: SectionMarkdown


class SectionWriterSection(StrictModel):
    """一个已补齐 Planner 标题和引用索引的子主题正文。"""

    subtheme_id: NonEmptyStr
    title: NonEmptyStr
    markdown: SectionMarkdown
    used_paper_ids: list[NonEmptyStr]


class SectionWriterOutput(StrictModel):
    """工作流按 Planner 顺序聚合的 Section Writer 阶段结果。"""

    topic_id: NonEmptyStr
    subtheme_sections: list[SectionWriterSection] = Field(min_length=3, max_length=5)

    @model_validator(mode="after")
    def subtheme_ids_are_unique(self) -> SectionWriterOutput:
        subtheme_ids = [section.subtheme_id for section in self.subtheme_sections]
        if len(subtheme_ids) != len(set(subtheme_ids)):
            raise ValueError("Section Writer 聚合输出包含重复 subtheme_id")
        return self


def validate_section_writer_input_against_upstream(
    planner_output: PlannerOutput,
    comparator_output: ComparatorSubthemeResult,
    section_input: SectionWriterSubthemeInput,
) -> None:
    """核对一次 Section Writer 输入是否准确对应上游当前子主题。"""

    if section_input.topic_id != planner_output.topic_id:
        raise ValueError("Section Writer 输入 topic_id 与 Planner 输出不一致")

    subtheme_id = section_input.planning_context.subtheme.subtheme_id
    planner_subthemes = {
        subtheme.subtheme_id: subtheme for subtheme in planner_output.outline.subthemes
    }
    expected_subtheme = planner_subthemes.get(subtheme_id)
    if expected_subtheme is None:
        raise ValueError(f"Section Writer 输入引用未知 subtheme_id：{subtheme_id}")
    expected_context = {
        "topic_scope": planner_output.topic_scope,
        "narrative_spine": planner_output.narrative_spine,
        "subtheme": expected_subtheme.model_dump(mode="json"),
    }
    if section_input.planning_context.model_dump(mode="json") != expected_context:
        raise ValueError("Section Writer planning_context 与 Planner 当前子主题不一致")

    if comparator_output.topic_id != section_input.topic_id:
        raise ValueError("Section Writer 输入 topic_id 与 Comparator 输出不一致")
    if comparator_output.subtheme_id != subtheme_id:
        raise ValueError("Section Writer 输入子主题与 Comparator 输出不一致")
    if section_input.comparison_findings != comparator_output.comparison_findings:
        raise ValueError("Section Writer comparison_findings 与 Comparator 输出不一致")
    if section_input.research_gaps != comparator_output.research_gaps:
        raise ValueError("Section Writer research_gaps 与 Comparator 输出不一致")

    expected_roles: dict[str, Literal["primary", "secondary"]] = {}
    for assignment in planner_output.paper_assignments:
        if not isinstance(assignment, IncludedPaperAssignment):
            continue
        if assignment.primary_subtheme_id == subtheme_id:
            expected_roles[assignment.paper_id] = "primary"
        elif subtheme_id in assignment.secondary_subtheme_ids:
            expected_roles[assignment.paper_id] = "secondary"

    input_roles = {paper.paper_id: paper.assignment_role for paper in section_input.papers}
    missing = sorted(set(expected_roles) - set(input_roles))
    extra = sorted(set(input_roles) - set(expected_roles))
    if missing or extra:
        details: list[str] = []
        if missing:
            details.append(f"遗漏当前子主题 paper_id：{missing}")
        if extra:
            details.append(f"包含当前子主题之外的多余 paper_id：{extra}")
        raise ValueError("；".join(details))
    mismatched_roles = sorted(
        paper_id
        for paper_id, role in input_roles.items()
        if role != expected_roles[paper_id]
    )
    if mismatched_roles:
        raise ValueError(f"Section Writer 论文归属角色不一致：{mismatched_roles}")


def validate_section_writer_subtheme_handoff(
    section_input: SectionWriterSubthemeInput,
    section_output: SectionWriterSubthemeOutput,
) -> None:
    """正文已由 Schema 保证可用；引用质量留给后生成评价。"""


def validate_section_writer_aggregate_handoff(
    planner_output: PlannerOutput,
    section_output: SectionWriterOutput,
) -> None:
    """核对聚合结果是否完整保持 Planner 的子主题顺序与标题。"""

    if section_output.topic_id != planner_output.topic_id:
        raise ValueError("Section Writer 聚合输出 topic_id 与 Planner 输出不一致")
    expected = [
        (subtheme.subtheme_id, subtheme.title)
        for subtheme in planner_output.outline.subthemes
    ]
    actual = [
        (section.subtheme_id, section.title)
        for section in section_output.subtheme_sections
    ]
    if actual != expected:
        raise ValueError(
            "Section Writer 聚合输出的子主题集合、顺序或标题与 Planner 不一致："
            f"{actual} != {expected}"
        )
