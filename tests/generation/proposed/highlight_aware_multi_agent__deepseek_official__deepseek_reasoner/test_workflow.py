from __future__ import annotations

import importlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from methods.generation.shared.topic_io import TopicPaths
from tests.support.fake_llm import ScriptedFakeLlmClient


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
            topic = self._build_topic(root)
            resume_dir = root / "tmp" / "resume" / "review_001"
            client = ScriptedFakeLlmClient(self._valid_responses())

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
            client = ScriptedFakeLlmClient(self._valid_responses())

            workflow.run_workflow(
                topic=self._build_topic(root),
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
        responses = self._valid_responses()
        responses["auditor"]["rewritten_review_markdown"] = "不允许采用的改写"
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient(responses)

            bundle = workflow.run_workflow(
                topic=self._build_topic(root),
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )

            self.assertEqual(bundle.review_markdown, responses["review_editor"]["edited_review_markdown"])
            self.assertNotIn("不允许采用的改写", bundle.review_markdown)

    def test_missing_planner_sections_raise_stage_contract_error(self) -> None:
        workflow = self._load_workflow()
        responses = self._valid_responses()
        responses["planner"] = {"topic_id": "topic_001"}
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            with self.assertRaisesRegex(workflow.WorkflowContractError, "planner"):
                workflow.run_workflow(
                    topic=self._build_topic(root),
                    record_id="review_001",
                    client=ScriptedFakeLlmClient(responses),
                    resume_dir=root / "resume",
                )

    @staticmethod
    def _build_topic(root: Path) -> TopicPaths:
        topic_dir = root / "data" / "topics" / "topic_001_测试主题"
        highlights_dir = topic_dir / "highlight_representations"
        highlights_dir.mkdir(parents=True)
        source_table = topic_dir / "source_table.xlsx"
        source_table.write_bytes(b"fixture")
        papers = [
            {
                "paper_id": "paper_001",
                "title": "论文一",
                "abstract": "摘要一",
                "author_highlights": ["亮点一"],
                "auto_highlights": ["自动亮点一"],
            },
            {
                "paper_id": "paper_002",
                "title": "论文二",
                "abstract": "摘要二",
                "author_highlights": ["亮点二"],
            },
        ]
        papers_path = topic_dir / "papers.jsonl"
        papers_path.write_text(
            "\n".join(json.dumps(item, ensure_ascii=False) for item in papers) + "\n",
            encoding="utf-8",
        )
        registry_path = topic_dir / "reference_registry.json"
        registry_path.write_text(
            json.dumps(
                {
                    "ordered_paper_ids": ["paper_001", "paper_002"],
                    "entries": {
                        "paper_001": {"reference_entry": "论文一"},
                        "paper_002": {"reference_entry": "论文二"},
                    },
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        r1_path = highlights_dir / "r1_author_highlights.json"
        r1_path.write_text(
            json.dumps(
                {
                    "topic_id": "topic_001",
                    "representation": "r1",
                    "source": "author_highlights",
                    "schema_version": "1",
                    "papers": [
                        {
                            "paper_id": "paper_001",
                            "highlight_units": [{"highlight_id": "h1", "text": "亮点一"}],
                        }
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        return TopicPaths(
            topic_id="topic_001",
            title="测试主题",
            directory=topic_dir,
            source_table=source_table,
            topic_manifest=topic_dir / "topic_manifest.json",
            papers=papers_path,
            reference_registry=registry_path,
            highlight_representations=highlights_dir,
        )

    @staticmethod
    def _valid_responses() -> dict[str, dict[str, object]]:
        edited_review = (
            "# 测试综述\n\n## 引言\n引言正文。\n\n"
            "## 比较分析\n比较正文。[@paper_001; @paper_002]\n\n"
            "## 结论\n结论正文。\n"
        )
        return {
            "planner": {
                "topic_id": "topic_001",
                "sections": [
                    {
                        "section_id": "sec_001",
                        "title": "比较分析",
                        "objective": "比较代表性方法",
                    }
                ],
                "coverage_plan": [
                    {"section_id": "sec_001", "paper_ids": ["paper_001", "paper_002"]}
                ],
                "constraints": {"required_body_sections": ["比较分析"]},
            },
            "comparator": {
                "topic_id": "topic_001",
                "section_matrices": [
                    {
                        "section_id": "sec_001",
                        "dimensions": ["method_core"],
                        "items": [],
                        "claim_bank": [],
                    }
                ],
                "evidence_bank": [],
            },
            "section_writer": {
                "topic_id": "topic_001",
                "section_drafts": [
                    {
                        "section_id": "sec_001",
                        "title": "比较分析",
                        "markdown": "比较正文。[@paper_001; @paper_002]",
                        "used_paper_ids": ["paper_001", "paper_002"],
                    }
                ],
                "claim_citation": {
                    "claims": [
                        {
                            "claim_id": "claim_001",
                            "section_id": "sec_001",
                            "claim_text": "比较正文。",
                            "cited_paper_ids": ["paper_001", "paper_002"],
                        }
                    ]
                },
            },
            "intro_conclusion_writer": {
                "topic_id": "topic_001",
                "review_title": "测试综述",
                "intro_markdown": "引言正文。",
                "conclusion_markdown": "结论正文。",
                "global_storyline": {"scope_statement": "测试范围"},
                "intro_conclusion_claim_links": [],
                "used_paper_ids": ["paper_001", "paper_002"],
            },
            "review_editor": {
                "topic_id": "topic_001",
                "edited_review_markdown": edited_review,
                "edit_notes": ["统一术语"],
            },
            "auditor": {
                "topic_id": "topic_001",
                "passed": True,
                "issues": [],
                "stats": {"coverage": 1.0, "unsupported_rate": 0.0},
            },
        }


if __name__ == "__main__":
    unittest.main()
