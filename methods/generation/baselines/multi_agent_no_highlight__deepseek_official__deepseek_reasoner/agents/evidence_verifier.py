"""证据核验智能体的首次核验与简化复核调用。"""

from __future__ import annotations

from typing import Any

from .runtime import LlmClient, invoke_stage


def run_evidence_verifier_initial(
    *, client: LlmClient, prompt: str, payload: dict[str, Any]
) -> dict[str, Any]:
    """运行一次完整全文证据核验。"""

    return invoke_stage(
        client=client,
        agent_name="evidence_verifier_initial",
        prompt=prompt,
        payload=payload,
    )


def run_evidence_verifier_recheck(
    *, client: LlmClient, prompt: str, payload: dict[str, Any]
) -> dict[str, Any]:
    """运行单轮修订后的简化复核。"""

    return invoke_stage(
        client=client,
        agent_name="evidence_verifier_recheck",
        prompt=prompt,
        payload=payload,
    )
