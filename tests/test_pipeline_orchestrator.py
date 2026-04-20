from __future__ import annotations

import unittest
from unittest.mock import patch
from pathlib import Path

from review_pipeline.agents.runtime import build_agent_run_request
from review_pipeline.config import load_run_config
from review_pipeline.orchestrator import (
    REQUIRED_SECTION_TITLES,
    _load_agent_assets,
    _require_highlight_strategy,
    _resolve_run_identity,
)
from tests.highlight_runtime_test_helper import cleanup_highlight_runtime_fixture, create_highlight_runtime_fixture


class TestPipelineOrchestratorHelpers(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.config_path = self.root / "configs" / "run.yaml"
        self.resolved_config = load_run_config(self.config_path)

    def test_resolve_run_identity_uses_topic_scoped_mock_root_and_suffix(self) -> None:
        run_id, run_dir = _resolve_run_identity(
            project_root=self.root,
            project_cfg=self.resolved_config["raw"].get("project", {}),
            paths_cfg=self.resolved_config["paths"],
            use_mock=True,
        )
        self.assertEqual(run_id, "dev_topic001__mock")
        self.assertIn("/runs/tmp/mock/topics/topic_001/multi_agent/", run_dir.as_posix())

    def test_resolve_multi_agent_run_dir_uses_topic_scoped_layout(self) -> None:
        from review_pipeline.run_paths import resolve_multi_agent_run_dir

        result = resolve_multi_agent_run_dir(
            project_root=self.root,
            topic_id="topic_001",
            run_id="exp__deepseek__ma_a__run01",
            use_mock=False,
        )

        self.assertEqual(
            result,
            self.root / "runs" / "topics" / "topic_001" / "multi_agent" / "exp__deepseek__ma_a__run01",
        )

    def test_resolve_multi_agent_run_dir_uses_topic_mock_layout(self) -> None:
        from review_pipeline.run_paths import resolve_multi_agent_run_dir

        result = resolve_multi_agent_run_dir(
            project_root=self.root,
            topic_id="topic_001",
            run_id="exp__deepseek__ma_a__run01",
            use_mock=True,
        )

        self.assertEqual(
            result,
            self.root
            / "runs"
            / "tmp"
            / "mock"
            / "topics"
            / "topic_001"
            / "multi_agent"
            / "exp__deepseek__ma_a__run01__mock",
        )

    def test_require_highlight_strategy_rejects_missing_required_keys(self) -> None:
        with self.assertRaises(ValueError):
            _require_highlight_strategy({"strategy_id": "only_id"})

    def test_require_highlight_strategy_accepts_new_representation_axes(self) -> None:
        strategy = _require_highlight_strategy(
            {
                "strategy_id": "hs_r1_planner",
                "representation": "r1",
                "source": "author_highlights",
                "injection_mode": "planner_only",
            }
        )

        self.assertEqual(strategy["representation"], "r1")
        self.assertEqual(strategy["source"], "author_highlights")
        self.assertEqual(strategy["injection_mode"], "planner_only")

    def test_require_highlight_strategy_accepts_explicit_no_highlight_baseline(self) -> None:
        strategy = _require_highlight_strategy(
            {
                "strategy_id": "hs_none_none_v1",
                "representation": "none",
                "source": "author_highlights",
                "injection_mode": "none",
            }
        )

        self.assertEqual(strategy["representation"], "none")
        self.assertEqual(strategy["injection_mode"], "none")

    def test_require_highlight_strategy_rejects_legacy_values(self) -> None:
        with self.assertRaises(ValueError):
            _require_highlight_strategy(
                {
                    "strategy_id": "legacy",
                    "representation": "raw_bullets",
                    "source": "auto_highlights",
                    "injection_mode": "planner_and_writer",
                }
            )

    def test_load_agent_assets_reads_prompt_text_and_required_schema_bindings(self) -> None:
        prompt_texts, schema_paths, schemas = _load_agent_assets(
            project_root=self.root,
            agents_cfg=self.resolved_config["agents"],
        )

        self.assertIn("planner", prompt_texts)
        self.assertTrue(prompt_texts["planner"].strip())
        self.assertEqual(schema_paths["outline"].name, "outline.schema.json")
        self.assertEqual(schema_paths["comparison_matrix"].name, "comparison_matrix.schema.json")
        self.assertEqual(schema_paths["claim_citation"].name, "claim_citation.schema.json")
        self.assertEqual(schema_paths["audit_report"].name, "audit_report.schema.json")
        self.assertIn("type", schemas["outline"])

    def test_required_section_titles_use_chinese_body_defaults(self) -> None:
        self.assertEqual(REQUIRED_SECTION_TITLES, ["比较分析", "研究空白", "未来方向"])
        self.assertNotIn("引言", REQUIRED_SECTION_TITLES)
        self.assertNotIn("结论", REQUIRED_SECTION_TITLES)
        self.assertNotIn("Comparison", REQUIRED_SECTION_TITLES)
        self.assertNotIn("Research Gaps", REQUIRED_SECTION_TITLES)

    def test_run_config_agent_order_includes_review_editor_before_auditor(self) -> None:
        self.assertEqual(
            self.resolved_config["agent_order"],
            [
                "planner",
                "comparator",
                "section_writer",
                "intro_conclusion_writer",
                "review_editor",
                "auditor",
            ],
        )
        self.assertEqual(
            self.resolved_config["agents"]["review_editor"]["prompt"],
            "prompts/review_editor.md",
        )

    def test_runtime_overrides_can_derive_no_highlight_strategy_without_run_yaml_experiment(self) -> None:
        fixture = create_highlight_runtime_fixture(
            self.root,
            name="test_runtime_override_none",
            representation="r1",
            injection_mode="planner_and_section_writer",
        )
        self.addCleanup(lambda: cleanup_highlight_runtime_fixture(fixture))

        config_text = fixture.config_path.read_text(encoding="utf-8")
        experiment_block = (
            "experiment:\n"
            "  highlight_strategy:\n"
            "    strategy_id: hs_r1_test_runtime_override_none\n"
            "    representation: r1\n"
            "    source: author_highlights\n"
            "    injection_mode: planner_and_section_writer\n"
            "    notes: test fixture for r1 + planner_and_section_writer.\n"
        )
        fixture.config_path.write_text(config_text.replace(experiment_block, ""), encoding="utf-8")

        request = build_agent_run_request(
            config_path=fixture.config_path,
            use_mock=True,
            highlight_representation_override="none",
            highlight_injection_mode_override="none",
        )

        self.assertEqual(request.highlight_strategy["strategy_id"], "hs_none_none_v1")
        self.assertEqual(request.highlight_strategy["representation"], "none")
        self.assertEqual(request.highlight_strategy["injection_mode"], "none")
        self.assertIsNone(request.highlight_payload)
        self.assertTrue(request.artifact_paths["manifest"].exists())


if __name__ == "__main__":
    unittest.main()
