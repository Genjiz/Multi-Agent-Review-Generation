"""Intro/Conclusion Writer 输出合同。"""

from __future__ import annotations

from typing import Any

from .common import StageOutputModel


class IntroConclusionWriterOutput(StageOutputModel):
    review_title: str
    intro_markdown: str
    conclusion_markdown: str
    global_storyline: dict[str, Any]
    intro_conclusion_claim_links: list[dict[str, Any]]
    used_paper_ids: list[str]
