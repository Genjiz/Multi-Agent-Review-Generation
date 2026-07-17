"""Auditor 输出合同。"""

from __future__ import annotations

from typing import Any

from .common import StageOutputModel


class AuditorOutput(StageOutputModel):
    passed: bool
    issues: list[dict[str, Any] | str]
    stats: dict[str, Any]
