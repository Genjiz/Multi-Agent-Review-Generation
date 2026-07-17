"""Comparator 输出合同。"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from .common import StageOutputModel


class ComparatorOutput(StageOutputModel):
    section_matrices: list[dict[str, Any]] = Field(min_length=1)
    evidence_bank: list[dict[str, Any]]
