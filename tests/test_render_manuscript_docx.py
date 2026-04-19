from __future__ import annotations

from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from docx import Document

import tmp_render_manuscript_docx as renderer


def _make_template(path: Path) -> None:
    Document().save(path)


def _nonempty_paragraphs(doc: Document) -> list:
    return [paragraph for paragraph in doc.paragraphs if paragraph.text.strip()]


def _find_paragraph(paragraphs: list, text: str):
    for paragraph in paragraphs:
        if paragraph.text == text:
            return paragraph
    raise AssertionError(f"Paragraph not found: {text!r}")


class RenderManuscriptDocxTests(TestCase):
    def test_render_markdown_to_docx_applies_manuscript_formatting(self) -> None:
        markdown_text = """# 中文题目

中图分类号：[待补]  
文献标识码：[待补]  
基金项目：[待补]  
作者信息：[待补]

英文题名：English Title

## 摘要

这是中文摘要正文。

关键词：自动综述生成；研究亮点

## 1 引言

> 【图 1 预留位置】研究框架说明。

图 1 研究框架总览（预留）

表 1 示例结果

| 条件 | 值 |
|---|---:|
| SA-A | 5.00 |

## 参考文献

[1] 第一条参考文献。

[2] 第二条参考文献。

## 作者简介

[待补]
"""

        output_dir = Path.cwd() / "docs" / "paper_jqxb" / "output"
        output_dir.mkdir(parents=True, exist_ok=True)
        suffix = uuid4().hex
        template_path = output_dir / f"_tmp_template_{suffix}.docx"
        output_path = output_dir / f"_tmp_output_{suffix}.docx"

        try:
            _make_template(template_path)

            with patch.object(renderer, "TEMPLATE_PATH", template_path):
                renderer.render_markdown_to_docx(markdown_text, output_path)

            doc = Document(output_path)
            paragraphs = _nonempty_paragraphs(doc)
        finally:
            for path in (template_path, output_path):
                if path.exists():
                    path.unlink()

        self.assertEqual(paragraphs[0].text, "中文题目")
        self.assertIsNotNone(paragraphs[0].alignment)

        self.assertEqual(paragraphs[1].text, "中图分类号：[待补]")
        self.assertEqual(paragraphs[1].paragraph_format.first_line_indent.cm, 0)
        self.assertTrue(paragraphs[1].runs[0].bold)

        abstract_heading = _find_paragraph(paragraphs, "摘 要")
        abstract_body = _find_paragraph(paragraphs, "这是中文摘要正文。")
        keyword_line = _find_paragraph(paragraphs, "关键词：自动综述生成；研究亮点")
        figure_caption = _find_paragraph(paragraphs, "图 1 研究框架总览（预留）")
        table_caption = _find_paragraph(paragraphs, "表 1 示例结果")
        references_heading = _find_paragraph(paragraphs, "参考文献")
        first_reference = _find_paragraph(paragraphs, "[1] 第一条参考文献。")
        author_heading = _find_paragraph(paragraphs, "作者简介")
        author_placeholder = _find_paragraph(paragraphs, "[待补]")

        self.assertIsNotNone(abstract_heading.alignment)
        self.assertEqual(abstract_body.paragraph_format.first_line_indent.cm, 0)
        self.assertEqual(keyword_line.paragraph_format.first_line_indent.cm, 0)
        self.assertTrue(keyword_line.runs[0].bold)

        self.assertIsNotNone(figure_caption.alignment)
        self.assertIsNotNone(table_caption.alignment)

        self.assertEqual(len(doc.tables), 1)
        self.assertEqual(doc.tables[0].cell(1, 0).text, "SA-A")
        self.assertEqual(doc.tables[0].cell(1, 1).text, "5.00")

        self.assertEqual(references_heading.text, "参考文献")
        self.assertGreater(first_reference.paragraph_format.left_indent.cm, 0)
        self.assertLess(first_reference.paragraph_format.first_line_indent.cm, 0)

        self.assertEqual(author_heading.text, "作者简介")
        self.assertEqual(author_placeholder.text, "[待补]")
