from __future__ import annotations

import importlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock


UNITS = (
    (
        "llm_judges",
        "absolute_judge__deepseek_official__deepseek_reasoner",
        "DEEPSEEK_OFFICIAL",
        "DEEPSEEK_REASONER",
    ),
    (
        "llm_judges",
        "absolute_judge__qwen_maas__qwen3_7_max",
        "QWEN_MAAS",
        "QWEN3_7_MAX",
    ),
    (
        "llm_judges",
        "absolute_judge__glm_maas__glm_5_2",
        "GLM_MAAS",
        "GLM_5_2",
    ),
    (
        "expert_simulations",
        "expert_simulation__deepseek_official__deepseek_reasoner",
        "DEEPSEEK_OFFICIAL",
        "DEEPSEEK_REASONER",
    ),
    (
        "expert_simulations",
        "expert_simulation__qwen_maas__qwen3_7_max",
        "QWEN_MAAS",
        "QWEN3_7_MAX",
    ),
    (
        "expert_simulations",
        "expert_simulation__glm_maas__glm_5_2",
        "GLM_MAAS",
        "GLM_5_2",
    ),
)

SEVEN_POINT_UNITS = (
    (
        "llm_judges",
        "absolute_judge_7_point__deepseek_official__deepseek_reasoner",
        "DEEPSEEK_OFFICIAL",
        "DEEPSEEK_REASONER",
    ),
    (
        "llm_judges",
        "absolute_judge_7_point__qwen_maas__qwen3_7_max",
        "QWEN_MAAS",
        "QWEN3_7_MAX",
    ),
    (
        "llm_judges",
        "absolute_judge_7_point__glm_maas__glm_5_2",
        "GLM_MAAS",
        "GLM_5_2",
    ),
    (
        "expert_simulations",
        "expert_simulation_7_point__deepseek_official__deepseek_reasoner",
        "DEEPSEEK_OFFICIAL",
        "DEEPSEEK_REASONER",
    ),
    (
        "expert_simulations",
        "expert_simulation_7_point__qwen_maas__qwen3_7_max",
        "QWEN_MAAS",
        "QWEN3_7_MAX",
    ),
    (
        "expert_simulations",
        "expert_simulation_7_point__glm_maas__glm_5_2",
        "GLM_MAAS",
        "GLM_5_2",
    ),
)

NEW_MODEL_CONFIGS = (
    (
        "methods.evaluation.llm_judges.absolute_judge__qwen_maas__qwen3_7_max",
        "LLM_QWEN_MAAS",
        "QWEN3_7_MAX",
        "qwen3.7-max",
        "QwenJsonClient",
    ),
    (
        "methods.evaluation.llm_judges.absolute_judge__glm_maas__glm_5_2",
        "LLM_GLM_MAAS",
        "GLM_5_2",
        "glm-5.2",
        "GLMJsonClient",
    ),
)

NEW_RUNTIME_UNITS = (
    *(
        (category, unit_id, "absolute")
        for category, unit_id, _backend_id, _model_id in (*UNITS, *SEVEN_POINT_UNITS)
        if unit_id.startswith("absolute_") and "__deepseek_" not in unit_id
    ),
    *(
        (category, unit_id, "expert")
        for category, unit_id, _backend_id, _model_id in (*UNITS, *SEVEN_POINT_UNITS)
        if unit_id.startswith("expert_") and "__deepseek_" not in unit_id
    ),
)

ABSOLUTE_DIMENSIONS = (
    "content_coverage_and_representativeness",
    "evidence_fidelity_and_claim_calibration",
    "cross_paper_synthesis_and_explanatory_depth",
    "topic_focus_and_boundary_control",
    "critical_analysis_and_gap_validity",
    "structural_organization_and_academic_expression",
)

EXPERT_DIMENSIONS = (
    "literature_understanding_support",
    "credible_research_inspiration",
    "research_use_reliability",
)


def _absolute_response(*, score: int = 4) -> dict[str, object]:
    return {
        "review_id": "review_001",
        "dimensions": {
            key: {
                "score": score,
                "rationale": f"{key} 的评分理由",
                "evidence_or_issues": f"{key} 的主要证据或问题",
            }
            for key in ABSOLUTE_DIMENSIONS
        },
        "overall_observation": "总体质量良好，但仍有局部改进空间。",
    }


def _expert_response() -> dict[str, object]:
    return {
        "review_id": "review_001",
        "dimensions": {
            "literature_understanding_support": {
                "score": 5,
                "rationale": "能够清楚呈现主要研究脉络。",
            },
            "credible_research_inspiration": {
                "score": 4,
                "rationale": "研究启发具体且有文献依据。",
            },
            "research_use_reliability": {
                "score": 3,
                "rationale": "部分判断仍需回查原文。",
            },
        },
        "overall_use_willingness": {
            "score": 1,
            "rationale": "辅助项故意设为低分，用于验证不计入正式均值。",
        },
        "expert_overall_opinion": "可以作为初步科研材料，但仍需核验若干判断。",
    }


def _write_candidate(root: Path, identity: object) -> None:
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
        "# 综述\n\n正文引用一篇论文 [@paper_001]。\n", encoding="utf-8"
    )
    (candidate_root / "records" / "review_001.json").write_text(
        json.dumps(
            {
                "status": "completed",
                "generation_type": identity.generation_type,
                "generation_unit_id": identity.generation_unit_id,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    topic_root = root / "data" / "topics" / "topic_001_fixture"
    topic_root.mkdir(parents=True)
    (root / "data" / "topics" / "index.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "topics": {
                    "topic_002": {
                        "directory": "topic_001_fixture",
                        "title": "测试主题",
                    }
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (topic_root / "papers.jsonl").write_text(
        json.dumps(
            {
                "paper_id": "paper_001",
                "title": "测试论文",
                "abstract": "测试摘要。",
                "author_highlights": ["研究亮点。"],
                "reference_entry": "作者（2026）。测试论文。",
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )


def _as_io_path(path: Path) -> Path:
    resolved = str(path.resolve())
    if not resolved.startswith("\\\\?\\"):
        resolved = "\\\\?\\" + resolved
    return Path(resolved)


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

    def test_five_point_units_are_isolated_and_have_fixed_result_mapping(self) -> None:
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

    def test_seven_point_units_are_isolated_and_have_fixed_result_mapping(self) -> None:
        root = Path(__file__).resolve().parents[2]
        for category, unit_id, backend_id, model_id in SEVEN_POINT_UNITS:
            with self.subTest(unit_id=unit_id):
                unit_root = root / "methods" / "evaluation" / category / unit_id
                for filename in (
                    "__init__.py",
                    "run.py",
                    "config.py",
                    "llm_client.py",
                    "evaluator.py",
                    "rubric_contract.py",
                ):
                    self.assertTrue((unit_root / filename).is_file(), f"缺少 {unit_id}/{filename}")
                package = f"methods.evaluation.{category}.{unit_id}"
                run_module = importlib.import_module(f"{package}.run")
                source = (unit_root / "config.py").read_text(encoding="utf-8")
                self.assertEqual(run_module.EVALUATION_TYPE, category)
                self.assertEqual(run_module.EVALUATION_UNIT_ID, unit_id)
                self.assertIn(f"LLM_{backend_id}_BASE_URL", source)
                self.assertIn(f"LLM_{backend_id}_{model_id}_MODEL", source)

    def test_new_model_units_copy_the_corresponding_deepseek_evaluation_contract(
        self,
    ) -> None:
        root = Path(__file__).resolve().parents[2]
        for category, unit_id, _backend_id, _model_id in (
            *UNITS,
            *SEVEN_POINT_UNITS,
        ):
            if "__deepseek_" in unit_id:
                continue
            evaluation_id = unit_id.split("__", 1)[0]
            mother_unit_id = (
                f"{evaluation_id}__deepseek_official__deepseek_reasoner"
            )
            unit_root = root / "methods" / "evaluation" / category / unit_id
            mother_root = (
                root / "methods" / "evaluation" / category / mother_unit_id
            )
            identical_files = ["evaluator.py"]
            qwen_expert_unit = (
                unit_id
                == "expert_simulation_7_point__qwen_maas__qwen3_7_max"
            )
            if not qwen_expert_unit:
                identical_files.append("prompts/judge.md")
            if "7_point" in evaluation_id:
                identical_files.append("rubric_contract.py")
            with self.subTest(unit_id=unit_id):
                for relative_path in identical_files:
                    self.assertEqual(
                        (unit_root / relative_path).read_bytes(),
                        (mother_root / relative_path).read_bytes(),
                        f"{unit_id} 不应改变 DeepSeek 母本的 {relative_path}",
                    )
                if qwen_expert_unit:
                    mother_prompt = (
                        mother_root / "prompts" / "judge.md"
                    ).read_text(encoding="utf-8")
                    expected_prompt = mother_prompt.replace(
                        "只返回一个 JSON 对象，根节点和各子对象不得增加字段。"
                        "`review_id` 必须原样复制输入值。",
                        "只返回一个 JSON 对象，根节点和各子对象不得增加字段，"
                        "也不得省略示例中的任何字段。"
                        "`overall_use_willingness` 虽不参与均值，但仍是必填字段，"
                        "必须同时给出整数分数和非空理由。"
                        "`review_id` 必须原样复制输入值。",
                    )
                    self.assertEqual(
                        (unit_root / "prompts" / "judge.md").read_text(
                            encoding="utf-8"
                        ),
                        expected_prompt,
                    )

    def test_deepseek_seven_point_units_reuse_one_code_unit_for_replications(
        self,
    ) -> None:
        root = Path(__file__).resolve().parents[2]
        identity_module = importlib.import_module(
            "methods.evaluation.shared.candidate_identity"
        )
        identity = identity_module.CandidateIdentity(
            generation_type="proposed",
            generation_unit_id=(
                "highlight_aware_multi_agent__deepseek_official__deepseek_reasoner"
            ),
            topic_id="topic_002",
            record_id="review_001",
        )
        units = (
            (
                "llm_judges",
                "absolute_judge_7_point__deepseek_official__deepseek_reasoner",
                _absolute_response(score=5),
            ),
            (
                "expert_simulations",
                "expert_simulation_7_point__deepseek_official__deepseek_reasoner",
                _expert_response(),
            ),
        )
        for category, unit_id, response in units:
            with self.subTest(unit_id=unit_id), tempfile.TemporaryDirectory(
                ignore_cleanup_errors=True
            ) as temp_dir:
                temp_root = Path(temp_dir)
                _write_candidate(temp_root, identity)
                run_module = importlib.import_module(
                    f"methods.evaluation.{category}.{unit_id}.run"
                )

                class FakeJudge:
                    def __init__(self) -> None:
                        self.calls = 0

                    def invoke(self, **_kwargs):
                        self.calls += 1
                        return response

                judge = FakeJudge()
                first = run_module.execute(
                    project_root=temp_root,
                    identity=identity,
                    replication_id="replication_001",
                    client=judge,
                )
                second = run_module.execute(
                    project_root=temp_root,
                    identity=identity,
                    replication_id="replication_002",
                    client=judge,
                )
                repeated_second = run_module.execute(
                    project_root=temp_root,
                    identity=identity,
                    replication_id="replication_002",
                    client=judge,
                )
                record_root = _as_io_path(
                    temp_root
                    / "results"
                    / "evaluation"
                    / category
                    / unit_id
                    / identity.generation_type
                    / identity.generation_unit_id
                    / identity.topic_id
                    / identity.record_id
                )
                second_score = json.loads(
                    (
                        record_root / "replication_002" / "score.json"
                    ).read_text(encoding="utf-8")
                )

                self.assertEqual(first, "completed")
                self.assertEqual(second, "completed")
                self.assertEqual(repeated_second, "skipped")
                self.assertEqual(judge.calls, 2)
                self.assertTrue(
                    (record_root / "replication_001" / "score.json").is_file()
                )
                self.assertEqual(
                    second_score["replication_id"],
                    "replication_002",
                )
                replication_unit_id = unit_id.replace(
                    "_7_point__",
                    "_7_point_replication_002__",
                )
                self.assertFalse(
                    (
                        root
                        / "methods"
                        / "evaluation"
                        / category
                        / replication_unit_id
                    ).exists()
                )

    def test_new_model_units_complete_once_then_skip_with_fixed_result_mapping(
        self,
    ) -> None:
        identity_module = importlib.import_module(
            "methods.evaluation.shared.candidate_identity"
        )
        identity = identity_module.CandidateIdentity(
            generation_type="proposed",
            generation_unit_id=(
                "highlight_aware_multi_agent__deepseek_official__deepseek_reasoner"
            ),
            topic_id="topic_002",
            record_id="review_001",
        )
        for category, unit_id, response_kind in NEW_RUNTIME_UNITS:
            with self.subTest(unit_id=unit_id), tempfile.TemporaryDirectory() as temp_dir:
                root = Path(temp_dir)
                _write_candidate(root, identity)
                run_module = importlib.import_module(
                    f"methods.evaluation.{category}.{unit_id}.run"
                )

                class FakeJudge:
                    def __init__(self) -> None:
                        self.calls = 0

                    def invoke(self, **_kwargs):
                        self.calls += 1
                        if response_kind == "absolute":
                            return _absolute_response()
                        return _expert_response()

                judge = FakeJudge()
                first = run_module.execute(
                    project_root=root,
                    identity=identity,
                    client=judge,
                )
                second = run_module.execute(
                    project_root=root,
                    identity=identity,
                    client=judge,
                )
                record_root = (
                    root
                    / "results"
                    / "evaluation"
                    / category
                    / unit_id
                    / identity.generation_type
                    / identity.generation_unit_id
                    / identity.topic_id
                    / identity.record_id
                )
                self.assertEqual(first, "completed")
                self.assertEqual(second, "skipped")
                self.assertEqual(judge.calls, 1)
                self.assertTrue((record_root / "request.json").is_file())
                self.assertTrue((record_root / "response.json").is_file())
                self.assertTrue((record_root / "score.json").is_file())

    def test_prompts_embed_the_current_five_point_rubrics(self) -> None:
        root = Path(__file__).resolve().parents[2]
        for category, unit_id, _backend_id, _model_id in UNITS:
            prompt = (
                root
                / "methods"
                / "evaluation"
                / category
                / unit_id
                / "prompts"
                / "judge.md"
            ).read_text(encoding="utf-8")
            self.assertIn("1—5", prompt)
            if category == "llm_judges":
                for label in (
                    "内容覆盖与代表性",
                    "证据忠实与论断校准",
                    "跨文献综合与解释深度",
                    "主题聚焦与边界控制",
                    "批判性分析与研究空白合理性",
                    "结构组织与学术表达",
                ):
                    self.assertIn(label, prompt)
            else:
                for label in (
                    "文献理解支持",
                    "可信研究启发",
                    "科研使用可靠性",
                    "总体使用意愿",
                ):
                    self.assertIn(label, prompt)

    def test_seven_point_prompts_embed_all_score_anchors(self) -> None:
        root = Path(__file__).resolve().parents[2]
        for category, unit_id, _backend_id, _model_id in SEVEN_POINT_UNITS:
            prompt = (
                root
                / "methods"
                / "evaluation"
                / category
                / unit_id
                / "prompts"
                / "judge.md"
            ).read_text(encoding="utf-8")
            self.assertIn("统一 1—7 分规则", prompt)
            self.assertIn("每个分数必须是 1—7 的整数", prompt)
            expected_anchor_count = 7 if category == "llm_judges" else 5
            for score in range(1, 8):
                self.assertEqual(
                    prompt.count(f"- {score} 分："),
                    expected_anchor_count,
                )
            if category == "llm_judges":
                for label in (
                    "内容覆盖与代表性",
                    "证据忠实与论断校准",
                    "跨文献综合与解释深度",
                    "主题聚焦与边界控制",
                    "批判性分析与研究空白合理性",
                    "结构组织与学术表达",
                ):
                    self.assertIn(label, prompt)
            else:
                for label in (
                    "文献理解支持",
                    "可信研究启发",
                    "科研使用可靠性",
                    "总体使用意愿",
                ):
                    self.assertIn(label, prompt)

    def test_qwen_expert_prompt_marks_auxiliary_output_as_mandatory(self) -> None:
        prompt = (
            Path(__file__).resolve().parents[2]
            / "methods"
            / "evaluation"
            / "expert_simulations"
            / "expert_simulation_7_point__qwen_maas__qwen3_7_max"
            / "prompts"
            / "judge.md"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "`overall_use_willingness` 虽不参与均值，但仍是必填字段",
            prompt,
        )

    def test_seven_point_contracts_accept_7_reject_8_and_exclude_auxiliary(self) -> None:
        absolute_contract = importlib.import_module(
            "methods.evaluation.llm_judges."
            "absolute_judge_7_point__deepseek_official__deepseek_reasoner."
            "rubric_contract"
        )
        expert_contract = importlib.import_module(
            "methods.evaluation.expert_simulations."
            "expert_simulation_7_point__deepseek_official__deepseek_reasoner."
            "rubric_contract"
        )
        absolute_response = _absolute_response(score=7)
        normalized_absolute = absolute_contract.validate_response(
            absolute_response,
            expected_review_id="review_001",
        )
        self.assertEqual(normalized_absolute["rubric_id"], "llm_review_quality_7_point_v1")
        self.assertEqual(normalized_absolute["overall_score"], 7.0)

        invalid_absolute = _absolute_response(score=7)
        invalid_absolute["dimensions"][ABSOLUTE_DIMENSIONS[0]]["score"] = 8
        with self.assertRaisesRegex(ValueError, "1 到 7"):
            absolute_contract.validate_response(
                invalid_absolute,
                expected_review_id="review_001",
            )

        expert_response = _expert_response()
        expert_response["dimensions"]["literature_understanding_support"]["score"] = 7
        expert_response["dimensions"]["credible_research_inspiration"]["score"] = 6
        expert_response["dimensions"]["research_use_reliability"]["score"] = 5
        expert_response["overall_use_willingness"]["score"] = 1
        normalized_expert = expert_contract.validate_response(
            expert_response,
            expected_review_id="review_001",
        )
        self.assertEqual(
            normalized_expert["rubric_id"],
            "expert_research_use_value_7_point_v1",
        )
        self.assertEqual(normalized_expert["overall_score"], 6.0)
        self.assertEqual(normalized_expert["overall_use_willingness"]["score"], 1)

        invalid_expert = _expert_response()
        invalid_expert["dimensions"]["research_use_reliability"]["score"] = 8
        with self.assertRaisesRegex(ValueError, "1 到 7"):
            expert_contract.validate_response(
                invalid_expert,
                expected_review_id="review_001",
            )

    def test_deepseek_evaluation_client_uses_fixed_config_and_json_mode(self) -> None:
        package = (
            "methods.evaluation.llm_judges."
            "absolute_judge__deepseek_official__deepseek_reasoner"
        )
        config_module = importlib.import_module(f"{package}.config")
        client_module = importlib.import_module(f"{package}.llm_client")
        config = config_module.load_config(
            project_root=Path("."),
            env={
                "LLM_DEEPSEEK_OFFICIAL_BASE_URL": "https://example.invalid",
                "LLM_DEEPSEEK_OFFICIAL_API_KEY": "fake-key",
                "LLM_DEEPSEEK_OFFICIAL_API_STYLE": "openai",
                "LLM_DEEPSEEK_OFFICIAL_DEEPSEEK_REASONER_MODEL": "deepseek-reasoner",
            },
        )
        requests: list[dict[str, object]] = []

        def requester(arguments):
            requests.append(arguments)
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content='{"status":"ok"}')
                    )
                ]
            )

        client = client_module.DeepSeekJsonClient(config, requester=requester)
        response = client.invoke(
            agent_name="absolute_judge",
            prompt="只返回 JSON。",
            payload={"review_id": "review_001"},
        )
        self.assertEqual(response, {"status": "ok"})
        self.assertEqual(config.max_retries, 2)
        self.assertEqual(config.timeout_seconds, 900.0)
        self.assertEqual(requests[0]["response_format"], {"type": "json_object"})

    def test_new_evaluation_models_load_dedicated_maas_config_and_use_json_mode(
        self,
    ) -> None:
        for package, variable_prefix, model_variable, model_name, client_name in (
            NEW_MODEL_CONFIGS
        ):
            with self.subTest(package=package):
                config_module = importlib.import_module(f"{package}.config")
                client_module = importlib.import_module(f"{package}.llm_client")
                config = config_module.load_config(
                    project_root=Path("."),
                    env={
                        f"{variable_prefix}_BASE_URL": "https://example.invalid/v1",
                        f"{variable_prefix}_API_KEY": "fake-key",
                        f"{variable_prefix}_API_STYLE": "openai",
                        f"{variable_prefix}_{model_variable}_MODEL": model_name,
                    },
                )
                requests: list[dict[str, object]] = []

                def requester(arguments):
                    requests.append(arguments)
                    return SimpleNamespace(
                        choices=[
                            SimpleNamespace(
                                message=SimpleNamespace(content='{"status":"ok"}')
                            )
                        ]
                    )

                client = getattr(client_module, client_name)(
                    config,
                    requester=requester,
                )
                response = client.invoke(
                    agent_name="absolute_judge",
                    prompt="只返回 JSON。",
                    payload={"review_id": "review_001"},
                )
                self.assertEqual(response, {"status": "ok"})
                self.assertEqual(config.model, model_name)
                self.assertEqual(config.timeout_seconds, 900.0)
                self.assertEqual(requests[0]["model"], model_name)
                self.assertEqual(
                    requests[0]["response_format"],
                    {"type": "json_object"},
                )

    def test_glm_evaluation_clients_disable_thinking_for_structured_output(
        self,
    ) -> None:
        glm_units = (
            (
                "methods.evaluation.llm_judges."
                "absolute_judge__glm_maas__glm_5_2"
            ),
            (
                "methods.evaluation.expert_simulations."
                "expert_simulation__glm_maas__glm_5_2"
            ),
            (
                "methods.evaluation.llm_judges."
                "absolute_judge_7_point__glm_maas__glm_5_2"
            ),
            (
                "methods.evaluation.expert_simulations."
                "expert_simulation_7_point__glm_maas__glm_5_2"
            ),
        )
        for package in glm_units:
            with self.subTest(package=package):
                config_module = importlib.import_module(f"{package}.config")
                client_module = importlib.import_module(f"{package}.llm_client")
                config = config_module.load_config(
                    project_root=Path("."),
                    env={
                        "LLM_GLM_MAAS_BASE_URL": "https://example.invalid/v1",
                        "LLM_GLM_MAAS_API_KEY": "fake-key",
                        "LLM_GLM_MAAS_API_STYLE": "openai",
                        "LLM_GLM_MAAS_GLM_5_2_MODEL": "glm-5.2",
                    },
                )
                requests: list[dict[str, object]] = []

                def requester(arguments):
                    requests.append(arguments)
                    return SimpleNamespace(
                        choices=[
                            SimpleNamespace(
                                message=SimpleNamespace(content='{"status":"ok"}')
                            )
                        ]
                    )

                client = client_module.GLMJsonClient(config, requester=requester)
                client.invoke(
                    agent_name="absolute_judge",
                    prompt="只返回 JSON。",
                    payload={"review_id": "review_001"},
                )
                self.assertEqual(
                    requests[0]["extra_body"],
                    {"enable_thinking": False},
                )

    def test_qwen_evaluation_clients_disable_thinking_for_bounded_json_output(
        self,
    ) -> None:
        qwen_units = (
            (
                "methods.evaluation.llm_judges."
                "absolute_judge__qwen_maas__qwen3_7_max"
            ),
            (
                "methods.evaluation.expert_simulations."
                "expert_simulation__qwen_maas__qwen3_7_max"
            ),
            (
                "methods.evaluation.llm_judges."
                "absolute_judge_7_point__qwen_maas__qwen3_7_max"
            ),
            (
                "methods.evaluation.expert_simulations."
                "expert_simulation_7_point__qwen_maas__qwen3_7_max"
            ),
        )
        for package in qwen_units:
            with self.subTest(package=package):
                config_module = importlib.import_module(f"{package}.config")
                client_module = importlib.import_module(f"{package}.llm_client")
                config = config_module.load_config(
                    project_root=Path("."),
                    env={
                        "LLM_QWEN_MAAS_BASE_URL": "https://example.invalid/v1",
                        "LLM_QWEN_MAAS_API_KEY": "fake-key",
                        "LLM_QWEN_MAAS_API_STYLE": "openai",
                        "LLM_QWEN_MAAS_QWEN3_7_MAX_MODEL": "qwen3.7-max",
                    },
                )
                requests: list[dict[str, object]] = []

                def requester(arguments):
                    requests.append(arguments)
                    return SimpleNamespace(
                        choices=[
                            SimpleNamespace(
                                message=SimpleNamespace(content='{"status":"ok"}')
                            )
                        ]
                    )

                client = client_module.QwenJsonClient(config, requester=requester)
                client.invoke(
                    agent_name="absolute_judge",
                    prompt="只返回 JSON。",
                    payload={"review_id": "review_001"},
                )
                self.assertEqual(
                    requests[0]["extra_body"],
                    {"enable_thinking": False},
                )
                self.assertEqual(requests[0]["max_tokens"], 4096)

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
                replication_id="replication_003",
            )
            first = store.append_completed(
                identity=identity,
                score={"overall_score": 4.5, "rationale": "结构完整"},
                request_payload={"candidate_key": identity.key},
                response_payload={"overall_score": 4.5},
            )
            second = store.inspect(identity)
            record_root = (
                store.result_root
                / identity.generation_type
                / identity.generation_unit_id
                / identity.topic_id
                / identity.record_id
                / "replication_003"
            )
            score_row = json.loads(
                (record_root / "score.json").read_text(encoding="utf-8")
            )
            request_exists = (record_root / "request.json").is_file()
            response_exists = (record_root / "response.json").is_file()
            legacy_scores_exists = (store.result_root / "scores.jsonl").exists()
        self.assertEqual(first, "completed")
        self.assertEqual(second, "skip")
        self.assertEqual(score_row["candidate_key"], identity.key)
        self.assertEqual(score_row["replication_id"], "replication_003")
        self.assertTrue(request_exists)
        self.assertTrue(response_exists)
        self.assertFalse(legacy_scores_exists)

    def test_result_store_rejects_an_incomplete_record_directory(self) -> None:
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
                evaluation_unit_id="absolute_judge__deepseek_official__deepseek_reasoner",
                topic_id=identity.topic_id,
                replication_id="replication_002",
            )
            record_root = (
                store.result_root
                / identity.generation_type
                / identity.generation_unit_id
                / identity.topic_id
                / identity.record_id
                / "replication_002"
            )
            record_root.mkdir(parents=True)
            (record_root / "request.json").write_text("{}\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "不完整"):
                store.inspect(identity)

    def test_result_store_rejects_invalid_replication_id(self) -> None:
        store_module = importlib.import_module(
            "methods.evaluation.shared.result_store"
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(ValueError, "replication_id"):
                store_module.EvaluationResultStore(
                    project_root=Path(temp_dir),
                    evaluation_type="llm_judges",
                    evaluation_unit_id=(
                        "absolute_judge_7_point__deepseek_official__deepseek_reasoner"
                    ),
                    topic_id="topic_001",
                    replication_id="review_002",
                )

    def test_result_store_retries_transient_windows_directory_replace(
        self,
    ) -> None:
        store_module = importlib.import_module(
            "methods.evaluation.shared.result_store"
        )
        source = Path("source")
        target = Path("target")
        with mock.patch.object(
            Path,
            "replace",
            side_effect=(PermissionError("transient"), target),
        ) as replace, mock.patch.object(
            store_module.time,
            "sleep",
        ) as sleep:
            store_module._replace_directory_with_retry(source, target)
        self.assertEqual(replace.call_count, 2)
        sleep.assert_called_once()

    def test_statistics_scans_results_only_without_numpy(self) -> None:
        module = importlib.import_module(
            "methods.evaluation.statistics.experiment_aggregation.run"
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            formal = (
                root
                / "results"
                / "evaluation"
                / "llm_judges"
                / "unit"
                / "proposed"
                / "generation_unit"
                / "topic_001"
                / "review_001"
            )
            temporary = (
                root
                / "tmp"
                / "evaluation"
                / "unit"
                / "proposed"
                / "generation_unit"
                / "topic_001"
                / "review_001"
            )
            formal.mkdir(parents=True)
            temporary.mkdir(parents=True)
            (formal / "score.json").write_text(
                '{"candidate_key":"a","score":{"overall_score":4}}\n',
                encoding="utf-8",
            )
            (temporary / "score.json").write_text(
                '{"candidate_key":"b","score":{"overall_score":1}}\n',
                encoding="utf-8",
            )
            summary = module.aggregate(project_root=root)
        self.assertEqual(summary["score_count"], 1)
        self.assertEqual(summary["mean_overall_score"], 4.0)
        self.assertNotIn("numpy", module.__dict__)

    def test_statistics_writes_one_html_with_all_dimension_scores(self) -> None:
        module = importlib.import_module(
            "methods.evaluation.statistics.experiment_aggregation.run"
        )
        generation_unit = (
            "highlight_aware_multi_agent__deepseek_official__deepseek_reasoner"
        )
        identity = {
            "status": "completed",
            "candidate_key": f"proposed/{generation_unit}/topic_001/review_001",
            "generation_type": "proposed",
            "generation_unit_id": generation_unit,
            "topic_id": "topic_001",
            "record_id": "review_001",
        }
        absolute_score = {
            **identity,
            "score": {
                "rubric_id": "llm_review_quality_5_point_v1",
                "review_id": "review_001",
                "dimensions": {
                    key: {"score": index + 1}
                    for index, key in enumerate(ABSOLUTE_DIMENSIONS)
                },
                "overall_score": 3.5,
            },
        }
        expert_score = {
            **identity,
            "score": {
                "rubric_id": "expert_research_use_value_5_point_v1",
                "review_id": "review_001",
                "dimensions": {
                    key: {"score": index + 2}
                    for index, key in enumerate(EXPERT_DIMENSIONS)
                },
                "overall_score": 3.0,
                "overall_use_willingness": {"score": 4},
            },
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            for evaluation_type, evaluation_unit, row in (
                ("llm_judges", "absolute_unit", absolute_score),
                ("expert_simulations", "expert_unit", expert_score),
            ):
                record_root = _as_io_path(
                    root
                    / "results"
                    / "evaluation"
                    / evaluation_type
                    / evaluation_unit
                    / "proposed"
                    / generation_unit
                    / "topic_001"
                    / "review_001"
                )
                record_root.mkdir(parents=True)
                (record_root / "score.json").write_text(
                    json.dumps(row, ensure_ascii=False), encoding="utf-8"
                )
            summary = module.aggregate(project_root=root)
            output_root = module.write_aggregates(
                project_root=root,
                summary=summary,
            )
            report_path = output_root / "all_scores.html"
            report = report_path.read_text(encoding="utf-8")
            report_exists = report_path.is_file()
        self.assertTrue(report_exists)
        self.assertIn("全部大模型评价评分", report)
        self.assertIn("MA-H-Raw", report)
        self.assertIn("内容覆盖与代表性", report)
        self.assertIn("科研使用可靠性", report)
        self.assertIn("总体使用意愿", report)
        self.assertIn("3.5000", report)
        self.assertIn("3.0000", report)

    def test_statistics_separates_five_and_seven_point_reports(self) -> None:
        module = importlib.import_module(
            "methods.evaluation.statistics.experiment_aggregation.run"
        )
        five_unit = (
            "highlight_aware_multi_agent__deepseek_official__deepseek_reasoner"
        )
        seven_unit = (
            "multi_agent_no_highlight__deepseek_official__deepseek_reasoner"
        )

        def score_row(
            *,
            generation_type: str,
            generation_unit: str,
            rubric_id: str,
            overall_score: float,
        ) -> dict[str, object]:
            return {
                "status": "completed",
                "candidate_key": (
                    f"{generation_type}/{generation_unit}/topic_001/review_001"
                ),
                "generation_type": generation_type,
                "generation_unit_id": generation_unit,
                "topic_id": "topic_001",
                "record_id": "review_001",
                "score": {
                    "rubric_id": rubric_id,
                    "review_id": "review_001",
                    "dimensions": {},
                    "overall_score": overall_score,
                },
            }

        rows = (
            (
                "llm_judges",
                "absolute_5",
                "proposed",
                five_unit,
                score_row(
                    generation_type="proposed",
                    generation_unit=five_unit,
                    rubric_id="llm_review_quality_5_point_v1",
                    overall_score=4.0,
                ),
            ),
            (
                "expert_simulations",
                "expert_5",
                "proposed",
                five_unit,
                score_row(
                    generation_type="proposed",
                    generation_unit=five_unit,
                    rubric_id="expert_research_use_value_5_point_v1",
                    overall_score=3.0,
                ),
            ),
            (
                "llm_judges",
                "absolute_judge_7_point__deepseek_official__deepseek_reasoner",
                "baselines",
                seven_unit,
                score_row(
                    generation_type="baselines",
                    generation_unit=seven_unit,
                    rubric_id="llm_review_quality_7_point_v1",
                    overall_score=6.0,
                ),
            ),
            (
                "expert_simulations",
                "expert_simulation_7_point__deepseek_official__deepseek_reasoner",
                "baselines",
                seven_unit,
                score_row(
                    generation_type="baselines",
                    generation_unit=seven_unit,
                    rubric_id="expert_research_use_value_7_point_v1",
                    overall_score=5.0,
                ),
            ),
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            for evaluation_type, evaluation_unit, generation_type, generation_unit, row in rows:
                record_root = _as_io_path(
                    root
                    / "results"
                    / "evaluation"
                    / evaluation_type
                    / evaluation_unit
                    / generation_type
                    / generation_unit
                    / "topic_001"
                    / "review_001"
                )
                record_root.mkdir(parents=True)
                (record_root / "score.json").write_text(
                    json.dumps(row, ensure_ascii=False),
                    encoding="utf-8",
                )
            five_summary = module.aggregate(
                project_root=root,
                rubric_ids=module.FIVE_POINT_RUBRIC_IDS,
            )
            output_root = module.write_aggregates(
                project_root=root,
                summary=five_summary,
            )
            five_report = (output_root / "all_scores.html").read_text(
                encoding="utf-8"
            )
            seven_report = (output_root / "all_scores_7_point.html").read_text(
                encoding="utf-8"
            )
            grouped = json.loads(
                (output_root / "aggregates_by_rubric.json").read_text(
                    encoding="utf-8"
                )
            )
        self.assertEqual(five_summary["score_count"], 2)
        self.assertIn("MA-H-Raw", five_report)
        self.assertNotIn("MA-A", five_report)
        self.assertIn("五分制", five_report)
        self.assertIn("MA-A", seven_report)
        self.assertNotIn("MA-H-Raw", seven_report)
        self.assertIn("七分制", seven_report)
        self.assertEqual(grouped["llm_review_quality_7_point_v1"]["score_count"], 1)
        self.assertEqual(
            grouped["expert_research_use_value_7_point_v1"]["mean_overall_score"],
            5.0,
        )

    def test_statistics_discovers_three_seven_point_replications_dynamically(
        self,
    ) -> None:
        module = importlib.import_module(
            "methods.evaluation.statistics.experiment_aggregation.run"
        )
        generation_unit = "unit_a"
        rows = tuple(
            (
                evaluation_type,
                evaluation_unit,
                replication_id,
                rubric_id,
                overall_score,
            )
            for replication_id, absolute_score, expert_score in (
                ("replication_001", 4.0, 5.0),
                ("replication_002", 6.0, 4.0),
                ("replication_003", 5.0, 6.0),
            )
            for evaluation_type, evaluation_unit, rubric_id, overall_score in (
                (
                    "llm_judges",
                    "absolute_judge_7_point__deepseek_official__deepseek_reasoner",
                    "llm_review_quality_7_point_v1",
                    absolute_score,
                ),
                (
                    "expert_simulations",
                    "expert_simulation_7_point__deepseek_official__deepseek_reasoner",
                    "expert_research_use_value_7_point_v1",
                    expert_score,
                ),
            )
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            for (
                evaluation_type,
                evaluation_unit,
                replication_id,
                rubric_id,
                overall_score,
            ) in rows:
                record_root = _as_io_path(
                    root
                    / "results"
                    / "evaluation"
                    / evaluation_type
                    / evaluation_unit
                    / "proposed"
                    / generation_unit
                    / "topic_001"
                    / "review_001"
                    / replication_id
                )
                record_root.mkdir(parents=True)
                (record_root / "score.json").write_text(
                    json.dumps(
                        {
                            "status": "completed",
                            "candidate_key": (
                                f"proposed/{generation_unit}/topic_001/review_001"
                            ),
                            "generation_type": "proposed",
                            "generation_unit_id": generation_unit,
                            "topic_id": "topic_001",
                            "record_id": "review_001",
                            "replication_id": replication_id,
                            "score": {
                                "rubric_id": rubric_id,
                                "review_id": "review_001",
                                "dimensions": {},
                                "overall_score": overall_score,
                            },
                        },
                        ensure_ascii=False,
                    ),
                    encoding="utf-8",
                )
            five_summary = module.aggregate(
                project_root=root,
                rubric_ids=module.FIVE_POINT_RUBRIC_IDS,
            )
            stale_output_root = (
                root
                / "results"
                / "evaluation"
                / "statistics"
                / "experiment_aggregation"
            )
            stale_output_root.mkdir(parents=True, exist_ok=True)
            (
                stale_output_root
                / "all_scores_7_point_replication_002.html"
            ).write_text("stale", encoding="utf-8")
            (
                stale_output_root
                / "all_scores_7_point_repeated_comparison.html"
            ).write_text("stale", encoding="utf-8")
            output_root = module.write_aggregates(
                project_root=root,
                summary=five_summary,
            )
            report = (output_root / "all_scores_7_point.html").read_text(
                encoding="utf-8"
            )
            second_report_exists = (
                output_root / "all_scores_7_point_replication_002.html"
            ).exists()
            comparison_report_exists = (
                output_root / "all_scores_7_point_repeated_comparison.html"
            ).exists()
            by_unit = json.loads(
                (output_root / "aggregates_by_evaluation_unit.json").read_text(
                    encoding="utf-8"
                )
            )
        self.assertIn("七分制重复评价", report)
        self.assertIn('data-view-target="summary"', report)
        self.assertIn('data-view-target="replication_001"', report)
        self.assertIn('data-view-target="replication_002"', report)
        self.assertIn('data-view-target="replication_003"', report)
        self.assertIn('id="view-summary"', report)
        self.assertIn('id="view-replication_001"', report)
        self.assertIn('id="view-replication_002"', report)
        self.assertIn('id="view-replication_003"', report)
        self.assertIn("第一次详细结果", report)
        self.assertIn("第二次详细结果", report)
        self.assertIn("第三次详细结果", report)
        self.assertIn('id="replication_001-absolute-body"', report)
        self.assertIn('id="replication_003-expert-body"', report)
        self.assertIn("4.0000", report)
        self.assertIn("6.0000", report)
        self.assertFalse(second_report_exists)
        self.assertFalse(comparison_report_exists)
        self.assertEqual(
            by_unit[
                "absolute_judge_7_point__deepseek_official__deepseek_reasoner"
            ]["score_count"],
            3,
        )

    def test_absolute_judge_runs_once_then_skips_without_second_model_call(self) -> None:
        identity_module = importlib.import_module("methods.evaluation.shared.candidate_identity")
        run_module = importlib.import_module(
            "methods.evaluation.llm_judges."
            "absolute_judge__deepseek_official__deepseek_reasoner.run"
        )
        identity = identity_module.CandidateIdentity(
            generation_type="proposed",
            generation_unit_id="highlight_aware_multi_agent__deepseek_official__deepseek_reasoner",
            topic_id="topic_002",
            record_id="review_001",
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            _write_candidate(root, identity)

            class FakeJudge:
                def __init__(self) -> None:
                    self.calls = 0
                    self.payload: dict[str, object] | None = None

                def invoke(self, **kwargs):
                    self.calls += 1
                    self.payload = kwargs["payload"]
                    return _absolute_response()

            judge = FakeJudge()
            first = run_module.execute(project_root=root, identity=identity, client=judge)
            second = run_module.execute(project_root=root, identity=identity, client=judge)
        self.assertEqual(first, "completed")
        self.assertEqual(second, "skipped")
        self.assertEqual(judge.calls, 1)
        self.assertIsNotNone(judge.payload)
        self.assertNotIn("candidate_key", judge.payload)
        self.assertNotIn("generation_record", judge.payload)
        self.assertNotIn("generation_type", json.dumps(judge.payload, ensure_ascii=False))
        self.assertNotIn("generation_unit_id", json.dumps(judge.payload, ensure_ascii=False))
        self.assertEqual(judge.payload["review_id"], "review_001")
        self.assertEqual(judge.payload["topic"]["title"], "测试主题")
        self.assertEqual(judge.payload["reference_materials"][0]["paper_id"], "paper_001")

    def test_absolute_judge_rejects_an_incomplete_dimension_contract(self) -> None:
        identity_module = importlib.import_module("methods.evaluation.shared.candidate_identity")
        evaluator = importlib.import_module(
            "methods.evaluation.llm_judges."
            "absolute_judge__deepseek_official__deepseek_reasoner.evaluator"
        )
        identity = identity_module.CandidateIdentity(
            generation_type="proposed",
            generation_unit_id="highlight_aware_multi_agent__deepseek_official__deepseek_reasoner",
            topic_id="topic_002",
            record_id="review_001",
        )
        response = _absolute_response()
        del response["dimensions"][ABSOLUTE_DIMENSIONS[-1]]

        class FakeJudge:
            def invoke(self, **_kwargs):
                return response

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            _write_candidate(root, identity)
            with self.assertRaisesRegex(ValueError, "dimensions"):
                evaluator.evaluate(project_root=root, identity=identity, client=FakeJudge())

    def test_expert_auxiliary_item_is_not_included_in_formal_mean(self) -> None:
        identity_module = importlib.import_module("methods.evaluation.shared.candidate_identity")
        evaluator = importlib.import_module(
            "methods.evaluation.expert_simulations."
            "expert_simulation__deepseek_official__deepseek_reasoner.evaluator"
        )
        identity = identity_module.CandidateIdentity(
            generation_type="proposed",
            generation_unit_id="highlight_aware_multi_agent__deepseek_official__deepseek_reasoner",
            topic_id="topic_002",
            record_id="review_001",
        )

        class FakeJudge:
            def invoke(self, **_kwargs):
                return _expert_response()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            _write_candidate(root, identity)
            score, request_payload = evaluator.evaluate(
                project_root=root,
                identity=identity,
                client=FakeJudge(),
            )
        self.assertEqual(set(score["dimensions"]), set(EXPERT_DIMENSIONS))
        self.assertEqual(score["overall_score"], 4.0)
        self.assertEqual(score["overall_use_willingness"]["score"], 1)
        self.assertNotIn("candidate_key", request_payload)


if __name__ == "__main__":
    unittest.main()
