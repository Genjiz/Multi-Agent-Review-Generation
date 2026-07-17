from __future__ import annotations

import importlib
import json
import tempfile
import unittest
from pathlib import Path


UNITS = (
    ("llm_judges", "absolute_judge__glm_relay__glm_5", "GLM_RELAY", "GLM_5"),
    ("llm_judges", "absolute_judge__qwen_official__qwen3_5_plus", "QWEN_OFFICIAL", "QWEN3_5_PLUS"),
    ("llm_judges", "absolute_judge__kimi_relay__kimi_k2_5", "KIMI_RELAY", "KIMI_K2_5"),
    ("expert_simulations", "expert_simulation__glm_relay__glm_5", "GLM_RELAY", "GLM_5"),
    ("expert_simulations", "expert_simulation__qwen_official__qwen3_5_plus", "QWEN_OFFICIAL", "QWEN3_5_PLUS"),
    ("expert_simulations", "expert_simulation__kimi_relay__kimi_k2_5", "KIMI_RELAY", "KIMI_K2_5"),
)


class EvaluationArchitectureTests(unittest.TestCase):
    def test_candidate_identity_uses_all_four_stable_axes(self) -> None:
        module = importlib.import_module("methods.evaluation.shared.candidate_identity")
        identity = module.CandidateIdentity(
            generation_type="proposed",
            generation_unit_id="highlight_aware_multi_agent__deepseek_official__deepseek_reasoner",
            topic_id="topic_002",
            record_id="review_001",
        )
        self.assertEqual(
            identity.key,
            "proposed/highlight_aware_multi_agent__deepseek_official__deepseek_reasoner/topic_002/review_001",
        )
        changed = module.CandidateIdentity(
            generation_type="baselines",
            generation_unit_id=identity.generation_unit_id,
            topic_id=identity.topic_id,
            record_id=identity.record_id,
        )
        self.assertNotEqual(identity.key, changed.key)

    def test_all_six_llm_units_are_isolated_and_have_fixed_result_mapping(self) -> None:
        root = Path(__file__).resolve().parents[2]
        for category, unit_id, backend_id, model_id in UNITS:
            with self.subTest(unit_id=unit_id):
                unit_root = root / "methods" / "evaluation" / category / unit_id
                for filename in ("__init__.py", "run.py", "config.py", "llm_client.py", "evaluator.py"):
                    self.assertTrue((unit_root / filename).is_file(), f"缺少 {unit_id}/{filename}")
                package = f"methods.evaluation.{category}.{unit_id}"
                run_module = importlib.import_module(f"{package}.run")
                source = (unit_root / "config.py").read_text(encoding="utf-8")
                self.assertEqual(run_module.EVALUATION_TYPE, category)
                self.assertEqual(run_module.EVALUATION_UNIT_ID, unit_id)
                self.assertIn(f"LLM_{backend_id}_BASE_URL", source)
                self.assertIn(f"LLM_{backend_id}_{model_id}_MODEL", source)

    def test_result_store_appends_once_and_skips_valid_candidate(self) -> None:
        identity_module = importlib.import_module("methods.evaluation.shared.candidate_identity")
        store_module = importlib.import_module("methods.evaluation.shared.result_store")
        identity = identity_module.CandidateIdentity(
            generation_type="proposed",
            generation_unit_id="highlight_aware_multi_agent__deepseek_official__deepseek_reasoner",
            topic_id="topic_002",
            record_id="review_001",
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            store = store_module.EvaluationResultStore(
                project_root=Path(temp_dir),
                evaluation_type="llm_judges",
                evaluation_unit_id="absolute_judge__glm_relay__glm_5",
                topic_id="topic_002",
            )
            first = store.append_completed(
                identity=identity,
                score={"overall_score": 4.5, "rationale": "结构完整"},
                request_payload={"candidate_key": identity.key},
                response_payload={"overall_score": 4.5},
            )
            second = store.inspect(identity)
            lines = (store.result_root / "scores.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(first, "completed")
        self.assertEqual(second, "skip")
        self.assertEqual(len(lines), 1)
        self.assertEqual(json.loads(lines[0])["candidate_key"], identity.key)

    def test_statistics_scans_results_only_without_numpy(self) -> None:
        module = importlib.import_module(
            "methods.evaluation.statistics.experiment_aggregation.run"
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            formal = root / "results" / "evaluation" / "llm_judges" / "unit" / "topic_001"
            temporary = root / "tmp" / "evaluation" / "unit" / "topic_001"
            formal.mkdir(parents=True)
            temporary.mkdir(parents=True)
            (formal / "scores.jsonl").write_text(
                '{"candidate_key":"a","score":{"overall_score":4}}\n', encoding="utf-8"
            )
            (temporary / "scores.jsonl").write_text(
                '{"candidate_key":"b","score":{"overall_score":1}}\n', encoding="utf-8"
            )
            summary = module.aggregate(project_root=root)
        self.assertEqual(summary["score_count"], 1)
        self.assertEqual(summary["mean_overall_score"], 4.0)
        self.assertNotIn("numpy", module.__dict__)

    def test_absolute_judge_runs_once_then_skips_without_second_model_call(self) -> None:
        identity_module = importlib.import_module("methods.evaluation.shared.candidate_identity")
        run_module = importlib.import_module(
            "methods.evaluation.llm_judges.absolute_judge__glm_relay__glm_5.run"
        )
        identity = identity_module.CandidateIdentity(
            generation_type="proposed",
            generation_unit_id="highlight_aware_multi_agent__deepseek_official__deepseek_reasoner",
            topic_id="topic_002",
            record_id="review_001",
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            candidate_root = (
                root
                / "results"
                / "generation"
                / identity.generation_type
                / identity.generation_unit_id
                / identity.topic_id
            )
            (candidate_root / "reviews").mkdir(parents=True)
            (candidate_root / "records").mkdir(parents=True)
            (candidate_root / "reviews" / "review_001.md").write_text(
                "# 综述\n\n正文。\n", encoding="utf-8"
            )
            (candidate_root / "records" / "review_001.json").write_text(
                '{"status":"completed"}', encoding="utf-8"
            )

            class FakeJudge:
                def __init__(self) -> None:
                    self.calls = 0

                def invoke(self, **_kwargs):
                    self.calls += 1
                    return {"overall_score": 4.5, "rationale": "结构完整"}

            judge = FakeJudge()
            first = run_module.execute(project_root=root, identity=identity, client=judge)
            second = run_module.execute(project_root=root, identity=identity, client=judge)
        self.assertEqual(first, "completed")
        self.assertEqual(second, "skipped")
        self.assertEqual(judge.calls, 1)


if __name__ == "__main__":
    unittest.main()
