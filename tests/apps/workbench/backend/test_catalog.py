from __future__ import annotations

import importlib
import json
import tempfile
import unittest
from pathlib import Path


class WorkbenchCatalogTests(unittest.TestCase):
    def test_catalog_reads_topic_index_and_formal_generation_units(self) -> None:
        module = importlib.import_module("apps.workbench.backend.catalog")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            topics = root / "data" / "topics"
            topics.mkdir(parents=True)
            (topics / "index.json").write_text(
                json.dumps(
                    {
                        "topics": {
                            "topic_002": {
                                "title": "信息检索",
                                "directory": "topic_002_信息检索",
                            }
                        }
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            unit = (
                root
                / "methods"
                / "generation"
                / "proposed"
                / "highlight_aware_multi_agent__deepseek_official__deepseek_reasoner"
            )
            unit.mkdir(parents=True)
            (unit / "run.py").write_text("", encoding="utf-8")

            topic_rows = module.load_topics(project_root=root)
            unit_rows = module.discover_generation_units(project_root=root)

        self.assertEqual(topic_rows[0].topic_id, "topic_002")
        self.assertEqual(len(unit_rows), 1)
        self.assertEqual(unit_rows[0].generation_type, "proposed")
        self.assertEqual(
            unit_rows[0].module,
            "methods.generation.proposed.highlight_aware_multi_agent__deepseek_official__deepseek_reasoner.run",
        )

    def test_command_preview_contains_only_stable_runtime_arguments(self) -> None:
        module = importlib.import_module("apps.workbench.backend.catalog")
        unit = module.GenerationUnit(
            generation_type="proposed",
            unit_id="highlight_aware_multi_agent__deepseek_official__deepseek_reasoner",
            module="methods.generation.proposed.highlight_aware_multi_agent__deepseek_official__deepseek_reasoner.run",
        )
        command = module.build_generation_command(
            unit=unit,
            topic_id="topic_002",
            record_id="review_001",
        )
        joined = " ".join(command)
        self.assertIn("python -X utf8 -m methods.generation.proposed", joined)
        self.assertIn("--topic-id topic_002", joined)
        self.assertIn("--record-id review_001", joined)
        for legacy in ("profile", "run-id", "architecture", "representation"):
            self.assertNotIn(legacy, joined)

    def test_workbench_logs_are_under_root_tmp(self) -> None:
        module = importlib.import_module("apps.workbench.backend.catalog")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.assertEqual(
                module.workbench_log_root(project_root=root),
                root.resolve() / "tmp" / "logs" / "workbench",
            )


if __name__ == "__main__":
    unittest.main()
