from __future__ import annotations

import json
import unittest
from pathlib import Path

from review_pipeline.artifacts import resolve_run_output, save_json, save_markdown


class TestPipelineArtifacts(unittest.TestCase):
    def test_resolve_run_output_supports_relative_and_absolute_paths(self) -> None:
        run_dir = Path("C:/tmp/example_run")
        self.assertEqual(resolve_run_output(run_dir, "final/review.md"), (run_dir / "final/review.md").resolve())
        absolute = Path("C:/tmp/example_output.json").resolve()
        self.assertEqual(resolve_run_output(run_dir, str(absolute)), absolute)

    def test_save_json_creates_parent_and_writes_utf8(self) -> None:
        root = Path(__file__).resolve().parents[1]
        target = root / "runs" / "tmp_artifacts" / "sample.json"
        target.unlink(missing_ok=True)
        target.parent.mkdir(parents=True, exist_ok=True)

        save_json(target, {"name": "alpha", "value": 1})

        payload = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(payload["name"], "alpha")
        self.assertEqual(payload["value"], 1)
        target.unlink(missing_ok=True)

    def test_save_markdown_creates_parent_and_writes_text(self) -> None:
        root = Path(__file__).resolve().parents[1]
        target = root / "runs" / "tmp_artifacts" / "sample.md"
        target.unlink(missing_ok=True)
        target.parent.mkdir(parents=True, exist_ok=True)

        save_markdown(target, "# Title\n")

        self.assertEqual(target.read_text(encoding="utf-8"), "# Title\n")
        target.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
