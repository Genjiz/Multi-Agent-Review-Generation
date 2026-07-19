from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence


@dataclass(frozen=True, slots=True)
class RecordedCall:
    agent_name: str
    prompt: str
    payload: dict[str, Any]


class ScriptedFakeLlmClient:
    """按 agent 名称返回固定响应，并保留真实调用载荷。"""

    def __init__(
        self,
        responses: Mapping[str, Mapping[str, Any] | Sequence[Mapping[str, Any]]],
    ) -> None:
        self._responses: dict[str, list[dict[str, Any]]] = {}
        for name, payload in responses.items():
            if isinstance(payload, Mapping):
                self._responses[name] = [dict(payload)]
            else:
                self._responses[name] = [dict(item) for item in payload]
        self.calls: list[RecordedCall] = []

    def invoke(
        self,
        *,
        agent_name: str,
        prompt: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        self.calls.append(
            RecordedCall(
                agent_name=agent_name,
                prompt=prompt,
                payload=payload,
            )
        )
        if agent_name not in self._responses:
            raise AssertionError(f"未配置 fake 响应：{agent_name}")
        queued = self._responses[agent_name]
        if not queued:
            raise AssertionError(f"fake 响应已耗尽：{agent_name}")
        if len(queued) == 1:
            return dict(queued[0])
        return dict(queued.pop(0))
