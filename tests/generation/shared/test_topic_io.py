from __future__ import annotations

import importlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
MODULE_NAME = "methods.generation.shared.topic_io"


class TopicIoTests(unittest.TestCase):
    def _load_module(self):
        try:
            spec = importlib.util.find_spec(MODULE_NAME)
        except ModuleNotFoundError:
            spec = None
        self.assertIsNotNone(spec, f"缺少主题路径模块：{MODULE_NAME}")
        return importlib.import_module(MODULE_NAME)

    def test_topic_index_resolves_semantic_directory(self) -> None:
        topic_io = self._load_module()

        topic = topic_io.load_topic("topic_002", project_root=PROJECT_ROOT)

        self.assertEqual(topic.topic_id, "topic_002")
        self.assertEqual(topic.title, "信息检索、查询理解与排序")
        self.assertEqual(topic.directory.name, "topic_002_信息检索、查询理解与排序")
        self.assertEqual(topic.source_table.name, "source_table.xlsx")
        self.assertEqual(topic.papers.name, "papers.jsonl")
        self.assertFalse(hasattr(topic, "topic_manifest"))
        self.assertFalse(hasattr(topic, "reference_registry"))
        self.assertFalse(hasattr(topic, "highlight_representations"))
        self.assertTrue(topic.source_table.is_file())

    def test_unknown_topic_fails_without_path_guessing(self) -> None:
        topic_io = self._load_module()

        with self.assertRaisesRegex(KeyError, "topic_999"):
            topic_io.load_topic("topic_999", project_root=PROJECT_ROOT)

    def test_topic_directory_cannot_escape_topics_root(self) -> None:
        topic_io = self._load_module()
        with tempfile.TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            topics_root = project_root / "data" / "topics"
            topics_root.mkdir(parents=True)
            (topics_root / "index.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "topics": {
                            "topic_001": {
                                "directory": "../../outside",
                                "title": "越界主题",
                            }
                        },
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "data/topics"):
                topic_io.load_topic("topic_001", project_root=project_root)


if __name__ == "__main__":
    unittest.main()
