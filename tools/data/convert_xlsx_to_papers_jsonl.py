"""使用 openpyxl 将主题来源表转换为标准论文记录。"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

from openpyxl import load_workbook

from methods.generation.shared.topic_io import load_topic


EXPECTED_COLUMNS = (
    "url",
    "pii",
    "title",
    "authors",
    "year",
    "journal",
    "doi",
    "abstract",
    "highlights",
    "keywords",
)


@dataclass(frozen=True, slots=True)
class ConversionSummary:
    """单个主题转换完成后的记录数量。"""

    topic_id: str
    topic_directory: Path
    paper_count: int
    skipped_blank_rows: int


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="将主题来源表转换为唯一论文输入")
    parser.add_argument("--topic-id", required=True)
    return parser


def convert_topic(*, project_root: Path, topic_id: str) -> ConversionSummary:
    """按稳定 topic ID 只生成对应目录中的 papers.jsonl。"""

    topic = load_topic(topic_id, project_root=Path(project_root).resolve())
    paper_count, skipped = convert_xlsx(
        xlsx_path=topic.source_table,
        output_path=topic.papers,
    )
    return ConversionSummary(
        topic_id=topic.topic_id,
        topic_directory=topic.directory,
        paper_count=paper_count,
        skipped_blank_rows=skipped,
    )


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
        if headers != list(EXPECTED_COLUMNS):
            raise ValueError(
                f"主题输入表表头必须严格等于 {list(EXPECTED_COLUMNS)}：{xlsx_path}；"
                f"实际为 {headers}"
            )

        records: list[dict[str, Any]] = []
        skipped = 0
        used_ids: dict[str, int] = {}
        for row_number, values in enumerate(rows, start=2):
            row = dict(zip(EXPECTED_COLUMNS, values))
            title = _clean_text(row["title"])
            abstract = _clean_text(row["abstract"])
            highlights_raw = _clean_text(row["highlights"])
            if not title and not abstract and not highlights_raw:
                skipped += 1
                continue
            authors = _clean_text(row["authors"])
            year = _require_year(row["year"], row_number=row_number)
            journal = _clean_text(row["journal"])
            doi = _clean_text(row["doi"])
            pii = _clean_text(row["pii"])
            highlights = _parse_highlights(highlights_raw)
            if not highlights:
                raise ValueError(
                    f"主题输入表第 {row_number} 行处理后没有研究亮点：{xlsx_path}"
                )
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
                    "metadata": {
                        "year": year,
                        "journal": journal,
                        "doi": doi,
                        "authors": authors,
                        "keywords": _clean_text(row["keywords"]),
                    },
                    "reference_entry": _build_reference_entry(
                        authors, year, title, journal, doi
                    ),
                }
            )
        if not records:
            raise ValueError(f"主题输入表没有可用论文记录：{xlsx_path}")
        return records, skipped
    finally:
        workbook.close()


def _clean_text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _require_year(value: Any, *, row_number: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"主题输入表第 {row_number} 行 year 必须是整数")
    return value


def _parse_highlights(value: str) -> list[str]:
    text = value.replace("\r", "\n")
    first_bullet = re.search(r"[•●▪·]", text)
    if first_bullet is not None:
        text = text[first_bullet.start() :]
    text = re.sub(r"[•●▪·]+", "\n", text)
    return [
        cleaned
        for part in re.split(r"[;\n；]+", text)
        for cleaned in [re.sub(r"^[-*•●▪·]+", "", part).strip()]
        if cleaned
    ]
def _build_reference_entry(
    authors: str,
    year: int,
    title: str,
    journal: str,
    doi: str,
) -> str:
    prefix = (
        f"{authors or 'Unknown'} ({year}). {title or 'Untitled'}. "
        f"{journal or 'Unknown Journal'}."
    )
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


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    project_root = Path(__file__).resolve().parents[2]
    summary = convert_topic(project_root=project_root, topic_id=arguments.topic_id)
    print(
        f"converted: {summary.topic_id}, papers={summary.paper_count}, "
        f"skipped={summary.skipped_blank_rows}, directory={summary.topic_directory}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
