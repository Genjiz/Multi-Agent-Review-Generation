from __future__ import annotations

from pathlib import Path
from unittest import TestCase


class TestPromptLanguagePolicy(TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]

    def test_section_writer_prompt_requires_chinese_body_with_limited_exceptions(self) -> None:
        prompt = (self.root / "prompts" / "section_writer.md").read_text(encoding="utf-8")

        self.assertIn("正文与 `section_claim_trace.claims[].claim_text` 默认使用中文学术写作", prompt)
        self.assertIn("引用标签、`paper_id`、论文标题、模型名、必要英文术语可以保留原文", prompt)
        self.assertIn("不要因为输入中出现英文摘要、英文 highlights 或英文 comparison 条目就把整段正文切换成英文", prompt)

    def test_section_writer_prompt_requires_future_conclusion_grounding_repair_rules(self) -> None:
        prompt = (self.root / "prompts" / "section_writer.md").read_text(encoding="utf-8")

        self.assertIn("`future` 与 `conclusion` 章节中的 `supported` claim 必须绑定具体 `evidence_spans`", prompt)
        self.assertIn("如果输入中包含 `revision_request` 与 `previous_section_output`，表示你正在执行局部修复回合", prompt)
        self.assertIn("优先局部修改当前章节 trace 中有问题的正文和 claim，不要重写无关内容", prompt)

    def test_intro_conclusion_prompt_requires_chinese_body_with_limited_exceptions(self) -> None:
        prompt = (self.root / "prompts" / "intro_conclusion_writer.md").read_text(encoding="utf-8")

        self.assertIn(
            "`intro_markdown`、`conclusion_markdown`、`review_markdown` 与 `future_directions` 默认使用中文学术写作",
            prompt,
        )
        self.assertIn("引用标签、`paper_id`、论文标题、模型名、必要英文术语可以保留原文", prompt)
        self.assertIn("不要因为 `section_drafts` 中出现英文片段就把引言、结论或整篇综述整体切换成英文", prompt)
