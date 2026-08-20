"""agent 阶段调用的最小运行时。"""

from __future__ import annotations

import json
from typing import Any, Protocol

from ..contracts import stage_output_json_schema, validate_stage_output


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

    schema = stage_output_json_schema(agent_name)
    schema_prompt = (
        f"{prompt.strip()}\n\n"
        "输出必须直接匹配下面的 JSON Schema，不得把结果包在 outline、result、data 或其他外层键中；"
        "所有 required 字段都必须出现。\n"
        "JSON Schema:\n"
        f"{json.dumps(schema, ensure_ascii=False, separators=(',', ':'))}"
    )
    raw_output = client.invoke(
        agent_name=agent_name,
        prompt=schema_prompt,
        payload=payload,
    )
    if not isinstance(raw_output, dict):
        raise TypeError(f"{agent_name} 输出必须是对象")
    return validate_stage_output(agent_name, raw_output)
