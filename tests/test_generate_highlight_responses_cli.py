from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path


class TestGenerateHighlightResponsesCli(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.temp_root = self.root / "runs" / "_tmp_tests" / "generate_highlight_responses_cli"
        shutil.rmtree(self.temp_root, ignore_errors=True)
        self.temp_root.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_root, ignore_errors=True)

    def test_script_help_runs_from_repo_root(self) -> None:
        result = subprocess.run(
            [sys.executable, "scripts/generate_highlight_responses.py", "--help"],
            cwd=self.root,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("Generate offline highlight responses", result.stdout)

    def test_parse_args_accepts_llm_profile_override(self) -> None:
        from scripts.generate_highlight_responses import parse_args

        args = parse_args(
            [
                "--run-config",
                "configs/run.yaml",
                "--representation",
                "r5",
                "--llm-profile",
                "qwen",
            ]
        )

        self.assertEqual(args.llm_profile, "qwen")

    def test_script_generates_r3_response_files_from_run_config_llm_settings(self) -> None:
        topic_dir = self.temp_root / "topic"
        output_dir = topic_dir / "r3_responses"
        papers_file = topic_dir / "papers.jsonl"
        run_config = topic_dir / "run.yaml"
        topic_dir.mkdir(parents=True, exist_ok=True)
        papers_file_text = str(papers_file).replace("\\", "/")
        papers_file.write_text(
            "\n".join(
                [
                    json.dumps(
                        {
                            "paper_id": "paper_001",
                            "title": "Example Paper One",
                            "abstract": "Example abstract one.",
                            "author_highlights": ["First highlight."],
                        },
                        ensure_ascii=False,
                    ),
                    json.dumps(
                        {
                            "paper_id": "paper_002",
                            "title": "Example Paper Two",
                            "abstract": "Example abstract two.",
                            "author_highlights": ["Second highlight."],
                        },
                        ensure_ascii=False,
                    ),
                ]
            ),
            encoding="utf-8",
        )
        run_config.write_text(
            "\n".join(
                [
                    "version: 2",
                    "runtime:",
                    "  orchestrator:",
                    "    backend: langgraph",
                    "    graph_profile: focused_review_v1",
                    "  llm:",
                    "    adapter: tests_support.fake_highlight_adapter.FakeHighlightModel",
                    "    provider: openai_compatible",
                    "    model: fake-highlight-model",
                    "    api_key_env: TEST_FAKE_API_KEY",
                    "    stream: false",
                    "    stream_print: false",
                    "execution:",
                    "  mode: single_run",
                    "input:",
                    f"  topic_id: topic_001",
                    f"  papers_file: {papers_file_text}",
                    "experiment:",
                    "  highlight_strategy:",
                    "    strategy_id: hs_r1_psw_v1",
                    "    representation: r1",
                    "    source: author_highlights",
                    "    injection_mode: planner_and_section_writer",
                    "graph:",
                    "  enabled_agents:",
                    "    - planner",
                    "agents:",
                    "  planner:",
                    "    prompt: prompts/planner.md",
                    "validation:",
                    "  enabled: false",
                    "paths:",
                    "  run_root: runs",
                    "outputs:",
                    "  layout: staged_v1",
                ]
            ),
            encoding="utf-8",
        )

        env = dict(os.environ)
        env["TEST_FAKE_API_KEY"] = "fake-token"
        result = subprocess.run(
            [
                sys.executable,
                "scripts/generate_highlight_responses.py",
                "--run-config",
                str(run_config),
                "--representation",
                "r3",
                "--output-dir",
                str(output_dir),
            ],
            cwd=self.root,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertTrue((output_dir / "paper_001.json").exists())
        self.assertTrue((output_dir / "paper_002.json").exists())
        payload = json.loads((output_dir / "paper_001.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["highlight_units"][0]["facet"], "technical_key")


if __name__ == "__main__":
    unittest.main()
