from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from review_pipeline.workbench_api.app import create_app
from review_pipeline.workbench_api.task_runner import TaskRunRecord


class TestWorkbenchTasksApi(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.temp_dir = self.root / "runs" / "_tmp_tests" / "workbench_tasks_api"
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)
        (self.temp_dir / "data" / "topics" / "topic_001" / "highlight_representations").mkdir(
            parents=True,
            exist_ok=True,
        )
        (self.temp_dir / "configs").mkdir(parents=True, exist_ok=True)
        (self.temp_dir / "runs" / "topic_001_run").mkdir(parents=True, exist_ok=True)
        self.config_path = self.temp_dir / "configs" / "run.yaml"
        shutil.copyfile(self.root / "configs" / "run.yaml", self.config_path)
        self.topic_dir = self.temp_dir / "data" / "topics" / "topic_001"
        self.source_path = self.topic_dir / "source_table.xlsx"
        self.papers_path = self.topic_dir / "papers.jsonl"
        self.highlight_dir = self.topic_dir / "highlight_representations"
        self.manifest_path = self.highlight_dir / "manifest.json"
        self.r3_dir = self.highlight_dir / "r3_responses"
        self.r5_dir = self.highlight_dir / "r5_responses"
        self.run_index_path = self.temp_dir / "runs" / "topic_001_run" / "run_index.json"

        self.source_path.write_bytes(b"fake-xlsx")
        self.papers_path.write_text(json.dumps({"paper_id": "p1"}, ensure_ascii=False) + "\n", encoding="utf-8")
        self.manifest_path.write_text(json.dumps({"artifacts": {"r1": "r1.json"}}, ensure_ascii=False), encoding="utf-8")
        self.r3_dir.mkdir(parents=True, exist_ok=True)
        (self.r3_dir / "p1.json").write_text(json.dumps({"paper_id": "p1"}, ensure_ascii=False), encoding="utf-8")
        self.run_index_path.write_text(
            json.dumps(
                {
                    "run_id": "topic_001_run",
                    "topic_id": "topic_001",
                    "run_dir": "runs/topic_001_run",
                    "generated_at_utc": "2026-04-14T10:30:00+00:00",
                    "artifacts": {},
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        self._set_mtime(self.source_path, 1_000)
        self._set_mtime(self.papers_path, 2_000)
        self._set_mtime(self.manifest_path, 1_500)
        self._set_mtime(self.r3_dir / "p1.json", 2_500)
        self._set_mtime(self.run_index_path, 2_600)
        self.addCleanup(lambda: shutil.rmtree(self.temp_dir, ignore_errors=True))

    def _set_mtime(self, path: Path, timestamp: int) -> None:
        path.touch(exist_ok=True)
        path.chmod(path.stat().st_mode)
        import os

        os.utime(path, (timestamp, timestamp))

    def _make_client(self) -> TestClient:
        app = create_app(config_path=self.config_path)
        app.state.repo_root = str(self.temp_dir)
        return TestClient(app)

    def test_status_endpoint_reports_topic_scoped_artifact_states(self) -> None:
        client = self._make_client()

        response = client.get("/api/tasks/status", params={"topic_id": "topic_001"})

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["topic_id"], "topic_001")
        self.assertEqual(payload["tasks"]["xlsx_to_papers"]["status"], "completed")
        self.assertEqual(payload["tasks"]["highlight_build"]["status"], "stale")
        self.assertEqual(payload["tasks"]["highlight_response_generate"]["status"], "pending")
        self.assertEqual(payload["tasks"]["highlight_response_generate"]["variants"]["r3"]["status"], "completed")
        self.assertEqual(payload["tasks"]["highlight_response_generate"]["variants"]["r5"]["status"], "pending")
        self.assertEqual(payload["tasks"]["pipeline_run"]["status"], "completed")
        self.assertEqual(payload["tasks"]["pipeline_run"]["run_id"], "topic_001_run")
        self.assertIn("single_agent_baseline_run", payload["tasks"])
        self.assertIn("review_absolute_judge", payload["tasks"])
        self.assertIn("llm_expert_simulation", payload["tasks"])
        self.assertIn("export_agent_contract_docs", payload["tasks"])

    def test_catalog_endpoint_reports_task_groups(self) -> None:
        client = self._make_client()

        response = client.get("/api/tasks/catalog")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(
            [group["id"] for group in payload["groups"]],
            ["preprocessing", "generation", "evaluation", "maintenance"],
        )
        self.assertEqual(
            {task["id"]: task["group"] for task in payload["tasks"]},
            {
                "xlsx_to_papers": "preprocessing",
                "highlight_build": "preprocessing",
                "highlight_response_generate": "preprocessing",
                "pipeline_run": "generation",
                "single_agent_baseline_run": "generation",
                "single_agent_replay": "generation",
                "review_absolute_judge": "evaluation",
                "llm_expert_simulation": "evaluation",
                "validate_claim_citation": "maintenance",
                "validate_reference_consistency": "maintenance",
                "export_runtime_schemas": "maintenance",
                "export_agent_contract_docs": "maintenance",
            },
        )

    def test_status_endpoint_prefers_latest_failed_task_record(self) -> None:
        client = self._make_client()
        runner = client.app.state.task_runner
        record = TaskRunRecord(
            id="task_failed_001",
            task_id="highlight_build",
            title="构建研究亮点表征包",
            group="strong_entry",
            command=["conda", "run"],
            command_preview="conda run",
            cwd=str(self.temp_dir).replace("\\", "/"),
            status="failed",
            started_at_utc="2026-04-14T10:40:00+00:00",
            finished_at_utc="2026-04-14T10:41:00+00:00",
            params={"topic_id": "topic_001"},
            error="boom",
        )
        runner._tasks[record.id] = record
        runner._history_order.append(record.id)

        response = client.get("/api/tasks/status", params={"topic_id": "topic_001"})

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["tasks"]["highlight_build"]["status"], "failed")
        self.assertIn("最近一次执行失败", payload["tasks"]["highlight_build"]["summary"])

    def test_status_endpoint_prefers_formal_pipeline_run_over_newer_mock_run(self) -> None:
        mock_run_index = (
            self.temp_dir
            / "runs"
            / "tmp"
            / "mock"
            / "topics"
            / "topic_001"
            / "multi_agent"
            / "topic_001_run__mock"
            / "run_index.json"
        )
        mock_run_index.parent.mkdir(parents=True, exist_ok=True)
        mock_run_index.write_text(
            json.dumps(
                {
                    "run_id": "topic_001_run__mock",
                    "topic_id": "topic_001",
                    "run_dir": "runs/tmp/mock/topics/topic_001/multi_agent/topic_001_run__mock",
                    "generated_at_utc": "2026-04-14T10:45:00+00:00",
                    "artifacts": {},
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        self._set_mtime(mock_run_index, 3_000)

        client = self._make_client()
        response = client.get("/api/tasks/status", params={"topic_id": "topic_001"})

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["tasks"]["pipeline_run"]["status"], "completed")
        self.assertEqual(payload["tasks"]["pipeline_run"]["run_id"], "topic_001_run")
        self.assertEqual(payload["tasks"]["pipeline_run"]["run_dir"], "runs/topic_001_run")

    def test_preview_endpoint_accepts_multi_agent_experiment_overrides(self) -> None:
        client = self._make_client()

        response = client.post(
            "/api/tasks/preview",
            json={
                "task_id": "pipeline_run",
                "params": {
                    "topic_id": "topic_001",
                    "run_config": "configs/run.yaml",
                    "mock": True,
                    "architecture": "multi_agent",
                    "representation": "none",
                    "injection_mode": "none",
                    "llm_profile": "qwen",
                },
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("--highlight-representation", payload["command_preview"])
        self.assertIn("none", payload["command_preview"])
        self.assertIn("--highlight-injection-mode", payload["command_preview"])
        self.assertIn("--topic-id topic_001", payload["command_preview"])
        self.assertIn("--llm-profile qwen", payload["command_preview"])

    def test_preview_endpoint_accepts_single_agent_baseline_representation(self) -> None:
        client = self._make_client()

        response = client.post(
            "/api/tasks/preview",
            json={
                "task_id": "single_agent_baseline_run",
                "params": {
                    "topic_id": "topic_001",
                    "run_config": "configs/run.yaml",
                    "mock": True,
                    "architecture": "single_agent",
                    "representation": "r3",
                    "llm_profile": "kimi",
                },
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("scripts/run_single_agent_baseline.py", payload["command_preview"])
        self.assertIn("--representation r3", payload["command_preview"])
        self.assertIn("--topic-id topic_001", payload["command_preview"])
        self.assertIn("--llm-profile kimi", payload["command_preview"])
        self.assertNotIn("--condition", payload["command_preview"])

    def test_preview_endpoint_accepts_absolute_judge_review_file(self) -> None:
        client = self._make_client()

        response = client.post(
            "/api/tasks/preview",
            json={
                "task_id": "review_absolute_judge",
                "params": {
                    "topic_id": "topic_001",
                    "run_config": "configs/run.yaml",
                    "llm_profile": "glm",
                    "review_file": "runs/topic_001_run/final/review_final.md",
                    "repeat_count": 3,
                },
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("scripts/run_review_absolute_judge.py", payload["command_preview"])
        self.assertIn("--review-file runs/topic_001_run/final/review_final.md", payload["command_preview"])
        self.assertIn(
            "--reference-registry runs/topic_001_run/final/reference_registry_final.json",
            payload["command_preview"],
        )
        self.assertIn("--topic-id topic_001", payload["command_preview"])
        self.assertIn("--llm-profile glm", payload["command_preview"])
        self.assertIn("--candidate-id topic_001_run", payload["command_preview"])

    def test_preview_endpoint_accepts_expert_simulation_task(self) -> None:
        client = self._make_client()

        response = client.post(
            "/api/tasks/preview",
            json={
                "task_id": "llm_expert_simulation",
                "params": {
                    "topic_id": "topic_001",
                    "run_config": "configs/run.yaml",
                    "llm_profile": "deepseek",
                    "judge_scores": "runs/topics/topic_001/summaries/judge_absolute_scores.csv",
                    "mock": True,
                },
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("scripts/run_llm_expert_simulation.py", payload["command_preview"])
        self.assertIn("--topic-id topic_001", payload["command_preview"])
        self.assertIn("--judge-profiles deepseek", payload["command_preview"])
        self.assertIn("--judge-scores runs/topics/topic_001/summaries/judge_absolute_scores.csv", payload["command_preview"])
        self.assertIn("--mock", payload["command_preview"])


if __name__ == "__main__":
    unittest.main()
