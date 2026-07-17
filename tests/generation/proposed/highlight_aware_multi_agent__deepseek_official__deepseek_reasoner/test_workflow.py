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
    "auditor",
)
HIGHLIGHT_CONSUMERS = {
    "planner",
    "comparator",
    "section_writer",
    "intro_conclusion_writer",
    "auditor",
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
            self.assertTrue(bundle.audit_summary["passed"])
            self.assertEqual(tuple(bundle.stages), AGENT_ORDER)
            self.assertEqual([call.agent_name for call in client.calls], list(AGENT_ORDER))
            self.assertTrue((resume_dir / "reviews" / "review_001.md").is_file())
            for suffix in (
                "reference_registry",
                "claim_citation",
                "citation_map",
                "audit_summary",
            ):
                self.assertTrue(
                    (resume_dir / "artifacts" / f"review_001__{suffix}.json").is_file()
                )
            self.assertEqual(
                len(list((resume_dir / "stages").glob("review_001__*.json"))),
                6,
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

    def test_auditor_cannot_rewrite_review(self) -> None:
        workflow = self._load_workflow()
        responses = valid_responses()
        responses["auditor"]["rewritten_review_markdown"] = "不允许采用的改写"
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient(responses)

            bundle = workflow.run_workflow(
                topic=build_topic(root),
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )

            self.assertEqual(bundle.review_markdown, responses["review_editor"]["edited_review_markdown"])
            self.assertNotIn("不允许采用的改写", bundle.review_markdown)

    def test_failed_audit_is_not_written_as_completed_bundle(self) -> None:
        workflow = self._load_workflow()
        responses = valid_responses()
        responses["auditor"]["passed"] = False
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            resume_dir = root / "resume"

            with self.assertRaisesRegex(workflow.WorkflowContractError, "audit"):
                workflow.run_workflow(
                    topic=build_topic(root),
                    record_id="review_001",
                    client=ScriptedFakeLlmClient(responses),
                    resume_dir=resume_dir,
                )

            self.assertFalse((resume_dir / "reviews" / "review_001.md").exists())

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

if __name__ == "__main__":
    unittest.main()
