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

    def test_section_writer_prompt_uses_section_scoped_input_and_output_contract(self) -> None:
        text = (self.root / "prompts" / "section_writer.md").read_text(encoding="utf-8")

        self.assertIn("输入是 `section_task / section_matrix / section_claim_seed`", text)
        self.assertIn("输出是 `section_draft + section_claim_trace`", text)
        self.assertNotIn("claim_citation", text)
        self.assertIn("如果输入中包含 `revision_request` 与 `previous_section_output`，表示你正在执行局部修复回合", text)
        self.assertIn("优先局部修改当前章节 trace 中有问题的正文和 claim，不要重写无关内容", text)
        self.assertIn("future grounding repair", text)

    def test_comparator_prompt_uses_explicit_papers_and_highlight_payload_boundary(self) -> None:
        text = (self.root / "prompts/comparator.md").read_text(encoding="utf-8")

        self.assertNotIn("论文证据", text)
        self.assertNotIn("claim_bank_seed", text)
        self.assertNotIn("`highlight_strategy`", text)
        self.assertIn("`papers`：提供摘要级基础证据上下文与论文身份信息", text)
        self.assertIn("`highlight_payload`：在可见条件下提供由 runtime 注入的高亮辅助信号", text)

    def test_intro_conclusion_prompt_uses_storyline_seed_and_claim_links(self) -> None:
        text = (self.root / "prompts" / "intro_conclusion_writer.md").read_text(encoding="utf-8")

        self.assertIn("`storyline_seed`", text)
        self.assertIn("`body_sections`", text)
        self.assertIn("`global_storyline`", text)
        self.assertIn("`intro_conclusion_claim_links`", text)
        self.assertNotIn("future_directions", text)
        self.assertNotIn("review_markdown", text)
        self.assertIn("`highlight_payload`", text)
        self.assertIn("不能脱离正文既有 claim 或证据链", text)

    def test_review_editor_prompt_uses_guardrail_payload_without_highlight_context(self) -> None:
        text = (self.root / "prompts" / "review_editor.md").read_text(encoding="utf-8")

        self.assertIn("`review_structure`", text)
        self.assertIn("`claim_guardrails`", text)
        self.assertIn("`allowed_citation_ids`", text)
        self.assertNotIn("planner_outline", text)
        self.assertNotIn("section_drafts", text)
        self.assertNotIn("claim_citation", text)
        self.assertNotIn("reference_registry", text)
        self.assertNotIn("highlight_payload", text)
        self.assertNotIn("highlight_strategy", text)


if __name__ == "__main__":
    unittest.main()
