from __future__ import annotations

import subprocess
import sys
import time
import unittest
from pathlib import Path


class TestRunWorkbenchApiScript(unittest.TestCase):
    def test_script_help_runs_from_repo_root(self) -> None:
        root = Path(__file__).resolve().parents[1]
        script_path = root / "scripts" / "run_workbench_api.py"

        result = subprocess.run(
            [sys.executable, str(script_path), "--help"],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("Run local visual workbench API", result.stdout)

    def test_script_reload_does_not_exit_immediately(self) -> None:
        root = Path(__file__).resolve().parents[1]
        script_path = root / "scripts" / "run_workbench_api.py"

        process = subprocess.Popen(
            [sys.executable, str(script_path), "--host", "127.0.0.1", "--port", "8011", "--reload"],
            cwd=root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            time.sleep(3)
            if process.poll() is not None:
                stdout, stderr = process.communicate(timeout=5)
                self.fail(f"reload mode exited early\nstdout:\n{stdout}\nstderr:\n{stderr}")
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
            if process.stdout is not None:
                process.stdout.close()
            if process.stderr is not None:
                process.stderr.close()


if __name__ == "__main__":
    unittest.main()
