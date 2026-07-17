from __future__ import annotations

import unittest
from pathlib import Path


class TestStartWorkbenchBat(unittest.TestCase):
    def test_start_script_exists_and_starts_api_and_ui(self) -> None:
        root = Path(__file__).resolve().parents[1]
        script_path = root / "start_workbench.bat"

        self.assertTrue(script_path.exists(), "start_workbench.bat should exist at repo root")

        content = script_path.read_text(encoding="utf-8")
        self.assertIn("scripts\\start_workbench_api.bat", content)
        self.assertIn("scripts\\start_workbench_ui.bat", content)
        self.assertIn("http://127.0.0.1:5173", content)
        self.assertIn("http://127.0.0.1:5173/api/health", content)
        self.assertIn("Invoke-WebRequest", content)

    def test_helper_scripts_exist_with_expected_commands(self) -> None:
        root = Path(__file__).resolve().parents[1]
        api_script = root / "scripts" / "start_workbench_api.bat"
        ui_script = root / "scripts" / "start_workbench_ui.bat"

        self.assertTrue(api_script.exists(), "scripts/start_workbench_api.bat should exist")
        self.assertTrue(ui_script.exists(), "scripts/start_workbench_ui.bat should exist")

        api_content = api_script.read_text(encoding="utf-8")
        ui_content = ui_script.read_text(encoding="utf-8")

        self.assertIn("C:\\ProgramData\\miniconda3\\Scripts\\conda.exe", api_content)
        self.assertIn('"%CONDA_EXE%" run -n AutoReview python scripts/run_workbench_api.py --host 127.0.0.1 --port 8000 --reload', api_content)
        self.assertNotIn("mac_auto_review", api_content)
        self.assertIn("npm --prefix workbench_ui run dev -- --host 127.0.0.1 --port 5173", ui_content)


if __name__ == "__main__":
    unittest.main()
