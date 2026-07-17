from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_LINE_SPACING, WD_PARAGRAPH_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


PROJECT_ROOT = Path(__file__).resolve().parents[2]
MARKDOWN_PATH = PROJECT_ROOT / "docs" / "paper_jqxb" / "03_manuscript_draft.md"
TEMPLATE_PATH = PROJECT_ROOT / "docs" / "paper_jqxb" / "templates" / "论文模板_中文.docx"
OUTPUT_PATH = PROJECT_ROOT / "docs" / "paper_jqxb" / "output" / "多智能体驱动与研究亮点增强的综述自动生成研究_模板成稿.docx"

ORDERED_LIST_PATTERN = re.compile(r"^\d+\.\s+")
CAPTION_PATTERN = re.compile(r"^(图|表)\s*\d+")
IMAGE_PATTERN = re.compile(r"^!\[(?P<alt>.*?)\]\((?P<path>.+?)\)$")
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
PAGE_BREAK_BEFORE_CAPTIONS = {
    "表 7 代表性案例与两类评价证据对照",
}

ALIGNMENT_MAP = {
    "center": WD_PARAGRAPH_ALIGNMENT.CENTER,
    "left": WD_PARAGRAPH_ALIGNMENT.LEFT,
}

# 按表头识别不同表格，分别控制列宽与对齐，避免第 4、5 章的大表在 Word 中挤压失衡。
TABLE_LAYOUTS = {
    ("条件", "架构", "输入信息", "生成模型", "重复次数"): {
        "font_size": 10.0,
        "column_widths_cm": [1.5, 1.8, 5.0, 4.2, 1.5],
        "alignments": ["center", "center", "left", "center", "center"],
    },
    ("实验组合", "架构", "输入信息", "生成模型", "重复次数"): {
        "font_size": 10.0,
        "column_widths_cm": [1.5, 1.8, 5.0, 4.2, 1.5],
        "alignments": ["center", "center", "left", "center", "center"],
    },
    ("维度", "核心含义", "评分关注点", "典型失分表现"): {
        "font_size": 9.5,
        "column_widths_cm": [2.4, 3.6, 4.8, 4.0],
        "alignments": ["center", "left", "left", "left"],
    },
    ("条件", "n", "覆盖度", "贡献识别", "跨文献综合", "结构连贯", "学术表达", "事实依据", "总体均值", "95% CI"): {
        "font_size": 9.0,
        "column_widths_cm": [1.2, 0.7, 1.1, 1.2, 1.3, 1.2, 1.2, 1.2, 1.2, 1.8],
        "alignments": ["center"] * 10,
    },
    ("实验组合", "评分记录数", "覆盖度", "贡献识别", "跨文献综合", "结构连贯", "学术表达", "事实依据", "总体均值", "95% 置信区间"): {
        "font_size": 8.8,
        "column_widths_cm": [1.4, 1.2, 1.1, 1.2, 1.3, 1.2, 1.2, 1.2, 1.2, 2.1],
        "alignments": ["center"] * 10,
    },
    ("条件对", "比较重点", "Mean(A)", "Mean(B)", "差值", "统计量", "p 值", "效应量"): {
        "font_size": 9.2,
        "column_widths_cm": [2.4, 4.1, 1.3, 1.3, 1.2, 2.2, 1.0, 1.0],
        "alignments": ["center", "left", "center", "center", "center", "center", "center", "center"],
    },
    ("实验组合对", "比较重点", "均值(A)", "均值(B)", "差值", "t 值", "p 值", "Cohen's d"): {
        "font_size": 9.2,
        "column_widths_cm": [2.6, 4.0, 1.3, 1.3, 1.2, 1.2, 1.0, 1.4],
        "alignments": ["center", "left", "center", "center", "center", "center", "center", "center"],
    },
    ("实验组合对", "比较重点", "均值(A)", "均值(B)", "差值", "t 值", "p 值", "效应量(d)"): {
        "font_size": 9.2,
        "column_widths_cm": [2.6, 4.0, 1.3, 1.3, 1.2, 1.2, 1.0, 1.4],
        "alignments": ["center", "left", "center", "center", "center", "center", "center", "center"],
    },
    ("条件", "n", "总体均值", "跨文献综合", "事实依据", "科研辅助价值"): {
        "font_size": 9.4,
        "column_widths_cm": [1.4, 0.8, 1.8, 2.2, 1.8, 2.3],
        "alignments": ["center", "center", "center", "center", "center", "center"],
    },
    ("实验组合", "评分记录数", "总体均值", "跨文献综合", "事实依据", "科研辅助价值"): {
        "font_size": 9.4,
        "column_widths_cm": [1.4, 1.3, 1.7, 2.1, 1.8, 2.2],
        "alignments": ["center", "center", "center", "center", "center", "center"],
    },
    ("实验组合", "评分记录数", "总体均值", "研究启发价值", "阅读效率增益", "科研辅助价值", "95% 置信区间"): {
        "font_size": 8.8,
        "column_widths_cm": [1.35, 1.15, 1.25, 1.65, 1.65, 1.65, 2.15],
        "alignments": ["center"] * 7,
    },
    ("条件", "生成模型", "原始研究亮点", "代表性综述段落", "说明"): {
        "font_size": 9.0,
        "column_widths_cm": [2.5, 1.4, 3.4, 3.8, 4.4],
        "alignments": ["center", "center", "left", "left", "left"],
        "data_vertical_alignment": WD_CELL_VERTICAL_ALIGNMENT.TOP,
    },
    ("类型", "条件与样本", "代表性现象", "关键分数变化", "机制解释"): {
        "font_size": 9.0,
        "column_widths_cm": [1.7, 3.2, 4.3, 3.0, 4.0],
        "alignments": ["center", "center", "left", "left", "left"],
        "data_vertical_alignment": WD_CELL_VERTICAL_ALIGNMENT.TOP,
    },
    ("类型", "实验组合与样本", "代表性现象", "关键分数变化", "机制解释"): {
        "font_size": 9.0,
        "column_widths_cm": [1.7, 3.2, 4.3, 3.0, 4.0],
        "alignments": ["center", "center", "left", "left", "left"],
        "data_vertical_alignment": WD_CELL_VERTICAL_ALIGNMENT.TOP,
    },
    ("类型", "实验组合与样本", "代表性现象", "大模型多维评分变化", "模拟专家评价变化", "机制解释"): {
        "font_size": 8.0,
        "column_widths_cm": [1.3, 2.3, 3.0, 2.8, 2.9, 3.0],
        "alignments": ["center", "center", "left", "left", "left", "left"],
        "data_vertical_alignment": WD_CELL_VERTICAL_ALIGNMENT.TOP,
    },
}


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
    return (
        text.replace("<br/>", "\n")
        .replace("<br />", "\n")
        .replace("<br>", "\n")
        .replace("&nbsp;", " ")
        .replace("`", "")
        .replace("\\|", "|")
        .strip()
    )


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
    space_before_pt: float = 0,
    space_after_pt: float = 0,
    line_spacing_rule=WD_LINE_SPACING.ONE_POINT_FIVE,
    keep_with_next: bool = False,
    page_break_before: bool = False,
) -> None:
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(space_before_pt)
    fmt.space_after = Pt(space_after_pt)
    fmt.line_spacing_rule = line_spacing_rule
    fmt.first_line_indent = Cm(first_line_indent_cm)
    fmt.left_indent = Cm(left_indent_cm)
    fmt.keep_with_next = keep_with_next
    if page_break_before:
        paragraph._p.get_or_add_pPr().append(OxmlElement("w:pageBreakBefore"))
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
    space_before_pt: float = 0,
    space_after_pt: float = 0,
    line_spacing_rule=WD_LINE_SPACING.ONE_POINT_FIVE,
    keep_with_next: bool = False,
    page_break_before: bool = False,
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
        space_before_pt=space_before_pt,
        space_after_pt=space_after_pt,
        line_spacing_rule=line_spacing_rule,
        keep_with_next=keep_with_next,
        page_break_before=page_break_before,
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
        space_before_pt=10 if level == 1 else 6,
        space_after_pt=4,
        keep_with_next=True,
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
        space_before_pt=4,
        space_after_pt=4,
        keep_with_next=True,
        page_break_before=text in PAGE_BREAK_BEFORE_CAPTIONS,
    )


def resolve_markdown_asset_path(raw_path: str) -> Path:
    return (MARKDOWN_PATH.parent / raw_path).resolve()


def add_image(doc: Document, raw_path: str) -> None:
    image_path = resolve_markdown_asset_path(raw_path)
    if not image_path.exists():
        add_placeholder_note(doc, f"【缺图】{raw_path}")
        return

    paragraph = doc.add_paragraph()
    format_paragraph(
        paragraph,
        first_line_indent_cm=0,
        alignment=WD_PARAGRAPH_ALIGNMENT.CENTER,
        space_before_pt=4,
        space_after_pt=4,
        keep_with_next=True,
    )
    paragraph.add_run().add_picture(str(image_path), width=Cm(15.0))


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


def shade_cell(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def apply_table_widths(table, widths_cm: list[float]) -> None:
    if len(widths_cm) != len(table.columns):
        return

    table.autofit = False
    for col_idx, width_cm in enumerate(widths_cm):
        table.columns[col_idx].width = Cm(width_cm)
        for cell in table.columns[col_idx].cells:
            cell.width = Cm(width_cm)


def resolve_table_layout(rows: list[list[str]]) -> dict[str, object]:
    if not rows:
        return {}
    return TABLE_LAYOUTS.get(tuple(rows[0]), {})


def set_cell_text(
    cell,
    text: str,
    *,
    bold: bool = False,
    alignment: WD_PARAGRAPH_ALIGNMENT = WD_PARAGRAPH_ALIGNMENT.CENTER,
    font_size: float = 10.5,
    vertical_alignment: WD_CELL_VERTICAL_ALIGNMENT = WD_CELL_VERTICAL_ALIGNMENT.CENTER,
) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.alignment = alignment
    fmt = paragraph.paragraph_format
    fmt.first_line_indent = Cm(0)
    fmt.space_before = Pt(0)
    fmt.space_after = Pt(0)
    fmt.line_spacing_rule = WD_LINE_SPACING.SINGLE

    lines = clean_inline(text).splitlines() or [""]
    for line_index, line in enumerate(lines):
        if line_index:
            paragraph.add_run().add_break()
        run = paragraph.add_run(line)
        set_run_font(run, size_pt=font_size, bold=bold)
    cell.vertical_alignment = vertical_alignment


def add_table(doc: Document, rows: list[list[str]]) -> None:
    """将 Markdown 表格写入 Word。"""
    if not rows:
        return

    col_count = max(len(row) for row in rows)
    layout = resolve_table_layout(rows)
    alignments = list(layout.get("alignments", ["center"] * col_count))
    font_size = float(layout.get("font_size", 10.5))
    data_vertical_alignment = layout.get("data_vertical_alignment", WD_CELL_VERTICAL_ALIGNMENT.CENTER)
    table = doc.add_table(rows=len(rows), cols=col_count)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    try:
        table.style = "Table Grid"
    except KeyError:
        pass

    for row_idx, row in enumerate(rows):
        normalized = row + [""] * (col_count - len(row))
        for col_idx, text in enumerate(normalized):
            cell = table.cell(row_idx, col_idx)
            cell_alignment = ALIGNMENT_MAP.get(alignments[col_idx], WD_PARAGRAPH_ALIGNMENT.CENTER)
            set_cell_text(
                cell,
                text,
                bold=(row_idx == 0),
                alignment=WD_PARAGRAPH_ALIGNMENT.CENTER if row_idx == 0 else cell_alignment,
                font_size=font_size,
                vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER if row_idx == 0 else data_vertical_alignment,
            )
            if row_idx == 0:
                shade_cell(cell, "D9E2F3")

    apply_table_widths(table, list(layout.get("column_widths_cm", [])))
    set_repeat_table_header(table.rows[0])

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


def try_add_markdown_image(doc: Document, text: str) -> bool:
    image_match = IMAGE_PATTERN.match(text)
    if image_match is None:
        return False
    add_image(doc, image_match.group("path"))
    return True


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

        if IMAGE_PATTERN.match(stripped):
            flush_buffer(doc, buffer, context=context)
            try_add_markdown_image(doc, stripped)
            index += 1
            continue

        if stripped.startswith(">"):
            flush_buffer(doc, buffer, context=context)
            quoted_text = stripped[1:].strip()
            if not try_add_markdown_image(doc, quoted_text):
                add_placeholder_note(doc, quoted_text)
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
