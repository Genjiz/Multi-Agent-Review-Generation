from __future__ import annotations

import importlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


MODULE_NAME = "methods.generation.shared.result_store"
UNIT_ID = "highlight_aware_multi_agent__deepseek_official__deepseek_reasoner"


class ResultStoreTests(unittest.TestCase):
    def _load_module(self):
        spec = importlib.util.find_spec(MODULE_NAME)
        self.assertIsNotNone(spec, f"缺少正式结果存储模块：{MODULE_NAME}")
        return importlib.import_module(MODULE_NAME)

    def _make_store(self, project_root: Path):
        result_store = self._load_module()
        return result_store.GenerationResultStore(
            project_root=project_root,
            generation_type="proposed",
            generation_unit_id=UNIT_ID,
            topic_id="topic_001",
        )

    def test_valid_record_is_skipped_without_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            store = self._make_store(project_root)
            review_path = self._seed_valid_record(project_root)
            original_content = review_path.read_text(encoding="utf-8")

            inspection = store.inspect("review_001")
            preparation = store.prepare("review_001")

            self.assertEqual(inspection.decision, "skip")
            self.assertEqual(preparation.decision, "skip")
            self.assertEqual(review_path.read_text(encoding="utf-8"), original_content)

    def test_damaged_record_requires_explicit_retry(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            result_store = self._load_module()
            store = self._make_store(project_root)
            review_path = store.result_root / "reviews" / "review_001.md"
            review_path.parent.mkdir(parents=True)
            review_path.write_text("不完整综述", encoding="utf-8")

            with self.assertRaisesRegex(result_store.ExistingResultError, "retry"):
                store.prepare("review_001")

    def test_orphan_stage_is_treated_as_damaged_formal_result(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            store = self._make_store(project_root)
            stage_path = store.result_root / "stages" / "review_001__01_planner.json"
            stage_path.parent.mkdir(parents=True)
            stage_path.write_text('{"topic_id": "topic_001"}', encoding="utf-8")

            inspection = store.inspect("review_001")

            self.assertEqual(inspection.decision, "damaged")

    def test_damaged_record_is_quarantined_before_retry(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            store = self._make_store(project_root)
            review_path = store.result_root / "reviews" / "review_001.md"
            review_path.parent.mkdir(parents=True)
            review_path.write_text("不完整综述", encoding="utf-8")

            preparation = store.prepare("review_001", retry_failed=True)

            self.assertEqual(preparation.decision, "run")
            self.assertIsNotNone(preparation.quarantine_dir)
            self.assertTrue(preparation.quarantine_dir.is_dir())
            self.assertTrue((preparation.quarantine_dir / "reviews" / "review_001.md").is_file())
            self.assertFalse(review_path.exists())

    def test_commit_writes_completed_record_after_valid_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            store = self._make_store(project_root)
            preparation = store.prepare("review_001")
            store.write_resume_bundle(
                "review_001",
                review_markdown="# 测试综述\n\n正文。\n",
                claim_citation={"claims": []},
                citation_map={"citations": []},
                stages={"01_planner": {"topic_id": "topic_001"}},
            )

            committed = store.commit_resume("review_001")

            self.assertEqual(committed.status, "completed")
            self.assertEqual(store.inspect("review_001").decision, "skip")
            record_path = store.result_root / "records" / "review_001.json"
            payload = json.loads(record_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["status"], "completed")
            self.assertEqual(payload["record_id"], "review_001")
            self.assertFalse(preparation.resume_dir.exists())

    def test_incomplete_resume_bundle_is_not_committed(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            result_store = self._load_module()
            store = self._make_store(project_root)
            preparation = store.prepare("review_001")
            reviews_dir = preparation.resume_dir / "reviews"
            reviews_dir.mkdir(parents=True)
            (reviews_dir / "review_001.md").write_text("只有综述", encoding="utf-8")

            with self.assertRaisesRegex(result_store.ResultValidationError, "claim_citation"):
                store.commit_resume("review_001")

            self.assertFalse((store.result_root / "records" / "review_001.json").exists())

    def test_store_can_require_only_unit_specific_json_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            result_store = self._load_module()
            store = result_store.GenerationResultStore(
                project_root=project_root,
                generation_type="proposed",
                generation_unit_id=UNIT_ID,
                topic_id="topic_001",
                json_artifact_names=("citation_map",),
            )
            preparation = store.prepare("review_001")
            review_path = preparation.resume_dir / "reviews" / "review_001.md"
            citation_map_path = (
                preparation.resume_dir
                / "artifacts"
                / "review_001__citation_map.json"
            )
            review_path.parent.mkdir(parents=True)
            citation_map_path.parent.mkdir(parents=True)
            review_path.write_text("# 测试综述\n\n正文。\n", encoding="utf-8")
            citation_map_path.write_text('{"citations": []}', encoding="utf-8")

            store.commit_resume("review_001")

            record_path = store.result_root / "records" / "review_001.json"
            record = json.loads(record_path.read_text(encoding="utf-8"))
            self.assertEqual(set(record["artifacts"]), {"review", "citation_map"})
            self.assertEqual(store.inspect("review_001").decision, "skip")

    @staticmethod
    def _seed_valid_record(project_root: Path) -> Path:
        result_root = (
            project_root
            / "results"
            / "generation"
            / "proposed"
            / UNIT_ID
            / "topic_001"
        )
        paths = {
            "review": result_root / "reviews" / "review_001.md",
            "claim_citation": result_root / "artifacts" / "review_001__claim_citation.json",
            "citation_map": result_root / "artifacts" / "review_001__citation_map.json",
        }
        for path in paths.values():
            path.parent.mkdir(parents=True, exist_ok=True)
        paths["review"].write_text("# 已有有效综述\n", encoding="utf-8")
        paths["claim_citation"].write_text('{"claims": []}', encoding="utf-8")
        paths["citation_map"].write_text('{"citations": []}', encoding="utf-8")

        record_path = result_root / "records" / "review_001.json"
        record_path.parent.mkdir(parents=True)
        record_path.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "status": "completed",
                    "record_id": "review_001",
                    "topic_id": "topic_001",
                    "generation_type": "proposed",
                    "generation_unit_id": UNIT_ID,
                    "artifacts": {
                        key: path.relative_to(result_root).as_posix()
                        for key, path in paths.items()
                    },
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        return paths["review"]


if __name__ == "__main__":
    unittest.main()
