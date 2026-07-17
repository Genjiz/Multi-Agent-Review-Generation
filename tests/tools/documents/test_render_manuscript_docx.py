from __future__ import annotations

import base64
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.oxml.ns import qn

from tools.documents import render_manuscript_docx as renderer


def _make_template(path: Path) -> None:
    Document().save(path)


def _nonempty_paragraphs(doc: Document) -> list:
    return [paragraph for paragraph in doc.paragraphs if paragraph.text.strip()]


def _find_paragraph(paragraphs: list, text: str):
    for paragraph in paragraphs:
        if paragraph.text == text:
            return paragraph
    raise AssertionError(f"Paragraph not found: {text!r}")


def _has_page_break_before(paragraph) -> bool:
    p_pr = paragraph._p.pPr
    return p_pr is not None and p_pr.find(qn("w:pageBreakBefore")) is not None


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

关键词：综述自动生成；研究亮点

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
        keyword_line = _find_paragraph(paragraphs, "关键词：综述自动生成；研究亮点")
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

    def test_render_markdown_to_docx_formats_chapter_headings_and_case_table(self) -> None:
        markdown_text = """## 4 实验设计

### 4.1 实验数据与样本来源

这里是第四章正文。

## 5 实验结果与分析

### 5.3 典型案例与边界分析

表 5 代表性案例分析

| 条件 | 生成模型 | 原始研究亮点 | 代表性综述段落 | 说明 |
|---|---|---|---|---|
| SA-H | GLM | 第一条亮点<br>第二条亮点 | 第一段表述<br>第二段表述 | 这里是案例说明。 |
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

        chapter_heading = _find_paragraph(paragraphs, "4 实验设计")
        section_heading = _find_paragraph(paragraphs, "5.3 典型案例与边界分析")
        table_caption = _find_paragraph(paragraphs, "表 5 代表性案例分析")

        self.assertEqual(chapter_heading.paragraph_format.space_before.pt, 10)
        self.assertEqual(chapter_heading.paragraph_format.space_after.pt, 4)
        self.assertTrue(chapter_heading.paragraph_format.keep_with_next)

        self.assertEqual(section_heading.paragraph_format.space_before.pt, 6)
        self.assertEqual(section_heading.paragraph_format.space_after.pt, 4)
        self.assertTrue(section_heading.paragraph_format.keep_with_next)
        self.assertTrue(table_caption.paragraph_format.keep_with_next)

        self.assertEqual(len(doc.tables), 1)
        case_table = doc.tables[0]
        self.assertAlmostEqual(case_table.rows[0].cells[0].width.cm, 2.5, places=1)

        highlights_cell = case_table.cell(1, 2)
        excerpt_cell = case_table.cell(1, 3)
        note_cell = case_table.cell(1, 4)

        self.assertNotIn("<br>", highlights_cell.text)
        self.assertEqual(highlights_cell.text, "第一条亮点\n第二条亮点")
        self.assertEqual(excerpt_cell.text, "第一段表述\n第二段表述")
        self.assertEqual(highlights_cell.paragraphs[0].alignment, WD_PARAGRAPH_ALIGNMENT.LEFT)
        self.assertEqual(excerpt_cell.paragraphs[0].alignment, WD_PARAGRAPH_ALIGNMENT.LEFT)
        self.assertEqual(note_cell.paragraphs[0].alignment, WD_PARAGRAPH_ALIGNMENT.LEFT)
        self.assertEqual(highlights_cell.vertical_alignment, WD_CELL_VERTICAL_ALIGNMENT.TOP)

    def test_render_markdown_to_docx_formats_new_chapter5_tables(self) -> None:
        markdown_text = """## 5 实验结果与分析

### 5.2 分维度结果与生成架构差异分析

表 5 关键成对比较结果

| 实验组合对 | 比较重点 | 均值(A) | 均值(B) | 差值 | t 值 | p 值 | 效应量(d) |
|---|---|---:|---:|---:|---:|---:|---:|
| MA-H vs MA-A | 研究亮点在多智能体中的增益 | 8.3210 | 8.3951 | -0.0741 | -0.3193 | 0.7508 | -0.0869 |

### 5.3 模拟专家评价的补充结果

表 6 固定样本模拟专家评价结果

| 实验组合 | 评分记录数 | 总体均值 | 跨文献综合 | 事实依据 | 科研辅助价值 |
|---|---:|---:|---:|---:|---:|
| MA-A | 9 | 7.0000 | 6.3333 | 7.6667 | 7.0000 |

### 5.4 典型案例与边界分析

表 7 代表性案例与两类评价证据对照

| 类型 | 实验组合与样本 | 代表性现象 | 大模型多维评分变化 | 模拟专家评价变化 | 机制解释 |
|---|---|---|---|---|---|
| 中间态权衡 | `MA-H` vs `MA-A`（`deepseek/run03`） | 仍覆盖核心任务，但引入跨域议题。 | 总体均值由 `8.7778` 降至 `8.3333`。 | 模拟专家总体均值提升 `+0.2222`。 | 两类评价出现轻微分化。 |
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

        self.assertEqual(len(doc.tables), 3)

        pairwise_table = doc.tables[0]
        expert_table = doc.tables[1]
        case_table = doc.tables[2]
        case_caption = _find_paragraph(paragraphs, "表 7 代表性案例与两类评价证据对照")

        self.assertEqual(pairwise_table.cell(0, 0).text, "实验组合对")
        self.assertAlmostEqual(pairwise_table.rows[0].cells[0].width.cm, 2.6, places=1)
        self.assertEqual(pairwise_table.cell(1, 1).paragraphs[0].alignment, WD_PARAGRAPH_ALIGNMENT.LEFT)

        self.assertEqual(expert_table.cell(0, 0).text, "实验组合")
        self.assertAlmostEqual(expert_table.rows[0].cells[0].width.cm, 1.4, places=1)
        self.assertEqual(expert_table.cell(0, 5).text, "科研辅助价值")
        self.assertEqual(expert_table.cell(1, 0).text, "MA-A")

        self.assertEqual(case_table.cell(0, 0).text, "类型")
        self.assertEqual(case_table.cell(0, 4).text, "模拟专家评价变化")
        self.assertAlmostEqual(case_table.rows[0].cells[1].width.cm, 2.3, places=1)
        self.assertEqual(case_table.cell(1, 0).text, "中间态权衡")
        self.assertEqual(case_table.rows[1].cells[2].vertical_alignment, WD_CELL_VERTICAL_ALIGNMENT.TOP)
        self.assertTrue(_has_page_break_before(case_caption))

    def test_render_markdown_to_docx_embeds_markdown_images(self) -> None:
        markdown_text = """## 3 方法

> ![图 1 研究框架总览](tiny.png)

图 1 研究框架总览
"""

        output_dir = Path.cwd() / "docs" / "paper_jqxb" / "output"
        output_dir.mkdir(parents=True, exist_ok=True)
        suffix = uuid4().hex
        template_path = output_dir / f"_tmp_template_{suffix}.docx"
        output_path = output_dir / f"_tmp_output_{suffix}.docx"
        markdown_path = output_dir / f"_tmp_markdown_{suffix}.md"
        image_path = output_dir / "tiny.png"

        tiny_png = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO2pW3QAAAAASUVORK5CYII="
        )

        try:
            _make_template(template_path)
            markdown_path.write_text(markdown_text, encoding="utf-8")
            image_path.write_bytes(tiny_png)

            with patch.object(renderer, "TEMPLATE_PATH", template_path), patch.object(renderer, "MARKDOWN_PATH", markdown_path):
                renderer.render_markdown_to_docx(markdown_text, output_path)

            doc = Document(output_path)
            paragraphs = _nonempty_paragraphs(doc)
        finally:
            for path in (template_path, output_path, markdown_path, image_path):
                if path.exists():
                    path.unlink()

        self.assertEqual(len(doc.inline_shapes), 1)
        caption = _find_paragraph(paragraphs, "图 1 研究框架总览")
        self.assertTrue(caption.paragraph_format.keep_with_next)
