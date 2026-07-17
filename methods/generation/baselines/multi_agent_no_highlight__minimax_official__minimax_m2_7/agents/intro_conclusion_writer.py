"""Intro/Conclusion Writer 阶段。"""

from __future__ import annotations

from typing import Any

from .runtime import LlmClient, invoke_stage


def run_intro_conclusion_writer(
    *, client: LlmClient, prompt: str, payload: dict[str, Any]
) -> dict[str, Any]:
    return invoke_stage(
        client=client,
        agent_name="intro_conclusion_writer",
        prompt=prompt,
        payload=payload,
    )
