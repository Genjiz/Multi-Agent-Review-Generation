from __future__ import annotations

import sys
import types
import unittest
from pathlib import Path

from review_pipeline.llm.adapter import LLMRuntimeConfig, create_model, extract_json_object, invoke_json
from scripts.llm_adapter import (
    LLMRuntimeConfig as ScriptLLMRuntimeConfig,
    create_model as script_create_model,
    extract_json_object as script_extract_json_object,
    invoke_json as script_invoke_json,
)


class TestLLMAdapterJsonExtraction(unittest.TestCase):
    def test_script_wrapper_reexports_package_llm_api(self) -> None:
        self.assertIs(ScriptLLMRuntimeConfig, LLMRuntimeConfig)
        self.assertIs(script_create_model, create_model)
        self.assertIs(script_extract_json_object, extract_json_object)
        self.assertIs(script_invoke_json, invoke_json)

    def test_extract_direct_json(self) -> None:
        payload = extract_json_object('{"a": 1, "b": "x"}')
        self.assertEqual(payload["a"], 1)
        self.assertEqual(payload["b"], "x")

    def test_extract_json_from_fenced_block(self) -> None:
        text = "Here is output:\n```json\n{\"ok\": true, \"n\": 2}\n```"
        payload = extract_json_object(text)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["n"], 2)

    def test_extract_json_uses_last_valid_object_when_think_preface_contains_braces(self) -> None:
        text = (
            "<think>\n"
            "先举一个示例对象：{\"draft\": true}\n"
            "这个示例不是最终答案。\n"
            "</think>\n"
            "{\"ok\": true, \"n\": 2}"
        )
        payload = extract_json_object(text)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["n"], 2)

    def test_extract_json_prefers_outer_object_over_nested_tail_object(self) -> None:
        text = (
            "<think>\n"
            "中间可能会出现对象示例：{\"draft\": true}\n"
            "</think>\n"
            "{\"meta\": {\"n\": 2}, \"sections\": [{\"section_id\": \"sec_01\"}]}"
        )
        payload = extract_json_object(text)
        self.assertEqual(payload["meta"]["n"], 2)
        self.assertEqual(payload["sections"][0]["section_id"], "sec_01")

    def test_extract_json_repairs_unescaped_quote_inside_string_value(self) -> None:
        text = (
            "{"
            "\"judge_model\": \"qwen3.5-plus\", "
            "\"topic_id\": \"topic_001\", "
            "\"candidate_id\": \"MA-A_run01\", "
            "\"scores\": {\"coverage\": 10}, "
            "\"dimension_reasons\": {"
            "\"coverage\": \"语言规范，术语使用准确（如“宏观 F1\"、“变分自编码器”）。\""
            "}, "
            "\"overall_summary\": \"整体较好。\", "
            "\"confidence\": 0.95"
            "}"
        )

        payload = extract_json_object(text)

        self.assertEqual(payload["judge_model"], "qwen3.5-plus")
        self.assertEqual(payload["scores"]["coverage"], 10)
        self.assertIn("宏观 F1", payload["dimension_reasons"]["coverage"])

    def test_extract_invalid_raises(self) -> None:
        with self.assertRaises(ValueError):
            extract_json_object("not json")

    def test_create_model_passes_extra_body(self) -> None:
        fake_mod = types.ModuleType("fake_adapter_mod")

        class FakeModel:
            def __init__(self, **kwargs) -> None:
                self.kwargs = kwargs

        fake_mod.FakeModel = FakeModel
        sys.modules["fake_adapter_mod"] = fake_mod
        try:
            cfg = LLMRuntimeConfig(
                adapter="fake_adapter_mod.FakeModel",
                model="x-model",
                extra_body={"enable_thinking": True},
                temperature=None,
                max_tokens=None,
            )
            model = create_model(cfg)
            self.assertEqual(model.kwargs["model"], "x-model")
            self.assertEqual(model.kwargs["extra_body"], {"enable_thinking": True})
            self.assertNotIn("temperature", model.kwargs)
            self.assertNotIn("max_tokens", model.kwargs)
        finally:
            sys.modules.pop("fake_adapter_mod", None)

    def test_create_model_passes_timeout(self) -> None:
        fake_mod = types.ModuleType("fake_adapter_mod")

        class FakeModel:
            def __init__(self, **kwargs) -> None:
                self.kwargs = kwargs

        fake_mod.FakeModel = FakeModel
        sys.modules["fake_adapter_mod"] = fake_mod
        try:
            cfg = LLMRuntimeConfig(
                adapter="fake_adapter_mod.FakeModel",
                model="x-model",
                temperature=None,
                max_tokens=None,
                timeout=45.0,
            )
            model = create_model(cfg)
            self.assertEqual(model.kwargs["timeout"], 45.0)
        finally:
            sys.modules.pop("fake_adapter_mod", None)

    def test_create_model_passes_max_retries(self) -> None:
        fake_mod = types.ModuleType("fake_adapter_mod")

        class FakeModel:
            def __init__(self, **kwargs) -> None:
                self.kwargs = kwargs

        fake_mod.FakeModel = FakeModel
        sys.modules["fake_adapter_mod"] = fake_mod
        try:
            cfg = LLMRuntimeConfig(
                adapter="fake_adapter_mod.FakeModel",
                model="x-model",
                temperature=None,
                max_tokens=None,
                max_retries=0,
            )
            model = create_model(cfg)
            self.assertEqual(model.kwargs["max_retries"], 0)
        finally:
            sys.modules.pop("fake_adapter_mod", None)

    def test_invoke_json_streaming(self) -> None:
        class Chunk:
            def __init__(self, content: str) -> None:
                self.content = content

        class StreamModel:
            def stream(self, _request: str):
                yield Chunk('{"ok": ')
                yield Chunk("true}")

        streamed_parts: list[str] = []
        out = invoke_json(
            model=StreamModel(),
            agent_name="custom_json_agent",
            prompt_text="prompt",
            payload={"x": 1},
            stream=True,
            stream_handler=lambda s: streamed_parts.append(s),
        )
        self.assertEqual(out, {"ok": True})
        self.assertEqual(streamed_parts, ['{"ok": ', "true}"])

    def test_invoke_json_includes_format_instructions_in_request(self) -> None:
        class CaptureModel:
            def __init__(self) -> None:
                self.request = ""

            def invoke(self, request: str):
                self.request = request

                class Response:
                    content = '{"ok": true}'

                return Response()

        model = CaptureModel()
        out = invoke_json(
            model=model,
            agent_name="custom_json_agent",
            prompt_text="prompt",
            payload={"x": 1},
            format_instructions="FORMAT BLOCK",
        )

        self.assertEqual(out, {"ok": True})
        self.assertIn("FORMAT BLOCK", model.request)
        self.assertIn("# Runtime Input (custom_json_agent)", model.request)

    def test_invoke_json_retries_when_planner_fragment_lacks_required_keys(self) -> None:
        class RetryModel:
            def __init__(self) -> None:
                self.calls = 0

            def invoke(self, _request: str):
                self.calls += 1

                class Response:
                    content = ""

                response = Response()
                if self.calls == 1:
                    response.content = (
                        "<think>\n"
                        "这里只是思维链中的片段："
                        "{\"representation\": \"r1\", \"source\": \"author_highlights\"}\n"
                        "</think>"
                    )
                else:
                    response.content = (
                        "{\"topic_id\": \"topic_001\", "
                        "\"sections\": [], "
                        "\"coverage_plan\": [], "
                        "\"constraints\": {}}"
                    )
                return response

        model = RetryModel()
        out = invoke_json(
            model=model,
            agent_name="planner",
            prompt_text="prompt",
            payload={"x": 1},
            max_retries=1,
        )

        self.assertEqual(out["topic_id"], "topic_001")
        self.assertEqual(model.calls, 2)

    def test_invoke_json_review_absolute_judge_rejects_nested_scores_fragment(self) -> None:
        class FragmentModel:
            def invoke(self, _request: str):
                class Response:
                    content = "<think>{\"coverage\": 10}</think>"

                return Response()

        with self.assertRaises(RuntimeError):
            invoke_json(
                model=FragmentModel(),
                agent_name="review_absolute_judge",
                prompt_text="prompt",
                payload={"x": 1},
                max_retries=0,
            )

    def test_invoke_json_saves_request_and_raw_response(self) -> None:
        class CaptureModel:
            def invoke(self, _request: str):
                class Response:
                    content = '```json\n{"ok": true}\n```'

                return Response()

        root = Path(__file__).resolve().parents[1]
        tmpdir = root / "runs" / "_mock" / "test_llm_adapter_logs"
        if tmpdir.exists():
            for child in tmpdir.iterdir():
                child.unlink()
        else:
            tmpdir.mkdir(parents=True, exist_ok=True)
        request_path = tmpdir / "request.txt"
        response_path = tmpdir / "response.txt"
        try:
            out = invoke_json(
                model=CaptureModel(),
                agent_name="custom_json_agent",
                prompt_text="prompt",
                payload={"x": 1},
                format_instructions="FORMAT BLOCK",
                request_dump_path=request_path,
                response_dump_path=response_path,
            )

            self.assertEqual(out, {"ok": True})
            self.assertTrue(request_path.exists())
            self.assertTrue(response_path.exists())
            self.assertIn("FORMAT BLOCK", request_path.read_text(encoding="utf-8"))
            self.assertIn("# Runtime Input (custom_json_agent)", request_path.read_text(encoding="utf-8"))
            self.assertEqual(response_path.read_text(encoding="utf-8"), '```json\n{"ok": true}\n```')
        finally:
            for child in tmpdir.iterdir():
                child.unlink()
            tmpdir.rmdir()


if __name__ == "__main__":
    unittest.main()
