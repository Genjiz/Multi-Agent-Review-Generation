from __future__ import annotations

import importlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from tests.support.fake_llm import ScriptedFakeLlmClient
from tests.support.proposed_fixture import (
    build_topic,
    valid_responses,
)


BACKENDS = {
    "deepseek_official__deepseek_reasoner": (
        "DEEPSEEK_OFFICIAL",
        "DEEPSEEK_REASONER",
    ),
    "minimax_official__minimax_m2_7": ("MINIMAX_OFFICIAL", "MINIMAX_M2_7"),
    "glm_relay__glm_5": ("GLM_RELAY", "GLM_5"),
}
METHODS = {
    "baselines": {
        "multi_agent_no_highlight": ("multi_agent", False, 5),
        "single_agent_no_highlight": ("single_agent", False, 1),
        "single_agent_with_highlight": ("single_agent", True, 1),
    },
}
EXTRA_UNITS = (
    (
        "proposed",
        "highlight_aware_multi_agent__deepseek_official__deepseek_reasoner",
        "highlight_aware_multi_agent",
        ("multi_agent", True, 5),
        BACKENDS["deepseek_official__deepseek_reasoner"],
    ),
    (
        "proposed",
        "controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner",
        "controlled_highlight_multi_agent",
        ("multi_agent", True, 5),
        BACKENDS["deepseek_official__deepseek_reasoner"],
    ),
)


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
    yield from EXTRA_UNITS


class FormalGenerationUnitTests(unittest.TestCase):
    def test_deepseek_reasoner_compatibility_variable_uses_v4_flash(self) -> None:
        project_root = Path(__file__).resolve().parents[2]
        values = {}
        for raw_line in (project_root / ".env.example").read_text(
            encoding="utf-8"
        ).splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            values[name.strip()] = value.strip()

        self.assertEqual(
            values["LLM_DEEPSEEK_OFFICIAL_DEEPSEEK_REASONER_MODEL"],
            "deepseek-v4-flash",
        )

    def test_all_eleven_units_have_fixed_identity_entrypoint_and_local_client(self) -> None:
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

    def test_all_units_run_from_papers_without_parallel_topic_artifacts(self) -> None:
        single_response = {
            "single_writer": {
                "review_markdown": "# 单智能体综述\n\n" + "正文分析。" * 15 + "[@paper_001]\n",
            }
        }
        for category, unit_id, _method_id, behavior, _environment_ids in formal_units():
            with self.subTest(unit_id=unit_id), tempfile.TemporaryDirectory() as temp_dir:
                root = Path(temp_dir)
                topic = build_topic(root)
                workflow = importlib.import_module(
                    f"methods.generation.{category}.{unit_id}.workflow"
                )
                if behavior[0] == "multi_agent":
                    responses = valid_responses()
                else:
                    responses = single_response

                bundle = workflow.run_workflow(
                    topic=topic,
                    record_id="review_001",
                    client=ScriptedFakeLlmClient(responses),
                    resume_dir=root / "resume",
                )

                self.assertTrue(bundle.review_markdown.strip())
                self.assertFalse(hasattr(bundle, "reference_registry"))
                self.assertFalse((topic.directory / "reference_registry.json").exists())
                self.assertFalse((topic.directory / "topic_manifest.json").exists())
                self.assertFalse((topic.directory / "highlight_representations").exists())

    def test_active_units_do_not_describe_registry_or_r1_inputs(self) -> None:
        project_root = Path(__file__).resolve().parents[2]
        forbidden_terms = ("reference_registry", "参考文献注册表", "r1_author_highlights", "R1")
        for category, unit_id, _method_id, _behavior, _environment_ids in formal_units():
            unit_root = project_root / "methods" / "generation" / category / unit_id
            for path in (*unit_root.glob("*.py"), *unit_root.glob("prompts/*.md")):
                content = path.read_text(encoding="utf-8")
                for term in forbidden_terms:
                    with self.subTest(path=path, term=term):
                        self.assertNotIn(term, content)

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
        self.assertEqual(len(client.calls), 9)
        for call in client.calls:
            self.assertNotIn(
                "author_highlights",
                str(call.payload),
            )

    def test_deepseek_single_agent_variants_differ_only_in_author_highlights_input(self) -> None:
        response = {
            "single_writer": {
                "review_markdown": "# 单智能体综述\n\n" + "正文分析。" * 15 + "[@paper_001]\n",
            }
        }
        payloads: dict[str, dict[str, object]] = {}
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
                payloads[method_id] = client.calls[0].payload
                self.assertEqual(
                    "author_highlights" in str(client.calls[0].payload),
                    expected_highlights,
                )
                self.assertNotIn("highlight_payload", client.calls[0].payload)
                self.assertNotIn("reference_registry", client.calls[0].payload)

    def test_single_agent_keeps_short_or_uncited_output_for_evaluation(self) -> None:
        workflow = importlib.import_module(
            "methods.generation.baselines."
            "single_agent_no_highlight__deepseek_official__deepseek_reasoner.workflow"
        )
        low_quality_outputs = (
            "# 过短\n\n[@paper_001]",
            "# 综述\n\n" + "正文分析。" * 15,
        )
        for review_markdown in low_quality_outputs:
            with self.subTest(review_markdown=review_markdown), tempfile.TemporaryDirectory() as temp_dir:
                root = Path(temp_dir)
                low_quality = {"review_markdown": review_markdown}
                client = ScriptedFakeLlmClient({"single_writer": low_quality})
                bundle = workflow.run_workflow(
                    topic=build_topic(root),
                    record_id="review_001",
                    client=client,
                    resume_dir=root / "resume",
                )
                self.assertEqual(bundle.review_markdown, review_markdown)
                self.assertEqual(len(client.calls), 1)

    def test_minimax_and_glm_keep_independent_request_clients(self) -> None:
        for package, config_class_name, client_class_name, model in (
            (
                "methods.generation.baselines.multi_agent_no_highlight__minimax_official__minimax_m2_7",
                "MiniMaxConfig",
                "MiniMaxJsonClient",
                "MiniMax-M2.7",
            ),
            (
                "methods.generation.baselines.multi_agent_no_highlight__glm_relay__glm_5",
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
