"""agent 阶段调用的最小运行时。"""

from __future__ import annotations

from typing import Any, Protocol

from ..contracts import validate_stage_output


class LlmClient(Protocol):
    """Task 4 将实现的本单元专属客户端接口。"""

    def invoke(
        self,
        *,
        agent_name: str,
        prompt: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]: ...


def invoke_stage(
    *,
    client: LlmClient,
    agent_name: str,
    prompt: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """调用模型并立即执行阶段合同校验。"""

    raw_output = client.invoke(
        agent_name=agent_name,
        prompt=prompt,
        payload=payload,
    )
    if not isinstance(raw_output, dict):
        raise TypeError(f"{agent_name} 输出必须是对象")
    return validate_stage_output(agent_name, raw_output)
