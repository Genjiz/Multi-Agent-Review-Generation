from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from review_pipeline.workbench_api.app import create_app


class TestWorkbenchTopicsApi(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.temp_dir = self.root / "runs" / "_tmp_tests" / "workbench_topics_api"
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)
        (self.temp_dir / "data" / "topics" / "topic_001").mkdir(parents=True, exist_ok=True)
        (self.temp_dir / "configs").mkdir(parents=True, exist_ok=True)
        self.config_path = self.temp_dir / "configs" / "run.yaml"
        shutil.copyfile(self.root / "configs" / "run.yaml", self.config_path)
        (self.temp_dir / "data" / "topics" / "topic_001" / "papers.jsonl").write_text(
            json.dumps({"paper_id": "p1"}, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        self.addCleanup(lambda: shutil.rmtree(self.temp_dir, ignore_errors=True))

    def _make_client(self) -> TestClient:
        app = create_app(config_path=self.config_path)
        app.state.repo_root = str(self.temp_dir)
        return TestClient(app)

    def test_list_topics_marks_current_topic(self) -> None:
        client = self._make_client()

        response = client.get("/api/topics")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["current_topic_id"], "topic_001")
        self.assertEqual(len(payload["topics"]), 1)
        self.assertEqual(payload["topics"][0]["topic_id"], "topic_001")
        self.assertTrue(payload["topics"][0]["is_current"])
        self.assertEqual(payload["topics"][0]["papers_file"], "data/topics/topic_001/papers.jsonl")

    def test_upload_creates_new_topic_with_source_table_and_papers_jsonl(self) -> None:
        client = self._make_client()

        def fake_convert(xlsx_path: Path, output_path: Path, sheet_name: str | None = None) -> tuple[int, int]:
            self.assertEqual(sheet_name, None)
            output_path.write_text(
                json.dumps({"paper_id": "p2"}, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            return 1, 0

        with patch("review_pipeline.workbench_api.topic_store.convert", side_effect=fake_convert):
            response = client.post(
                "/api/topics/upload",
                files={
                    "file": (
                        "论文详细数据_筛选后_50篇.xlsx",
                        b"fake-xlsx-bytes",
                        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    )
                },
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["topic"]
        self.assertEqual(payload["topic_id"], "topic_002")
        self.assertEqual(payload["source_file_name"], "论文详细数据_筛选后_50篇.xlsx")
        self.assertEqual(payload["source_table_file"], "data/topics/topic_002/source_table.xlsx")
        self.assertEqual(payload["papers_file"], "data/topics/topic_002/papers.jsonl")
        self.assertFalse(payload["is_current"])

        topic_dir = self.temp_dir / "data" / "topics" / "topic_002"
        self.assertTrue((topic_dir / "source_table.xlsx").exists())
        self.assertTrue((topic_dir / "papers.jsonl").exists())
        manifest = json.loads((topic_dir / "topic_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["source_file_name"], "论文详细数据_筛选后_50篇.xlsx")
        self.assertEqual(manifest["paper_count"], 1)

    def test_activate_topic_updates_current_run_config(self) -> None:
        client = self._make_client()
        topic_dir = self.temp_dir / "data" / "topics" / "topic_003"
        topic_dir.mkdir(parents=True, exist_ok=True)
        (topic_dir / "papers.jsonl").write_text(
            json.dumps({"paper_id": "p3"}, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

        response = client.post("/api/topics/topic_003/activate")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["current_topic_id"], "topic_003")
        config_text = self.config_path.read_text(encoding="utf-8")
        self.assertIn("topic_id: topic_003", config_text)
        self.assertIn("papers_file: data/topics/topic_003/papers.jsonl", config_text)


if __name__ == "__main__":
    unittest.main()
