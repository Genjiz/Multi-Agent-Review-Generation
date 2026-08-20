from __future__ import annotations

import importlib
import json
import tempfile
import unittest
from pathlib import Path

from tests.support.fake_llm import ScriptedFakeLlmClient
from tests.support.proposed_fixture import build_topic, valid_responses


BACKEND_SUFFIXES = (
    "deepseek_official__deepseek_reasoner",
    "minimax_official__minimax_m2_7",
    "glm_relay__glm_5",
)
MA_AGENT_ORDER = (
    "planner",
    "comparator",
    "section_writer",
    "fulltext_coordinator",
    "evidence_verifier",
)
MA_EXPECTED_CALLS = (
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


def _contains_key(value: object, target: str) -> bool:
    if isinstance(value, dict):
        return target in value or any(
            _contains_key(item, target) for item in value.values()
        )
    if isinstance(value, list):
        return any(_contains_key(item, target) for item in value)
    return False


def _valid_single_writer_response() -> dict[str, str]:
    return {
        "review_markdown": (
            "# 测试主题综述\n\n"
            + "现有研究形成了可以核查的主题关系。"
            + "综合比较表明不同工作具有互补性。"
            + "后续研究仍需加强跨情境验证。"
            + "[@paper_001; @paper_002; @paper_003]\n"
        ),
    }


class MultiAgentNoHighlightRedesignTests(unittest.TestCase):
    def test_deepseek_ma_a_matches_current_raw_topology_without_highlights(self) -> None:
        workflow = importlib.import_module(
            "methods.generation.baselines."
            "multi_agent_no_highlight__deepseek_official__deepseek_reasoner.workflow"
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient(valid_responses())
            bundle = workflow.run_workflow(
                topic=build_topic(root),
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )

        self.assertEqual(workflow.METHOD_ID, "multi_agent_no_highlight")
        self.assertEqual(workflow.AGENT_ORDER, MA_AGENT_ORDER)
        self.assertFalse(workflow.USES_HIGHLIGHTS)
        self.assertEqual(
            [call.agent_name for call in client.calls],
            list(MA_EXPECTED_CALLS),
        )
        self.assertFalse(hasattr(bundle, "claim_citation"))
        for call in client.calls:
            with self.subTest(agent_name=call.agent_name):
                self.assertFalse(_contains_key(call.payload, "author_highlights"))
                self.assertNotIn("author_highlights", call.prompt)

    def test_all_ma_a_backends_are_current_five_role_units(self) -> None:
        for suffix in BACKEND_SUFFIXES:
            with self.subTest(suffix=suffix):
                workflow = importlib.import_module(
                    "methods.generation.baselines."
                    f"multi_agent_no_highlight__{suffix}.workflow"
                )
                contracts = importlib.import_module(
                    "methods.generation.baselines."
                    f"multi_agent_no_highlight__{suffix}.contracts"
                )
                self.assertEqual(workflow.AGENT_ORDER, MA_AGENT_ORDER)
                self.assertEqual(workflow.CONTENT_RETRY_LIMIT, 3)
                self.assertFalse(workflow.USES_HIGHLIGHTS)
                self.assertIn(
                    "evidence_verifier_initial",
                    contracts._INPUT_MODELS,
                )
                section_schema = contracts.stage_output_json_schema("section_writer")
                self.assertEqual(
                    set(section_schema["properties"]),
                    {"markdown"},
                )
                self.assertNotIn("claims", section_schema.get("$defs", {}))
                section_prompt = (
                    Path(workflow.__file__).resolve().parent
                    / "prompts"
                    / "section_writer.md"
                ).read_text(encoding="utf-8")
                self.assertIn("只输出当前子主题正文", section_prompt)
                self.assertNotIn("claims", section_prompt)


class SingleAgentRedesignTests(unittest.TestCase):
    def test_all_sa_units_have_strict_single_writer_contracts(self) -> None:
        for method_id in (
            "single_agent_no_highlight",
            "single_agent_with_highlight",
        ):
            for suffix in BACKEND_SUFFIXES:
                with self.subTest(method_id=method_id, suffix=suffix):
                    workflow = importlib.import_module(
                        "methods.generation.baselines."
                        f"{method_id}__{suffix}.workflow"
                    )
                    contracts = importlib.import_module(
                        "methods.generation.baselines."
                        f"{method_id}__{suffix}.contracts"
                    )
                    self.assertEqual(workflow.CONTENT_RETRY_LIMIT, 3)
                    self.assertEqual(
                        set(contracts._INPUT_MODELS),
                        {"single_writer"},
                    )
                    self.assertEqual(
                        set(contracts._OUTPUT_MODELS),
                        {"single_writer"},
                    )

    def test_deepseek_sa_variants_differ_only_by_per_paper_highlights(self) -> None:
        payloads: dict[str, dict[str, object]] = {}
        for method_id in (
            "single_agent_no_highlight",
            "single_agent_with_highlight",
        ):
            with self.subTest(method_id=method_id), tempfile.TemporaryDirectory() as temp_dir:
                workflow = importlib.import_module(
                    "methods.generation.baselines."
                    f"{method_id}__deepseek_official__deepseek_reasoner.workflow"
                )
                root = Path(temp_dir)
                client = ScriptedFakeLlmClient(
                    {"single_writer": _valid_single_writer_response()}
                )
                bundle = workflow.run_workflow(
                    topic=build_topic(root),
                    record_id="review_001",
                    client=client,
                    resume_dir=root / "resume",
                )
                self.assertFalse(hasattr(bundle, "claim_citation"))
                self.assertEqual(len(client.calls), 1)
                payloads[method_id] = client.calls[0].payload

        no_highlight = payloads["single_agent_no_highlight"]
        with_highlight = payloads["single_agent_with_highlight"]
        self.assertEqual(set(no_highlight), {"topic_id", "topic_title", "papers"})
        self.assertEqual(set(with_highlight), {"topic_id", "topic_title", "papers"})
        self.assertFalse(_contains_key(no_highlight, "author_highlights"))
        self.assertTrue(_contains_key(with_highlight, "author_highlights"))

        normalized_with_highlight = json.loads(
            json.dumps(with_highlight, ensure_ascii=False)
        )
        for paper in normalized_with_highlight["papers"]:
            paper.pop("author_highlights")
        self.assertEqual(no_highlight, normalized_with_highlight)

    def test_single_writer_does_not_retry_for_short_or_unknown_citations(self) -> None:
        workflow = importlib.import_module(
            "methods.generation.baselines."
            "single_agent_no_highlight__deepseek_official__deepseek_reasoner.workflow"
        )
        low_quality = {"review_markdown": "# 短文\n\n[@missing_id; @1]"}
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient({"single_writer": low_quality})
            bundle = workflow.run_workflow(
                topic=build_topic(root),
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )

        self.assertEqual(len(client.calls), 1)
        self.assertEqual(bundle.review_markdown, low_quality["review_markdown"])
        self.assertEqual(bundle.citation_map, {"citations": []})

    def test_single_writer_retries_three_times_for_missing_essential_markdown(self) -> None:
        workflow = importlib.import_module(
            "methods.generation.baselines."
            "single_agent_no_highlight__deepseek_official__deepseek_reasoner.workflow"
        )
        invalid = {"unexpected": "missing review_markdown"}
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient(
                {
                    "single_writer": [
                        invalid,
                        invalid,
                        invalid,
                        _valid_single_writer_response(),
                    ]
                }
            )
            workflow.run_workflow(
                topic=build_topic(root),
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )

        self.assertEqual(len(client.calls), 4)
        for call in client.calls[1:]:
            self.assertEqual(client.calls[0].prompt, call.prompt)
            self.assertEqual(client.calls[0].payload, call.payload)

    def test_single_writer_retries_model_response_error_three_times(self) -> None:
        unit_package = (
            "methods.generation.baselines."
            "single_agent_no_highlight__deepseek_official__deepseek_reasoner"
        )
        workflow = importlib.import_module(f"{unit_package}.workflow")
        model_response_error = importlib.import_module(
            f"{unit_package}.llm_client"
        ).ModelResponseError
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient(
                {
                    "single_writer": [
                        model_response_error("模型响应不包含有效 JSON 对象"),
                        model_response_error("模型响应不包含有效 JSON 对象"),
                        model_response_error("模型响应不包含有效 JSON 对象"),
                        _valid_single_writer_response(),
                    ]
                }
            )
            workflow.run_workflow(
                topic=build_topic(root),
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )

        self.assertEqual(len(client.calls), 4)
        for call in client.calls[1:]:
            self.assertEqual(client.calls[0].prompt, call.prompt)
            self.assertEqual(client.calls[0].payload, call.payload)

    def test_single_writer_checkpoint_can_resume_without_model_call(self) -> None:
        workflow = importlib.import_module(
            "methods.generation.baselines."
            "single_agent_no_highlight__deepseek_official__deepseek_reasoner.workflow"
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            topic = build_topic(root)
            resume_dir = root / "resume"
            first_client = ScriptedFakeLlmClient(
                {"single_writer": _valid_single_writer_response()}
            )
            first_bundle = workflow.run_workflow(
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
            checkpoint_exists = (
                resume_dir / "checkpoints" / "single_writer.json"
            ).is_file()

        self.assertEqual(first_bundle.review_markdown, second_bundle.review_markdown)
        self.assertEqual(second_client.calls, [])
        self.assertTrue(checkpoint_exists)


class BaselineEntrypointTests(unittest.TestCase):
    def test_all_nine_baseline_entries_commit_review_and_citation_map(self) -> None:
        for method_id in (
            "multi_agent_no_highlight",
            "single_agent_no_highlight",
            "single_agent_with_highlight",
        ):
            for suffix in BACKEND_SUFFIXES:
                unit_id = f"{method_id}__{suffix}"
                with self.subTest(unit_id=unit_id), tempfile.TemporaryDirectory() as temp_dir:
                    project_root = Path(temp_dir)
                    topic = build_topic(project_root)
                    topics_root = project_root / "data" / "topics"
                    (topics_root / "index.json").write_text(
                        json.dumps(
                            {
                                "schema_version": 1,
                                "topics": {
                                    topic.topic_id: {
                                        "directory": topic.directory.name,
                                        "title": topic.title,
                                    }
                                },
                            },
                            ensure_ascii=False,
                        ),
                        encoding="utf-8",
                    )
                    responses = (
                        valid_responses()
                        if method_id == "multi_agent_no_highlight"
                        else {"single_writer": _valid_single_writer_response()}
                    )
                    client = ScriptedFakeLlmClient(responses)
                    run_module = importlib.import_module(
                        f"methods.generation.baselines.{unit_id}.run"
                    )

                    outcome = run_module.execute(
                        project_root=project_root,
                        topic_id=topic.topic_id,
                        record_id="review_001",
                        client=client,
                    )

                    record = json.loads(outcome.record_path.read_text(encoding="utf-8"))
                    self.assertEqual(outcome.status, "completed")
                    self.assertEqual(
                        set(record["artifacts"]),
                        {"review", "citation_map"},
                    )
                    result_root = outcome.record_path.parents[1]
                    self.assertFalse(
                        (
                            result_root
                            / "artifacts"
                            / "review_001__claim_citation.json"
                        ).exists()
                    )


if __name__ == "__main__":
    unittest.main()
