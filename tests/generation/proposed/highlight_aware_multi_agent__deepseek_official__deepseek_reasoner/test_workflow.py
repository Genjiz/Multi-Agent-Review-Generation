from __future__ import annotations

import importlib
import importlib.util
import json
import tempfile
import unittest
from copy import deepcopy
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
    "fulltext_coordinator_initial",
    "evidence_verifier_initial",
)
EXPECTED_AGENT_CALLS = (
    "planner",
    "comparator",
    "comparator",
    "comparator",
    "section_writer",
    "section_writer",
    "section_writer",
    "fulltext_coordinator_initial",
    "evidence_verifier_initial",
)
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
            self.assertFalse(hasattr(bundle, "reference_registry"))
            self.assertFalse(hasattr(bundle, "claim_citation"))
            self.assertEqual(bundle.citation_map["citations"][0]["paper_id"], "paper_001")
            self.assertEqual(tuple(bundle.stages), AGENT_ORDER)
            self.assertEqual(
                [
                    item["subtheme_id"]
                    for item in bundle.stages["comparator"]["subtheme_comparisons"]
                ],
                ["ST01", "ST02", "ST03"],
            )
            self.assertNotIn("paper_profiles", bundle.stages["comparator"])
            self.assertEqual(
                [call.agent_name for call in client.calls],
                list(EXPECTED_AGENT_CALLS),
            )
            self.assertEqual(
                sorted(path.name for path in (resume_dir / "checkpoints").glob("comparator*.json")),
                ["comparator__01.json", "comparator__02.json", "comparator__03.json"],
            )
            self.assertEqual(
                sorted(path.name for path in (resume_dir / "checkpoints").glob("section_writer*.json")),
                ["section_writer__01.json", "section_writer__02.json", "section_writer__03.json"],
            )
            self.assertTrue((resume_dir / "reviews" / "review_001.md").is_file())
            for suffix in (
                "citation_map",
            ):
                self.assertTrue(
                    (resume_dir / "artifacts" / f"review_001__{suffix}.json").is_file()
                )
            self.assertFalse(
                (resume_dir / "artifacts" / "review_001__claim_citation.json").exists()
            )
            self.assertEqual(
                len(list((resume_dir / "stages").glob("review_001__*.json"))),
                5,
            )

    def test_author_highlights_are_derived_from_papers_for_fixed_consumers(self) -> None:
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
                    if call.agent_name == "planner":
                        self.assertNotIn("author_highlights", call.payload)
                        for paper in call.payload["papers"]:
                            self.assertIn("author_highlights", paper)
                            self.assertNotIn("reference_entry", paper)
                    elif call.agent_name == "comparator":
                        self.assertNotIn("author_highlights", call.payload)
                        self.assertIn("planning_context", call.payload)
                        self.assertNotIn("planner_outline", call.payload)
                        self.assertIn("subtheme", call.payload["planning_context"])
                        self.assertNotIn("outline", call.payload["planning_context"])
                        for paper in call.payload["papers"]:
                            self.assertIn("author_highlights", paper)
                            self.assertIn("assignment_role", paper)
                            self.assertNotIn("planner_assignment", paper)
                            self.assertNotIn("reference_entry", paper)
                    elif call.agent_name == "section_writer":
                        self.assertNotIn("author_highlights", call.payload)
                        self.assertIn("planning_context", call.payload)
                        self.assertNotIn("organizing_logic", call.payload["planning_context"])
                        self.assertNotIn("planner_outline", call.payload)
                        self.assertNotIn("comparison_matrix", call.payload)
                        self.assertNotIn("allowed_citation_ids", call.payload)
                        for paper in call.payload["papers"]:
                            self.assertIn("author_highlights", paper)
                            self.assertIn("assignment_role", paper)
                            self.assertNotIn("reference_entry", paper)
                            self.assertNotIn("metadata", paper)
                    else:
                        self.assertNotIn("author_highlights", call.payload)
                    self.assertNotIn("highlight_payload", call.payload)
                    self.assertNotIn("reference_registry", call.payload)
                    for paper in call.payload.get("papers", []):
                        if call.agent_name not in {
                            "planner",
                            "comparator",
                            "section_writer",
                        }:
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
                "planner": "outline",
                "comparator": "comparison_findings",
                "section_writer": "markdown",
                "fulltext_coordinator_initial": "review_document",
                "evidence_verifier_initial": "issues",
            }
            for call in client.calls:
                with self.subTest(agent_name=call.agent_name):
                    self.assertIn("JSON Schema", call.prompt)
                    self.assertIn(f'"{expected_fields[call.agent_name]}"', call.prompt)

    def test_comparator_receives_only_planner_included_papers(self) -> None:
        workflow = self._load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            topic = build_topic(root)
            extra_paper = {
                "paper_id": "paper_004",
                "title": "排除论文",
                "abstract": "不应发送给 Comparator 的摘要",
                "author_highlights": ["不应发送给 Comparator 的亮点"],
                "metadata": {
                    "authors": "作者丁",
                    "year": 2021,
                    "journal": "期刊丁",
                    "doi": "10.1/d",
                    "keywords": "",
                },
                "reference_entry": "作者丁 (2021). 排除论文. 期刊丁.",
            }
            with topic.papers.open("a", encoding="utf-8", newline="\n") as stream:
                stream.write(json.dumps(extra_paper, ensure_ascii=False) + "\n")

            responses = valid_responses(
                paper_ids=("paper_001", "paper_002", "paper_003", "paper_004")
            )
            responses["planner"]["paper_assignments"][-1] = {
                "paper_id": "paper_004",
                "status": "excluded",
                "primary_subtheme_id": None,
                "secondary_subtheme_ids": [],
                "assignment_reason": "不属于综述范围",
            }
            responses["section_writer"] = valid_responses()["section_writer"]
            responses["fulltext_coordinator_initial"] = valid_responses()[
                "fulltext_coordinator_initial"
            ]
            client = ScriptedFakeLlmClient(responses)

            workflow.run_workflow(
                topic=topic,
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )

            comparator_calls = [
                call for call in client.calls if call.agent_name == "comparator"
            ]
            self.assertEqual(
                [
                    call.payload["planning_context"]["subtheme"]["subtheme_id"]
                    for call in comparator_calls
                ],
                ["ST01", "ST02", "ST03"],
            )
            self.assertEqual(
                [paper["paper_id"] for paper in comparator_calls[0].payload["papers"]],
                ["paper_001", "paper_002"],
            )
            self.assertEqual(
                [paper["paper_id"] for paper in comparator_calls[1].payload["papers"]],
                ["paper_002"],
            )
            self.assertEqual(
                [paper["paper_id"] for paper in comparator_calls[2].payload["papers"]],
                ["paper_003"],
            )
            serialized = json.dumps(
                [call.payload for call in comparator_calls], ensure_ascii=False
            )
            self.assertNotIn("paper_004", serialized)
            self.assertNotIn("不应发送给 Comparator", serialized)

            section_calls = [
                call for call in client.calls if call.agent_name == "section_writer"
            ]
            section_serialized = json.dumps(
                [call.payload for call in section_calls], ensure_ascii=False
            )
            self.assertNotIn("paper_004", section_serialized)
            self.assertNotIn("不应发送给 Comparator", section_serialized)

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

    def test_planner_retries_up_to_three_times_without_contract_feedback(self) -> None:
        workflow = self._load_workflow()
        responses = valid_responses()
        invalid_planner = deepcopy(responses["planner"])
        invalid_planner["paper_assignments"][0]["secondary_subtheme_ids"] = ["ST01"]
        responses["planner"] = [
            invalid_planner,
            invalid_planner,
            invalid_planner,
            responses["planner"],
        ]
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient(responses)

            workflow.run_workflow(
                topic=build_topic(root),
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )

            planner_calls = [call for call in client.calls if call.agent_name == "planner"]
            self.assertEqual(len(planner_calls), 4)
            for call in planner_calls[1:]:
                self.assertEqual(call.prompt, planner_calls[0].prompt)
                self.assertEqual(call.payload, planner_calls[0].payload)
                self.assertNotIn("上一次输出", call.prompt)

    def test_planner_stops_after_three_independent_validation_retries(self) -> None:
        workflow = self._load_workflow()
        responses = valid_responses()
        invalid_planner = deepcopy(responses["planner"])
        invalid_planner["paper_assignments"][0]["secondary_subtheme_ids"] = ["ST01"]
        responses["planner"] = [invalid_planner] * 4
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient(responses)

            with self.assertRaisesRegex(workflow.WorkflowContractError, "planner"):
                workflow.run_workflow(
                    topic=build_topic(root),
                    record_id="review_001",
                    client=client,
                    resume_dir=root / "resume",
                )

            planner_calls = [call for call in client.calls if call.agent_name == "planner"]
            self.assertEqual(len(planner_calls), 4)
            for call in planner_calls[1:]:
                self.assertEqual(call.prompt, planner_calls[0].prompt)
                self.assertEqual(call.payload, planner_calls[0].payload)

    def test_model_response_error_uses_three_content_retries(self) -> None:
        workflow = self._load_workflow()
        model_response_error = importlib.import_module(
            f"{UNIT_PACKAGE}.llm_client"
        ).ModelResponseError
        responses = valid_responses()
        valid_sections = responses["section_writer"]
        assert isinstance(valid_sections, list)
        responses["section_writer"] = [
            model_response_error("模型响应不包含有效 JSON 对象"),
            model_response_error("模型响应不包含有效 JSON 对象"),
            model_response_error("模型响应不包含有效 JSON 对象"),
            *valid_sections,
        ]
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient(responses)

            workflow.run_workflow(
                topic=build_topic(root),
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )

        section_calls = [
            call for call in client.calls if call.agent_name == "section_writer"
        ]
        self.assertEqual(len(section_calls), 6)
        for call in section_calls[1:4]:
            self.assertEqual(call.prompt, section_calls[0].prompt)
            self.assertEqual(call.payload, section_calls[0].payload)

    def test_comparator_evidence_id_error_does_not_trigger_quality_retry(self) -> None:
        workflow = self._load_workflow()
        responses = valid_responses()
        valid_comparators = responses["comparator"]
        assert isinstance(valid_comparators, list)
        invalid_comparator = deepcopy(valid_comparators[0])
        invalid_comparator["comparison_findings"][0]["evidence"][0]["paper_id"] = (
            "missing_id"
        )
        responses["comparator"] = [invalid_comparator, *valid_comparators]
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient(responses)

            workflow.run_workflow(
                topic=build_topic(root),
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )

            comparator_calls = [
                call for call in client.calls if call.agent_name == "comparator"
            ]
            self.assertEqual(len(comparator_calls), 3)

    def test_section_writer_rejects_contract_fields_from_the_old_single_call(self) -> None:
        workflow = self._load_workflow()
        responses = valid_responses()
        responses["section_writer"] = [{
            "topic_id": "topic_001",
            "section_drafts": [{"section_id": "sec_001", "text": "错误字段"}],
            "claim_citation": {"[1]": {"paper_id": "paper_001"}},
        }]
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            with self.assertRaisesRegex(workflow.WorkflowContractError, "section_writer"):
                workflow.run_workflow(
                    topic=build_topic(root),
                    record_id="review_001",
                    client=ScriptedFakeLlmClient(responses),
                    resume_dir=root / "resume",
                )

    def test_section_writer_rejects_numeric_ordinals_instead_of_guessing_mapping(self) -> None:
        workflow = self._load_workflow()
        responses = valid_responses()
        valid_sections = responses["section_writer"]
        assert isinstance(valid_sections, list)
        responses["section_writer"] = [{
            "markdown": "该结论使用了序号而非稳定论文标识。[@1]",
        }, *valid_sections]
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient(responses)

            bundle = workflow.run_workflow(
                topic=build_topic(root),
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )

            self.assertEqual(len([call for call in client.calls if call.agent_name == "section_writer"]), 3)
            section_output = bundle.stages["section_writer"]
            self.assertIn("[@1]", section_output["subtheme_sections"][0]["markdown"])
            self.assertNotIn("citation_id_normalizations", section_output)

    def test_section_writer_derives_allowed_ids_from_current_subtheme_papers(self) -> None:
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

            section_calls = [call for call in client.calls if call.agent_name == "section_writer"]
            self.assertEqual(
                [[paper["paper_id"] for paper in call.payload["papers"]] for call in section_calls],
                [["paper_001", "paper_002"], ["paper_002"], ["paper_003"]],
            )
            self.assertNotIn("本次唯一允许引用的完整 ID", section_calls[0].prompt)

    def test_section_writer_unknown_citation_does_not_trigger_quality_retry(self) -> None:
        workflow = self._load_workflow()
        responses = valid_responses()
        valid_sections = responses["section_writer"]
        assert isinstance(valid_sections, list)
        invalid_section_writer = {
            "markdown": "第一次错误地使用了未知引用。[@missing_id]",
        }
        responses["section_writer"] = [
            invalid_section_writer,
            *valid_sections,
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
            self.assertEqual(len(section_calls), 3)
            self.assertIn(
                "missing_id",
                bundle.stages["section_writer"]["subtheme_sections"][0][
                    "used_paper_ids"
                ],
            )
            self.assertNotIn(
                "1",
                bundle.stages["section_writer"]["subtheme_sections"][0][
                    "used_paper_ids"
                ],
            )

    def test_fulltext_coordinator_receives_only_plan_and_section_drafts(self) -> None:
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

            call = next(
                item
                for item in client.calls
                if item.agent_name == "fulltext_coordinator_initial"
            )
            self.assertEqual(
                set(call.payload),
                {"topic_id", "topic_title", "planning_context", "subtheme_drafts"},
            )
            serialized = json.dumps(call.payload, ensure_ascii=False)
            for forbidden in (
                "papers",
                "author_highlights",
                "comparison_findings",
                "claims",
                "used_paper_ids",
                "allowed_citation_ids",
                "reference_entry",
                "paper_assignments",
            ):
                self.assertNotIn(forbidden, serialized)

    def test_fulltext_citation_error_does_not_trigger_quality_retry(self) -> None:
        workflow = self._load_workflow()
        responses = valid_responses()
        valid_output = responses["fulltext_coordinator_initial"]
        assert isinstance(valid_output, dict)
        invalid_output = deepcopy(valid_output)
        invalid_output["review_document"]["subtheme_sections"][0]["markdown"] += (
            "[@missing_id]"
        )
        responses["fulltext_coordinator_initial"] = [invalid_output, valid_output]
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient(responses)

            workflow.run_workflow(
                topic=build_topic(root),
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )

            calls = [
                call
                for call in client.calls
                if call.agent_name == "fulltext_coordinator_initial"
            ]
            self.assertEqual(len(calls), 1)

    def test_verifier_receives_only_included_compact_evidence(self) -> None:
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

            call = next(
                item
                for item in client.calls
                if item.agent_name == "evidence_verifier_initial"
            )
            self.assertEqual(
                set(call.payload),
                {
                    "topic_id",
                    "topic_title",
                    "review_scope",
                    "review_document",
                    "evidence_papers",
                },
            )
            self.assertEqual(
                [paper["paper_id"] for paper in call.payload["evidence_papers"]],
                ["paper_001", "paper_002", "paper_003"],
            )
            for paper in call.payload["evidence_papers"]:
                self.assertEqual(
                    set(paper),
                    {"paper_id", "title", "abstract", "year", "author_highlights"},
                )

    def test_no_verification_issues_skip_revision_and_recheck(self) -> None:
        workflow = self._load_workflow()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient(valid_responses())
            bundle = workflow.run_workflow(
                topic=build_topic(root),
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )

            self.assertNotIn("fulltext_coordinator_revision", bundle.stages)
            self.assertNotIn("evidence_verifier_recheck", bundle.stages)
            self.assertEqual(len(client.calls), 9)

    def test_material_issues_trigger_one_revision_and_one_recheck(self) -> None:
        workflow = self._load_workflow()
        responses = valid_responses()
        document = deepcopy(
            responses["fulltext_coordinator_initial"]["review_document"]
        )
        responses["evidence_verifier_initial"] = {
            "topic_id": "topic_001",
            "issues": [
                {
                    "issue_type": "overgeneralization",
                    "section_id": "landscape",
                    "target_text": "现有研究形成三个相互关联的方向。[@paper_001]",
                    "evidence_paper_ids": ["paper_001"],
                    "rationale": "现有证据不足以支持完整总体判断。",
                }
            ],
        }
        responses["fulltext_coordinator_revision"] = {
            "topic_id": "topic_001",
            "revised_review_document": document,
            "issue_responses": [
                {
                    "issue_id": "ISSUE_001",
                    "status": "not_addressed",
                    "explanation": "保留原文并交由最终复核记录。",
                }
            ],
        }
        responses["evidence_verifier_recheck"] = {
            "topic_id": "topic_001",
            "issue_reviews": [
                {
                    "issue_id": "ISSUE_001",
                    "status": "unresolved",
                    "rationale": "相关表述未发生变化。",
                }
            ],
            "new_issues": [],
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

            self.assertEqual(len(client.calls), 11)
            self.assertEqual(
                bundle.stages["evidence_verifier_recheck"]["issue_reviews"][0][
                    "status"
                ],
                "unresolved",
            )
            self.assertEqual(
                list(bundle.stages),
                [
                    "planner",
                    "comparator",
                    "section_writer",
                    "fulltext_coordinator_initial",
                    "evidence_verifier_initial",
                    "fulltext_coordinator_revision",
                    "evidence_verifier_recheck",
                ],
            )

    def test_verification_revision_and_recheck_use_three_feedback_free_retries(self) -> None:
        workflow = self._load_workflow()
        responses = valid_responses()
        document = deepcopy(
            responses["fulltext_coordinator_initial"]["review_document"]
        )
        valid_issue_output = {
            "topic_id": "topic_001",
            "issues": [
                {
                    "issue_type": "overgeneralization",
                    "section_id": "landscape",
                    "target_text": "现有研究形成三个相互关联的方向。[@paper_001]",
                    "evidence_paper_ids": ["paper_001"],
                    "rationale": "总体判断超过现有证据范围。",
                }
            ],
        }
        invalid_issue_output = deepcopy(valid_issue_output)
        invalid_issue_output["issues"][0]["target_text"] = "不存在的逐字片段"
        responses["evidence_verifier_initial"] = [
            invalid_issue_output,
            invalid_issue_output,
            invalid_issue_output,
            valid_issue_output,
        ]

        valid_revision = {
            "topic_id": "topic_001",
            "revised_review_document": document,
            "issue_responses": [
                {
                    "issue_id": "ISSUE_001",
                    "status": "not_addressed",
                    "explanation": "暂不修改并交由复核记录。",
                }
            ],
        }
        invalid_revision = deepcopy(valid_revision)
        invalid_revision["issue_responses"][0]["issue_id"] = "ISSUE_999"
        responses["fulltext_coordinator_revision"] = [
            invalid_revision,
            invalid_revision,
            invalid_revision,
            valid_revision,
        ]

        valid_recheck = {
            "topic_id": "topic_001",
            "issue_reviews": [
                {
                    "issue_id": "ISSUE_001",
                    "status": "unresolved",
                    "rationale": "原问题仍然存在。",
                }
            ],
            "new_issues": [],
        }
        invalid_recheck = deepcopy(valid_recheck)
        invalid_recheck["issue_reviews"][0]["issue_id"] = "ISSUE_999"
        responses["evidence_verifier_recheck"] = [
            invalid_recheck,
            invalid_recheck,
            invalid_recheck,
            valid_recheck,
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient(responses)
            workflow.run_workflow(
                topic=build_topic(root),
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )

            for agent_name in (
                "evidence_verifier_initial",
                "fulltext_coordinator_revision",
                "evidence_verifier_recheck",
            ):
                calls = [
                    call for call in client.calls if call.agent_name == agent_name
                ]
                self.assertEqual(len(calls), 4)
                for call in calls[1:]:
                    self.assertEqual(call.prompt, calls[0].prompt)
                    self.assertEqual(call.payload, calls[0].payload)
                    self.assertNotIn("上一次输出", call.prompt)

if __name__ == "__main__":
    unittest.main()
