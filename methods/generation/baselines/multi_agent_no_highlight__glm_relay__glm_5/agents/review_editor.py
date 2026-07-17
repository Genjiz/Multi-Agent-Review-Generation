"""Review Editor 阶段。"""

from __future__ import annotations

from typing import Any

from .runtime import LlmClient, invoke_stage


def run_review_editor(*, client: LlmClient, prompt: str, payload: dict[str, Any]) -> dict[str, Any]:
    return invoke_stage(client=client, agent_name="review_editor", prompt=prompt, payload=payload)
