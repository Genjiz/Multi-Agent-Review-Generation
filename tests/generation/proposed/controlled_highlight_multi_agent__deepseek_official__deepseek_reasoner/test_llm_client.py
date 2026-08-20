from __future__ import annotations

import importlib
import importlib.util
import json
import unittest
from types import SimpleNamespace


PACKAGE = (
    "methods.generation.proposed."
    "controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner"
)


class _RetryableError(RuntimeError):
    def __init__(self, status_code: int) -> None:
        super().__init__(f"status={status_code}")
        self.status_code = status_code


class APIConnectionError(RuntimeError):
    """模拟 OpenAI SDK 的瞬时连接异常。"""


class DeepSeekJsonClientTests(unittest.TestCase):
    def _load_modules(self):
        module_name = f"{PACKAGE}.llm_client"
        try:
            spec = importlib.util.find_spec(module_name)
        except ModuleNotFoundError:
            spec = None
        self.assertIsNotNone(spec, f"缺少 DeepSeek 客户端模块：{module_name}")
        return importlib.import_module(f"{PACKAGE}.config"), importlib.import_module(module_name)

    @staticmethod
    def _response(content: str):
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
        )

    def test_builds_openai_json_request_and_returns_object(self) -> None:
        config_module, client_module = self._load_modules()
        requests: list[dict[str, object]] = []

        def requester(request: dict[str, object]):
            requests.append(request)
            return self._response('{"topic_id":"topic_001"}')

        client = client_module.DeepSeekJsonClient(
            config_module.DeepSeekConfig(
                base_url="https://api.deepseek.com",
                api_key="fixture-secret",
                api_style="openai",
                model="deepseek-reasoner",
            ),
            requester=requester,
            sleep=lambda _seconds: None,
        )

        payload = client.invoke(
            agent_name="planner",
            prompt="只返回 JSON",
            payload={"topic_id": "topic_001", "中文": "保留"},
        )

        self.assertEqual(payload, {"topic_id": "topic_001"})
        self.assertEqual(requests[0]["model"], "deepseek-reasoner")
        self.assertEqual(requests[0]["response_format"], {"type": "json_object"})
        messages = requests[0]["messages"]
        self.assertEqual(messages[0]["role"], "system")
        self.assertIn("保留", messages[1]["content"])

    def test_extracts_json_from_code_fence_or_surrounding_text(self) -> None:
        config_module, client_module = self._load_modules()
        contents = iter(
            [
                '```json\n{"value": 1}\n```',
                '结果如下： {"value": 2, "nested": {"ok": true}} 请查收。',
            ]
        )
        client = client_module.DeepSeekJsonClient(
            config_module.DeepSeekConfig(
                base_url="https://api.deepseek.com",
                api_key="fixture-secret",
                api_style="openai",
                model="deepseek-reasoner",
            ),
            requester=lambda _request: self._response(next(contents)),
            sleep=lambda _seconds: None,
        )

        self.assertEqual(client.invoke(agent_name="a", prompt="p", payload={}), {"value": 1})
        self.assertEqual(
            client.invoke(agent_name="b", prompt="p", payload={}),
            {"value": 2, "nested": {"ok": True}},
        )

    def test_retries_429_and_5xx_then_succeeds(self) -> None:
        config_module, client_module = self._load_modules()
        events: list[int] = []

        def requester(_request: dict[str, object]):
            attempt = len(events)
            events.append(attempt)
            if attempt == 0:
                raise _RetryableError(429)
            if attempt == 1:
                raise _RetryableError(503)
            return self._response(json.dumps({"ok": True}))

        client = client_module.DeepSeekJsonClient(
            config_module.DeepSeekConfig(
                base_url="https://api.deepseek.com",
                api_key="fixture-secret",
                api_style="openai",
                model="deepseek-reasoner",
                max_retries=2,
                retry_base_seconds=0,
            ),
            requester=requester,
            sleep=lambda _seconds: None,
        )

        self.assertEqual(client.invoke(agent_name="planner", prompt="p", payload={}), {"ok": True})
        self.assertEqual(len(events), 3)

    def test_retries_timeout_then_succeeds(self) -> None:
        config_module, client_module = self._load_modules()
        attempts = 0

        def requester(_request: dict[str, object]):
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise TimeoutError("temporary timeout")
            return self._response('{"ok":true}')

        client = client_module.DeepSeekJsonClient(
            config_module.DeepSeekConfig(
                base_url="https://api.deepseek.com",
                api_key="fixture-secret",
                api_style="openai",
                model="deepseek-reasoner",
                max_retries=1,
                retry_base_seconds=0,
            ),
            requester=requester,
            sleep=lambda _seconds: None,
        )

        self.assertEqual(client.invoke(agent_name="planner", prompt="p", payload={}), {"ok": True})
        self.assertEqual(attempts, 2)

    def test_retries_api_connection_error_then_succeeds(self) -> None:
        config_module, client_module = self._load_modules()
        attempts = 0

        def requester(_request: dict[str, object]):
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise APIConnectionError("temporary TLS EOF")
            return self._response('{"ok":true}')

        client = client_module.DeepSeekJsonClient(
            config_module.DeepSeekConfig(
                base_url="https://api.deepseek.com",
                api_key="fixture-secret",
                api_style="openai",
                model="deepseek-reasoner",
                max_retries=1,
                retry_base_seconds=0,
            ),
            requester=requester,
            sleep=lambda _seconds: None,
        )

        self.assertEqual(client.invoke(agent_name="planner", prompt="p", payload={}), {"ok": True})
        self.assertEqual(attempts, 2)

    def test_default_network_policy_attempts_at_most_three_requests(self) -> None:
        config_module, client_module = self._load_modules()
        attempts = 0

        def always_busy(_request: dict[str, object]):
            nonlocal attempts
            attempts += 1
            raise _RetryableError(429)

        client = client_module.DeepSeekJsonClient(
            config_module.DeepSeekConfig(
                base_url="https://api.deepseek.com",
                api_key="fixture-secret",
                api_style="openai",
                model="deepseek-reasoner",
                retry_base_seconds=0,
            ),
            requester=always_busy,
            sleep=lambda _seconds: None,
        )

        with self.assertRaises(client_module.ModelRequestError):
            client.invoke(agent_name="planner", prompt="p", payload={})
        self.assertEqual(attempts, 3)

    def test_empty_malformed_and_retry_exhaustion_are_explicit(self) -> None:
        config_module, client_module = self._load_modules()
        base_config = config_module.DeepSeekConfig(
            base_url="https://api.deepseek.com",
            api_key="fixture-secret",
            api_style="openai",
            model="deepseek-reasoner",
            max_retries=1,
            retry_base_seconds=0,
        )
        for content in ("", "not-json", "[]"):
            with self.subTest(content=content):
                client = client_module.DeepSeekJsonClient(
                    base_config,
                    requester=lambda _request, value=content: self._response(value),
                    sleep=lambda _seconds: None,
                )
                with self.assertRaises(client_module.ModelResponseError):
                    client.invoke(agent_name="planner", prompt="p", payload={})

        attempts = 0

        def always_busy(_request: dict[str, object]):
            nonlocal attempts
            attempts += 1
            raise _RetryableError(429)

        client = client_module.DeepSeekJsonClient(
            base_config,
            requester=always_busy,
            sleep=lambda _seconds: None,
        )
        with self.assertRaises(client_module.ModelRequestError):
            client.invoke(agent_name="planner", prompt="p", payload={})
        self.assertEqual(attempts, 2)


if __name__ == "__main__":
    unittest.main()
