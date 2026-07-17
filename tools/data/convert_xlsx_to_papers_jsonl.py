"""使用 openpyxl 将主题来源表转换为标准论文记录。"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


COLUMN_CANDIDATES = {
    "pii": ("pii", "PII"),
    "title": ("title", "Title"),
    "authors": ("authors", "author", "Authors", "Author"),
    "year": ("year", "Year"),
    "journal": ("journal", "venue", "Journal", "Venue"),
    "doi": ("doi", "DOI"),
    "abstract": ("abstract", "Abstract"),
    "highlights": ("highlights", "Highlights", "research_highlights", "研究亮点"),
    "keywords": ("keywords", "Keywords", "keyword", "Keyword"),
}


def convert_xlsx(
    *,
    xlsx_path: Path,
    output_path: Path,
    sheet_name: str | None = None,
) -> tuple[int, int]:
    """转换首个或指定工作表，返回写入与空记录跳过数量。"""

    records, skipped = load_records(xlsx_path=xlsx_path, sheet_name=sheet_name)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records),
        encoding="utf-8",
        newline="\n",
    )
    return len(records), skipped


def load_records(
    *,
    xlsx_path: Path,
    sheet_name: str | None = None,
) -> tuple[list[dict[str, Any]], int]:
    """读取来源表；避免导入依赖 NumPy 二进制扩展的 pandas。"""

    if not xlsx_path.is_file():
        raise FileNotFoundError(f"主题输入表不存在：{xlsx_path}")
    workbook = load_workbook(xlsx_path, read_only=True, data_only=True)
    try:
        worksheet = workbook[sheet_name] if sheet_name else workbook.worksheets[0]
        rows = worksheet.iter_rows(values_only=True)
        try:
            headers = [_clean_text(value) for value in next(rows)]
        except StopIteration as exc:
            raise ValueError(f"主题输入表没有表头：{xlsx_path}") from exc
        if not any(headers):
            raise ValueError(f"主题输入表表头为空：{xlsx_path}")

        records: list[dict[str, Any]] = []
        skipped = 0
        used_ids: dict[str, int] = {}
        for values in rows:
            row = {header: value for header, value in zip(headers, values) if header}
            title = _pick_value(row, "title")
            abstract = _pick_value(row, "abstract")
            highlights_raw = _pick_value(row, "highlights")
            if not title and not abstract and not highlights_raw:
                skipped += 1
                continue
            authors = _clean_authors(_pick_value(row, "authors"))
            year = _parse_year(_pick_value(row, "year"))
            venue = _pick_value(row, "journal")
            doi = _normalize_doi(_pick_value(row, "doi"))
            pii = _pick_value(row, "pii")
            highlights = _parse_highlights(highlights_raw)
            base_id = _make_base_paper_id(pii, doi, title, year, authors)
            count = used_ids.get(base_id, 0) + 1
            used_ids[base_id] = count
            paper_id = base_id if count == 1 else f"{base_id}_{count}"
            records.append(
                {
                    "paper_id": paper_id,
                    "title": title,
                    "abstract": abstract,
                    "author_highlights": highlights,
                    "auto_highlights": list(highlights),
                    "metadata": {
                        "year": year,
                        "venue": venue,
                        "doi": doi,
                        "authors": authors,
                        "keywords": _pick_value(row, "keywords"),
                    },
                    "reference_entry": _build_reference_entry(
                        authors, year, title, venue, doi
                    ),
                }
            )
        if not records:
            raise ValueError(f"主题输入表没有可用论文记录：{xlsx_path}")
        return records, skipped
    finally:
        workbook.close()


def _pick_value(row: dict[str, Any], key: str) -> str:
    for column in COLUMN_CANDIDATES[key]:
        if column in row and _clean_text(row[column]):
            return _clean_text(row[column])
    return ""


def _clean_text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _parse_year(value: str) -> int | None:
    match = re.search(r"\d{4}", value)
    return int(match.group(0)) if match else None


def _normalize_doi(value: str) -> str:
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", value, flags=re.IGNORECASE).strip()


def _parse_highlights(value: str) -> list[str]:
    text = re.sub(r"[•●▪·]+", "\n", value.replace("\r", "\n"))
    return [
        cleaned
        for part in re.split(r"[;\n；]+", text)
        for cleaned in [re.sub(r"^[-*•●▪·]+", "", part).strip()]
        if cleaned
    ]


def _clean_authors(value: str) -> str:
    text = value.replace("\r", " ").replace("\n", " ").strip()
    text = re.split(r"\bAbstract\b", text, maxsplit=1, flags=re.IGNORECASE)[0].strip(" ;,")
    if len(text) > 200 and ";" in text:
        text = text.split(";", 1)[0].strip()
    return text


def _build_reference_entry(
    authors: str,
    year: int | None,
    title: str,
    venue: str,
    doi: str,
) -> str:
    prefix = f"{authors or 'Unknown'} ({year if year is not None else 'n.d.'}). {title or 'Untitled'}. {venue or 'Unknown Venue'}."
    return f"{prefix} https://doi.org/{doi}" if doi else prefix


def _make_base_paper_id(
    pii: str,
    doi: str,
    title: str,
    year: int | None,
    authors: str,
) -> str:
    if pii:
        return pii
    if doi:
        slug = re.sub(r"[^A-Za-z0-9]+", "_", doi).strip("_").lower()[:80]
        return f"doi_{slug}"
    digest = hashlib.sha1(
        f"{title}|{year if year is not None else ''}|{authors}".encode("utf-8")
    ).hexdigest()[:12]
    return f"hash_{digest}"
