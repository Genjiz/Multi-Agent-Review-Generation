from __future__ import annotations

import os
import unittest
from unittest.mock import patch


class TestLLMProfiles(unittest.TestCase):
    def test_resolve_kimi_profile_from_env(self) -> None:
        from review_pipeline.llm.profiles import resolve_llm_profile

        with patch.dict(
            os.environ,
            {
                "KIMI_MODEL": "kimi-k2.5",
                "KIMI_BASE_URL": "https://dashscope.aliyuncs.com/compatible-mode/v1",
                "KIMI_API_KEY": "dummy",
            },
            clear=False,
        ):
            resolved = resolve_llm_profile("kimi")

        self.assertEqual(resolved["profile"], "kimi")
        self.assertEqual(resolved["model"], "kimi-k2.5")
        self.assertEqual(resolved["base_url"], "https://dashscope.aliyuncs.com/compatible-mode/v1")
        self.assertEqual(resolved["api_key_env"], "KIMI_API_KEY")

    def test_resolve_qwen_profile_from_env(self) -> None:
        from review_pipeline.llm.profiles import resolve_llm_profile

        with patch.dict(
            os.environ,
            {
                "QWEN_MODEL": "qwen3.5-plus",
                "QWEN_BASE_URL": "https://dashscope.aliyuncs.com/compatible-mode/v1",
                "QWEN_API_KEY": "dummy",
            },
            clear=False,
        ):
            resolved = resolve_llm_profile("qwen")

        self.assertEqual(resolved["profile"], "qwen")
        self.assertEqual(resolved["model"], "qwen3.5-plus")
        self.assertEqual(resolved["base_url"], "https://dashscope.aliyuncs.com/compatible-mode/v1")
        self.assertEqual(resolved["api_key_env"], "QWEN_API_KEY")

    def test_resolve_deepseek_profile_from_env(self) -> None:
        from review_pipeline.llm.profiles import resolve_llm_profile

        with patch.dict(
            os.environ,
            {
                "DEEPSEEK_MODEL": "deepseek-reasoner",
                "DEEPSEEK_BASE_URL": "https://api.deepseek.com",
                "DEEPSEEK_API_KEY": "dummy",
            },
            clear=False,
        ):
            resolved = resolve_llm_profile("deepseek")

        self.assertEqual(resolved["profile"], "deepseek")
        self.assertEqual(resolved["model"], "deepseek-reasoner")
        self.assertEqual(resolved["base_url"], "https://api.deepseek.com")
        self.assertEqual(resolved["api_key_env"], "DEEPSEEK_API_KEY")

    def test_resolve_runtime_llm_config_supports_profile_only(self) -> None:
        from review_pipeline.llm.profiles import resolve_runtime_llm_config

        with patch.dict(
            os.environ,
            {
                "GLM_MODEL": "glm-4.5",
                "GLM_BASE_URL": "https://open.bigmodel.cn/api/paas/v4",
                "GLM_API_KEY": "dummy",
            },
            clear=False,
        ):
            resolved = resolve_runtime_llm_config(
                {
                    "adapter": "langchain_openai.ChatOpenAI",
                    "provider": "openai_compatible",
                    "profile": "glm",
                    "stream": True,
                }
            )

        self.assertEqual(resolved["profile"], "glm")
        self.assertEqual(resolved["model"], "glm-4.5")
        self.assertEqual(resolved["base_url"], "https://open.bigmodel.cn/api/paas/v4")
        self.assertEqual(resolved["api_key_env"], "GLM_API_KEY")
        self.assertEqual(resolved["adapter"], "langchain_openai.ChatOpenAI")
        self.assertTrue(resolved["stream"])

    def test_resolve_runtime_llm_config_keeps_legacy_inline_fields(self) -> None:
        from review_pipeline.llm.profiles import resolve_runtime_llm_config

        resolved = resolve_runtime_llm_config(
            {
                "adapter": "langchain_openai.ChatOpenAI",
                "model": "legacy-model",
                "base_url": "https://legacy.example.com",
                "api_key_env": "LEGACY_API_KEY",
            }
        )

        self.assertNotIn("profile", resolved)
        self.assertEqual(resolved["model"], "legacy-model")
        self.assertEqual(resolved["base_url"], "https://legacy.example.com")
        self.assertEqual(resolved["api_key_env"], "LEGACY_API_KEY")


if __name__ == "__main__":
    unittest.main()
