from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from tools.data.convert_xlsx_to_papers_jsonl import EXPECTED_COLUMNS, load_records


class SourceTableTests(unittest.TestCase):
    def test_all_five_source_tables_follow_the_fixed_input_contract(self) -> None:
        project_root = Path(__file__).resolve().parents[3]
        topics_root = project_root / "data" / "topics"
        index = json.loads((topics_root / "index.json").read_text(encoding="utf-8"))

        for topic_id in ("topic_001", "topic_002", "topic_003", "topic_004", "topic_005"):
            with self.subTest(topic_id=topic_id):
                topic_directory = topics_root / index["topics"][topic_id]["directory"]
                source_table = topic_directory / "source_table.xlsx"
                papers, skipped = load_records(xlsx_path=source_table)

                self.assertEqual(tuple(EXPECTED_COLUMNS), (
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
                ))
                self.assertEqual(len(papers), 50)
                self.assertEqual(skipped, 0)
                for paper in papers:
                    self.assertNotIn("auto_highlights", paper)
                    self.assertTrue(paper["author_highlights"])
                    metadata = paper["metadata"]
                    self.assertNotIn("venue", metadata)
                    self.assertTrue(metadata["journal"])
                    self.assertIsInstance(metadata["year"], int)
                    self.assertRegex(metadata["doi"], r"^10\.\d{4,9}/")
                    self.assertIsNone(re.search(r"abstract", metadata["authors"], re.IGNORECASE))


if __name__ == "__main__":
    unittest.main()
