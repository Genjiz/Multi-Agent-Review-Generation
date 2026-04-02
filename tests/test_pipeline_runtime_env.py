from __future__ import annotations

import os
import unittest
from pathlib import Path

from review_pipeline.runtime_env import load_dotenv_if_exists, parse_dotenv_lines


class TestPipelineRuntimeEnv(unittest.TestCase):
    def test_parse_dotenv_lines_supports_export_and_quotes(self) -> None:
        text = """
        # comment
        A=1
        export B="two"
        C='three'
        """
        data = parse_dotenv_lines(text)
        self.assertEqual(data["A"], "1")
        self.assertEqual(data["B"], "two")
        self.assertEqual(data["C"], "three")

    def test_load_dotenv_preserves_existing_env(self) -> None:
        root = Path(__file__).resolve().parents[1]
        dotenv = root / "runs" / "tmp_pipeline_runtime.env"
        dotenv.write_text("KEEP_KEY=from_file\nNEW_KEY=from_file\n", encoding="utf-8")
        try:
            os.environ["KEEP_KEY"] = "from_system"
            load_dotenv_if_exists(dotenv)
            self.assertEqual(os.environ.get("KEEP_KEY"), "from_system")
            self.assertEqual(os.environ.get("NEW_KEY"), "from_file")
        finally:
            dotenv.unlink(missing_ok=True)
            os.environ.pop("KEEP_KEY", None)
            os.environ.pop("NEW_KEY", None)


if __name__ == "__main__":
    unittest.main()
