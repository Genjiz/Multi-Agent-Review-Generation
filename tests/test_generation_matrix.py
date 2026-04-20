from __future__ import annotations

import csv
import json
import shutil
import unittest
from pathlib import Path
from unittest.mock import patch

from tests.highlight_runtime_test_helper import cleanup_highlight_runtime_fixture, create_highlight_runtime_fixture


class TestGenerationMatrix(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.fixture = create_highlight_runtime_fixture(self.root, name="test_generation_matrix", paper_count=2)
        self.experiment_root = self.root / "runs" / "_tmp_tests" / "test_generation_matrix"
        shutil.rmtree(self.experiment_root, ignore_errors=True)

    def tearDown(self) -> None:
        cleanup_highlight_runtime_fixture(self.fixture)
        shutil.rmtree(self.experiment_root, ignore_errors=True)

    def test_generation_matrix_builds_36_jobs(self) -> None:
        from review_pipeline.experiments.generation_matrix import build_generation_jobs

        jobs = build_generation_jobs(
            generator_profiles=["deepseek", "minimax", "glm"],
            repeats=3,
            topic_title="自然语言处理关键任务与方法研究",
        )

        self.assertEqual(len(jobs), 36)
        self.assertEqual(
            {job["condition_id"] for job in jobs},
            {"SA-A", "SA-H", "MA-A", "MA-H"},
        )

    def test_generation_matrix_assigns_stable_run_ids(self) -> None:
        from review_pipeline.experiments.generation_matrix import build_generation_jobs

        job = build_generation_jobs(
            generator_profiles=["deepseek"],
            repeats=1,
            topic_title="X",
        )[0]

        self.assertTrue(job["run_id"].startswith("exp__deepseek__"))
        self.assertIn("__run01", job["run_id"])

    def test_generation_matrix_writes_registry_rows(self) -> None:
        from review_pipeline.experiments.generation_matrix import run_generation_matrix

        def fake_multi_agent(**kwargs: object) -> dict[str, object]:
            run_id = str(kwargs["run_id"])
            run_dir = self.experiment_root / run_id
            final_dir = run_dir / "final"
            final_dir.mkdir(parents=True, exist_ok=True)
            (final_dir / "review_final.md").write_text("# mock\n", encoding="utf-8")
            (final_dir / "reference_registry_final.json").write_text(
                json.dumps({"entries": {}}, ensure_ascii=False),
                encoding="utf-8",
            )
            (final_dir / "claim_citation_final.json").write_text(
                json.dumps({"claims": [], "coverage": {"claim_level_citation_coverage": 1.0}}, ensure_ascii=False),
                encoding="utf-8",
            )
            (final_dir / "audit_summary.json").write_text(
                json.dumps({"audit_passed": True, "unsupported_claim_rate": 0.0}, ensure_ascii=False),
                encoding="utf-8",
            )
            return {
                "run_id": run_id,
                "run_dir": run_dir.as_posix(),
                "artifacts": {
                    "final_review": (final_dir / "review_final.md").as_posix(),
                    "reference_registry": (final_dir / "reference_registry_final.json").as_posix(),
                    "claim_citation": (final_dir / "claim_citation_final.json").as_posix(),
                    "audit_summary": (final_dir / "audit_summary.json").as_posix(),
                },
            }

        def fake_single_agent(**kwargs: object) -> dict[str, object]:
            run_id = str(kwargs["run_id"])
            run_dir = self.experiment_root / run_id
            run_dir.mkdir(parents=True, exist_ok=True)
            (run_dir / "review_final.md").write_text("# mock\n", encoding="utf-8")
            (run_dir / "reference_registry.json").write_text(json.dumps({"entries": {}}, ensure_ascii=False), encoding="utf-8")
            return {
                "review_title": "mock",
                "_artifacts": {
                    "review_final": run_dir / "review_final.md",
                    "reference_registry": run_dir / "reference_registry.json",
                },
            }

        with patch("review_pipeline.experiments.generation_matrix.run_pipeline", side_effect=fake_multi_agent):
            with patch(
                "review_pipeline.experiments.generation_matrix.run_single_agent_baseline",
                side_effect=fake_single_agent,
            ):
                result = run_generation_matrix(
                    config_path=self.fixture.config_path,
                    generator_profiles=["deepseek"],
                    repeats=1,
                    topic_title="自然语言处理关键任务与方法研究",
                    use_mock=True,
                    experiment_root=self.experiment_root,
                )

        registry_path = Path(result["registry_path"])
        self.assertTrue(registry_path.exists())
        self.assertEqual(
            registry_path,
            self.experiment_root / "topics" / "topic_001" / "summaries" / "experiment_run_registry.csv",
        )
        with registry_path.open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 4)
        self.assertEqual({row["condition_id"] for row in rows}, {"SA-A", "SA-H", "MA-A", "MA-H"})
        self.assertEqual({row["generator_profile"] for row in rows}, {"deepseek"})
        self.assertEqual({row["topic_title"] for row in rows}, {"自然语言处理关键任务与方法研究"})


if __name__ == "__main__":
    unittest.main()
