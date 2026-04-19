from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_LINE_SPACING, WD_PARAGRAPH_ALIGNMENT
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


PROJECT_ROOT = Path(__file__).resolve().parent
MARKDOWN_PATH = PROJECT_ROOT / "docs" / "paper_jqxb" / "03_manuscript_draft.md"
TEMPLATE_PATH = PROJECT_ROOT / "docs" / "paper_jqxb" / "templates" / "论文模板_中文.docx"
OUTPUT_PATH = PROJECT_ROOT / "docs" / "paper_jqxb" / "output" / "研究亮点信息增强的自动综述生成方法研究_模板成稿.docx"

ORDERED_LIST_PATTERN = re.compile(r"^\d+\.\s+")
CAPTION_PATTERN = re.compile(r"^(图|表)\s*\d+")
REFERENCE_ENTRY_PATTERN = re.compile(r"^\[\d+\]")
METADATA_PREFIXES = (
    "中图分类号：",
    "文献标识码：",
    "基金项目：",
    "作者信息：",
    "英文题名：",
    "关键词：",
    "Keywords:",
)


def clear_document(doc: Document) -> None:
    """清空模板正文内容，但保留节设置。"""
    body = doc._element.body
    for child in list(body):
        if child.tag.endswith("sectPr"):
            continue
        body.remove(child)


def set_doc_defaults(doc: Document) -> None:
    """统一正文基础字体。"""
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")


def clean_inline(text: str) -> str:
    return text.replace("`", "").replace("\\|", "|").strip()


def set_run_font(
    run,
    *,
    latin_font: str = "Times New Roman",
    east_asia_font: str = "宋体",
    size_pt: float = 12,
    bold: bool = False,
    italic: bool = False,
) -> None:
    run.bold = bold
    run.italic = italic
    run.font.name = latin_font
    run.font.size = Pt(size_pt)
    run._element.rPr.rFonts.set(qn("w:eastAsia"), east_asia_font)


def format_paragraph(
    paragraph,
    *,
    first_line_indent_cm: float = 0.74,
    left_indent_cm: float = 0,
    alignment: WD_PARAGRAPH_ALIGNMENT = WD_PARAGRAPH_ALIGNMENT.LEFT,
) -> None:
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(0)
    fmt.space_after = Pt(0)
    fmt.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    fmt.first_line_indent = Cm(first_line_indent_cm)
    fmt.left_indent = Cm(left_indent_cm)
    paragraph.alignment = alignment


def add_text_run(
    paragraph,
    text: str,
    *,
    size_pt: float = 12,
    bold: bool = False,
    italic: bool = False,
    east_asia_font: str = "宋体",
    latin_font: str = "Times New Roman",
) -> None:
    run = paragraph.add_run(clean_inline(text))
    set_run_font(
        run,
        latin_font=latin_font,
        east_asia_font=east_asia_font,
        size_pt=size_pt,
        bold=bold,
        italic=italic,
    )


def add_paragraph(
    doc: Document,
    text: str,
    *,
    size_pt: float = 12,
    east_asia_font: str = "宋体",
    latin_font: str = "Times New Roman",
    italic: bool = False,
    bold: bool = False,
    first_line_indent_cm: float = 0.74,
    left_indent_cm: float = 0,
    alignment: WD_PARAGRAPH_ALIGNMENT = WD_PARAGRAPH_ALIGNMENT.LEFT,
) -> None:
    paragraph = doc.add_paragraph()
    add_text_run(
        paragraph,
        text,
        size_pt=size_pt,
        bold=bold,
        italic=italic,
        east_asia_font=east_asia_font,
        latin_font=latin_font,
    )
    format_paragraph(
        paragraph,
        first_line_indent_cm=first_line_indent_cm,
        left_indent_cm=left_indent_cm,
        alignment=alignment,
    )


def add_labeled_paragraph(
    doc: Document,
    text: str,
    *,
    size_pt: float = 10.5,
    first_line_indent_cm: float = 0,
) -> None:
    paragraph = doc.add_paragraph()
    delimiter = "：" if "：" in text else ":"
    if delimiter in text:
        label, value = text.split(delimiter, 1)
        add_text_run(paragraph, f"{label}{delimiter}", size_pt=size_pt, bold=True)
        add_text_run(paragraph, value.strip(), size_pt=size_pt)
    else:
        add_text_run(paragraph, text, size_pt=size_pt, bold=True)
    format_paragraph(paragraph, first_line_indent_cm=first_line_indent_cm)


def add_title(doc: Document, text: str) -> None:
    add_paragraph(
        doc,
        text,
        size_pt=16,
        east_asia_font="黑体",
        bold=True,
        first_line_indent_cm=0,
        alignment=WD_PARAGRAPH_ALIGNMENT.CENTER,
    )


def add_heading(doc: Document, text: str, *, level: int) -> None:
    add_paragraph(
        doc,
        text,
        size_pt=14 if level == 1 else 12,
        east_asia_font="黑体",
        bold=True,
        first_line_indent_cm=0,
    )


def add_section_label(
    doc: Document,
    text: str,
    *,
    center: bool = True,
) -> None:
    add_paragraph(
        doc,
        text,
        size_pt=14,
        east_asia_font="黑体",
        bold=True,
        first_line_indent_cm=0,
        alignment=WD_PARAGRAPH_ALIGNMENT.CENTER if center else WD_PARAGRAPH_ALIGNMENT.LEFT,
    )


def add_caption(doc: Document, text: str) -> None:
    add_paragraph(
        doc,
        text,
        size_pt=10.5,
        first_line_indent_cm=0,
        alignment=WD_PARAGRAPH_ALIGNMENT.CENTER,
    )


def add_placeholder_note(doc: Document, text: str) -> None:
    add_paragraph(
        doc,
        text,
        size_pt=10.5,
        italic=True,
        first_line_indent_cm=0,
    )


def add_reference_entry(doc: Document, text: str) -> None:
    add_paragraph(
        doc,
        text,
        size_pt=10.5,
        first_line_indent_cm=-0.74,
        left_indent_cm=0.74,
    )


def set_cell_text(cell, text: str, *, bold: bool = False) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    fmt = paragraph.paragraph_format
    fmt.first_line_indent = Cm(0)
    fmt.space_before = Pt(0)
    fmt.space_after = Pt(0)
    fmt.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE

    run = paragraph.add_run(clean_inline(text))
    run.bold = bold
    run.font.name = "Times New Roman"
    run.font.size = Pt(10.5)
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def add_table(doc: Document, rows: list[list[str]]) -> None:
    """将 Markdown 表格写入 Word。"""
    if not rows:
        return

    col_count = max(len(row) for row in rows)
    table = doc.add_table(rows=len(rows), cols=col_count)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    try:
        table.style = "Table Grid"
    except KeyError:
        pass

    for row_idx, row in enumerate(rows):
        normalized = row + [""] * (col_count - len(row))
        for col_idx, text in enumerate(normalized):
            set_cell_text(table.cell(row_idx, col_idx), text, bold=(row_idx == 0))

    doc.add_paragraph()


def parse_table(lines: list[str], start_index: int) -> tuple[list[list[str]], int]:
    table_lines: list[str] = []
    index = start_index
    while index < len(lines) and lines[index].strip().startswith("|"):
        table_lines.append(lines[index].strip())
        index += 1

    rows: list[list[str]] = []
    for line_index, line in enumerate(table_lines):
        if line_index == 1 and set(line.replace("|", "").replace("-", "").replace(":", "").strip()) == set():
            continue
        rows.append([cell.strip() for cell in line.strip().strip("|").split("|")])
    return rows, index


def flush_buffer(doc: Document, buffer: list[str], *, context: str) -> None:
    if not buffer:
        return

    text = "".join(buffer).strip()
    buffer.clear()
    if not text:
        return

    if CAPTION_PATTERN.match(text):
        add_caption(doc, text)
        return
    if REFERENCE_ENTRY_PATTERN.match(text):
        add_reference_entry(doc, text)
        return
    if text.startswith(METADATA_PREFIXES):
        add_labeled_paragraph(doc, text)
        return
    if context in {"abstract_cn", "abstract_en", "author_info"} or text == "[待补]":
        add_paragraph(doc, text, first_line_indent_cm=0)
        return
    add_paragraph(doc, text)


def render_markdown_to_docx(markdown_text: str, output_path: Path) -> None:
    doc = Document(TEMPLATE_PATH)
    clear_document(doc)
    set_doc_defaults(doc)

    lines = markdown_text.splitlines()
    buffer: list[str] = []
    index = 0
    context = "front_matter"
    while index < len(lines):
        raw_line = lines[index]
        stripped = raw_line.strip()

        if not stripped:
            flush_buffer(doc, buffer, context=context)
            index += 1
            continue

        if stripped.startswith("|"):
            flush_buffer(doc, buffer, context=context)
            rows, index = parse_table(lines, index)
            add_table(doc, rows)
            continue

        if stripped.startswith("# "):
            flush_buffer(doc, buffer, context=context)
            add_title(doc, stripped[2:].strip())
            index += 1
            continue

        if stripped.startswith("## "):
            flush_buffer(doc, buffer, context=context)
            heading_text = stripped[3:].strip()
            if heading_text == "摘要":
                context = "abstract_cn"
                add_section_label(doc, "摘 要")
            elif heading_text == "Abstract":
                context = "abstract_en"
                add_section_label(doc, "Abstract")
            elif heading_text == "参考文献":
                context = "references"
                add_section_label(doc, heading_text)
            elif heading_text in {"作者简介", "作者贡献声明"}:
                context = "author_info"
                add_section_label(doc, heading_text, center=False)
            else:
                context = "body"
                add_heading(doc, heading_text, level=1)
            index += 1
            continue

        if stripped.startswith("### "):
            flush_buffer(doc, buffer, context=context)
            context = "body"
            add_heading(doc, stripped[4:].strip(), level=2)
            index += 1
            continue

        if stripped.startswith(">"):
            flush_buffer(doc, buffer, context=context)
            add_placeholder_note(doc, stripped[1:].strip())
            index += 1
            continue

        if ORDERED_LIST_PATTERN.match(stripped):
            flush_buffer(doc, buffer, context=context)
            add_paragraph(doc, stripped, first_line_indent_cm=0)
            index += 1
            continue

        if raw_line.endswith("  "):
            flush_buffer(doc, buffer, context=context)
            flush_buffer(doc, [raw_line.rstrip()], context=context)
            index += 1
            continue

        buffer.append(raw_line)
        index += 1

    flush_buffer(doc, buffer, context=context)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(output_path)


def main() -> None:
    markdown_text = MARKDOWN_PATH.read_text(encoding="utf-8")
    render_markdown_to_docx(markdown_text, OUTPUT_PATH)


if __name__ == "__main__":
    main()
