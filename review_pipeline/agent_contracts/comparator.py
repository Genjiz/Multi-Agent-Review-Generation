"""Comparator 阶段的输入输出合同模型。"""

from __future__ import annotations

from pydantic import BaseModel, Field

from review_pipeline.agent_contracts.common import (
    AgentPaperContext,
    HighlightPayload,
    HighlightStrategy,
)
from review_pipeline.agent_contracts.planner import PlannerOutput


class ComparatorInput(BaseModel):
    """Comparator 的运行时输入。"""

    topic_id: str = Field(description="当前主题标识")
    planner_outline: PlannerOutput = Field(description="planner 的完整结构化输出")
    papers: list[AgentPaperContext] = Field(description="当前主题的基础论文视图集合")
    highlight_payload: HighlightPayload | None = Field(default=None, description="当前 agent 可见的高亮表征工件")


class ComparisonMatrixItem(BaseModel):
    """章节局部比较矩阵中的标准化比较条目。"""

    item_id: str = Field(description="比较条目的唯一标识")
    normalized_statement: str = Field(description="标准化后的可比较陈述，而不是最终正文句子")
    dimension_values: dict[str, str] = Field(description="该条目在本章节比较维度上的标准化取值")
    supporting_paper_ids: list[str] = Field(description="支持该比较条目的论文标识列表")
    evidence_spans: list[str] = Field(default_factory=list, description="支持该条目的证据片段定位列表")
    confidence: float | None = Field(default=None, description="该比较条目的置信度分数")


class ClaimBankItem(BaseModel):
    """可复用的比较性论断候选条目。"""

    claim_id: str = Field(description="候选论断的唯一标识")
    claim_text: str = Field(description="标准化后的候选论断文本")
    source_paper_ids: list[str] = Field(description="支持该候选论断的论文标识列表")


class SectionClaimSeed(BaseModel):
    """供 section_writer 使用的章节级初始 claim seed。"""

    section_id: str = Field(description="seed 所属章节标识")
    claim_id: str = Field(description="seed 对应的候选论断标识")
    claim_text: str = Field(description="可直接进入章节写作的初始论断文本")
    source_paper_ids: list[str] = Field(description="支撑该 seed 的论文标识列表")
    evidence_ids: list[str] = Field(default_factory=list, description="关联的 evidence_bank 条目标识列表")
    evidence_spans: list[str] = Field(default_factory=list, description="关联的证据片段定位列表")


class EvidenceBankItem(BaseModel):
    """显式整理后的证据片段条目。"""

    evidence_id: str = Field(description="证据片段的唯一标识")
    paper_id: str = Field(description="该证据片段所属论文")
    span: str | None = Field(default=None, description="证据片段在原文中的定位")
    text: str | None = Field(default=None, description="证据片段文本")


class SectionComparisonMatrix(BaseModel):
    """单个章节的局部比较矩阵。"""

    section_id: str = Field(description="该章节比较包对应的章节标识")
    dimensions: list[str] = Field(description="该章节内部使用的比较维度列表")
    items: list[ComparisonMatrixItem] = Field(description="该章节局部比较矩阵的条目列表")
    claim_bank: list[ClaimBankItem] = Field(default_factory=list, description="该章节的可复用候选论断列表")


class ComparatorOutput(BaseModel):
    """Comparator 的结构化输出。"""

    version: int = Field(description="输出结构版本号")
    topic_id: str = Field(description="当前主题标识")
    generated_at_utc: str = Field(description="输出生成时间")
    highlight_strategy: HighlightStrategy = Field(description="本次运行使用的高亮策略")
    section_matrices: list[SectionComparisonMatrix] = Field(description="按章节组织的比较矩阵列表")
    section_claim_seeds: list[SectionClaimSeed] = Field(
        default_factory=list,
        description="按章节组织的初始 claim seed 集合",
    )
    evidence_bank: list[EvidenceBankItem] = Field(default_factory=list, description="显式整理后的证据片段库")
