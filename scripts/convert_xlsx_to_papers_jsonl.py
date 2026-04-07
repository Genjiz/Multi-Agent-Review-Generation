"""将 Excel 论文表转换为 review pipeline 使用的 papers.jsonl。

常见输入列：
- url, pii, title, authors, year, journal, doi, abstract, highlights, keywords

每行输出结构：
{
  "paper_id": str,
  "title": str,
  "abstract": str,
  "author_highlights": [str, ...],
  "auto_highlights": [str, ...],
  "metadata": {
    "year": int | null,
    "venue": str,
    "doi": str,
    "authors": str,
    "keywords": str
  },
  "reference_entry": str
}
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import pandas as pd


COL_CANDIDATES = {
    "url": ["url", "URL"],
    "pii": ["pii", "PII"],
    "title": ["title", "Title"],
    "authors": ["authors", "author", "Authors", "Author"],
    "year": ["year", "Year"],
    "journal": ["journal", "venue", "Journal", "Venue"],
    "doi": ["doi", "DOI"],
    "abstract": ["abstract", "Abstract"],
    "highlights": ["highlights", "Highlights", "research_highlights", "研究亮点"],
    "keywords": ["keywords", "Keywords", "keyword", "Keyword"],
}


def _is_missing(v: Any) -> bool:
    return v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() == ""


def _clean_text(v: Any) -> str:
    if _is_missing(v):
        return ""
    return str(v).strip()


def _pick_value(row: pd.Series, key: str) -> str:
    for col in COL_CANDIDATES[key]:
        if col in row.index and not _is_missing(row[col]):
            return _clean_text(row[col])
    return ""


def _parse_year(v: str) -> int | None:
    if not v:
        return None
    m = re.search(r"\d{4}", v)
    if not m:
        return None
    return int(m.group(0))


def _normalize_doi(doi: str) -> str:
    doi = doi.strip()
    doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi, flags=re.IGNORECASE)
    return doi.strip()


def _parse_highlights(raw: str) -> list[str]:
    if not raw:
        return []
    text = raw.replace("\r\n", "\n").replace("\r", "\n").strip()
    # Many exports concatenate bullets with "•" without line breaks.
    text = re.sub(r"[•●▪·]+", "\n", text)
    parts = re.split(r"[;\n；]+", text)
    cleaned = []
    for p in parts:
        item = re.sub(r"^[\-\*\u2022\u25CF\u25AA\u00B7]+", "", p).strip()
        if item:
            cleaned.append(item)
    return cleaned


def _clean_authors(raw: str) -> str:
    if not raw:
        return ""
    text = raw.replace("\r", " ").replace("\n", " ").strip()
    # Some rows contain concatenated "...; Abstract ...".
    text = re.split(r"\bAbstract\b", text, maxsplit=1, flags=re.IGNORECASE)[0].strip(" ;,")
    # Fallback: if still suspiciously long, keep left side before first semicolon.
    if len(text) > 200 and ";" in text:
        text = text.split(";", 1)[0].strip()
    return text


def _build_reference_entry(authors: str, year: int | None, title: str, venue: str, doi: str) -> str:
    ref_authors = authors or "Unknown"
    ref_year = str(year) if year is not None else "n.d."
    ref_title = title or "Untitled"
    ref_venue = venue or "Unknown Venue"
    if doi:
        return f"{ref_authors} ({ref_year}). {ref_title}. {ref_venue}. https://doi.org/{doi}"
    return f"{ref_authors} ({ref_year}). {ref_title}. {ref_venue}."


def _slug_for_id(text: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_").lower()
    return slug[:80]


def _make_base_paper_id(pii: str, doi: str, title: str, year: int | None, authors: str) -> str:
    if pii:
        return pii
    if doi:
        return f"doi_{_slug_for_id(doi)}"
    src = f"{title}|{year if year is not None else ''}|{authors}"
    digest = hashlib.sha1(src.encode("utf-8")).hexdigest()[:12]
    return f"hash_{digest}"


def convert(xlsx_path: Path, output_path: Path, sheet_name: str | None = None) -> tuple[int, int]:
    if not xlsx_path.exists():
        raise FileNotFoundError(f"Input xlsx not found: {xlsx_path}")

    df = pd.read_excel(xlsx_path, sheet_name=sheet_name if sheet_name else 0)
    records: list[dict[str, Any]] = []
    skipped = 0
    used_ids: dict[str, int] = {}

    for _, row in df.iterrows():
        title = _pick_value(row, "title")
        abstract = _pick_value(row, "abstract")
        highlights_raw = _pick_value(row, "highlights")
        authors = _pick_value(row, "authors")
        year_raw = _pick_value(row, "year")
        venue = _pick_value(row, "journal")
        doi_raw = _pick_value(row, "doi")
        pii = _pick_value(row, "pii")
        keywords = _pick_value(row, "keywords")

        # Skip blank rows.
        if not title and not abstract and not highlights_raw:
            skipped += 1
            continue

        year = _parse_year(year_raw)
        doi = _normalize_doi(doi_raw)
        authors = _clean_authors(authors)
        parsed_highlights = _parse_highlights(highlights_raw)
        reference_entry = _build_reference_entry(authors, year, title, venue, doi)

        base_id = _make_base_paper_id(pii, doi, title, year, authors)
        count = used_ids.get(base_id, 0) + 1
        used_ids[base_id] = count
        paper_id = base_id if count == 1 else f"{base_id}_{count}"

        record = {
            "paper_id": paper_id,
            "title": title,
            "abstract": abstract,
            # `author_highlights` 是当前主实验字段，保留 `auto_highlights` 兼容历史数据。
            "author_highlights": list(parsed_highlights),
            "auto_highlights": list(parsed_highlights),
            "metadata": {
                "year": year,
                "venue": venue,
                "doi": doi,
                "authors": authors,
                "keywords": keywords,
            },
            "reference_entry": reference_entry,
        }
        records.append(record)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    return len(records), skipped


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Convert xlsx paper table to papers.jsonl")
    parser.add_argument(
        "--input-xlsx",
        default="论文详细数据.xlsx",
        help="Path to input .xlsx file (default: 论文详细数据.xlsx)",
    )
    parser.add_argument(
        "--output-jsonl",
        default="data/topics/topic_001/papers.jsonl",
        help="Path to output .jsonl file",
    )
    parser.add_argument(
        "--sheet-name",
        default=None,
        help="Optional sheet name; default reads first sheet",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    xlsx_path = Path(args.input_xlsx)
    output_path = Path(args.output_jsonl)
    n_written, n_skipped = convert(xlsx_path=xlsx_path, output_path=output_path, sheet_name=args.sheet_name)
    print(f"Done. wrote={n_written}, skipped_blank_rows={n_skipped}, output={output_path}")


if __name__ == "__main__":
    main()
