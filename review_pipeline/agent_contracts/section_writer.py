"""Section Writer 阶段的输入输出合同模型。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from review_pipeline.agent_contracts.common import (
    AgentPaperContext,
    ClaimCitation,
    HighlightPayload,
    HighlightStrategy,
    ReferenceRegistry,
)
from review_pipeline.agent_contracts.comparator import ComparatorOutput, SectionComparisonMatrix
from review_pipeline.agent_contracts.planner import PlannerOutput


class SectionTaskSubsection(BaseModel):
    """单个章节任务下的小节任务。"""

    subsection_id: str = Field(description="小节唯一标识")
    title: str = Field(description="小节标题")
    objective: str = Field(description="小节需要完成的写作目标")


class SectionTask(BaseModel):
    """单个章节的写作任务真值。"""

    section_id: str = Field(description="章节唯一标识")
    title: str = Field(description="章节标题")
    objective: str = Field(description="该章节的核心写作目标")
    subsections: list[SectionTaskSubsection] = Field(default_factory=list, description="该章节下的小节任务列表")
    planned_paper_ids: list[str] = Field(description="该章节计划重点覆盖的论文标识列表")


class SectionClaimSeed(BaseModel):
    """单个章节的初始 claim seed。"""

    claim_id: str = Field(description="claim seed 的唯一标识")
    section_id: str = Field(description="该 claim seed 所属章节")
    claim_text: str = Field(description="可供 section_writer 继续写作的候选论断文本")
    cited_paper_ids: list[str] = Field(description="支持该候选论断的论文标识列表")
    evidence_spans: list[str] = Field(default_factory=list, description="支持该候选论断的证据片段定位列表")
    support_level: Literal["strong", "medium", "weak", "none"] | None = Field(
        default=None,
        description="该候选论断当前的支持强度",
    )
    status: Literal["supported", "weak", "unsupported"] = Field(description="该候选论断的支持状态")
    evidence_source: Literal["abstract", "auto_highlights", "author_highlights", "mixed"] = Field(
        description="该候选论断主要依赖的证据来源"
    )


class SectionClaimTraceClaim(BaseModel):
    """单个章节正文中的 claim trace 条目。"""

    claim_id: str = Field(description="正文论断的唯一标识")
    section_id: str = Field(description="该论断所属章节")
    claim_text: str = Field(description="已写入正文或可直接定位到正文的论断文本")
    source_claim_ids: list[str] = Field(description="该正文论断来源于哪些上游 claim seed")
    cited_paper_ids: list[str] = Field(description="支持该论断的论文标识列表")
    evidence_spans: list[str] = Field(default_factory=list, description="证据片段定位列表")
    support_level: Literal["strong", "medium", "weak", "none"] | None = Field(
        default=None,
        description="该正文论断当前的支持强度",
    )
    status: Literal["supported", "weak", "unsupported"] = Field(description="该正文论断的支持状态")
    evidence_source: Literal["abstract", "auto_highlights", "author_highlights", "mixed"] = Field(
        description="该正文论断主要依赖的证据来源"
    )


class SectionClaimTrace(BaseModel):
    """单个章节的正文 claim 与证据对齐结果。"""

    version: int = Field(description="输出结构版本号")
    topic_id: str = Field(description="当前主题标识")
    section_id: str = Field(description="当前章节标识")
    highlight_strategy: HighlightStrategy = Field(description="本次运行使用的高亮信息策略")
    claims: list[SectionClaimTraceClaim] = Field(description="当前章节正文与证据对齐列表")


class SectionWriterSectionInput(BaseModel):
    """单次 section_writer 调用可见的章节级输入。"""

    topic_id: str = Field(description="当前主题标识")
    highlight_strategy: HighlightStrategy = Field(description="本次运行使用的高亮信息策略")
    section_task: SectionTask = Field(description="当前章节的写作任务真值")
    section_matrix: SectionComparisonMatrix = Field(description="当前章节对应的比较矩阵视图")
    section_claim_seed: list[SectionClaimSeed] = Field(description="当前章节的初始 claim seed 列表")
    reference_registry: ReferenceRegistry = Field(description="整次运行共享的引用注册表真值")
    papers: list[AgentPaperContext] = Field(description="当前调用优先使用的基础论文视图集合")
    highlight_payload: HighlightPayload | None = Field(default=None, description="当前 agent 可见的高亮表征工件")
    revision_request: SectionWriterRevisionRequest | None = Field(
        default=None,
        description="可选的局部修复请求；存在时表示当前调用应在 previous_section_output 基础上仅修复 grounding 问题",
    )
    previous_section_output: SectionWriterSectionOutput | None = Field(
        default=None,
        description="可选的上一轮章节级输出；用于局部修复时保留已通过的正文与 claim trace",
    )


class SectionWriterSectionOutput(BaseModel):
    """单次 section_writer 调用的章节级输出。"""

    section_draft: SectionDraft = Field(description="当前章节的正文草稿")
    section_claim_trace: SectionClaimTrace = Field(description="当前章节正文中的 claim trace")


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
    revision_request: SectionWriterRevisionRequest | None = Field(
        default=None,
        description="可选的局部修复请求；存在时表示当前调用应在 previous_output 基础上仅修复 grounding 问题",
    )
    previous_output: SectionWriterOutput | None = Field(
        default=None,
        description="可选的上一轮 section_writer 输出；用于局部修复时保留已通过的正文与 claim 结构",
    )


class SectionWriterStageOutput(SectionWriterOutput):
    """Section Writer 的阶段级聚合输出，保留 runtime 落盘兼容语义。"""

    pass

SectionWriterSectionInput.model_rebuild()
SectionWriterSectionOutput.model_rebuild()
