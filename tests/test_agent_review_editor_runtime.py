from __future__ import annotations

import shutil
import unittest
from pathlib import Path

from tests.highlight_runtime_test_helper import (
    cleanup_highlight_runtime_fixture,
    create_highlight_runtime_fixture,
)


class TestReviewEditorRuntime(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.fixture = create_highlight_runtime_fixture(self.root, name="test_agent_runtime_review_editor")
        self.config_path = self.fixture.config_path
        self.run_dir = self.fixture.run_dir
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def tearDown(self) -> None:
        cleanup_highlight_runtime_fixture(self.fixture)
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def _seed_upstream_artifacts(self, request) -> Path:
        review_path = request.run_dir / "final" / "review_final.md"
        review_path.parent.mkdir(parents=True, exist_ok=True)
        review_path.write_text(
            "# 面向主题的自动综述\n\n## 引言\n引言正文。\n\n## 比较分析\n比较分析正文。[@paper_001]\n\n## 结论\n结论正文。\n",
            encoding="utf-8",
        )
        request.artifact_paths["final_review"] = review_path
        request.stage_outputs["planner_outline"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": request.highlight_strategy,
            "sections": [
                {"section_id": "sec_comp", "title": "比较分析", "objective": "比较方法", "subsections": []}
            ],
            "coverage_plan": [{"section_id": "sec_comp", "paper_ids": [request.papers[0]["paper_id"]]}],
            "constraints": {
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_sections": ["引言", "比较分析", "研究空白", "未来方向", "结论"],
            },
        }
        request.stage_outputs["section_draft"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "section_drafts": [
                {
                    "section_id": "sec_comp",
                    "title": "比较分析",
                    "markdown": "比较分析正文。[@paper_001]",
                    "used_paper_ids": [request.papers[0]["paper_id"]],
                }
            ],
            "claim_citation": {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "claims": [
                    {
                        "claim_id": "claim_1",
                        "section_id": "sec_comp",
                        "claim_text": "比较分析正文。",
                        "cited_paper_ids": [request.papers[0]["paper_id"]],
                        "evidence_spans": [f"{request.papers[0]['paper_id']}:abstract:1"],
                        "support_level": "strong",
                        "status": "supported",
                        "evidence_source": "abstract",
                    }
                ],
            },
        }
        request.stage_outputs["claim_citation"] = request.stage_outputs["section_draft"]["claim_citation"]
        request.stage_outputs["intro_conclusion_draft"] = {
            "version": 1,
            "topic_id": request.topic_id,
            "highlight_strategy": request.highlight_strategy,
            "review_title": "面向主题的自动综述",
            "intro_markdown": "引言正文。",
            "conclusion_markdown": "结论正文。",
            "future_directions": ["方向一。"],
            "review_markdown": review_path.read_text(encoding="utf-8"),
            "used_paper_ids": [request.papers[0]["paper_id"]],
        }
        return review_path

    def test_run_review_editor_agent_receives_full_review_context_and_writes_outputs(self) -> None:
        from review_pipeline.agents.review_editor import run_review_editor_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        review_path = self._seed_upstream_artifacts(request)
        captured_payload: dict[str, object] = {}

        def invoke_stage(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "review_editor")
            captured_payload.update(payload)
            return {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "edited_review_markdown": review_path.read_text(encoding="utf-8").replace("结论正文。", "经编辑后的结论正文。"),
                "edit_notes": ["统一了全文衔接语气。"],
            }

        request.invoke_stage = invoke_stage
        result = run_review_editor_agent(request)

        self.assertEqual(result.agent_name, "review_editor")
        self.assertIn("review_markdown", captured_payload)
        self.assertIn("planner_outline", captured_payload)
        self.assertIn("section_drafts", captured_payload)
        self.assertIn("claim_citation", captured_payload)
        self.assertIn("reference_registry", captured_payload)
        self.assertTrue(result.artifacts["review_editor_draft"].exists())
        self.assertTrue(result.artifacts["final_review"].exists())
        self.assertIn("经编辑后的结论正文。", result.artifacts["final_review"].read_text(encoding="utf-8"))

    def test_run_review_editor_agent_rejects_new_paper_ids(self) -> None:
        from review_pipeline.agents.review_editor import run_review_editor_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        review_path = self._seed_upstream_artifacts(request)

        def invoke_stage(agent_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "review_editor")
            return {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "edited_review_markdown": review_path.read_text(encoding="utf-8").replace(
                    "[@paper_001]",
                    "[@paper_new]",
                ),
                "edit_notes": ["错误地引入了新的引用标识。"],
            }

        request.invoke_stage = invoke_stage

        with self.assertRaisesRegex(ValueError, "paper_id"):
            run_review_editor_agent(request)


if __name__ == "__main__":
    unittest.main()
