from __future__ import annotations

import unittest

from review_pipeline.workbench_api.task_catalog import build_task_catalog


class TestWorkbenchTaskCatalog(unittest.TestCase):
    def test_catalog_exposes_expected_task_order(self) -> None:
        catalog = build_task_catalog()

        self.assertEqual(
            catalog.ids(),
            [
                "xlsx_to_papers",
                "highlight_response_generate",
                "highlight_build",
                "pipeline_run",
                "single_agent_baseline_run",
                "single_agent_replay",
                "review_absolute_judge",
                "llm_expert_simulation",
                "validate_claim_citation",
                "validate_reference_consistency",
                "export_runtime_schemas",
                "export_agent_contract_docs",
            ],
        )

        with self.assertRaises(KeyError):
            catalog.get("freeze_config")

    def test_catalog_exposes_four_task_groups(self) -> None:
        catalog_payload = build_task_catalog().to_dict()

        self.assertEqual(
            [group["id"] for group in catalog_payload["groups"]],
            ["preprocessing", "generation", "evaluation", "maintenance"],
        )
        preprocessing_group = next(group for group in catalog_payload["groups"] if group["id"] == "preprocessing")
        self.assertEqual(
            preprocessing_group["description"],
            "准备 topic 论文语料、研究亮点逐篇表征缓存与正式表征包。",
        )
        self.assertEqual(
            {task["id"]: task["group"] for task in catalog_payload["tasks"]},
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

    def test_pipeline_run_derives_highlight_cli_overrides(self) -> None:
        task = build_task_catalog().get("pipeline_run")

        no_highlight = task.preview_command(
            {
                "run_config": "configs/run.yaml",
                "mock": "false",
                "architecture": "multi_agent",
                "representation": "none",
                "injection_mode": "none",
            }
        )
        with_highlight = task.preview_command(
            {
                "run_config": "configs/run.yaml",
                "mock": "true",
                "architecture": "multi_agent",
                "representation": "r5",
                "injection_mode": "all_highlight_consumers",
                "llm_profile": "glm",
                "topic_id": "topic_999",
            }
        )

        self.assertIn("--highlight-representation none", no_highlight)
        self.assertIn("--highlight-injection-mode none", no_highlight)
        self.assertNotIn("--mock", no_highlight)
        self.assertIn("--highlight-representation r5", with_highlight)
        self.assertIn("--highlight-injection-mode all_highlight_consumers", with_highlight)
        self.assertIn("--topic-id topic_999", with_highlight)
        self.assertIn("--llm-profile glm", with_highlight)
        self.assertIn("--run-id workbench__ma__r5__ahc__glm", with_highlight)
        self.assertIn("--mock", with_highlight)

    def test_single_agent_baseline_uses_representation_instead_of_condition(self) -> None:
        task = build_task_catalog().get("single_agent_baseline_run")

        self.assertEqual(
            [parameter.name for parameter in task.parameters],
            ["run_config", "llm_profile", "representation", "run_id", "mock"],
        )

        preview = task.preview_command(
            {
                "run_config": "configs/run.yaml",
                "mock": "true",
                "architecture": "single_agent",
                "representation": "r3",
                "llm_profile": "glm",
                "topic_id": "topic_999",
            }
        )

        self.assertIn("scripts/run_single_agent_baseline.py", preview)
        self.assertIn("--representation r3", preview)
        self.assertIn("--topic-id topic_999", preview)
        self.assertIn("--llm-profile glm", preview)
        self.assertIn("--run-id workbench__sa__glm", preview)
        self.assertIn("--run-config configs/run.yaml", preview)
        self.assertIn("--mock", preview)
        self.assertNotIn("--condition", preview)

    def test_single_agent_replay_exposes_fixed_agent_options(self) -> None:
        task = build_task_catalog().get("single_agent_replay")

        agent_parameter = next(parameter for parameter in task.parameters if parameter.name == "agent")
        run_dir_parameter = next(parameter for parameter in task.parameters if parameter.name == "run_dir")

        self.assertEqual(
            list(agent_parameter.options),
            [
                "planner",
                "comparator",
                "section_writer",
                "auditor",
                "intro_conclusion_writer",
                "review_editor",
            ],
        )
        self.assertEqual(run_dir_parameter.default, "")

        preview = task.preview_command({"topic_id": "topic_999", "llm_profile": "deepseek"})
        self.assertNotIn("runs/dev_topic001", preview)
        self.assertNotIn("--run-dir", preview)

    def test_absolute_judge_derives_single_agent_artifact_paths_from_review_file(self) -> None:
        task = build_task_catalog().get("review_absolute_judge")

        self.assertEqual(
            [parameter.name for parameter in task.parameters],
            ["run_config", "llm_profile", "review_file", "repeat_count"],
        )

        preview = task.preview_command(
            {
                "topic_id": "topic_999",
                "run_config": "configs/run.yaml",
                "llm_profile": "kimi",
                "review_file": "runs/topics/topic_999/single_agent/dev_topic001__sa-a__20260418_streamfix__none/review_final.md",
                "repeat_count": "5",
            }
        )

        self.assertIn("scripts/run_review_absolute_judge.py", preview)
        self.assertIn(
            "--review-file runs/topics/topic_999/single_agent/dev_topic001__sa-a__20260418_streamfix__none/review_final.md",
            preview,
        )
        self.assertIn(
            "--reference-registry runs/topics/topic_999/single_agent/dev_topic001__sa-a__20260418_streamfix__none/reference_registry.json",
            preview,
        )
        self.assertIn("--topic-id topic_999", preview)
        self.assertIn("--llm-profile kimi", preview)
        self.assertIn("--candidate-id dev_topic001__sa-a__20260418_streamfix__none", preview)
        self.assertIn("--condition-id dev_topic001__sa-a__20260418_streamfix__none", preview)
        self.assertIn("--repeat-count 5", preview)

    def test_absolute_judge_derives_multi_agent_artifact_paths_from_review_file(self) -> None:
        task = build_task_catalog().get("review_absolute_judge")

        preview = task.preview_command(
            {
                "topic_id": "topic_001",
                "run_config": "configs/run.yaml",
                "review_file": "runs/topics/topic_001/multi_agent/dev_topic001_live_r1_ahc_20260416/final/review_final.md",
                "repeat_count": "3",
            }
        )

        self.assertIn(
            "--reference-registry runs/topics/topic_001/multi_agent/dev_topic001_live_r1_ahc_20260416/final/reference_registry_final.json",
            preview,
        )
        self.assertIn("--candidate-id dev_topic001_live_r1_ahc_20260416", preview)
        self.assertIn("--condition-id dev_topic001_live_r1_ahc_20260416", preview)

    def test_topic_managed_tasks_no_longer_expose_free_form_file_paths(self) -> None:
        catalog = build_task_catalog()

        rebuild_papers = catalog.get("xlsx_to_papers")
        self.assertEqual(rebuild_papers.title, "生成/更新标准论文语料")
        self.assertIn("标准论文记录", rebuild_papers.description)
        self.assertEqual([parameter.name for parameter in rebuild_papers.parameters], ["sheet_name"])
        rebuild_preview = rebuild_papers.preview_command({"topic_id": "topic_999"})
        self.assertIn("data/topics/topic_999/source_table.xlsx", rebuild_preview)
        self.assertIn("data/topics/topic_999/papers.jsonl", rebuild_preview)
        self.assertNotIn("input_xlsx", rebuild_preview)
        self.assertNotIn("output_jsonl", rebuild_preview)

        highlight_build = catalog.get("highlight_build")
        self.assertEqual(highlight_build.title, "构建研究亮点表征包")
        self.assertIn("正式表征文件", highlight_build.description)
        self.assertEqual([parameter.name for parameter in highlight_build.parameters], [])
        highlight_preview = highlight_build.preview_command({"topic_id": "topic_999"})
        self.assertIn("--topic-id topic_999", highlight_preview)
        self.assertIn("data/topics/topic_999/papers.jsonl", highlight_preview)
        self.assertIn("data/topics/topic_999/highlight_representations", highlight_preview)

        response_generate = catalog.get("highlight_response_generate")
        self.assertEqual(response_generate.title, "生成 R3/R5 逐篇表征缓存")
        self.assertIn("逐篇模型输出缓存", response_generate.description)
        self.assertEqual(
            [parameter.name for parameter in response_generate.parameters],
            ["llm_profile", "representation"],
        )
        response_preview = response_generate.preview_command(
            {
                "topic_id": "topic_999",
                "llm_profile": "qwen",
                "representation": "r5",
            }
        )
        self.assertIn("--run-config configs/run.yaml", response_preview)
        self.assertIn("--llm-profile qwen", response_preview)
        self.assertIn("--papers-file data/topics/topic_999/papers.jsonl", response_preview)
        self.assertIn(
            "--output-dir data/topics/topic_999/highlight_representations/r5_responses",
            response_preview,
        )

    def test_llm_expert_simulation_task_uses_topic_and_judge_profile(self) -> None:
        task = build_task_catalog().get("llm_expert_simulation")

        self.assertEqual(
            [parameter.name for parameter in task.parameters],
            ["run_config", "llm_profile", "judge_scores", "mock"],
        )

        preview = task.preview_command(
            {
                "topic_id": "topic_999",
                "run_config": "configs/run.yaml",
                "llm_profile": "deepseek",
                "judge_scores": "runs/topics/topic_999/summaries/judge_absolute_scores.csv",
                "mock": "true",
            }
        )

        self.assertIn("scripts/run_llm_expert_simulation.py", preview)
        self.assertIn("--topic-id topic_999", preview)
        self.assertIn("--judge-profiles deepseek", preview)
        self.assertIn("--judge-scores runs/topics/topic_999/summaries/judge_absolute_scores.csv", preview)
        self.assertIn("--mock", preview)

    def test_topic_scoped_default_paths_do_not_use_legacy_dev_run(self) -> None:
        catalog = build_task_catalog()
        expected_run_dir = "runs/topics/topic_999/multi_agent/workbench__ma__r1__psw__deepseek"

        absolute_preview = catalog.get("review_absolute_judge").preview_command(
            {
                "topic_id": "topic_999",
                "run_config": "configs/run.yaml",
                "llm_profile": "glm",
            }
        )
        self.assertIn(f"--review-file {expected_run_dir}/final/review_final.md", absolute_preview)
        self.assertIn(
            f"--reference-registry {expected_run_dir}/final/reference_registry_final.json",
            absolute_preview,
        )

        claim_preview = catalog.get("validate_claim_citation").preview_command({"topic_id": "topic_999"})
        self.assertIn(f"--claim-citation-file {expected_run_dir}/final/claim_citation_final.json", claim_preview)
        self.assertIn(f"--reference-registry {expected_run_dir}/final/reference_registry_final.json", claim_preview)
        self.assertIn(
            f"--output-report {expected_run_dir}/tools/validators/claim_citation_validation.json",
            claim_preview,
        )

        reference_preview = catalog.get("validate_reference_consistency").preview_command({"topic_id": "topic_999"})
        self.assertIn(f"--review-file {expected_run_dir}/final/review_final.md", reference_preview)
        self.assertIn(
            f"--output-report {expected_run_dir}/tools/validators/reference_consistency_report.json",
            reference_preview,
        )

        for preview in (absolute_preview, claim_preview, reference_preview):
            self.assertNotIn("runs/dev_topic001", preview)


if __name__ == "__main__":
    unittest.main()
