"""全文统筹智能体首次调用的输入、输出与跨阶段交接合同。"""

from __future__ import annotations

from pydantic import Field, model_validator

from .planner import (
    GlobalSectionPlan,
    NonEmptyStr,
    PlannerOutput,
    StrictModel,
    SubthemePlan,
)
from .section_writer import SectionMarkdown, SectionWriterOutput


class FulltextPlanningContext(StrictModel):
    """从 Planner 输出裁剪出的全文级规划信息。"""

    topic_scope: NonEmptyStr
    organizing_logic: NonEmptyStr
    narrative_spine: NonEmptyStr
    landscape: GlobalSectionPlan
    cross_theme_synthesis: GlobalSectionPlan
    gaps_and_future: GlobalSectionPlan


class FulltextSubthemeDraft(StrictModel):
    """一个带有原始 Planner 定义的子主题正文。"""

    subtheme: SubthemePlan
    section_markdown: SectionMarkdown


class FulltextCoordinatorInitialInput(StrictModel):
    """全文统筹智能体首次调用的最小充分输入。"""

    topic_id: NonEmptyStr
    topic_title: NonEmptyStr
    planning_context: FulltextPlanningContext
    subtheme_drafts: list[FulltextSubthemeDraft] = Field(min_length=3, max_length=5)

    @model_validator(mode="after")
    def subtheme_ids_are_unique(self) -> FulltextCoordinatorInitialInput:
        subtheme_ids = [draft.subtheme.subtheme_id for draft in self.subtheme_drafts]
        if len(subtheme_ids) != len(set(subtheme_ids)):
            raise ValueError("全文统筹输入包含重复 subtheme_id")
        return self


class CoordinatedSubthemeSection(StrictModel):
    """全文统筹后的一节子主题正文。"""

    subtheme_id: NonEmptyStr
    markdown: SectionMarkdown


class ReviewDocument(StrictModel):
    """可确定性渲染为完整综述的结构化文档。"""

    review_title: NonEmptyStr
    intro_markdown: NonEmptyStr
    landscape_markdown: SectionMarkdown
    subtheme_sections: list[CoordinatedSubthemeSection] = Field(
        min_length=3,
        max_length=5,
    )
    cross_theme_synthesis_markdown: SectionMarkdown
    gaps_and_future_markdown: SectionMarkdown
    conclusion_markdown: NonEmptyStr

    @model_validator(mode="after")
    def subtheme_ids_are_unique(self) -> ReviewDocument:
        subtheme_ids = [section.subtheme_id for section in self.subtheme_sections]
        if len(subtheme_ids) != len(set(subtheme_ids)):
            raise ValueError("全文统筹输出包含重复 subtheme_id")
        return self


class FulltextCoordinatorInitialOutput(StrictModel):
    """全文统筹智能体首次调用的严格结构化输出。"""

    topic_id: NonEmptyStr
    review_document: ReviewDocument


def validate_fulltext_coordinator_input_against_upstream(
    planner_output: PlannerOutput,
    section_writer_output: SectionWriterOutput,
    coordinator_input: FulltextCoordinatorInitialInput,
) -> None:
    """核对全文统筹输入是否无损来自 Planner 与 Section Writer。"""

    if coordinator_input.topic_id != planner_output.topic_id:
        raise ValueError("全文统筹输入 topic_id 与 Planner 输出不一致")
    if section_writer_output.topic_id != planner_output.topic_id:
        raise ValueError("Section Writer 输出 topic_id 与 Planner 输出不一致")

    expected_context = {
        "topic_scope": planner_output.topic_scope,
        "organizing_logic": planner_output.organizing_logic,
        "narrative_spine": planner_output.narrative_spine,
        "landscape": planner_output.outline.landscape.model_dump(mode="json"),
        "cross_theme_synthesis": (
            planner_output.outline.cross_theme_synthesis.model_dump(mode="json")
        ),
        "gaps_and_future": planner_output.outline.gaps_and_future.model_dump(
            mode="json"
        ),
    }
    if coordinator_input.planning_context.model_dump(mode="json") != expected_context:
        raise ValueError("全文统筹 planning_context 与 Planner 输出不一致")

    expected_drafts = [
        {
            "subtheme": subtheme.model_dump(mode="json"),
            "section_markdown": section.markdown,
        }
        for subtheme, section in zip(
            planner_output.outline.subthemes,
            section_writer_output.subtheme_sections,
            strict=True,
        )
    ]
    actual_drafts = [
        draft.model_dump(mode="json") for draft in coordinator_input.subtheme_drafts
    ]
    if actual_drafts != expected_drafts:
        raise ValueError(
            "全文统筹 subtheme_drafts 与 Planner 或 Section Writer 输出不一致"
        )


def validate_fulltext_coordinator_initial_handoff(
    planner_output: PlannerOutput,
    coordinator_input: FulltextCoordinatorInitialInput,
    coordinator_output: FulltextCoordinatorInitialOutput,
) -> None:
    """校验首次统筹输出的结构、引用边界和论文覆盖。"""

    if coordinator_output.topic_id != coordinator_input.topic_id:
        raise ValueError("全文统筹输出 topic_id 与输入不一致")

    expected_subtheme_ids = [
        draft.subtheme.subtheme_id for draft in coordinator_input.subtheme_drafts
    ]
    actual_subtheme_ids = [
        section.subtheme_id
        for section in coordinator_output.review_document.subtheme_sections
    ]
    if actual_subtheme_ids != expected_subtheme_ids:
        raise ValueError("全文统筹输出的子主题集合或顺序与输入不一致")



__all__ = [
    "CoordinatedSubthemeSection",
    "FulltextCoordinatorInitialInput",
    "FulltextCoordinatorInitialOutput",
    "FulltextPlanningContext",
    "FulltextSubthemeDraft",
    "ReviewDocument",
    "validate_fulltext_coordinator_initial_handoff",
    "validate_fulltext_coordinator_input_against_upstream",
]
