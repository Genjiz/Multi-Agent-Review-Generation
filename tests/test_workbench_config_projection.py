from __future__ import annotations

import unittest
from pathlib import Path

from review_pipeline.config import load_run_config
from review_pipeline.workbench_api.config_projection import project_config


class TestWorkbenchConfigProjection(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.config_path = self.root / "configs" / "run.yaml"
        self.resolved_config = load_run_config(self.config_path)

    def test_projection_splits_effective_and_diagnostic_fields(self) -> None:
        projection = project_config(self.resolved_config)

        self.assertIn("input", projection.effective)
        self.assertEqual(
            projection.effective["runtime"]["llm"],
            {
                "model": "deepseek-reasoner",
                "base_url": "https://api.deepseek.com",
                "api_key_env": "DEEPSEEK_API_KEY",
            },
        )
        self.assertNotIn("provider", projection.effective["runtime"]["llm"])
        self.assertNotIn("graph", projection.effective)
        self.assertIn("runtime.llm.provider", projection.diagnostics["items"])
        self.assertIn("graph.enabled_agents", projection.diagnostics["items"])
        self.assertIn("graph.revision_loops", projection.diagnostics["diagnostic_keys"])
        self.assertNotIn("execution.seeds", projection.diagnostics["diagnostic_keys"])

    def test_projection_hides_non_editable_highlight_and_output_fields(self) -> None:
        projection = project_config(self.resolved_config)

        highlight_strategy = projection.effective["experiment"]["highlight_strategy"]
        self.assertEqual(
            highlight_strategy,
            {
                "representation": "r1",
                "injection_mode": "planner_and_section_writer",
            },
        )
        self.assertIn("experiment.highlight_strategy.strategy_id", projection.diagnostics["items"])
        self.assertEqual(
            projection.diagnostics["items"]["experiment.highlight_strategy.strategy_id"]["value"],
            "hs_r1_psw_v1",
        )
        self.assertNotIn("notes", highlight_strategy)
        self.assertNotIn("source", highlight_strategy)
        self.assertIn("experiment.highlight_strategy.source", projection.diagnostics["items"])
        self.assertIn("outputs", projection.diagnostics["items"])


if __name__ == "__main__":
    unittest.main()
