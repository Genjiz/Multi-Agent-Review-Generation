from __future__ import annotations

import importlib
import importlib.util
import tempfile
import unittest
from pathlib import Path

from tests.support.fake_llm import ScriptedFakeLlmClient
from tests.support.proposed_fixture import build_topic, valid_responses


UNIT_PACKAGE = (
    "methods.generation.proposed."
    "highlight_aware_multi_agent__deepseek_official__deepseek_reasoner"
)
AGENT_ORDER = (
    "planner",
    "comparator",
    "section_writer",
    "intro_conclusion_writer",
    "review_editor",
)
HIGHLIGHT_CONSUMERS = {
    "planner",
    "comparator",
    "section_writer",
    "intro_conclusion_writer",
}


class WorkflowTests(unittest.TestCase):
    def _load_workflow(self):
        module_name = f"{UNIT_PACKAGE}.workflow"
        try:
            spec = importlib.util.find_spec(module_name)
        except ModuleNotFoundError:
            spec = None
        self.assertIsNotNone(spec, f"缺少 proposed workflow：{module_name}")
        return importlib.import_module(module_name)

    def test_workflow_produces_complete_resume_bundle(self) -> None:
        workflow = self._load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            topic = build_topic(root)
            resume_dir = root / "tmp" / "resume" / "review_001"
            client = ScriptedFakeLlmClient(valid_responses())

            bundle = workflow.run_workflow(
                topic=topic,
                record_id="review_001",
                client=client,
                resume_dir=resume_dir,
            )

            self.assertTrue(bundle.review_markdown.strip())
            self.assertEqual(bundle.reference_registry["ordered_paper_ids"], ["paper_001", "paper_002"])
            self.assertEqual(bundle.claim_citation["claims"][0]["claim_id"], "claim_001")
            self.assertEqual(bundle.citation_map["citations"][0]["paper_id"], "paper_001")
            self.assertEqual(tuple(bundle.stages), AGENT_ORDER)
            self.assertEqual([call.agent_name for call in client.calls], list(AGENT_ORDER))
            self.assertTrue((resume_dir / "reviews" / "review_001.md").is_file())
            for suffix in (
                "reference_registry",
                "claim_citation",
                "citation_map",
            ):
                self.assertTrue(
                    (resume_dir / "artifacts" / f"review_001__{suffix}.json").is_file()
                )
            self.assertEqual(
                len(list((resume_dir / "stages").glob("review_001__*.json"))),
                5,
            )

    def test_r1_highlights_are_visible_only_to_fixed_consumers(self) -> None:
        workflow = self._load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient(valid_responses())

            workflow.run_workflow(
                topic=build_topic(root),
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )

            for call in client.calls:
                with self.subTest(agent_name=call.agent_name):
                    if call.agent_name in HIGHLIGHT_CONSUMERS:
                        self.assertEqual(call.payload["highlight_payload"]["representation"], "r1")
                    else:
                        self.assertNotIn("highlight_payload", call.payload)
                    for paper in call.payload.get("papers", []):
                        self.assertNotIn("author_highlights", paper)
                        self.assertNotIn("auto_highlights", paper)

    def test_each_real_stage_prompt_contains_its_output_json_schema(self) -> None:
        workflow = self._load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient(valid_responses())

            workflow.run_workflow(
                topic=build_topic(root),
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )

            expected_fields = {
                "planner": "sections",
                "comparator": "section_matrices",
                "section_writer": "section_drafts",
                "intro_conclusion_writer": "intro_markdown",
                "review_editor": "edited_review_markdown",
            }
            for call in client.calls:
                with self.subTest(agent_name=call.agent_name):
                    self.assertIn("JSON Schema", call.prompt)
                    self.assertIn(f'"{expected_fields[call.agent_name]}"', call.prompt)

    def test_retry_reuses_valid_stage_checkpoints(self) -> None:
        workflow = self._load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            resume_dir = root / "resume"
            first_client = ScriptedFakeLlmClient(valid_responses())
            topic = build_topic(root)
            workflow.run_workflow(
                topic=topic,
                record_id="review_001",
                client=first_client,
                resume_dir=resume_dir,
            )

            second_client = ScriptedFakeLlmClient({})
            second_bundle = workflow.run_workflow(
                topic=topic,
                record_id="review_001",
                client=second_client,
                resume_dir=resume_dir,
            )

            self.assertTrue(second_bundle.review_markdown.strip())
            self.assertEqual(second_client.calls, [])

    def test_missing_planner_sections_raise_stage_contract_error(self) -> None:
        workflow = self._load_workflow()
        responses = valid_responses()
        responses["planner"] = {"topic_id": "topic_001"}
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            with self.assertRaisesRegex(workflow.WorkflowContractError, "planner"):
                workflow.run_workflow(
                    topic=build_topic(root),
                    record_id="review_001",
                    client=ScriptedFakeLlmClient(responses),
                    resume_dir=root / "resume",
                )

    def test_section_writer_rejects_text_alias_and_numbered_claim_map(self) -> None:
        workflow = self._load_workflow()
        responses = valid_responses()
        responses["section_writer"] = {
            "topic_id": "topic_001",
            "section_drafts": [
                {"section_id": "sec_001", "title": "比较分析", "text": "错误字段"}
            ],
            "claim_citation": {"[1]": {"paper_id": "paper_001"}},
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            with self.assertRaisesRegex(workflow.WorkflowContractError, "section_writer"):
                workflow.run_workflow(
                    topic=build_topic(root),
                    record_id="review_001",
                    client=ScriptedFakeLlmClient(responses),
                    resume_dir=root / "resume",
                )

    def test_section_writer_normalizes_numeric_ordinals_with_mapping_record(self) -> None:
        workflow = self._load_workflow()
        responses = valid_responses()
        responses["section_writer"] = {
            "topic_id": "topic_001",
            "section_drafts": [
                {
                    "section_id": "sec_001",
                    "title": "比较分析",
                    "markdown": "该结论使用了序号而非稳定论文标识 [@1]。",
                    "used_paper_ids": ["1"],
                }
            ],
            "claim_citation": {
                "claims": [
                    {
                        "claim_id": "claim_001",
                        "section_id": "sec_001",
                        "claim_text": "错误引用示例",
                        "cited_paper_ids": ["1"],
                    }
                ]
            },
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient(responses)

            bundle = workflow.run_workflow(
                topic=build_topic(root),
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )

            self.assertEqual(
                [call.agent_name for call in client.calls],
                list(AGENT_ORDER),
            )
            section_output = bundle.stages["section_writer"]
            self.assertIn("[@paper_001]", section_output["section_drafts"][0]["markdown"])
            self.assertEqual(section_output["section_drafts"][0]["used_paper_ids"], ["paper_001"])
            self.assertEqual(
                section_output["claim_citation"]["claims"][0]["cited_paper_ids"],
                ["paper_001"],
            )
            self.assertEqual(
                section_output["citation_id_normalizations"],
                [{"source_ordinal": "1", "paper_id": "paper_001"}],
            )

    def test_section_writer_prompt_spells_out_allowed_citation_ids(self) -> None:
        workflow = self._load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient(valid_responses())

            workflow.run_workflow(
                topic=build_topic(root),
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )

            section_call = next(
                call for call in client.calls if call.agent_name == "section_writer"
            )
            self.assertIn(
                "本次唯一允许引用的完整 ID：paper_001, paper_002",
                section_call.prompt,
            )

    def test_section_writer_retries_once_with_semantic_citation_feedback(self) -> None:
        workflow = self._load_workflow()
        responses = valid_responses()
        invalid_section_writer = {
            "topic_id": "topic_001",
            "section_drafts": [
                {
                    "section_id": "sec_001",
                    "title": "比较分析",
                    "markdown": "第一次错误地使用了未知引用 [@missing_id]。",
                    "used_paper_ids": ["missing_id"],
                }
            ],
            "claim_citation": {
                "claims": [
                    {
                        "claim_id": "claim_001",
                        "section_id": "sec_001",
                        "claim_text": "错误引用示例",
                        "cited_paper_ids": ["missing_id"],
                    }
                ]
            },
        }
        responses["section_writer"] = [
            invalid_section_writer,
            valid_responses()["section_writer"],
        ]
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient(responses)

            bundle = workflow.run_workflow(
                topic=build_topic(root),
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )

            section_calls = [
                call for call in client.calls if call.agent_name == "section_writer"
            ]
            self.assertEqual(len(section_calls), 2)
            self.assertIn("上一次输出被拒绝", section_calls[1].prompt)
            self.assertIn("['missing_id']", section_calls[1].prompt)
            self.assertNotIn(
                "1",
                bundle.claim_citation["claims"][0]["cited_paper_ids"],
            )

    def test_editor_cannot_remove_all_paper_id_citations(self) -> None:
        workflow = self._load_workflow()
        responses = valid_responses()
        responses["review_editor"]["edited_review_markdown"] = "# 无引用综述\n\n正文没有任何论文引用。" * 20
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            with self.assertRaisesRegex(workflow.WorkflowContractError, "引用"):
                workflow.run_workflow(
                    topic=build_topic(root),
                    record_id="review_001",
                    client=ScriptedFakeLlmClient(responses),
                    resume_dir=root / "resume",
                )

    def test_editor_numeric_ordinals_are_normalized_before_citation_map(self) -> None:
        workflow = self._load_workflow()
        responses = valid_responses()
        responses["review_editor"]["edited_review_markdown"] = (
            "# 综述\n\nP@1 是评价指标，不是引用；传统数字引用 [@1] 必须转成稳定标识。" * 10
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            bundle = workflow.run_workflow(
                topic=build_topic(root),
                record_id="review_001",
                client=ScriptedFakeLlmClient(responses),
                resume_dir=root / "resume",
            )

            self.assertIn("@paper_001", bundle.review_markdown)
            self.assertIn("P@1 是评价指标", bundle.review_markdown)
            self.assertNotIn("引用 [@1]", bundle.review_markdown)
            self.assertEqual(
                bundle.stages["review_editor"]["citation_id_normalizations"],
                [{"source_ordinal": "1", "paper_id": "paper_001"}],
            )
            self.assertEqual(
                bundle.citation_map["citations"][0]["paper_id"],
                "paper_001",
            )

if __name__ == "__main__":
    unittest.main()
