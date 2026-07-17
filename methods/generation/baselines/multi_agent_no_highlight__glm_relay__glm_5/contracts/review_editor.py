"""Review Editor 输出合同。"""

from __future__ import annotations

from .common import StageOutputModel


class ReviewEditorOutput(StageOutputModel):
    edited_review_markdown: str
    edit_notes: list[str]
