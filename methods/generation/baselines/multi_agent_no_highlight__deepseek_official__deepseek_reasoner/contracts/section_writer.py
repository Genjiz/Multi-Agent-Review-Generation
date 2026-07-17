"""Section Writer 输出合同。"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from .common import StageOutputModel


class SectionWriterOutput(StageOutputModel):
    section_drafts: list[dict[str, Any]] = Field(min_length=1)
    claim_citation: dict[str, Any]
