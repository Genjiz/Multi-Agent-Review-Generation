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
        self.assertIn("graph.enabled_agents", projection.diagnostics["effective_keys"])
        self.assertIn("graph.revision_loops", projection.diagnostics["diagnostic_keys"])
        self.assertNotIn("execution.seeds", projection.diagnostics["diagnostic_keys"])


if __name__ == "__main__":
    unittest.main()
