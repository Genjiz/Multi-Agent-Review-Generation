"""共享的 agent 合同模型定义。"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class HighlightStrategy(BaseModel):
    """描述一次运行中使用的高亮策略。"""

    strategy_id: str = Field(description="本次高亮策略的唯一标识")
    representation: Literal["raw_bullets", "compressed_claims", "hybrid"] = Field(
        description="高亮信息的表征方式"
    )
    source: Literal["auto_highlights", "author_highlights", "mixed"] = Field(
        description="高亮信息的来源"
    )
    injection_mode: str = Field(description="高亮信息注入到哪些 agent")
    planner_view: Literal["none", "highlights_only", "abstract_plus_highlights"] | None = Field(
        default=None,
        description="planner 如何组合使用 abstract 与 highlights",
    )
    notes: str | None = Field(default=None, description="对当前策略的补充说明")


class PaperRecord(BaseModel):
    """描述主题语料中的单篇论文记录。"""

    paper_id: str = Field(description="论文唯一标识")
    title: str = Field(description="论文标题")
    abstract: str = Field(description="论文摘要")
    auto_highlights: list[str] | None = Field(default=None, description="自动生成的高亮列表")
    author_highlights: list[str] | None = Field(default=None, description="作者提供的高亮列表")
    metadata: dict[str, Any] | None = Field(default=None, description="论文元数据")
    reference_entry: str | None = Field(default=None, description="参考文献条目文本")


class ReferenceEntryMetadata(BaseModel):
    """描述引用注册表条目中保留的论文元数据。"""

    year: int | None = Field(default=None, description="论文年份")
    venue: str = Field(default="", description="论文发表期刊或会议")
    doi: str = Field(default="", description="论文 DOI")
    authors: str = Field(default="", description="作者文本")
    keywords: str = Field(default="", description="关键词文本")


class ReferenceRegistryEntry(BaseModel):
    """描述 reference_registry 中单篇论文的引用条目。"""

    paper_id: str = Field(description="论文唯一标识")
    citation_index: int = Field(description="按注册表顺序分配的引用编号")
    citation_tag_numeric: str = Field(description="数字形式的引用标签，例如 [1]")
    citation_tag_id: str = Field(description="paper_id 形式的引用标签，例如 [@paper_001]")
    reference_entry: str = Field(description="最终参考文献条目文本")
    title: str = Field(description="论文标题")
    metadata: ReferenceEntryMetadata = Field(description="引用条目中保留的论文元数据")


class ReferenceRegistry(BaseModel):
    """描述整次运行共享的引用注册表真值。

    当前不由某个 agent 生成，而是主流程在调用各 agent 之前通过代码预先构建。
    """

    registry_version: int = Field(description="引用注册表结构版本")
    source_papers_jsonl: str = Field(description="生成该注册表的原始 papers.jsonl 路径")
    count: int = Field(description="注册表中论文条目数量")
    ordered_paper_ids: list[str] = Field(description="按引用顺序排列的 paper_id 列表")
    entries: dict[str, ReferenceRegistryEntry] = Field(description="paper_id 到引用条目的映射表")
    warnings: list[str] = Field(default_factory=list, description="构建注册表过程中的告警列表")


class ClaimCitationClaim(BaseModel):
    """描述正文中一条论断与其证据的映射。"""

    claim_id: str = Field(description="论断唯一标识")
    section_id: str = Field(description="该论断所属章节")
    claim_text: str = Field(description="已写入或即将写入正文的论断文本")
    cited_paper_ids: list[str] = Field(description="支撑该论断的论文标识列表")
    evidence_spans: list[str] = Field(default_factory=list, description="证据片段定位列表")
    support_level: Literal["strong", "medium", "weak", "none"] | None = Field(
        default=None,
        description="该论断当前的支撑强度",
    )
    status: Literal["supported", "weak", "unsupported"] = Field(description="该论断的支持状态")
    evidence_source: Literal["abstract", "auto_highlights", "author_highlights", "mixed"] = Field(
        description="该论断主要依赖的证据来源"
    )


class ClaimCitation(BaseModel):
    """描述整篇综述的论断级引用映射结果。

    它不是正文，也不是引用表，而是正文论断和证据之间的结构化对照表。
    当前实现中由 section_writer 首次生成，后续继续传给 intro_conclusion_writer 与 auditor。
    """

    version: int = Field(description="claim_citation 结构版本")
    topic_id: str = Field(description="当前主题标识")
    highlight_strategy: HighlightStrategy = Field(description="本次运行使用的高亮策略")
    claims: list[ClaimCitationClaim] = Field(description="当前正文中全部论断与证据的映射列表")
