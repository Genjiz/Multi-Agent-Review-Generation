"""Planner 阶段的输入输出合同模型。"""

from __future__ import annotations

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

from review_pipeline.agent_contracts.common import (
    AgentPaperContext,
    HighlightPayload,
    HighlightStrategy,
)

DEFAULT_CANONICAL_SECTION_TITLES = [
    "比较分析",
    "研究空白",
    "未来方向",
]


class PlannerConstraints(BaseModel):
    """描述综述规划阶段的字数与正文章节约束。"""

    model_config = ConfigDict(populate_by_name=True)

    target_words_min: int = Field(description="目标最少字数")
    target_words_max: int = Field(description="目标最多字数")
    required_body_sections: list[str] = Field(
        default_factory=lambda: list(DEFAULT_CANONICAL_SECTION_TITLES),
        validation_alias=AliasChoices("required_body_sections", "required_sections"),
        description="必须覆盖的正文章节标题列表",
    )


class PlannerInput(BaseModel):
    """Planner 的运行时输入。"""

    topic_id: str = Field(description="当前主题标识")
    highlight_strategy: HighlightStrategy = Field(description="本次运行的高亮策略")
    papers: list[AgentPaperContext] = Field(description="当前主题下的基础论文视图集合")
    highlight_payload: HighlightPayload | None = Field(default=None, description="当前 agent 可见的高亮表征工件")
    constraints: PlannerConstraints | None = Field(default=None, description="规划阶段的字数与章节约束")


class SubsectionPlan(BaseModel):
    """章节下的小节规划。"""

    subsection_id: str = Field(description="小节唯一标识")
    title: str = Field(description="小节标题")
    objective: str = Field(description="小节需要完成的写作目标")


class SectionPlan(BaseModel):
    """综述正文中的单个章节规划。"""

    section_id: str = Field(description="章节唯一标识")
    title: str = Field(description="章节标题")
    objective: str = Field(description="该章节的核心写作目标")
    subsections: list[SubsectionPlan] = Field(default_factory=list, description="该章节下的小节规划列表")


class CoveragePlanItem(BaseModel):
    """章节到论文集合的覆盖计划。"""

    section_id: str = Field(description="该覆盖计划所属章节")
    paper_ids: list[str] = Field(description="该章节重点覆盖的论文标识集合")


class PlannerLLMOutput(BaseModel):
    """Planner 直接要求大模型返回的结构化输出。"""

    topic_id: str = Field(description="当前主题标识")
    generated_at_utc: str = Field(description="输出生成时间")
    highlight_strategy: HighlightStrategy = Field(description="本次运行的高亮策略")
    sections: list[SectionPlan] = Field(description="综述正文章节规划结果，而不是正文内容")
    coverage_plan: list[CoveragePlanItem] = Field(description="章节覆盖计划，说明每章重点覆盖哪些论文")
    constraints: PlannerConstraints = Field(description="本次综述规划阶段使用的约束")


class PlannerOutput(BaseModel):
    """Planner 的结构化输出。"""

    version: int = Field(description="输出结构版本号")
    topic_id: str = Field(description="当前主题标识")
    generated_at_utc: str = Field(description="输出生成时间")
    highlight_strategy: HighlightStrategy = Field(description="本次运行的高亮策略")
    sections: list[SectionPlan] = Field(description="综述正文章节规划结果，而不是正文内容")
    coverage_plan: list[CoveragePlanItem] = Field(description="章节覆盖计划，说明每章重点覆盖哪些论文")
    constraints: PlannerConstraints = Field(description="本次综述规划阶段使用的约束")
