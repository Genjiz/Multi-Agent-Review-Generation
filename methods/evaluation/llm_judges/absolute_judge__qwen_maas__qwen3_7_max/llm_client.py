"""Qwen 3.7 Max 的 OpenAI 协议 JSON 客户端。"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from typing import Any

from .config import QwenConfig


class ModelRequestError(RuntimeError):
    """模型请求失败或重试耗尽。"""


class ModelResponseError(RuntimeError):
    """模型响应为空或不是可用 JSON 对象。"""


class QwenJsonClient:
    """只服务当前实验单元的 Qwen 结构化输出客户端。"""

    def __init__(
        self,
        config: QwenConfig,
        *,
        requester: Callable[[dict[str, Any]], Any] | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._config = config
        self._requester = requester or _build_openai_requester(config)
        self._sleep = sleep

    def invoke(
        self,
        *,
        agent_name: str,
        prompt: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """发起一次 JSON 请求，并对限流、超时和服务端错误重试。"""

        request = {
            "model": self._config.model,
            "messages": [
                {
                    "role": "system",
                    "content": f"{prompt.strip()}\n\n必须只返回一个有效 JSON 对象。",
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        {"agent_name": agent_name, "input": payload},
                        ensure_ascii=False,
                    ),
                },
            ],
            "response_format": {"type": "json_object"},
            "max_tokens": 4096,
            "extra_body": {"enable_thinking": False},
        }
        attempts = self._config.max_retries + 1
        for attempt in range(attempts):
            try:
                response = self._requester(request)
                return _parse_response(response)
            except ModelResponseError:
                raise
            except Exception as exc:
                if not _is_retryable(exc) or attempt + 1 >= attempts:
                    raise ModelRequestError(
                        f"{agent_name} 模型请求失败，已尝试 {attempt + 1} 次："
                        f"{type(exc).__name__}"
                    ) from exc
                self._sleep(self._config.retry_base_seconds * (2**attempt))
        raise AssertionError("模型请求循环不应到达此处")


def _build_openai_requester(config: QwenConfig) -> Callable[[dict[str, Any]], Any]:
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise ModelRequestError("运行 Qwen 评估需要已安装 openai") from exc
    sdk_client = OpenAI(
        api_key=config.api_key,
        base_url=config.base_url,
        timeout=config.timeout_seconds,
        max_retries=0,
    )

    def request(arguments: dict[str, Any]) -> Any:
        return sdk_client.chat.completions.create(**arguments)

    return request


def _parse_response(response: Any) -> dict[str, Any]:
    try:
        content = response.choices[0].message.content
    except (AttributeError, IndexError, TypeError) as exc:
        raise ModelResponseError("模型响应缺少 choices[0].message.content") from exc
    if not isinstance(content, str) or not content.strip():
        raise ModelResponseError("模型响应内容为空")
    return _extract_json_object(content)


def _extract_json_object(content: str) -> dict[str, Any]:
    normalized = content.strip()
    try:
        payload = json.loads(normalized)
    except json.JSONDecodeError:
        payload = None
    if isinstance(payload, dict):
        return payload
    if payload is not None:
        raise ModelResponseError("模型响应 JSON 根节点必须是对象")

    decoder = json.JSONDecoder()
    for position, character in enumerate(normalized):
        if character != "{":
            continue
        try:
            candidate, _end = decoder.raw_decode(normalized[position:])
        except json.JSONDecodeError:
            continue
        if isinstance(candidate, dict):
            return candidate
    raise ModelResponseError("模型响应不包含有效 JSON 对象")


def _is_retryable(exc: Exception) -> bool:
    if isinstance(exc, TimeoutError) or type(exc).__name__ in {
        "APIConnectionError",
        "APITimeoutError",
        "ConnectError",
        "ConnectTimeout",
        "ReadTimeout",
        "RemoteProtocolError",
    }:
        return True
    status_code = getattr(exc, "status_code", None)
    if status_code is None:
        status_code = getattr(getattr(exc, "response", None), "status_code", None)
    return isinstance(status_code, int) and (status_code == 429 or status_code >= 500)
