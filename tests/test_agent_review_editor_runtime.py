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

    def _seed_upstream_artifacts(self, request) -> tuple[Path, Path]:
        structured_review_path = request.run_dir / "04_intro_conclusion" / "review_structured_draft_v1.md"
        structured_review_path.parent.mkdir(parents=True, exist_ok=True)
        structured_review_path.write_text(
            "# 面向主题的自动综述\n\n## 引言\n引言正文。\n\n## 比较分析\n比较分析正文。[@paper_001]\n\n## 结论\n结论正文。\n",
            encoding="utf-8",
        )
        final_review_path = request.run_dir / "final" / "review_final.md"
        final_review_path.parent.mkdir(parents=True, exist_ok=True)
        final_review_path.write_text(
            "# 过时旧稿\n\n## 引言\n旧引言。\n\n## 比较分析\n旧正文。[@paper_001]\n\n## 结论\n旧结论。\n",
            encoding="utf-8",
        )
        request.artifact_paths["review_structured_draft"] = structured_review_path
        request.artifact_paths["final_review"] = final_review_path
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
            "global_storyline": {
                "scope_statement": "scope",
                "organizing_principle": "principle",
                "major_takeaways": ["takeaway"],
                "open_tensions": ["tension"],
            },
            "intro_markdown": "引言正文。",
            "conclusion_markdown": "结论正文。",
            "intro_conclusion_claim_links": [
                {
                    "link_id": "link_001",
                    "location": "conclusion",
                    "claim_text": "结论正文。",
                    "source_claim_ids": ["claim_1"],
                }
            ],
            "used_paper_ids": [request.papers[0]["paper_id"]],
        }
        return structured_review_path, final_review_path

    def test_run_review_editor_agent_receives_guardrail_payload_and_writes_outputs(self) -> None:
        from review_pipeline.agents.review_editor import run_review_editor_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        structured_review_path, _ = self._seed_upstream_artifacts(request)
        captured_payload: dict[str, object] = {}

        def invoke_stage(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "review_editor")
            captured_payload.update(payload)
            return {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "edited_review_markdown": structured_review_path.read_text(encoding="utf-8").replace(
                    "结论正文。",
                    "经编辑后的结论正文。",
                ),
                "edit_notes": ["统一了全文衔接语气。"],
            }

        request.invoke_stage = invoke_stage
        result = run_review_editor_agent(request)

        self.assertEqual(result.agent_name, "review_editor")
        self.assertIn("review_markdown", captured_payload)
        self.assertIn("review_structure", captured_payload)
        self.assertIn("claim_guardrails", captured_payload)
        self.assertIn("allowed_citation_ids", captured_payload)
        self.assertNotIn("planner_outline", captured_payload)
        self.assertNotIn("section_drafts", captured_payload)
        self.assertNotIn("claim_citation", captured_payload)
        self.assertNotIn("reference_registry", captured_payload)
        self.assertNotIn("highlight_payload", captured_payload)
        self.assertNotIn("highlight_payload_meta", captured_payload)
        self.assertEqual(captured_payload["review_markdown"], structured_review_path.read_text(encoding="utf-8"))
        self.assertTrue(result.artifacts["review_editor_draft"].exists())
        self.assertTrue(result.artifacts["final_review"].exists())
        self.assertTrue(result.artifacts["review_structured_draft"].exists())
        self.assertIn("经编辑后的结论正文。", result.artifacts["final_review"].read_text(encoding="utf-8"))

    def test_run_review_editor_agent_falls_back_to_final_review_when_structured_draft_missing(self) -> None:
        from review_pipeline.agents.review_editor import run_review_editor_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        structured_review_path, final_review_path = self._seed_upstream_artifacts(request)
        expected_review_markdown = final_review_path.read_text(encoding="utf-8")
        request.artifact_paths.pop("review_structured_draft", None)
        structured_review_path.unlink()

        captured_payload: dict[str, object] = {}

        def invoke_stage(agent_name: str, payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "review_editor")
            captured_payload.update(payload)
            return {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "edited_review_markdown": str(payload["review_markdown"]),
                "edit_notes": ["兼容旧路径读取。"],
            }

        request.invoke_stage = invoke_stage
        run_review_editor_agent(request)

        self.assertEqual(captured_payload["review_markdown"], expected_review_markdown)

    def test_run_review_editor_agent_rejects_new_paper_ids(self) -> None:
        from review_pipeline.agents.review_editor import run_review_editor_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        structured_review_path, _ = self._seed_upstream_artifacts(request)

        def invoke_stage(agent_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "review_editor")
            return {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "edited_review_markdown": structured_review_path.read_text(encoding="utf-8").replace(
                    "[@paper_001]",
                    "[@paper_new]",
                ),
                "edit_notes": ["错误地引入了新的引用标识。"],
            }

        request.invoke_stage = invoke_stage

        with self.assertRaisesRegex(ValueError, "paper_id"):
            run_review_editor_agent(request)

    def test_run_review_editor_agent_accepts_numeric_citations_mapped_from_reference_registry(self) -> None:
        from review_pipeline.agents.review_editor import run_review_editor_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        structured_review_path, _ = self._seed_upstream_artifacts(request)

        def invoke_stage(agent_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "review_editor")
            return {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "edited_review_markdown": structured_review_path.read_text(encoding="utf-8").replace(
                    "[@paper_001]",
                    "[1]",
                ),
                "edit_notes": ["将原始 paper_id 引用改写成顺序编号引用。"],
            }

        request.invoke_stage = invoke_stage

        result = run_review_editor_agent(request)

        self.assertTrue(result.artifacts["final_review"].exists())

    def test_run_review_editor_agent_rejects_heading_drift(self) -> None:
        from review_pipeline.agents.review_editor import run_review_editor_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        structured_review_path, _ = self._seed_upstream_artifacts(request)

        def invoke_stage(agent_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "review_editor")
            return {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "edited_review_markdown": structured_review_path.read_text(encoding="utf-8").replace(
                    "## 比较分析",
                    "## 对比分析",
                ),
                "edit_notes": ["错误地改动了章节标题。"],
            }

        request.invoke_stage = invoke_stage

        with self.assertRaisesRegex(ValueError, "heading"):
            run_review_editor_agent(request)

    def test_run_review_editor_agent_rejects_claim_guardrail_drift(self) -> None:
        from review_pipeline.agents.review_editor import run_review_editor_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        structured_review_path, _ = self._seed_upstream_artifacts(request)

        def invoke_stage(agent_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "review_editor")
            return {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "edited_review_markdown": structured_review_path.read_text(encoding="utf-8").replace(
                    "比较分析正文。[@paper_001]",
                    "比较分析正文。",
                ),
                "edit_notes": ["错误地移除了正文 claim 的证据引用。"],
            }

        request.invoke_stage = invoke_stage

        with self.assertRaisesRegex(ValueError, "claim guardrail"):
            run_review_editor_agent(request)

    def test_run_review_editor_agent_accepts_nested_subsection_citations_for_parent_guardrail(self) -> None:
        from review_pipeline.agents.review_editor import run_review_editor_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        structured_review_path, _ = self._seed_upstream_artifacts(request)
        structured_review_path.write_text(
            (
                "# 面向主题的自动综述\n\n"
                "## 引言\n引言正文。\n\n"
                "## 比较分析\n比较分析导语。\n\n"
                "## 文本分类方法的比较\n比较分析正文。[@paper_001]\n\n"
                "## 结论\n结论正文。\n"
            ),
            encoding="utf-8",
        )

        def invoke_stage(agent_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "review_editor")
            return {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "edited_review_markdown": structured_review_path.read_text(encoding="utf-8"),
                "edit_notes": ["保留了父章节下子标题中的证据引用。"],
            }

        request.invoke_stage = invoke_stage

        result = run_review_editor_agent(request)

        self.assertTrue(result.artifacts["final_review"].exists())

    def test_run_review_editor_agent_only_enforces_citations_present_in_original_draft(self) -> None:
        from review_pipeline.agents.review_editor import run_review_editor_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        structured_review_path, _ = self._seed_upstream_artifacts(request)
        request.stage_outputs["section_draft"]["claim_citation"]["claims"][0]["cited_paper_ids"] = [
            request.papers[0]["paper_id"],
            request.papers[1]["paper_id"],
        ]
        request.stage_outputs["claim_citation"] = request.stage_outputs["section_draft"]["claim_citation"]

        def invoke_stage(agent_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "review_editor")
            return {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "edited_review_markdown": structured_review_path.read_text(encoding="utf-8"),
                "edit_notes": ["保留了原始正文中已有的证据引用。"],
            }

        request.invoke_stage = invoke_stage

        result = run_review_editor_agent(request)

        self.assertTrue(result.artifacts["final_review"].exists())

    def test_run_review_editor_agent_accepts_same_heading_text_with_deeper_subheading_level(self) -> None:
        from review_pipeline.agents.review_editor import run_review_editor_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        structured_review_path, _ = self._seed_upstream_artifacts(request)
        structured_review_path.write_text(
            (
                "# 面向主题的自动综述\n\n"
                "## 引言\n引言正文。\n\n"
                "## 比较分析\n比较分析导语。\n\n"
                "## 文本分类方法\n比较分析正文。[@paper_001]\n\n"
                "## 结论\n结论正文。\n"
            ),
            encoding="utf-8",
        )

        def invoke_stage(agent_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "review_editor")
            return {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "edited_review_markdown": structured_review_path.read_text(encoding="utf-8").replace(
                    "## 文本分类方法",
                    "### 文本分类方法",
                ),
                "edit_notes": ["仅调整了子标题层级。"],
            }

        request.invoke_stage = invoke_stage

        result = run_review_editor_agent(request)

        self.assertTrue(result.artifacts["final_review"].exists())

    def test_run_review_editor_agent_allows_additional_subheadings_without_reordering_existing_headings(self) -> None:
        from review_pipeline.agents.review_editor import run_review_editor_agent
        from review_pipeline.agents.runtime import build_agent_run_request

        request = build_agent_run_request(
            config_path=self.config_path,
            use_mock=True,
            run_dir_override=self.run_dir,
        )
        structured_review_path, _ = self._seed_upstream_artifacts(request)
        structured_review_path.write_text(
            (
                "# 面向主题的自动综述\n\n"
                "## 引言\n引言正文。\n\n"
                "## 比较分析\n比较分析正文。[@paper_001]\n\n"
                "## 研究空白\n研究空白正文。\n\n"
                "## 结论\n结论正文。\n"
            ),
            encoding="utf-8",
        )

        def invoke_stage(agent_name: str, _payload: dict[str, object]) -> dict[str, object]:
            self.assertEqual(agent_name, "review_editor")
            return {
                "version": 1,
                "topic_id": request.topic_id,
                "highlight_strategy": request.highlight_strategy,
                "edited_review_markdown": structured_review_path.read_text(encoding="utf-8").replace(
                    "研究空白正文。",
                    "### 数据层面的局限\n研究空白正文。",
                ),
                "edit_notes": ["补充了不改变原顺序的子标题。"],
            }

        request.invoke_stage = invoke_stage

        result = run_review_editor_agent(request)

        self.assertTrue(result.artifacts["final_review"].exists())


if __name__ == "__main__":
    unittest.main()
