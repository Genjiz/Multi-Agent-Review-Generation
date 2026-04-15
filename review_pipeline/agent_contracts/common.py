"""共享 agent 合同模型定义。"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


HighlightRepresentation = Literal["none", "r1", "r3", "r5"]
HighlightPayloadRepresentation = Literal["r1", "r3", "r5"]
HighlightSource = Literal["author_highlights"]
HighlightInjectionMode = Literal[
    "none",
    "planner_only",
    "section_writer_only",
    "planner_and_section_writer",
    "all_highlight_consumers",
]
HighlightFacet = Literal[
    "research_object",
    "proposed_idea",
    "technical_key",
    "empirical_gain",
    "practical_value",
    "limitation",
    "other",
]


class HighlightStrategy(BaseModel):
    """描述一次运行中使用的高亮实验策略。"""

    strategy_id: str = Field(description="本次高亮策略的唯一标识")
    representation: HighlightRepresentation = Field(description="高亮表征方式")
    source: HighlightSource = Field(description="高亮来源")
    injection_mode: HighlightInjectionMode = Field(description="高亮信息注入到哪些 agent")
    notes: str | None = Field(default=None, description="对当前策略的补充说明")

    @model_validator(mode="after")
    def validate_no_highlight_baseline(self) -> "HighlightStrategy":
        """无高亮基线必须同时关闭表征与注入，避免出现半开状态。"""

        uses_no_highlight_representation = self.representation == "none"
        uses_no_highlight_injection = self.injection_mode == "none"
        if uses_no_highlight_representation != uses_no_highlight_injection:
            raise ValueError("representation=none 与 injection_mode=none 必须同时出现")
        return self


class PaperRecord(BaseModel):
    """描述主题语料中的原始论文记录。"""

    paper_id: str = Field(description="论文唯一标识")
    title: str = Field(description="论文标题")
    abstract: str = Field(description="论文摘要")
    auto_highlights: list[str] | None = Field(default=None, description="自动生成的高亮列表")
    author_highlights: list[str] | None = Field(default=None, description="作者提供的高亮列表")
    metadata: dict[str, Any] | None = Field(default=None, description="论文元数据")
    reference_entry: str | None = Field(default=None, description="参考文献条目文本")


class AgentPaperContext(BaseModel):
    """描述传递给 agent 的基础论文视图，不包含原始 highlights。"""

    paper_id: str = Field(description="论文唯一标识")
    title: str = Field(description="论文标题")
    abstract: str = Field(description="论文摘要")
    metadata: dict[str, Any] | None = Field(default=None, description="论文元数据")
    reference_entry: str | None = Field(default=None, description="参考文献条目文本")


class HighlightEvidenceRef(BaseModel):
    """描述 R5 claim card 可回溯的证据锚点。"""

    source: Literal["author_highlights", "abstract"] = Field(description="证据来源")
    ref: str = Field(description="证据定位锚点")
    text: str = Field(description="证据文本")


class R1HighlightUnit(BaseModel):
    """描述 R1 表征中的原始高亮条目。"""

    highlight_id: str = Field(description="高亮条目的稳定标识")
    text: str = Field(description="原始 author highlight 文本")


class R3HighlightUnit(BaseModel):
    """描述 R3 表征中的 facet-tagged 高亮条目。"""

    highlight_id: str = Field(description="高亮条目的稳定标识")
    text: str = Field(description="原始 author highlight 文本")
    facet: HighlightFacet = Field(description="受控 facet 标签")


class R5ClaimCard(BaseModel):
    """描述 R5 表征中的 claim card。"""

    claim_id: str = Field(description="claim card 的稳定标识")
    claim_text: str = Field(description="保守规范化后的 claim 文本")
    claim_type: HighlightFacet = Field(description="claim card 的受控类型")
    evidence_refs: list[HighlightEvidenceRef] = Field(description="可回溯证据锚点列表")


class HighlightPayloadMeta(BaseModel):
    """描述 highlight payload 的附加元数据。"""

    representation: HighlightPayloadRepresentation = Field(description="当前工件的表征类型")
    source: HighlightSource = Field(description="当前工件的高亮来源")
    schema_version: str = Field(description="工件结构版本")
    strategy_id: str | None = Field(default=None, description="对应的 highlight_strategy.strategy_id")
    artifact_path: str | None = Field(default=None, description="当前工件文件路径")


class HighlightPayload(BaseModel):
    """描述由 runtime 注入给 agent 的高亮表征工件。"""

    topic_id: str = Field(description="当前主题标识")
    representation: HighlightPayloadRepresentation = Field(description="当前工件的表征类型")
    source: HighlightSource = Field(description="当前工件的高亮来源")
    schema_version: str = Field(description="工件结构版本")
    papers: list[dict[str, Any]] = Field(description="按表征形式组织的论文高亮工件列表")

    @model_validator(mode="after")
    def validate_representation_shape(self) -> "HighlightPayload":
        normalized_papers: list[dict[str, Any]] = []
        for paper in self.papers:
            if not isinstance(paper, dict):
                raise ValueError("highlight_payload.papers 必须是对象列表")

            paper_id = paper.get("paper_id")
            if not isinstance(paper_id, str) or not paper_id.strip():
                raise ValueError("每个 highlight payload paper 都必须包含非空 paper_id")

            normalized_paper: dict[str, Any] = {"paper_id": paper_id}
            if self.representation == "r1":
                units = paper.get("highlight_units")
                if not isinstance(units, list):
                    raise ValueError("R1 payload 必须包含 highlight_units")
                normalized_paper["highlight_units"] = [R1HighlightUnit.model_validate(unit) for unit in units]
            elif self.representation == "r3":
                units = paper.get("highlight_units")
                if not isinstance(units, list):
                    raise ValueError("R3 payload 必须包含 highlight_units")
                normalized_paper["highlight_units"] = [R3HighlightUnit.model_validate(unit) for unit in units]
            else:
                claim_cards = paper.get("claim_cards")
                if not isinstance(claim_cards, list):
                    raise ValueError("R5 payload 必须包含 claim_cards")
                normalized_paper["claim_cards"] = [R5ClaimCard.model_validate(card) for card in claim_cards]

            normalized_papers.append(normalized_paper)

        self.papers = normalized_papers
        return self


class ReferenceEntryMetadata(BaseModel):
    """描述引用注册表条目中的论文元数据。"""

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
    """描述整次运行共享的引用注册表真值。"""

    registry_version: int = Field(description="引用注册表结构版本")
    source_papers_jsonl: str = Field(description="生成该注册表的原始 papers.jsonl 路径")
    count: int = Field(description="注册表中的论文条目数量")
    ordered_paper_ids: list[str] = Field(description="按引用顺序排列的 paper_id 列表")
    entries: dict[str, ReferenceRegistryEntry] = Field(description="paper_id 到引用条目的映射表")
    warnings: list[str] = Field(default_factory=list, description="构建注册表过程中的告警列表")


class ClaimCitationClaim(BaseModel):
    """描述正文中的一条论断与其证据的映射。"""

    claim_id: str = Field(description="论断唯一标识")
    section_id: str = Field(description="该论断所属章节")
    claim_text: str = Field(description="已写入或即将写入正文的论断文本")
    cited_paper_ids: list[str] = Field(description="支持该论断的论文标识列表")
    evidence_spans: list[str] = Field(default_factory=list, description="证据片段定位列表")
    support_level: Literal["strong", "medium", "weak", "none"] | None = Field(
        default=None,
        description="该论断当前的支持强度",
    )
    status: Literal["supported", "weak", "unsupported"] = Field(description="该论断的支持状态")
    evidence_source: Literal["abstract", "auto_highlights", "author_highlights", "mixed"] = Field(
        description="该论断主要依赖的证据来源"
    )


class ClaimCitation(BaseModel):
    """描述整篇综述的论断级引用映射结果。"""

    version: int = Field(description="claim_citation 结构版本")
    topic_id: str = Field(description="当前主题标识")
    highlight_strategy: HighlightStrategy = Field(description="本次运行使用的高亮策略")
    claims: list[ClaimCitationClaim] = Field(description="当前正文中全部论断与证据的映射列表")
