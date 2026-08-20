"""Comparator 的亮点控制与跨文献比较模式。"""

from __future__ import annotations

from typing import Any

from .runtime import LlmClient, invoke_stage


def run_comparator_control(
    *, client: LlmClient, prompt: str, payload: dict[str, Any]
) -> dict[str, Any]:
    """先对当前子主题的原始亮点进行 A/B/C 分级。"""

    return invoke_stage(
        client=client,
        agent_name="comparator_control",
        prompt=prompt,
        payload=payload,
    )


def run_comparator(*, client: LlmClient, prompt: str, payload: dict[str, Any]) -> dict[str, Any]:
    return invoke_stage(client=client, agent_name="comparator", prompt=prompt, payload=payload)
