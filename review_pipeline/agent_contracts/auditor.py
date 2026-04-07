"""Auditor 阶段的输入输出合同模型。"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from review_pipeline.agent_contracts.common import (
    ClaimCitation,
    HighlightPayload,
    HighlightPayloadMeta,
    HighlightStrategy,
    ReferenceRegistry,
)


class AuditThresholds(BaseModel):
    """描述审计阶段使用的阈值配置。"""

    min_claim_level_citation_coverage: float = Field(description="论断级引用覆盖率下限")
    max_unsupported_claim_rate: float = Field(description="无支持论断比例上限")


class AuditStats(BaseModel):
    """描述审计报告中的核心统计指标。"""

    total_claims: int = Field(description="审计到的论断总数")
    covered_claims: int = Field(description="被引用覆盖的论断数量")
    unsupported_claims: int = Field(description="判定为无支持的论断数量")
    coverage: float = Field(description="论断级引用覆盖率")
    unsupported_rate: float = Field(description="无支持论断比例")
    unknown_cited_paper_ids: int = Field(description="引用中未知 paper_id 的数量")
    strategy_mismatches: int = Field(description="highlight_strategy 不一致次数")


class AuditIssue(BaseModel):
    """描述 auditor 返回的一条结构化问题。"""

    model_config = ConfigDict(extra="allow")

    type: str = Field(description="问题类型标识")
    description: str = Field(description="问题的人类可读描述")
    location: dict[str, Any] | str | None = Field(default=None, description="问题定位信息")
    context: Any | None = Field(default=None, description="补充上下文信息")


class AuditDetails(BaseModel):
    """描述审计报告中的细粒度问题明细。"""

    model_config = ConfigDict(extra="allow")

    strategy_mismatches: list[str] = Field(default_factory=list, description="策略不一致明细")
    unknown_in_text_ids: list[str] = Field(default_factory=list, description="正文中未知引用标识明细")
    missing_registry_for_claim_ids: list[str] = Field(
        default_factory=list,
        description="claim_citation 中找不到注册表条目的 claim_id 列表",
    )
    claim_ids_missing_in_text: list[str] = Field(
        default_factory=list,
        description="claim_citation 中存在但正文中未找到的 claim_id 列表",
    )
    unknown_cited_paper_ids_details: list[dict[str, Any]] = Field(
        default_factory=list,
        description="未知 cited_paper_ids 的结构化明细",
    )
    unsupported_claims_details: list[dict[str, Any]] = Field(
        default_factory=list,
        description="无支持论断的结构化明细",
    )
    strategy_mismatch_details: list[dict[str, Any]] = Field(
        default_factory=list,
        description="highlight_strategy 不一致的结构化明细",
    )
    citation_mismatch_details: list[dict[str, Any]] = Field(
        default_factory=list,
        description="正文与 claim_citation 不一致的结构化明细",
    )


class AuditorInput(BaseModel):
    """Auditor 的运行时输入。"""

    topic_id: str = Field(description="当前主题标识")
    highlight_strategy: HighlightStrategy = Field(description="本次运行使用的高亮策略")
    review_file: str = Field(description="待审计综述文件路径")
    review_markdown: str = Field(description="待审计综述 markdown")
    claim_citation_file: str = Field(description="待审计 claim_citation 文件路径")
    claim_citation: ClaimCitation = Field(description="待审计的论断级引用映射")
    reference_registry_file: str = Field(description="待审计 reference_registry 文件路径")
    reference_registry: ReferenceRegistry = Field(description="整次运行共享的引用注册表真值")
    thresholds: AuditThresholds = Field(description="当前审计使用的阈值配置")
    highlight_payload: HighlightPayload | None = Field(default=None, description="当前 agent 可见的高亮表征工件")
    highlight_payload_meta: HighlightPayloadMeta | None = Field(
        default=None,
        description="当前高亮表征工件的附加元数据",
    )


class AuditorOutput(BaseModel):
    """Auditor 的结构化输出。"""

    ok: bool = Field(description="当前综述是否通过审计")
    review_file: str | None = Field(default=None, description="被审计综述文件路径")
    claim_citation_file: str | None = Field(default=None, description="被审计 claim_citation 文件路径")
    reference_registry: str = Field(description="被审计 reference_registry 文件路径")
    highlight_strategy: HighlightStrategy = Field(description="本次运行使用的高亮策略")
    thresholds: AuditThresholds | None = Field(default=None, description="审计使用的阈值配置")
    stats: AuditStats = Field(description="审计核心统计指标")
    errors: list[AuditIssue] = Field(description="阻止放行的严重问题列表")
    warnings: list[AuditIssue] = Field(description="需要关注但不一定阻止放行的问题列表")
    details: AuditDetails | None = Field(default=None, description="更细粒度的问题明细")
