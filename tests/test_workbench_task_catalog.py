from __future__ import annotations

import unittest

from review_pipeline.workbench_api.task_catalog import build_task_catalog


class TestWorkbenchTaskCatalog(unittest.TestCase):
    def test_catalog_exposes_primary_task_groups(self) -> None:
        catalog = build_task_catalog()

        self.assertIn("pipeline_run", catalog.ids())
        self.assertIn("highlight_build", catalog.ids())


if __name__ == "__main__":
    unittest.main()
