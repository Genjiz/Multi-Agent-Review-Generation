from __future__ import annotations

import importlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from tests.support.fake_llm import ScriptedFakeLlmClient
from tests.support.proposed_fixture import build_topic, valid_responses


BACKENDS = {
    "deepseek_official__deepseek_reasoner": (
        "DEEPSEEK_OFFICIAL",
        "DEEPSEEK_REASONER",
    ),
    "minimax_official__minimax_m2_7": ("MINIMAX_OFFICIAL", "MINIMAX_M2_7"),
    "glm_relay__glm_5": ("GLM_RELAY", "GLM_5"),
}
METHODS = {
    "proposed": {
        "highlight_aware_multi_agent": ("multi_agent", True, 5),
    },
    "baselines": {
        "multi_agent_no_highlight": ("multi_agent", False, 5),
        "single_agent_no_highlight": ("single_agent", False, 1),
        "single_agent_with_highlight": ("single_agent", True, 1),
    },
}


def formal_units():
    for category, methods in METHODS.items():
        for method_id, behavior in methods.items():
            for backend_model, environment_ids in BACKENDS.items():
                yield (
                    category,
                    f"{method_id}__{backend_model}",
                    method_id,
                    behavior,
                    environment_ids,
                )


class FormalGenerationUnitTests(unittest.TestCase):
    def test_all_twelve_units_have_fixed_identity_entrypoint_and_local_client(self) -> None:
        project_root = Path(__file__).resolve().parents[2]
        for category, unit_id, method_id, behavior, environment_ids in formal_units():
            with self.subTest(unit_id=unit_id):
                unit_root = project_root / "methods" / "generation" / category / unit_id
                for filename in ("__init__.py", "run.py", "config.py", "llm_client.py", "workflow.py"):
                    self.assertTrue((unit_root / filename).is_file(), f"缺少 {unit_id}/{filename}")
                package = f"methods.generation.{category}.{unit_id}"
                run_module = importlib.import_module(f"{package}.run")
                workflow_module = importlib.import_module(f"{package}.workflow")
                config_source = (unit_root / "config.py").read_text(encoding="utf-8")
                backend_id, model_id = environment_ids
                self.assertEqual(run_module.GENERATION_TYPE, category)
                self.assertEqual(run_module.GENERATION_UNIT_ID, unit_id)
                self.assertEqual(workflow_module.METHOD_ID, method_id)
                self.assertEqual(
                    (workflow_module.METHOD_KIND, workflow_module.USES_HIGHLIGHTS, len(workflow_module.AGENT_ORDER)),
                    behavior,
                )
                self.assertIn(f"LLM_{backend_id}_BASE_URL", config_source)
                self.assertIn(f"LLM_{backend_id}_{model_id}_MODEL", config_source)
                for other_backend_id, _other_model_id in BACKENDS.values():
                    if other_backend_id != backend_id:
                        self.assertNotIn(f"LLM_{other_backend_id}_", config_source)

    def test_deepseek_multi_agent_baseline_never_injects_highlights(self) -> None:
        package = (
            "methods.generation.baselines."
            "multi_agent_no_highlight__deepseek_official__deepseek_reasoner.workflow"
        )
        workflow = importlib.import_module(package)
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            client = ScriptedFakeLlmClient(valid_responses())
            workflow.run_workflow(
                topic=build_topic(root),
                record_id="review_001",
                client=client,
                resume_dir=root / "resume",
            )
        self.assertEqual(len(client.calls), 5)
        for call in client.calls:
            self.assertNotIn("highlight_payload", call.payload)

    def test_deepseek_single_agent_variants_differ_only_in_r1_input(self) -> None:
        response = {
            "single_writer": {
                "topic_id": "topic_001",
                "review_markdown": "# 单智能体综述\n\n" + "正文分析。" * 15 + "[@paper_001]\n",
                "claim_citation": {
                    "claims": [
                        {
                            "claim_id": "claim_001",
                            "claim_text": "正文。",
                            "cited_paper_ids": ["paper_001"],
                        }
                    ]
                },
            }
        }
        for method_id, expected_highlights in (
            ("single_agent_no_highlight", False),
            ("single_agent_with_highlight", True),
        ):
            with self.subTest(method_id=method_id), tempfile.TemporaryDirectory() as temp_dir:
                workflow = importlib.import_module(
                    "methods.generation.baselines."
                    f"{method_id}__deepseek_official__deepseek_reasoner.workflow"
                )
                root = Path(temp_dir)
                client = ScriptedFakeLlmClient(response)
                bundle = workflow.run_workflow(
                    topic=build_topic(root),
                    record_id="review_001",
                    client=client,
                    resume_dir=root / "resume",
                )
                self.assertTrue(bundle.review_markdown.strip())
                self.assertEqual(len(client.calls), 1)
                self.assertEqual("highlight_payload" in client.calls[0].payload, expected_highlights)

    def test_multi_agent_rejects_too_short_final_review(self) -> None:
        workflow = importlib.import_module(
            "methods.generation.baselines."
            "multi_agent_no_highlight__deepseek_official__deepseek_reasoner.workflow"
        )
        responses = valid_responses()
        responses["review_editor"]["edited_review_markdown"] = "# 过短\n\n[@paper_001]"
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            with self.assertRaisesRegex(ValueError, "过短"):
                workflow.run_workflow(
                    topic=build_topic(root),
                    record_id="review_001",
                    client=ScriptedFakeLlmClient(responses),
                    resume_dir=root / "resume",
                )

    def test_single_agent_rejects_short_empty_claim_or_uncited_output(self) -> None:
        workflow = importlib.import_module(
            "methods.generation.baselines."
            "single_agent_no_highlight__deepseek_official__deepseek_reasoner.workflow"
        )
        valid_claim = {
            "claim_id": "claim_001",
            "claim_text": "正文分析。",
            "cited_paper_ids": ["paper_001"],
        }
        invalid_outputs = (
            (
                "过短",
                "# 过短\n\n[@paper_001]",
                {"claims": [valid_claim]},
            ),
            (
                "主张过少",
                "# 综述\n\n" + "正文分析。" * 15 + "[@paper_001]",
                {"claims": []},
            ),
            (
                "引用",
                "# 综述\n\n" + "正文分析。" * 15,
                {"claims": [valid_claim]},
            ),
        )
        for expected_error, review_markdown, claim_citation in invalid_outputs:
            with self.subTest(expected_error=expected_error), tempfile.TemporaryDirectory() as temp_dir:
                root = Path(temp_dir)
                response = {
                    "single_writer": {
                        "topic_id": "topic_001",
                        "review_markdown": review_markdown,
                        "claim_citation": claim_citation,
                    }
                }
                with self.assertRaisesRegex(ValueError, expected_error):
                    workflow.run_workflow(
                        topic=build_topic(root),
                        record_id="review_001",
                        client=ScriptedFakeLlmClient(response),
                        resume_dir=root / "resume",
                    )

    def test_minimax_and_glm_keep_independent_request_clients(self) -> None:
        for package, config_class_name, client_class_name, model in (
            (
                "methods.generation.proposed.highlight_aware_multi_agent__minimax_official__minimax_m2_7",
                "MiniMaxConfig",
                "MiniMaxJsonClient",
                "MiniMax-M2.7",
            ),
            (
                "methods.generation.proposed.highlight_aware_multi_agent__glm_relay__glm_5",
                "GLMConfig",
                "GLMJsonClient",
                "glm-5",
            ),
        ):
            with self.subTest(package=package):
                config_module = importlib.import_module(f"{package}.config")
                client_module = importlib.import_module(f"{package}.llm_client")
                requests: list[dict[str, object]] = []

                def requester(request: dict[str, object]):
                    requests.append(request)
                    return SimpleNamespace(
                        choices=[
                            SimpleNamespace(
                                message=SimpleNamespace(content='{"ok":true}')
                            )
                        ]
                    )

                config = getattr(config_module, config_class_name)(
                    base_url="https://fixture.invalid",
                    api_key="fixture-secret",
                    api_style="openai",
                    model=model,
                )
                client = getattr(client_module, client_class_name)(
                    config,
                    requester=requester,
                    sleep=lambda _seconds: None,
                )
                self.assertEqual(
                    client.invoke(agent_name="planner", prompt="p", payload={}),
                    {"ok": True},
                )
                self.assertEqual(requests[0]["model"], model)


if __name__ == "__main__":
    unittest.main()
