from __future__ import annotations

import csv
import json
import shutil
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.run_review_absolute_judge import parse_args as script_parse_args
from tests.highlight_runtime_test_helper import cleanup_highlight_runtime_fixture, create_highlight_runtime_fixture


def _sample_judge_output() -> dict[str, object]:
    return {
        "judge_model": "deepseek-reasoner",
        "topic_id": "topic_001",
        "candidate_id": "MA-H_run01",
        "scores": {
            "coverage": 8,
            "contribution_recognition": 8,
            "cross_paper_synthesis": 9,
            "structure_coherence": 8,
            "academic_writing": 8,
            "grounding": 7,
        },
        "dimension_reasons": {
            "coverage": "覆盖较充分。",
            "contribution_recognition": "贡献提炼较准。",
            "cross_paper_synthesis": "跨文献综合较强。",
            "structure_coherence": "结构较清晰。",
            "academic_writing": "表达规范。",
            "grounding": "大部分论断有依据。",
        },
        "overall_summary": "整体质量较好。",
        "confidence": 0.8,
    }


class TestReviewAbsoluteJudge(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.fixture = create_highlight_runtime_fixture(self.root, name="test_review_absolute_judge", paper_count=2)
        self.run_dir = self.root / "runs" / "_tmp_tests" / "test_review_absolute_judge_run"
        shutil.rmtree(self.run_dir, ignore_errors=True)
        self.run_dir.mkdir(parents=True, exist_ok=True)

        self.review_file = self.run_dir / "review_final.md"
        self.reference_registry_file = self.run_dir / "reference_registry.json"
        self.review_file.write_text(
            "# 测试综述\n\n## 引言\n内容 [1]。\n\n## 参考文献\n[1] 张三. 论文一[J]. 情报学报, 2024, 43(1): 1-10.\n",
            encoding="utf-8",
        )
        self.reference_registry_file.write_text(
            json.dumps(
                {
                    "ordered_paper_ids": ["paper_001"],
                    "entries": {
                        "paper_001": {
                            "paper_id": "paper_001",
                            "citation_index": 1,
                            "citation_tag_numeric": "[1]",
                            "citation_tag_id": "[@paper_001]",
                            "reference_entry": "张三. 论文一[J]. 情报学报, 2024, 43(1): 1-10.",
                        }
                    },
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        cleanup_highlight_runtime_fixture(self.fixture)
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def test_parse_absolute_judge_output_requires_six_dimensions(self) -> None:
        from review_pipeline.evaluation.absolute_judge import parse_absolute_judge_output

        payload = _sample_judge_output()
        del payload["scores"]["grounding"]

        with self.assertRaises(ValueError):
            parse_absolute_judge_output(payload)

    def test_parse_absolute_judge_output_accepts_chinese_dimension_reason_aliases(self) -> None:
        from review_pipeline.evaluation.absolute_judge import parse_absolute_judge_output

        payload = _sample_judge_output()
        payload["dimension_reasons"] = {
            "coverage": "覆盖较充分。",
            "contribution_recognition": "贡献提炼较准。",
            "跨文献综合与比较深度（cross_paper_synthesis）": "跨文献综合较强。",
            "结构逻辑与篇章连贯性（structure_coherence）": "结构较清晰。",
            "学术表达规范性（academic_writing）": "表达规范。",
            "事实依据充分性（grounding）": "大部分论断有依据。",
        }

        normalized = parse_absolute_judge_output(payload)

        self.assertEqual(normalized["dimension_reasons"]["cross_paper_synthesis"], "跨文献综合较强。")
        self.assertEqual(normalized["dimension_reasons"]["grounding"], "大部分论断有依据。")
        self.assertEqual(
            set(normalized["scores"].keys()),
            {
                "coverage",
                "contribution_recognition",
                "cross_paper_synthesis",
                "structure_coherence",
                "academic_writing",
                "grounding",
            },
        )

    def test_parse_absolute_judge_output_rejects_legacy_research_gap_dimension(self) -> None:
        from review_pipeline.evaluation.absolute_judge import parse_absolute_judge_output

        payload = _sample_judge_output()
        payload["scores"]["research_gap_quality"] = 6
        payload["dimension_reasons"]["research_gap_quality"] = "旧协议字段。"

        with self.assertRaises(ValueError):
            parse_absolute_judge_output(payload)

    def test_parse_absolute_judge_output_rejects_scores_above_ten(self) -> None:
        from review_pipeline.evaluation.absolute_judge import parse_absolute_judge_output

        payload = _sample_judge_output()
        payload["scores"]["coverage"] = 11

        with self.assertRaises(ValueError):
            parse_absolute_judge_output(payload)

    def test_aggregate_absolute_judge_results_computes_dimension_means(self) -> None:
        from review_pipeline.evaluation.absolute_judge import aggregate_absolute_judge_results

        first = _sample_judge_output()
        second = _sample_judge_output()
        second["scores"] = dict(second["scores"])
        second["scores"]["coverage"] = 10
        second["confidence"] = 0.6

        aggregate = aggregate_absolute_judge_results([first, second])

        self.assertEqual(aggregate["repeat_count"], 2)
        self.assertAlmostEqual(aggregate["scores_mean"]["coverage"], 9.0)
        self.assertEqual(aggregate["scores_max"]["coverage"], 10.0)
        self.assertEqual(aggregate["scores_min"]["coverage"], 8.0)
        self.assertAlmostEqual(aggregate["confidence_mean"], 0.7)

    def test_resolve_output_dir_places_results_under_evaluation_folder(self) -> None:
        from review_pipeline.evaluation.absolute_judge import resolve_absolute_judge_output_dir

        multi_agent_review = self.root / "runs" / "demo_run" / "final" / "review_final.md"
        single_agent_review = self.root / "runs" / "single_agent" / "demo_sa_run" / "review_final.md"

        self.assertEqual(
            resolve_absolute_judge_output_dir(multi_agent_review),
            self.root / "runs" / "demo_run" / "evaluation" / "deepseek_absolute",
        )
        self.assertEqual(
            resolve_absolute_judge_output_dir(single_agent_review),
            self.root / "runs" / "single_agent" / "demo_sa_run" / "evaluation" / "deepseek_absolute",
        )

    def test_resolve_output_dir_can_use_runtime_judge_profile(self) -> None:
        from review_pipeline.evaluation.absolute_judge import resolve_absolute_judge_output_dir

        review_file = self.root / "runs" / "demo_run" / "final" / "review_final.md"

        self.assertEqual(
            resolve_absolute_judge_output_dir(review_file, judge_profile="glm"),
            self.root / "runs" / "demo_run" / "evaluation" / "glm_absolute",
        )

    def test_parse_args_accepts_qwen_profile(self) -> None:
        args = script_parse_args(
            [
                "--run-config",
                "configs/run.yaml",
                "--review-file",
                "runs/topics/topic_001/multi_agent/exp__deepseek__ma_a__run01/final/review_final.md",
                "--reference-registry",
                "runs/topics/topic_001/multi_agent/exp__deepseek__ma_a__run01/final/reference_registry_final.json",
                "--topic-id",
                "topic_001",
                "--candidate-id",
                "MA-A_run01",
                "--condition-id",
                "MA-A",
                "--repeat-count",
                "1",
                "--llm-profile",
                "qwen",
            ]
        )

        self.assertEqual(args.llm_profile, "qwen")

    def test_parse_args_accepts_kimi_profile(self) -> None:
        args = script_parse_args(
            [
                "--run-config",
                "configs/run.yaml",
                "--review-file",
                "runs/topics/topic_001/multi_agent/exp__deepseek__ma_a__run01/final/review_final.md",
                "--reference-registry",
                "runs/topics/topic_001/multi_agent/exp__deepseek__ma_a__run01/final/reference_registry_final.json",
                "--topic-id",
                "topic_001",
                "--candidate-id",
                "MA-A_run01",
                "--condition-id",
                "MA-A",
                "--repeat-count",
                "1",
                "--llm-profile",
                "kimi",
            ]
        )

        self.assertEqual(args.llm_profile, "kimi")

    def test_run_absolute_judge_writes_repeated_results_and_aggregate_files(self) -> None:
        from review_pipeline.evaluation.absolute_judge import run_absolute_judge

        output_dir = self.run_dir / "evaluation" / "deepseek_absolute"
        call_count = {"value": 0}

        def fake_invoke_json(
            model: object,
            agent_name: str,
            prompt_text: str,
            payload: dict[str, object],
            format_instructions: str | None = None,
            **kwargs: object,
        ) -> dict[str, object]:
            call_count["value"] += 1
            response = _sample_judge_output()
            response["candidate_id"] = str(payload["candidate_id"])
            response["topic_id"] = str(payload["topic_id"])
            return response

        with patch.dict("os.environ", {"DEEPSEEK_API_KEY": "test-key"}, clear=False):
            with patch("review_pipeline.evaluation.absolute_judge.create_model", return_value=object()):
                with patch("review_pipeline.evaluation.absolute_judge.invoke_json", side_effect=fake_invoke_json):
                    result = run_absolute_judge(
                        config_path=self.fixture.config_path,
                        review_file=self.review_file,
                        reference_registry_file=self.reference_registry_file,
                        topic_id="topic_001",
                        candidate_id="MA-H_run01",
                        condition_id="MA-H",
                        repeat_count=3,
                        output_dir=output_dir,
                    )

        self.assertEqual(call_count["value"], 3)
        self.assertEqual(result["aggregate"]["repeat_count"], 3)
        self.assertTrue((output_dir / "judge_result_run01.json").exists())
        self.assertTrue((output_dir / "judge_result_run02.json").exists())
        self.assertTrue((output_dir / "judge_result_run03.json").exists())
        self.assertTrue((output_dir / "aggregate.json").exists())
        self.assertTrue((output_dir / "aggregate.csv").exists())

        aggregate = json.loads((output_dir / "aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(aggregate["candidate_id"], "MA-H_run01")
        self.assertEqual(aggregate["condition_id"], "MA-H")

        with (output_dir / "aggregate.csv").open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["candidate_id"], "MA-H_run01")
        self.assertEqual(rows[0]["condition_id"], "MA-H")

    def test_run_absolute_judge_uses_runtime_model_name_and_default_timeout(self) -> None:
        from review_pipeline.evaluation.absolute_judge import DEFAULT_JUDGE_TIMEOUT_SECONDS, run_absolute_judge

        output_dir = self.run_dir / "evaluation" / "minimax_absolute"
        captured: dict[str, object] = {}

        def fake_create_model(config: object) -> object:
            captured["timeout"] = getattr(config, "timeout")
            captured["max_retries"] = getattr(config, "max_retries")
            return object()

        def fake_invoke_json(
            model: object,
            agent_name: str,
            prompt_text: str,
            payload: dict[str, object],
            format_instructions: str | None = None,
            **kwargs: object,
        ) -> dict[str, object]:
            response = _sample_judge_output()
            response["judge_model"] = "deepseek-reasoner"
            response["candidate_id"] = str(payload["candidate_id"])
            response["topic_id"] = str(payload["topic_id"])
            return response

        with patch.dict(
            "os.environ",
            {
                "MINIMAX_MODEL": "MiniMax-M2.7",
                "MINIMAX_BASE_URL": "https://api.minimaxi.com/v1",
                "MINIMAX_API_KEY": "test-key",
            },
            clear=False,
        ):
            with patch("review_pipeline.evaluation.absolute_judge.create_model", side_effect=fake_create_model):
                with patch("review_pipeline.evaluation.absolute_judge.invoke_json", side_effect=fake_invoke_json):
                    result = run_absolute_judge(
                        config_path=self.fixture.config_path,
                        review_file=self.review_file,
                        reference_registry_file=self.reference_registry_file,
                        topic_id="topic_001",
                        candidate_id="MA-H_run01",
                        condition_id="MA-H",
                        repeat_count=1,
                        llm_profile="minimax",
                        output_dir=output_dir,
                    )

        self.assertEqual(captured["timeout"], DEFAULT_JUDGE_TIMEOUT_SECONDS)
        self.assertEqual(captured["max_retries"], 0)
        self.assertEqual(result["aggregate"]["judge_model"], "MiniMax-M2.7")
        parsed = json.loads((output_dir / "judge_result_run01.json").read_text(encoding="utf-8"))
        self.assertEqual(parsed["judge_model"], "MiniMax-M2.7")


if __name__ == "__main__":
    unittest.main()
