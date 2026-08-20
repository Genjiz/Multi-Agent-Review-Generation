from __future__ import annotations

import importlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from tests.support.fake_llm import ScriptedFakeLlmClient
from tests.support.proposed_fixture import build_topic, valid_responses


MODULE_NAME = (
    "methods.generation.proposed."
    "controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.run"
)


class ProposedRunTests(unittest.TestCase):
    def _load_module(self):
        try:
            spec = importlib.util.find_spec(MODULE_NAME)
        except ModuleNotFoundError:
            spec = None
        self.assertIsNotNone(spec, f"缺少统一入口：{MODULE_NAME}")
        return importlib.import_module(MODULE_NAME)

    def test_parser_exposes_only_stable_identity_and_retry_options(self) -> None:
        run_module = self._load_module()
        parser = run_module.build_parser()
        arguments = parser.parse_args(
            ["--topic-id", "topic_002", "--record-id", "review_001", "--retry-failed"]
        )
        self.assertEqual(arguments.topic_id, "topic_002")
        self.assertEqual(arguments.record_id, "review_001")
        self.assertTrue(arguments.retry_failed)
        for legacy_argument in ("--run-id", "--profile", "--architecture", "--representation"):
            with self.subTest(argument=legacy_argument), self.assertRaises(SystemExit):
                parser.parse_args(
                    ["--topic-id", "topic_002", "--record-id", "review_001", legacy_argument, "x"]
                )

    def test_execute_commits_once_then_skips_without_model_call(self) -> None:
        run_module = self._load_module()
        with tempfile.TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            topic = build_topic(project_root)
            topics_root = project_root / "data" / "topics"
            (topics_root / "index.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "topics": {
                            "topic_001": {
                                "directory": topic.directory.name,
                                "title": topic.title,
                            }
                        },
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            first_client = ScriptedFakeLlmClient(valid_responses())

            first = run_module.execute(
                project_root=project_root,
                topic_id="topic_001",
                record_id="review_001",
                client=first_client,
            )
            review_path = (
                project_root
                / "results"
                / "generation"
                / "proposed"
                / "controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner"
                / "topic_001"
                / "reviews"
                / "review_001.md"
            )
            original_text = review_path.read_text(encoding="utf-8")
            record_path = review_path.parents[1] / "records" / "review_001.json"
            record = json.loads(record_path.read_text(encoding="utf-8"))
            self.assertEqual(
                set(record["artifacts"]),
                {"review", "citation_map"},
            )
            self.assertFalse(
                (
                    review_path.parents[1]
                    / "artifacts"
                    / "review_001__claim_citation.json"
                ).exists()
            )

            class FailingClient:
                def invoke(self, **_kwargs):
                    raise AssertionError("有效正式结果被错误地重复调用")

            second = run_module.execute(
                project_root=project_root,
                topic_id="topic_001",
                record_id="review_001",
                client=FailingClient(),
            )

            self.assertEqual(first.status, "completed")
            self.assertEqual(second.status, "skipped")
            self.assertEqual(review_path.read_text(encoding="utf-8"), original_text)
            self.assertEqual(len(first_client.calls), 12)


if __name__ == "__main__":
    unittest.main()
