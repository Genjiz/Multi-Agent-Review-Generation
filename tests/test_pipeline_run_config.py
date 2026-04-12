from __future__ import annotations

import unittest
from importlib.util import find_spec
from pathlib import Path

from review_pipeline.config import load_run_config
from review_pipeline.config_parser import parse_simple_yaml as package_parse_simple_yaml
from scripts.freeze_config import parse_simple_yaml


class TestRunYamlV2Config(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.config_path = self.root / "configs" / "run.yaml"
        self.config = parse_simple_yaml(self.config_path.read_text(encoding="utf-8"))
        self.loaded = load_run_config(self.config_path)

    def test_run_yaml_uses_version_2(self) -> None:
        self.assertEqual(self.config.get("version"), 2)

    def test_runtime_orchestrator_is_object_with_backend_and_graph_profile(self) -> None:
        runtime = self.config.get("runtime", {})
        orchestrator = runtime.get("orchestrator", {})
        self.assertIsInstance(orchestrator, dict)
        self.assertEqual(orchestrator.get("backend"), "langgraph")
        self.assertEqual(orchestrator.get("graph_profile"), "focused_review_v1")

    def test_execution_block_does_not_require_seeds(self) -> None:
        execution = self.loaded["execution"]
        runtime = self.loaded["runtime"]

        self.assertNotIn("seeds", execution)
        self.assertNotIn("seeds", runtime)
        self.assertEqual(execution.get("mode"), "single_run")

    def test_agents_section_binds_prompts_and_output_schemas(self) -> None:
        agents = self.config.get("agents", {})
        planner = agents.get("planner", {})
        comparator = agents.get("comparator", {})
        review_editor = agents.get("review_editor", {})
        auditor = agents.get("auditor", {})

        self.assertEqual(planner.get("prompt"), "prompts/planner.md")
        self.assertEqual(planner.get("output_schema"), "schemas/outline.schema.json")
        self.assertEqual(comparator.get("prompt"), "prompts/comparator.md")
        self.assertEqual(review_editor.get("prompt"), "prompts/review_editor.md")
        self.assertEqual(auditor.get("output_schema"), "schemas/audit_report.schema.json")

    def test_agents_order_is_no_longer_present(self) -> None:
        agents = self.config.get("agents", {})
        self.assertNotIn("order", agents)

    def test_package_cli_entrypoint_exists(self) -> None:
        self.assertIsNotNone(find_spec("review_pipeline.__main__"))

    def test_package_config_parser_matches_existing_yaml_subset_parser(self) -> None:
        config_text = self.config_path.read_text(encoding="utf-8")

        self.assertEqual(package_parse_simple_yaml(config_text), parse_simple_yaml(config_text))


if __name__ == "__main__":
    unittest.main()
