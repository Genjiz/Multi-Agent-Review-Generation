from __future__ import annotations

import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from review_pipeline.workbench_api.app import create_app


class TestWorkbenchArtifactsApi(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.temp_dir = self.root / "runs" / "_tmp_tests" / "workbench_artifacts_api"
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        self.markdown_path = self.temp_dir / "sample.md"
        self.markdown_path.write_text("# Review\n\nBody\n", encoding="utf-8")

    def tearDown(self) -> None:
        if self.markdown_path.exists():
            self.markdown_path.unlink()
        if self.temp_dir.exists():
            self.temp_dir.rmdir()

    def test_artifact_endpoint_returns_markdown_payload(self) -> None:
        client = TestClient(create_app())
        response = client.get("/api/artifacts/content", params={"path": str(self.markdown_path)})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["kind"], "markdown")


if __name__ == "__main__":
    unittest.main()
