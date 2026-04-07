from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from scripts.convert_xlsx_to_papers_jsonl import convert


class TestConvertXlsxToPapersJsonl(unittest.TestCase):
    def test_convert_writes_author_highlights_and_legacy_auto_highlights(self) -> None:
        root = Path(__file__).resolve().parents[1]
        temp_dir = root / "runs" / "_tmp_tests" / "test_convert_xlsx_to_papers_jsonl"
        if temp_dir.exists():
            shutil.rmtree(temp_dir)
        temp_dir.mkdir(parents=True, exist_ok=True)
        self.addCleanup(lambda: shutil.rmtree(temp_dir, ignore_errors=True))

        input_xlsx = temp_dir / "input.xlsx"
        output_jsonl = temp_dir / "papers.jsonl"
        input_xlsx.write_bytes(b"placeholder")

        dataframe = pd.DataFrame(
            [
                {
                    "Title": "Paper A",
                    "Abstract": "Abstract A",
                    "Highlights": "• First highlight\n• Second highlight",
                    "Authors": "Alice",
                    "Year": "2024",
                    "Journal": "Venue A",
                    "DOI": "10.1000/test",
                }
            ]
        )

        with patch("scripts.convert_xlsx_to_papers_jsonl.pd.read_excel", return_value=dataframe):
            written, skipped = convert(input_xlsx, output_jsonl)

        self.assertEqual(written, 1)
        self.assertEqual(skipped, 0)

        records = [
            json.loads(line)
            for line in output_jsonl.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["author_highlights"], ["First highlight", "Second highlight"])
        self.assertEqual(records[0]["auto_highlights"], ["First highlight", "Second highlight"])


if __name__ == "__main__":
    unittest.main()
