from __future__ import annotations

import importlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook


MODULE_NAME = "tools.data.prepare_topic"


class PrepareTopicTests(unittest.TestCase):
    def _load_module(self):
        try:
            spec = importlib.util.find_spec(MODULE_NAME)
        except ModuleNotFoundError:
            spec = None
        self.assertIsNotNone(spec, f"缺少 topic 数据准备工具：{MODULE_NAME}")
        return importlib.import_module(MODULE_NAME)

    def test_prepares_all_standard_inputs_inside_indexed_topic_directory(self) -> None:
        module = self._load_module()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            topic_dir = self._write_topic_fixture(root)

            summary = module.prepare_topic(project_root=root, topic_id="topic_002")

            self.assertEqual(summary.topic_id, "topic_002")
            self.assertEqual(summary.paper_count, 2)
            self.assertEqual(summary.skipped_blank_rows, 1)
            papers = [
                json.loads(line)
                for line in (topic_dir / "papers.jsonl").read_text(encoding="utf-8").splitlines()
            ]
            self.assertEqual([paper["paper_id"] for paper in papers], ["PII001", "PII001_2"])
            self.assertEqual(papers[0]["author_highlights"], ["亮点一", "亮点二"])
            registry = json.loads((topic_dir / "reference_registry.json").read_text(encoding="utf-8"))
            self.assertEqual(registry["ordered_paper_ids"], ["PII001", "PII001_2"])
            highlights = json.loads(
                (topic_dir / "highlight_representations" / "r1_author_highlights.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(highlights["topic_id"], "topic_002")
            self.assertEqual(highlights["representation"], "r1")
            self.assertEqual(highlights["papers"][0]["highlight_units"][0]["text"], "亮点一")
            manifest = json.loads((topic_dir / "topic_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["topic_id"], "topic_002")
            self.assertEqual(manifest["paper_count"], 2)
            self.assertFalse((root / "results").exists())

    def test_cli_rejects_arbitrary_input_or_output_paths(self) -> None:
        module = self._load_module()
        parser = module.build_parser()
        parsed = parser.parse_args(["--topic-id", "topic_002"])
        self.assertEqual(parsed.topic_id, "topic_002")
        for forbidden in ("--input-xlsx", "--output-dir", "--papers-jsonl"):
            with self.subTest(argument=forbidden), self.assertRaises(SystemExit):
                parser.parse_args(["--topic-id", "topic_002", forbidden, "outside"])

    @staticmethod
    def _write_topic_fixture(root: Path) -> Path:
        topics_root = root / "data" / "topics"
        topic_dir = topics_root / "topic_002_测试检索主题"
        topic_dir.mkdir(parents=True)
        (topics_root / "index.json").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "topics": {
                        "topic_002": {
                            "directory": topic_dir.name,
                            "title": "测试检索主题",
                        }
                    },
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.append(
            [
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
        )
        worksheet.append(
            [
                "",
                "PII001",
                "论文一",
                "作者甲",
                2024,
                "期刊甲",
                "https://doi.org/10.1/a",
                "摘要一",
                "• 亮点一；亮点二",
                "检索",
            ]
        )
        worksheet.append(["", "PII001", "论文二", "作者乙", "2023", "期刊乙", "", "摘要二", "亮点三", "排序"])
        worksheet.append(["https://blank.example"] + [None] * 9)
        workbook.save(topic_dir / "source_table.xlsx")
        return topic_dir


if __name__ == "__main__":
    unittest.main()
