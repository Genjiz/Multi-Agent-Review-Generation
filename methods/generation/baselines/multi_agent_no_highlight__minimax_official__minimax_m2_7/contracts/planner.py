"""Planner 输出合同。"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from .common import StageOutputModel


class PlannerOutput(StageOutputModel):
    sections: list[dict[str, Any]] = Field(min_length=1)
    coverage_plan: list[dict[str, Any]]
    constraints: dict[str, Any]
