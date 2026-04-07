"""Section Writer 阶段的输入输出合同模型。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from review_pipeline.agent_contracts.common import (
    AgentPaperContext,
    ClaimCitation,
    HighlightPayload,
    HighlightPayloadMeta,
    HighlightStrategy,
    ReferenceRegistry,
)
from review_pipeline.agent_contracts.comparator import ComparatorOutput
from review_pipeline.agent_contracts.planner import PlannerOutput


class SectionDraft(BaseModel):
    """单个章节的正文草稿。"""

    section_id: str = Field(description="章节唯一标识")
    title: str = Field(description="章节标题")
    markdown: str = Field(description="该章节的正文 markdown 草稿")
    used_paper_ids: list[str] = Field(description="该章节实际使用到的论文标识列表")


class SectionWriterOutput(BaseModel):
    """Section Writer 的结构化输出。"""

    version: int = Field(description="输出结构版本号")
    topic_id: str = Field(description="当前主题标识")
    highlight_strategy: HighlightStrategy = Field(description="本次运行使用的高亮信息策略")
    section_drafts: list[SectionDraft] = Field(description="当前调用产出的章节正文草稿列表")
    claim_citation: ClaimCitation = Field(description="当前调用正文对应的论断级引用映射结果")


class SectionWriterRevisionIssue(BaseModel):
    """描述一次局部修复中需要处理的一条具体问题。"""

    claim_id: str | None = Field(default=None, description="若问题可定位到具体 claim，则记录对应 claim_id")
    problem: str = Field(description="当前问题的简洁描述")
    requirement: str | None = Field(default=None, description="对修复结果的明确要求")


class SectionWriterRevisionRequest(BaseModel):
    """描述 section_writer 局部修复回合的修订任务。"""

    target: Literal["grounding_repair"] = Field(description="当前修复回合的目标类型")
    instructions: str = Field(description="本次修复回合的总说明")
    issues: list[SectionWriterRevisionIssue] = Field(default_factory=list, description="待修复问题列表")


class SectionWriterInput(BaseModel):
    """Section Writer 的运行时输入。"""

    topic_id: str = Field(description="当前主题标识")
    highlight_strategy: HighlightStrategy = Field(description="本次运行使用的高亮信息策略")
    planner_outline: PlannerOutput = Field(
        description="当前调用可见的 planner 输出视图；在按 section 运行时，通常只包含当前目标章节"
    )
    comparison_matrix: ComparatorOutput = Field(
        description="当前调用可见的 comparator 输出视图；在按 section 运行时，通常只保留当前章节相关条目"
    )
    reference_registry: ReferenceRegistry = Field(description="整次运行共享的引用注册表真值")
    papers: list[AgentPaperContext] = Field(description="当前调用优先使用的基础论文视图集合；通常已按章节裁剪")
    highlight_payload: HighlightPayload | None = Field(default=None, description="当前 agent 可见的高亮表征工件")
    highlight_payload_meta: HighlightPayloadMeta | None = Field(
        default=None,
        description="当前高亮表征工件的附加元数据",
    )
    revision_request: SectionWriterRevisionRequest | None = Field(
        default=None,
        description="可选的局部修复请求；存在时表示当前调用应在 previous_output 基础上仅修复 grounding 问题",
    )
    previous_output: SectionWriterOutput | None = Field(
        default=None,
        description="可选的上一轮 section_writer 输出；用于局部修复时保留已通过的正文与 claim 结构",
    )
