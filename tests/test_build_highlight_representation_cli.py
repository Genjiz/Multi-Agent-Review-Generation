from __future__ import annotations

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path


class TestBuildHighlightRepresentationCli(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.fixtures_dir = self.root / "tests" / "fixtures" / "highlight_representation"
        self.temp_root = self.root / "runs" / "_tmp_tests" / "build_highlight_representation_cli"
        shutil.rmtree(self.temp_root, ignore_errors=True)
        self.temp_root.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_root, ignore_errors=True)

    def test_script_help_runs_from_repo_root(self) -> None:
        result = subprocess.run(
            [sys.executable, "scripts/build_highlight_representation.py", "--help"],
            cwd=self.root,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("Build highlight representation artifacts", result.stdout)

    def test_script_builds_r1_only_by_default(self) -> None:
        topic_dir = self.temp_root / "topic_default"
        output_dir = topic_dir / "highlight_representations"
        papers_file = topic_dir / "papers.jsonl"
        topic_dir.mkdir(parents=True, exist_ok=True)
        papers_file.write_text(
            "\n".join(
                [
                    json.dumps(
                        {
                            "paper_id": "paper_001",
                            "title": "Example Paper",
                            "abstract": "Example abstract.",
                            "author_highlights": ["First highlight.", "Second highlight."],
                        },
                        ensure_ascii=False,
                    )
                ]
            ),
            encoding="utf-8",
        )

        result = subprocess.run(
            [
                sys.executable,
                "scripts/build_highlight_representation.py",
                "--topic-id",
                "topic_001",
                "--papers-file",
                str(papers_file),
                "--output-dir",
                str(output_dir),
            ],
            cwd=self.root,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

        self.assertEqual(result.returncode, 0, msg=result.stderr)
        manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["artifacts"], {"r1": "r1_author_highlights.json"})
        self.assertTrue((output_dir / "r1_author_highlights.json").exists())
        self.assertFalse((output_dir / "r3_author_highlights.json").exists())
        self.assertFalse((output_dir / "r5_author_highlights.json").exists())

    def test_script_builds_r1_r3_r5_and_updates_manifest(self) -> None:
        topic_dir = self.temp_root / "topic_all"
        output_dir = topic_dir / "highlight_representations"
        papers_file = topic_dir / "papers.jsonl"
        r3_response_dir = topic_dir / "r3_responses"
        r5_response_dir = topic_dir / "r5_responses"
        topic_dir.mkdir(parents=True, exist_ok=True)
        r3_response_dir.mkdir(parents=True, exist_ok=True)
        r5_response_dir.mkdir(parents=True, exist_ok=True)
        papers_file.write_text(
            "\n".join(
                [
                    json.dumps(
                        {
                            "paper_id": "paper_001",
                            "title": "Example Paper",
                            "abstract": "Example abstract.",
                            "author_highlights": ["First highlight.", "Second highlight."],
                        },
                        ensure_ascii=False,
                    )
                ]
            ),
            encoding="utf-8",
        )
        (r3_response_dir / "paper_001.json").write_text(
            (self.fixtures_dir / "r3_response.json").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        (r5_response_dir / "paper_001.json").write_text(
            (self.fixtures_dir / "r5_response.json").read_text(encoding="utf-8"),
            encoding="utf-8",
        )

        result = subprocess.run(
            [
                sys.executable,
                "scripts/build_highlight_representation.py",
                "--topic-id",
                "topic_001",
                "--papers-file",
                str(papers_file),
                "--output-dir",
                str(output_dir),
                "--representations",
                "r1",
                "r3",
                "r5",
                "--r3-response-dir",
                str(r3_response_dir),
                "--r5-response-dir",
                str(r5_response_dir),
            ],
            cwd=self.root,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

        self.assertEqual(result.returncode, 0, msg=result.stderr)
        manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(
            manifest["artifacts"],
            {
                "r1": "r1_author_highlights.json",
                "r3": "r3_author_highlights.json",
                "r5": "r5_author_highlights.json",
            },
        )

        r3_payload = json.loads((output_dir / "r3_author_highlights.json").read_text(encoding="utf-8"))
        r5_payload = json.loads((output_dir / "r5_author_highlights.json").read_text(encoding="utf-8"))
        self.assertEqual(r3_payload["papers"][0]["highlight_units"][0]["facet"], "technical_key")
        self.assertEqual(r5_payload["papers"][0]["claim_cards"][0]["claim_type"], "technical_key")


if __name__ == "__main__":
    unittest.main()
