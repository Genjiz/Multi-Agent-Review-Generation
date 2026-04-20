from __future__ import annotations

import unittest


class TestCitationFormatting(unittest.TestCase):
    def _sample_registry(self) -> dict[str, object]:
        return {
            "ordered_paper_ids": ["paper_001", "paper_002", "paper_003"],
            "entries": {
                "paper_001": {
                    "paper_id": "paper_001",
                    "citation_index": 1,
                    "citation_tag_numeric": "[1]",
                    "citation_tag_id": "[@paper_001]",
                    "reference_entry": "张三, 李四. 论文一[J]. 情报学报, 2024, 43(1): 1-10.",
                },
                "paper_002": {
                    "paper_id": "paper_002",
                    "citation_index": 2,
                    "citation_tag_numeric": "[2]",
                    "citation_tag_id": "[@paper_002]",
                    "reference_entry": "王五, 赵六. 论文二[J]. 情报学报, 2024, 43(2): 11-20.",
                },
                "paper_003": {
                    "paper_id": "paper_003",
                    "citation_index": 3,
                    "citation_tag_numeric": "[3]",
                    "citation_tag_id": "[@paper_003]",
                    "reference_entry": "孙七. 论文三[J]. 情报学报, 2024, 43(3): 21-30.",
                },
            },
        }

    def test_format_review_markdown_converts_single_and_grouped_citations(self) -> None:
        from review_pipeline.citation_formatting import format_review_markdown_for_jqxb

        review_markdown = (
            "# 测试综述\n\n"
            "## 引言\n单引文 [@paper_001]。\n\n"
            "## 比较分析\n并列引文 [@paper_001][@paper_002]。\n\n"
            "## 研究空白\n同括号引文 [@paper_002; @paper_003]。\n"
        )

        formatted_markdown, citation_map = format_review_markdown_for_jqxb(
            review_markdown=review_markdown,
            reference_registry=self._sample_registry(),
        )

        self.assertIn("单引文 [1]。", formatted_markdown)
        self.assertIn("并列引文 [1,2]。", formatted_markdown)
        self.assertIn("同括号引文 [2,3]。", formatted_markdown)
        self.assertNotIn("@paper_001", formatted_markdown)
        self.assertEqual(
            [item["paper_id"] for item in citation_map["citations"]],
            ["paper_001", "paper_002", "paper_003"],
        )

    def test_format_review_markdown_appends_reference_list(self) -> None:
        from review_pipeline.citation_formatting import format_review_markdown_for_jqxb

        formatted_markdown, citation_map = format_review_markdown_for_jqxb(
            review_markdown="# 测试综述\n\n## 引言\n内容 [@paper_001]。",
            reference_registry=self._sample_registry(),
        )

        self.assertIn("## 参考文献", formatted_markdown)
        self.assertIn("[1] 张三, 李四. 论文一[J]. 情报学报, 2024, 43(1): 1-10.", formatted_markdown)
        self.assertEqual(citation_map["citations"][0]["citation_index"], 1)

    def test_format_review_markdown_skips_unknown_citations_without_aborting(self) -> None:
        from review_pipeline.citation_formatting import format_review_markdown_for_jqxb

        formatted_markdown, citation_map = format_review_markdown_for_jqxb(
            review_markdown=(
                "# 测试综述\n\n"
                "## 比较分析\n"
                "合法引用 [@paper_001]；"
                "混合引用 [@paper_002; @paper_404]；"
                "非法单引文 [@paper_404]。\n"
            ),
            reference_registry=self._sample_registry(),
        )

        self.assertIn("合法引用 [1]", formatted_markdown)
        self.assertIn("混合引用 [2]", formatted_markdown)
        self.assertNotIn("@paper_404", formatted_markdown)
        self.assertEqual(
            [item["paper_id"] for item in citation_map["citations"]],
            ["paper_001", "paper_002"],
        )
        self.assertIn(
            "Skipped unknown cited paper_id during formatting: paper_404",
            citation_map["reference_registry"]["warnings"],
        )

    def test_format_review_markdown_normalizes_highlight_anchor_and_close_typo_ids(self) -> None:
        from review_pipeline.citation_formatting import format_review_markdown_for_jqxb

        registry = {
            "ordered_paper_ids": ["S0268401222000780", "S0306457322000681"],
            "entries": {
                "S0268401222000780": {
                    "paper_id": "S0268401222000780",
                    "citation_index": 1,
                    "citation_tag_numeric": "[1]",
                    "citation_tag_id": "[@S0268401222000780]",
                    "reference_entry": "甲. 论文甲[J].",
                },
                "S0306457322000681": {
                    "paper_id": "S0306457322000681",
                    "citation_index": 2,
                    "citation_tag_numeric": "[2]",
                    "citation_tag_id": "[@S0306457322000681]",
                    "reference_entry": "乙. 论文乙[J].",
                },
            },
        }

        formatted_markdown, citation_map = format_review_markdown_for_jqxb(
            review_markdown=(
                "# 测试综述\n\n"
                "## 比较分析\n"
                "高亮锚点引用 [@S0268401222000780_h2]；"
                "近邻错引 [@S0306457316300681]。\n"
            ),
            reference_registry=registry,
        )

        self.assertIn("高亮锚点引用 [1]", formatted_markdown)
        self.assertIn("近邻错引 [2]", formatted_markdown)
        self.assertNotIn("_h2", formatted_markdown)
        self.assertNotIn("S0306457316300681", formatted_markdown)
        self.assertEqual(
            [item["paper_id"] for item in citation_map["citations"]],
            ["S0268401222000780", "S0306457322000681"],
        )


if __name__ == "__main__":
    unittest.main()
