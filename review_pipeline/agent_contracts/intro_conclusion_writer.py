"""Intro / Conclusion Writer 阶段的输入输出合同模型。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from review_pipeline.agent_contracts.common import HighlightPayload, HighlightStrategy, ReferenceRegistry


class BodySectionKeyClaim(BaseModel):
    """正文单章内供首尾叙事引用的关键 claim 摘要。"""

    claim_id: str = Field(description="正文 claim 的唯一标识")
    claim_text: str = Field(description="正文 claim 的文本摘要")


class BodySectionPackage(BaseModel):
    """传给 intro/conclusion writer 的单个正文章节包。"""

    section_id: str = Field(description="章节唯一标识")
    title: str = Field(description="章节标题")
    objective: str = Field(description="该章节的核心写作目标")
    markdown: str = Field(description="该章节的正文 markdown")
    used_paper_ids: list[str] = Field(description="该章节实际使用到的论文标识列表")
    key_claims: list[BodySectionKeyClaim] = Field(default_factory=list, description="该章节的关键 claim 摘要列表")


class StorylineSeedSectionSummary(BaseModel):
    """全局叙事种子中的章节级摘要。"""

    section_id: str = Field(description="章节唯一标识")
    title: str = Field(description="章节标题")
    summary: str = Field(description="该章节对全局叙事的摘要")


class StorylineSeed(BaseModel):
    """供首尾写作使用的全局叙事种子。"""

    review_scope: str = Field(description="综述范围的结构化摘要")
    organizing_principle: str = Field(description="组织整篇综述的主线原则")
    body_section_summaries: list[StorylineSeedSectionSummary] = Field(
        default_factory=list,
        description="按正文顺序组织的章节摘要列表",
    )
    shared_consensus: list[str] = Field(default_factory=list, description="正文已建立的主要共识")
    major_tensions: list[str] = Field(default_factory=list, description="正文已建立的主要分歧或张力")
    gap_signals: list[str] = Field(default_factory=list, description="正文已建立的研究空白信号")


class GlobalStoryline(BaseModel):
    """首尾写作阶段产出的全局叙事主线。"""

    scope_statement: str = Field(description="整篇综述范围的最终表述")
    organizing_principle: str = Field(description="整篇综述的最终组织主线")
    major_takeaways: list[str] = Field(default_factory=list, description="首尾中应强调的主要结论")
    open_tensions: list[str] = Field(default_factory=list, description="首尾中保留的主要开放张力")


class IntroConclusionClaimLink(BaseModel):
    """首尾中的总结性表述与正文 claim 之间的回链对象。"""

    link_id: str = Field(description="该回链条目的唯一标识")
    location: Literal["intro", "conclusion"] = Field(description="该表述位于引言还是结论")
    claim_text: str = Field(description="首尾中的总结性表述文本")
    source_claim_ids: list[str] = Field(description="该表述对应的正文 claim_id 列表")


class IntroConclusionWriterInput(BaseModel):
    """Intro / Conclusion Writer 的运行时输入。"""

    topic_id: str = Field(description="当前主题标识")
    highlight_strategy: HighlightStrategy = Field(description="本次运行使用的高亮策略")
    storyline_seed: StorylineSeed = Field(description="供标题、引言、结论写作使用的全局叙事种子")
    body_sections: list[BodySectionPackage] = Field(description="按正文顺序组织的章节语义包列表")
    reference_registry: ReferenceRegistry = Field(description="整次运行共享的引用注册表真值")
    highlight_payload: HighlightPayload | None = Field(default=None, description="当前 agent 可见的高亮表征工件")


class IntroConclusionWriterOutput(BaseModel):
    """Intro / Conclusion Writer 的结构化输出。"""

    version: int = Field(description="输出结构版本号")
    topic_id: str = Field(description="当前主题标识")
    highlight_strategy: HighlightStrategy = Field(description="本次运行使用的高亮策略")
    review_title: str = Field(description="全文综述标题")
    global_storyline: GlobalStoryline = Field(description="标题、引言、结论共享的全局叙事主线")
    intro_markdown: str = Field(description="引言正文 markdown")
    conclusion_markdown: str = Field(description="结论正文 markdown")
    intro_conclusion_claim_links: list[IntroConclusionClaimLink] = Field(
        default_factory=list,
        description="首尾总结性表述与正文 claim 之间的回链列表",
    )
    used_paper_ids: list[str] = Field(description="引言与结论实际使用到的论文标识列表")
