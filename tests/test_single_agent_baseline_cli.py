from __future__ import annotations

import io
import unittest
from pathlib import Path
from unittest.mock import patch

from review_pipeline.single_agent_baseline import parse_args as package_parse_args, run_single_agent_baseline
from scripts.run_single_agent_baseline import (
    main as script_main,
    parse_args as script_parse_args,
    run_single_agent_baseline as script_run_single_agent_baseline,
)


class TestSingleAgentBaselineCLI(unittest.TestCase):
    def test_script_wrapper_reexports_package_api(self) -> None:
        self.assertIs(script_run_single_agent_baseline, run_single_agent_baseline)
        self.assertIs(script_parse_args, package_parse_args)

    def test_parse_args_supports_required_parameters(self) -> None:
        args = script_parse_args(
            [
                "--run-config",
                "configs/run.yaml",
                "--representation",
                "r3",
                "--llm-profile",
                "kimi",
                "--run-id",
                "exp__minimax__sa_h__run02",
                "--topic-id",
                "topic_999",
                "--papers-file",
                "data/topics/topic_999/papers.jsonl",
                "--mock",
                "--run-dir",
                "runs/_mock/test_cli",
            ]
        )

        self.assertEqual(args.run_config, Path("configs/run.yaml"))
        self.assertEqual(args.representation, "r3")
        self.assertEqual(args.llm_profile, "kimi")
        self.assertEqual(args.run_id, "exp__minimax__sa_h__run02")
        self.assertEqual(args.topic_id, "topic_999")
        self.assertEqual(args.papers_file, "data/topics/topic_999/papers.jsonl")
        self.assertTrue(args.mock)
        self.assertEqual(args.run_dir, Path("runs/_mock/test_cli"))

    def test_main_invokes_package_runner(self) -> None:
        fake_result = {
            "review_title": "标题",
            "review_markdown": "# 标题\n\n## 引言\n...\n\n## 比较分析\n...\n\n## 研究空白\n...\n\n## 未来方向\n...\n\n## 结论\n...\n",
            "_artifacts": {
                "output_parsed": Path("runs/_mock/test_cli/output_parsed.json"),
                "review_final": Path("runs/_mock/test_cli/review_final.md"),
            },
        }

        with patch("scripts.run_single_agent_baseline.run_single_agent_baseline", return_value=fake_result) as mocked:
            with patch("sys.stdout", new_callable=io.StringIO) as stdout:
                script_main(
                    [
                        "--run-config",
                        "configs/run.yaml",
                        "--representation",
                        "r1",
                        "--llm-profile",
                        "glm",
                        "--run-id",
                        "exp__glm__sa_h__run01",
                        "--topic-id",
                        "topic_999",
                        "--papers-file",
                        "data/topics/topic_999/papers.jsonl",
                        "--mock",
                    ]
                )

        mocked.assert_called_once()
        self.assertEqual(mocked.call_args.kwargs["llm_profile"], "glm")
        self.assertEqual(mocked.call_args.kwargs["run_id"], "exp__glm__sa_h__run01")
        self.assertEqual(mocked.call_args.kwargs["topic_id"], "topic_999")
        self.assertEqual(mocked.call_args.kwargs["papers_file"], "data/topics/topic_999/papers.jsonl")
        output = stdout.getvalue()
        self.assertIn("output_parsed.json", output)
        self.assertIn("review_final.md", output)


if __name__ == "__main__":
    unittest.main()
