from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path
from unittest.mock import patch

from tests.highlight_runtime_test_helper import cleanup_highlight_runtime_fixture, create_highlight_runtime_fixture


def mock_payload() -> dict[str, object]:
    return {
        "judge_family": "glm",
        "judge_model": "glm-4.5",
        "topic_id": "topic_001",
        "candidate_id": "MA-H_run02",
        "scores": {
            "research_inspiration_value": 8,
            "reading_efficiency_gain": 7,
            "scholarly_support_value": 9,
        },
        "dimension_reasons": {
            "research_inspiration_value": "启发性较强。",
            "reading_efficiency_gain": "能降低阅读成本。",
            "scholarly_support_value": "辅助价值较高。",
        },
        "overall_summary": "整体表现较好。",
        "confidence": 0.8,
    }


class TestExpertSimulation(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.fixture = create_highlight_runtime_fixture(self.root, name="test_expert_simulation", paper_count=2)
        self.run_dir = self.root / "runs" / "_tmp_tests" / "test_expert_simulation"
        shutil.rmtree(self.run_dir, ignore_errors=True)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.review_file = self.run_dir / "review_final.md"
        self.review_file.write_text("# 测试综述\n", encoding="utf-8")

    def tearDown(self) -> None:
        cleanup_highlight_runtime_fixture(self.fixture)
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def test_expert_simulation_parses_three_subjective_dimensions(self) -> None:
        from review_pipeline.evaluation.expert_simulation import parse_expert_simulation_output

        payload = parse_expert_simulation_output(mock_payload())

        self.assertEqual(
            set(payload["scores"].keys()),
            {
                "research_inspiration_value",
                "reading_efficiency_gain",
                "scholarly_support_value",
            },
        )

    def test_expert_simulation_rejects_absolute_judge_dimensions(self) -> None:
        from review_pipeline.evaluation.expert_simulation import parse_expert_simulation_output

        payload = mock_payload()
        payload["scores"]["grounding"] = 6
        payload["dimension_reasons"]["grounding"] = "主 judge 绝对评分维度。"

        with self.assertRaises(ValueError):
            parse_expert_simulation_output(payload)

    def test_expert_simulation_rejects_legacy_research_gap_dimension(self) -> None:
        from review_pipeline.evaluation.expert_simulation import parse_expert_simulation_output

        payload = mock_payload()
        payload["scores"]["research_gap_quality"] = 6
        payload["dimension_reasons"]["research_gap_quality"] = "旧协议字段。"

        with self.assertRaises(ValueError):
            parse_expert_simulation_output(payload)

    def test_expert_simulation_rejects_scores_above_ten(self) -> None:
        from review_pipeline.evaluation.expert_simulation import parse_expert_simulation_output

        payload = mock_payload()
        payload["scores"]["reading_efficiency_gain"] = 11

        with self.assertRaises(ValueError):
            parse_expert_simulation_output(payload)

    def test_run_expert_simulation_writes_json_and_csv(self) -> None:
        from review_pipeline.evaluation.expert_simulation import run_expert_simulation

        with patch.dict("os.environ", {"GLM_API_KEY": "dummy"}, clear=False):
            with patch("review_pipeline.evaluation.expert_simulation.create_model", return_value=object()):
                with patch("review_pipeline.evaluation.expert_simulation.invoke_json", return_value=mock_payload()):
                    result = run_expert_simulation(
                        config_path=self.fixture.config_path,
                        review_file=self.review_file,
                        topic_id="topic_001",
                        candidate_id="MA-H_run02",
                        condition_id="MA-H",
                        llm_profile="glm",
                        output_dir=self.run_dir / "expert",
                    )

        self.assertTrue(Path(result["artifacts"]["result_json"]).exists())
        self.assertTrue(Path(result["artifacts"]["result_csv"]).exists())
        payload = json.loads(Path(result["artifacts"]["result_json"]).read_text(encoding="utf-8"))
        self.assertEqual(payload["judge_family"], "glm")

    def test_mock_expert_simulation_with_profile_does_not_require_profile_env(self) -> None:
        from review_pipeline.evaluation.expert_simulation import run_expert_simulation

        with patch("review_pipeline.evaluation.expert_simulation.load_dotenv_if_exists", return_value=None):
            with patch.dict("os.environ", {}, clear=True):
                result = run_expert_simulation(
                    config_path=self.fixture.config_path,
                    review_file=self.review_file,
                    topic_id="topic_001",
                    candidate_id="MA-H_run02",
                    condition_id="MA-H",
                    llm_profile="glm",
                    use_mock=True,
                    output_dir=self.run_dir / "expert_mock",
                )

        self.assertTrue(Path(result["artifacts"]["result_json"]).exists())
        payload = json.loads(Path(result["artifacts"]["result_json"]).read_text(encoding="utf-8"))
        self.assertEqual(payload["judge_family"], "glm")

    def test_run_expert_simulation_uses_runtime_model_name_and_default_timeout(self) -> None:
        from review_pipeline.evaluation.expert_simulation import DEFAULT_EXPERT_TIMEOUT_SECONDS, run_expert_simulation

        captured: dict[str, object] = {}

        def fake_create_model(config: object) -> object:
            captured["timeout"] = getattr(config, "timeout")
            captured["max_retries"] = getattr(config, "max_retries")
            return object()

        response_payload = mock_payload()
        response_payload["judge_model"] = "deepseek-reasoner"

        with patch.dict(
            "os.environ",
            {
                "GLM_MODEL": "glm-4.5",
                "GLM_BASE_URL": "https://open.bigmodel.cn/api/paas/v4",
                "GLM_API_KEY": "dummy",
            },
            clear=False,
        ):
            with patch("review_pipeline.evaluation.expert_simulation.create_model", side_effect=fake_create_model):
                with patch("review_pipeline.evaluation.expert_simulation.invoke_json", return_value=response_payload):
                    result = run_expert_simulation(
                        config_path=self.fixture.config_path,
                        review_file=self.review_file,
                        topic_id="topic_001",
                        candidate_id="MA-H_run02",
                        condition_id="MA-H",
                        llm_profile="glm",
                        output_dir=self.run_dir / "expert_runtime",
                    )

        self.assertEqual(captured["timeout"], DEFAULT_EXPERT_TIMEOUT_SECONDS)
        self.assertEqual(captured["max_retries"], 0)
        payload = json.loads(Path(result["artifacts"]["result_json"]).read_text(encoding="utf-8"))
        self.assertEqual(payload["judge_model"], "glm-4.5")


if __name__ == "__main__":
    unittest.main()
