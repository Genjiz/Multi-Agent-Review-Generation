from __future__ import annotations

import unittest
from pathlib import Path


PROMPT_FILES = [
    "prompts/planner.md",
    "prompts/comparator.md",
    "prompts/section_writer.md",
    "prompts/intro_conclusion_writer.md",
]

LEGACY_STRATEGY_TOKENS = (
    "raw_bullets",
    "compressed_claims",
    "hybrid",
    "planner_view",
    "highlights_only",
    "abstract_plus_highlights",
)


class TestPromptHighlightPolicy(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]

    def test_agent_prompts_no_longer_embed_strategy_branch_tokens(self) -> None:
        for relative_path in PROMPT_FILES:
            with self.subTest(prompt=relative_path):
                text = (self.root / relative_path).read_text(encoding="utf-8")
                for token in LEGACY_STRATEGY_TOKENS:
                    self.assertNotIn(token, text)

    def test_agent_prompts_only_keep_optional_highlight_payload_as_weak_signal(self) -> None:
        for relative_path in PROMPT_FILES:
            with self.subTest(prompt=relative_path):
                text = (self.root / relative_path).read_text(encoding="utf-8")
                self.assertIn("highlight_payload", text)

    def test_comparator_prompt_uses_explicit_papers_and_highlight_payload_boundary(self) -> None:
        text = (self.root / "prompts/comparator.md").read_text(encoding="utf-8")

        self.assertNotIn("论文证据", text)
        self.assertNotIn("claim_bank_seed", text)
        self.assertNotIn("`highlight_strategy`", text)
        self.assertIn("`papers`：提供摘要级基础证据上下文与论文身份信息", text)
        self.assertIn("`highlight_payload`：在可见条件下提供由 runtime 注入的高亮辅助信号", text)


if __name__ == "__main__":
    unittest.main()
