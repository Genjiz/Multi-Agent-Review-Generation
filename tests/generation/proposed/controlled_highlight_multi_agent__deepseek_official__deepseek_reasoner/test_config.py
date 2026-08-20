from __future__ import annotations

import importlib
import importlib.util
import tempfile
import unittest
from pathlib import Path


MODULE_NAME = (
    "methods.generation.proposed."
    "controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.config"
)


class DeepSeekConfigTests(unittest.TestCase):
    def _load_module(self):
        try:
            spec = importlib.util.find_spec(MODULE_NAME)
        except ModuleNotFoundError:
            spec = None
        self.assertIsNotNone(spec, f"缺少 DeepSeek 配置模块：{MODULE_NAME}")
        return importlib.import_module(MODULE_NAME)

    def test_loads_only_the_unit_specific_environment_contract(self) -> None:
        config_module = self._load_module()
        with tempfile.TemporaryDirectory() as temp_dir:
            config = config_module.load_config(
                project_root=Path(temp_dir),
                env={
                    "LLM_DEEPSEEK_OFFICIAL_BASE_URL": "https://api.deepseek.com",
                    "LLM_DEEPSEEK_OFFICIAL_API_KEY": "fixture-secret",
                    "LLM_DEEPSEEK_OFFICIAL_API_STYLE": "openai",
                    "LLM_DEEPSEEK_OFFICIAL_DEEPSEEK_REASONER_MODEL": "deepseek-reasoner",
                    "UNRELATED_KEY": "ignored",
                },
            )

        self.assertEqual(config.base_url, "https://api.deepseek.com")
        self.assertEqual(config.api_key, "fixture-secret")
        self.assertEqual(config.api_style, "openai")
        self.assertEqual(config.model, "deepseek-reasoner")

    def test_missing_variables_are_named_without_exposing_values(self) -> None:
        config_module = self._load_module()
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaises(config_module.ConfigurationError) as context:
                config_module.load_config(
                    project_root=Path(temp_dir),
                    env={
                        "LLM_DEEPSEEK_OFFICIAL_BASE_URL": "https://private.example",
                        "LLM_DEEPSEEK_OFFICIAL_API_KEY": "do-not-print-me",
                    },
                )

        message = str(context.exception)
        self.assertIn("LLM_DEEPSEEK_OFFICIAL_API_STYLE", message)
        self.assertIn("LLM_DEEPSEEK_OFFICIAL_DEEPSEEK_REASONER_MODEL", message)
        self.assertNotIn("do-not-print-me", message)
        self.assertNotIn("https://private.example", message)

    def test_rejects_non_openai_api_style(self) -> None:
        config_module = self._load_module()
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(config_module.ConfigurationError, "API_STYLE"):
                config_module.load_config(
                    project_root=Path(temp_dir),
                    env={
                        "LLM_DEEPSEEK_OFFICIAL_BASE_URL": "https://api.deepseek.com",
                        "LLM_DEEPSEEK_OFFICIAL_API_KEY": "fixture-secret",
                        "LLM_DEEPSEEK_OFFICIAL_API_STYLE": "gemini",
                        "LLM_DEEPSEEK_OFFICIAL_DEEPSEEK_REASONER_MODEL": "deepseek-reasoner",
                    },
                )


if __name__ == "__main__":
    unittest.main()
