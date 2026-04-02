from __future__ import annotations

import unittest
from pathlib import Path

from review_pipeline.config import load_run_config
from review_pipeline.orchestrator import (
    _load_agent_assets,
    _require_highlight_strategy,
    _resolve_run_identity,
)


class TestPipelineOrchestratorHelpers(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.config_path = self.root / "configs" / "run.yaml"
        self.resolved_config = load_run_config(self.config_path)

    def test_resolve_run_identity_uses_mock_root_and_suffix(self) -> None:
        run_id, run_dir = _resolve_run_identity(
            project_root=self.root,
            project_cfg=self.resolved_config["raw"].get("project", {}),
            paths_cfg=self.resolved_config["paths"],
            use_mock=True,
        )
        self.assertEqual(run_id, "dev_topic001__mock")
        self.assertIn("/runs/_mock/", run_dir.as_posix())

    def test_require_highlight_strategy_rejects_missing_required_keys(self) -> None:
        with self.assertRaises(ValueError):
            _require_highlight_strategy({"strategy_id": "only_id"})

    def test_load_agent_assets_reads_prompt_text_and_required_schema_bindings(self) -> None:
        prompt_texts, schema_paths, schemas = _load_agent_assets(
            project_root=self.root,
            agents_cfg=self.resolved_config["agents"],
        )

        self.assertIn("planner", prompt_texts)
        self.assertTrue(prompt_texts["planner"].strip())
        self.assertEqual(schema_paths["outline"].name, "outline.schema.json")
        self.assertEqual(schema_paths["comparison_matrix"].name, "comparison_matrix.schema.json")
        self.assertEqual(schema_paths["claim_citation"].name, "claim_citation.schema.json")
        self.assertEqual(schema_paths["audit_report"].name, "audit_report.schema.json")
        self.assertIn("type", schemas["outline"])


if __name__ == "__main__":
    unittest.main()
