"""Comparator 亮点控制模式的输入、输出和交接合同。"""

from __future__ import annotations

from typing import Literal

from pydantic import ConfigDict, Field, model_validator

from .planner import NonEmptyStr, PlannerOutput, StrictModel, SubthemePlan


HighlightClass = Literal["A", "B", "C"]
ReviewLevelFit = Literal["core", "adjacent", "off_scope"]
AbstractSupport = Literal["full", "partial", "insufficient"]
CrossPaperComparability = Literal["high", "limited", "none"]


class SourceHighlight(StrictModel):
    """由代码为作者原始亮点补齐稳定标识后的不可变视图。"""

    highlight_id: NonEmptyStr
    text: NonEmptyStr


class HighlightControlPaper(StrictModel):
    """当前子主题亮点分级可见的一篇 included 论文。"""

    paper_id: NonEmptyStr
    title: NonEmptyStr
    abstract: NonEmptyStr
    year: int
    assignment_role: Literal["primary", "secondary"]
    source_highlights: list[SourceHighlight] = Field(min_length=1)

    @model_validator(mode="after")
    def highlight_ids_are_unique(self) -> HighlightControlPaper:
        highlight_ids = [item.highlight_id for item in self.source_highlights]
        if len(highlight_ids) != len(set(highlight_ids)):
            raise ValueError(
                f"论文 {self.paper_id} 的 source_highlights 包含重复 highlight_id"
            )
        return self


class HighlightControlPlanningContext(StrictModel):
    """亮点分级所需的当前子主题边界。"""

    topic_scope: NonEmptyStr
    narrative_spine: NonEmptyStr
    subtheme: SubthemePlan


class HighlightControlSubthemeInput(StrictModel):
    """Comparator 一次亮点控制调用的最小充分输入。"""

    topic_id: NonEmptyStr
    topic_title: NonEmptyStr
    planning_context: HighlightControlPlanningContext
    papers: list[HighlightControlPaper] = Field(min_length=1)

    @model_validator(mode="after")
    def paper_ids_are_unique(self) -> HighlightControlSubthemeInput:
        paper_ids = [paper.paper_id for paper in self.papers]
        if len(paper_ids) != len(set(paper_ids)):
            raise ValueError("亮点控制输入包含重复 paper_id")
        return self


class HighlightClassification(StrictModel):
    """一条原始亮点在当前子主题中的受控使用等级。"""

    paper_id: NonEmptyStr
    highlight_id: NonEmptyStr
    classification: HighlightClass
    review_level_fit: ReviewLevelFit
    abstract_support: AbstractSupport
    cross_paper_comparability: CrossPaperComparability
    rationale: NonEmptyStr

class ControlledHighlight(StrictModel):
    """通过 A/B 分级后允许进入后续语义阶段的原始亮点。"""

    highlight_id: NonEmptyStr
    text: NonEmptyStr
    classification: Literal["A", "B"]


class HighlightControlSubthemeOutput(StrictModel):
    """Comparator 一次亮点控制调用的严格结构化输出。"""

    model_config = ConfigDict(extra="forbid")

    classifications: list[HighlightClassification] = Field(min_length=1)

    @model_validator(mode="after")
    def classification_identities_are_unique(self) -> HighlightControlSubthemeOutput:
        identities = [
            (item.paper_id, item.highlight_id) for item in self.classifications
        ]
        if len(identities) != len(set(identities)):
            raise ValueError("亮点控制输出包含重复的论文—亮点分类")
        return self


class HighlightControlSubthemeResult(StrictModel):
    """由代码绑定当前主题与子主题身份后的阶段结果。"""

    topic_id: NonEmptyStr
    subtheme_id: NonEmptyStr
    classifications: list[HighlightClassification] = Field(min_length=1)


class HighlightControlOutput(StrictModel):
    """工作流按 Planner 顺序聚合的亮点控制阶段结果。"""

    topic_id: NonEmptyStr
    subtheme_controls: list[HighlightControlSubthemeResult] = Field(
        min_length=3,
        max_length=5,
    )

    @model_validator(mode="after")
    def subtheme_ids_are_unique(self) -> HighlightControlOutput:
        subtheme_ids = [item.subtheme_id for item in self.subtheme_controls]
        if len(subtheme_ids) != len(set(subtheme_ids)):
            raise ValueError("亮点控制聚合输出包含重复 subtheme_id")
        return self


def validate_highlight_control_subtheme_handoff(
    control_input: HighlightControlSubthemeInput,
    control_output: HighlightControlSubthemeOutput,
) -> None:
    """Schema 已保证分类可解析；集合覆盖质量不阻断生成。"""


def derive_controlled_highlight_map(
    control_input: HighlightControlSubthemeInput,
    control_output: HighlightControlSubthemeOutput,
) -> dict[str, list[ControlledHighlight]]:
    """按输入顺序连接原文与分级，并确定性过滤 C 类。"""

    validate_highlight_control_subtheme_handoff(control_input, control_output)
    expected = {
        (paper.paper_id, highlight.highlight_id)
        for paper in control_input.papers
        for highlight in paper.source_highlights
    }
    classification_by_identity = {
        (item.paper_id, item.highlight_id): item.classification
        for item in control_output.classifications
        if (item.paper_id, item.highlight_id) in expected
    }
    controlled: dict[str, list[ControlledHighlight]] = {}
    for paper in control_input.papers:
        items: list[ControlledHighlight] = []
        for highlight in paper.source_highlights:
            classification = classification_by_identity.get(
                (paper.paper_id, highlight.highlight_id),
                "C",
            )
            if classification == "C":
                continue
            items.append(
                ControlledHighlight(
                    highlight_id=highlight.highlight_id,
                    text=highlight.text,
                    classification=classification,
                )
            )
        controlled[paper.paper_id] = items
    return controlled


def validate_highlight_control_aggregate_handoff(
    planner_output: PlannerOutput,
    control_output: HighlightControlOutput,
) -> None:
    """核对聚合结果是否完整保持 Planner 的有序子主题。"""

    if control_output.topic_id != planner_output.topic_id:
        raise ValueError("亮点控制聚合输出 topic_id 与 Planner 输出不一致")
    expected_ids = [
        subtheme.subtheme_id for subtheme in planner_output.outline.subthemes
    ]
    actual_ids = [item.subtheme_id for item in control_output.subtheme_controls]
    if actual_ids != expected_ids:
        raise ValueError(
            "亮点控制聚合输出的子主题集合或顺序与 Planner 不一致："
            f"{actual_ids} != {expected_ids}"
        )


__all__ = [
    "AbstractSupport",
    "CrossPaperComparability",
    "ControlledHighlight",
    "HighlightClass",
    "HighlightClassification",
    "HighlightControlOutput",
    "HighlightControlPaper",
    "HighlightControlPlanningContext",
    "HighlightControlSubthemeInput",
    "HighlightControlSubthemeOutput",
    "HighlightControlSubthemeResult",
    "ReviewLevelFit",
    "SourceHighlight",
    "derive_controlled_highlight_map",
    "validate_highlight_control_subtheme_handoff",
    "validate_highlight_control_aggregate_handoff",
]
