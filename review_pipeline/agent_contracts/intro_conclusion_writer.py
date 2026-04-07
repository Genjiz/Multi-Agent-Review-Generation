"""Intro / Conclusion Writer 阶段的输入输出合同模型。"""

from __future__ import annotations

from pydantic import BaseModel, Field

from review_pipeline.agent_contracts.common import (
    ClaimCitation,
    HighlightPayload,
    HighlightPayloadMeta,
    HighlightStrategy,
    ReferenceRegistry,
)
from review_pipeline.agent_contracts.planner import PlannerOutput
from review_pipeline.agent_contracts.section_writer import SectionDraft


class IntroConclusionWriterInput(BaseModel):
    """Intro / Conclusion Writer 的运行时输入。"""

    topic_id: str = Field(description="当前主题标识")
    highlight_strategy: HighlightStrategy = Field(description="本次运行使用的高亮策略")
    planner_outline: PlannerOutput = Field(description="planner 的完整结构化输出")
    section_drafts: list[SectionDraft] = Field(description="各章节正文草稿列表")
    claim_citation: ClaimCitation = Field(description="当前正文的论断级引用映射")
    reference_registry: ReferenceRegistry = Field(description="整次运行共享的引用注册表真值")
    highlight_payload: HighlightPayload | None = Field(default=None, description="当前 agent 可见的高亮表征工件")
    highlight_payload_meta: HighlightPayloadMeta | None = Field(
        default=None,
        description="当前高亮表征工件的附加元数据",
    )


class IntroConclusionWriterOutput(BaseModel):
    """Intro / Conclusion Writer 的结构化输出。"""

    version: int = Field(description="输出结构版本号")
    topic_id: str = Field(description="当前主题标识")
    highlight_strategy: HighlightStrategy = Field(description="本次运行使用的高亮策略")
    review_title: str = Field(description="全文综述标题")
    intro_markdown: str = Field(description="引言正文 markdown")
    conclusion_markdown: str = Field(description="结论正文 markdown")
    future_directions: list[str] = Field(description="未来研究方向列表")
    review_markdown: str = Field(description="组装后的完整综述 markdown")
    used_paper_ids: list[str] = Field(description="引言与结论实际使用到的论文标识列表")
