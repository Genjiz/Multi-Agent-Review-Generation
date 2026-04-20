from __future__ import annotations

import subprocess
import sys
import unittest


class TestExperimentsModuleImports(unittest.TestCase):
    def test_generation_matrix_submodule_import_does_not_require_aggregation_dependencies(self) -> None:
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "from review_pipeline.experiments.generation_matrix import build_generation_jobs; print('ok')",
            ],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, msg=result.stderr or result.stdout)
        self.assertIn("ok", result.stdout)


if __name__ == "__main__":
    unittest.main()
