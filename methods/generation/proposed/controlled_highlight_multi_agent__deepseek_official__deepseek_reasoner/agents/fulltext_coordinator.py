"""全文统筹智能体首次调用阶段。"""

from __future__ import annotations

from typing import Any

from .runtime import LlmClient, invoke_stage


def run_fulltext_coordinator_initial(
    *, client: LlmClient, prompt: str, payload: dict[str, Any]
) -> dict[str, Any]:
    """生成一篇结构完整、可继续审核的综述初稿。"""

    return invoke_stage(
        client=client,
        agent_name="fulltext_coordinator_initial",
        prompt=prompt,
        payload=payload,
    )


def run_fulltext_coordinator_revision(
    *, client: LlmClient, prompt: str, payload: dict[str, Any]
) -> dict[str, Any]:
    """依据稳定核验报告执行最多一次受约束修订。"""

    return invoke_stage(
        client=client,
        agent_name="fulltext_coordinator_revision",
        prompt=prompt,
        payload=payload,
    )
