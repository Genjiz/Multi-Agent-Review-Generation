from __future__ import annotations

import importlib
import json
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook

from tools.data.convert_xlsx_to_papers_jsonl import load_records


EXPECTED_HEADERS = [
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
]


class ConvertXlsxToPapersJsonlTests(unittest.TestCase):
    def test_topic_command_writes_only_papers_jsonl(self) -> None:
        module = importlib.import_module("tools.data.convert_xlsx_to_papers_jsonl")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            topics_root = root / "data" / "topics"
            topic_dir = topics_root / "topic_003_测试主题"
            topic_dir.mkdir(parents=True)
            (topics_root / "index.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "topics": {
                            "topic_003": {
                                "directory": topic_dir.name,
                                "title": "测试主题",
                            }
                        },
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            self._write_workbook(
                topic_dir / "source_table.xlsx",
                EXPECTED_HEADERS,
                ["", "PII003", "论文三", "作者丙", 2024, "期刊丙", "10.1/c", "摘要", "•亮点", ""],
            )

            summary = module.convert_topic(project_root=root, topic_id="topic_003")

            self.assertEqual(summary.topic_id, "topic_003")
            self.assertEqual(summary.paper_count, 1)
            self.assertEqual(summary.skipped_blank_rows, 0)
            self.assertEqual(
                {path.name for path in topic_dir.iterdir()},
                {"source_table.xlsx", "papers.jsonl"},
            )

    def test_cli_accepts_only_stable_topic_id(self) -> None:
        module = importlib.import_module("tools.data.convert_xlsx_to_papers_jsonl")
        parser = module.build_parser()
        parsed = parser.parse_args(["--topic-id", "topic_003"])
        self.assertEqual(parsed.topic_id, "topic_003")
        for forbidden in ("--input-xlsx", "--output-dir", "--papers-jsonl"):
            with self.subTest(argument=forbidden), self.assertRaises(SystemExit):
                parser.parse_args(["--topic-id", "topic_003", forbidden, "outside"])

    def test_tools_data_contains_only_converter_and_package_marker(self) -> None:
        project_root = Path(__file__).resolve().parents[3]
        python_files = {
            path.name for path in (project_root / "tools" / "data").glob("*.py")
        }
        self.assertEqual(
            python_files,
            {"__init__.py", "convert_xlsx_to_papers_jsonl.py"},
        )

    def test_uses_exact_headers_and_preserves_direct_source_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workbook_path = Path(temp_dir) / "source_table.xlsx"
            self._write_workbook(
                workbook_path,
                EXPECTED_HEADERS,
                [
                    "https://example.test/paper",
                    "PII001",
                    "论文一",
                    "作者甲; 作者乙",
                    2024,
                    "期刊甲",
                    " https://doi.org/10.1/example ",
                    "摘要一",
                    "Highlights•亮点一•亮点二",
                    "关键词一",
                ],
            )

            papers, skipped = load_records(xlsx_path=workbook_path)

            self.assertEqual(skipped, 0)
            self.assertEqual(len(papers), 1)
            paper = papers[0]
            self.assertEqual(paper["author_highlights"], ["亮点一", "亮点二"])
            self.assertNotIn("auto_highlights", paper)
            self.assertEqual(paper["metadata"]["authors"], "作者甲; 作者乙")
            self.assertEqual(paper["metadata"]["year"], 2024)
            self.assertEqual(paper["metadata"]["journal"], "期刊甲")
            self.assertNotIn("venue", paper["metadata"])
            self.assertEqual(paper["metadata"]["doi"], "https://doi.org/10.1/example")

    def test_rejects_header_aliases(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workbook_path = Path(temp_dir) / "source_table.xlsx"
            headers = list(EXPECTED_HEADERS)
            headers[2] = "Title"
            self._write_workbook(
                workbook_path,
                headers,
                ["", "PII001", "论文一", "作者甲", 2024, "期刊甲", "10.1/a", "摘要", "•亮点", ""],
            )

            with self.assertRaisesRegex(ValueError, "表头必须严格等于"):
                load_records(xlsx_path=workbook_path)

    def test_rejects_non_integer_year(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workbook_path = Path(temp_dir) / "source_table.xlsx"
            self._write_workbook(
                workbook_path,
                EXPECTED_HEADERS,
                ["", "PII001", "论文一", "作者甲", "2024", "期刊甲", "10.1/a", "摘要", "•亮点", ""],
            )

            with self.assertRaisesRegex(ValueError, "year 必须是整数"):
                load_records(xlsx_path=workbook_path)

    def test_rejects_highlights_that_become_empty_after_prefix_removal(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            workbook_path = Path(temp_dir) / "source_table.xlsx"
            self._write_workbook(
                workbook_path,
                EXPECTED_HEADERS,
                ["", "PII001", "论文一", "作者甲", 2024, "期刊甲", "10.1/a", "摘要", "Highlights••；", ""],
            )

            with self.assertRaisesRegex(ValueError, "处理后没有研究亮点"):
                load_records(xlsx_path=workbook_path)

    @staticmethod
    def _write_workbook(path: Path, headers: list[str], row: list[object]) -> None:
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.append(headers)
        worksheet.append(row)
        workbook.save(path)


if __name__ == "__main__":
    unittest.main()
