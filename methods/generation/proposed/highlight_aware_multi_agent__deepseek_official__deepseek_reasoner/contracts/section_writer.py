"""Section Writer 输出合同。"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from .common import StageOutputModel


class SectionDraft(BaseModel):
    """单个正文小节，字段名不得由模型自由替换。"""

    model_config = ConfigDict(extra="allow")

    section_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    markdown: str = Field(min_length=10)
    used_paper_ids: list[str] = Field(min_length=1)


class ClaimRecord(BaseModel):
    """可核查主张与稳定论文 ID 的绑定。"""

    model_config = ConfigDict(extra="allow")

    claim_id: str = Field(min_length=1)
    section_id: str = Field(min_length=1)
    claim_text: str = Field(min_length=5)
    cited_paper_ids: list[str] = Field(min_length=1)


class ClaimCitation(BaseModel):
    claims: list[ClaimRecord] = Field(min_length=1)


class SectionWriterOutput(StageOutputModel):
    section_drafts: list[SectionDraft] = Field(min_length=1)
    claim_citation: ClaimCitation
