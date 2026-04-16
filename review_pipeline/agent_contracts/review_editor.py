"""Review Editor 阶段的输入输出合同模型。"""

from __future__ import annotations

from pydantic import BaseModel, Field

from review_pipeline.agent_contracts.common import HighlightStrategy


class ReviewStructure(BaseModel):
    """编辑阶段可见的最小结构护栏。"""

    review_title: str = Field(description="全文标题真值")
    section_order: list[str] = Field(description="按顺序排列的章节标题列表")
    required_headings: list[str] = Field(description="编辑后必须继续存在的 heading 列表")


class ClaimGuardrail(BaseModel):
    """编辑阶段可见的单条 claim 护栏。"""

    claim_id: str = Field(description="claim 的唯一标识")
    location: str = Field(description="该 claim 所在章节或首尾位置")
    claim_text: str = Field(description="该 claim 当前的文本表述")
    cited_paper_ids: list[str] = Field(description="支持该 claim 的论文标识列表")
    source_claim_ids: list[str] = Field(default_factory=list, description="若该 claim 来自正文回链，则记录对应正文 claim_id")
    status: str = Field(description="该 claim 当前的支持状态")


class ReviewEditorInput(BaseModel):
    """Review Editor 的运行时输入。"""

    topic_id: str = Field(description="当前主题标识")
    highlight_strategy: HighlightStrategy = Field(description="本次运行使用的高亮策略")
    review_markdown: str = Field(description="待编辑的完整综述草稿")
    review_structure: ReviewStructure = Field(description="编辑阶段可见的最小结构护栏")
    claim_guardrails: list[ClaimGuardrail] = Field(description="编辑阶段可见的 claim 事实边界护栏")
    allowed_citation_ids: list[str] = Field(description="编辑后允许继续使用的 citation id 列表")


class ReviewEditorOutput(BaseModel):
    """Review Editor 的结构化输出。"""

    version: int = Field(description="输出结构版本号")
    topic_id: str = Field(description="当前主题标识")
    highlight_strategy: HighlightStrategy = Field(description="本次运行使用的高亮策略")
    edited_review_markdown: str = Field(description="编辑后的完整综述 markdown")
    edit_notes: list[str] = Field(description="本轮编辑所做的表达层修订说明")
