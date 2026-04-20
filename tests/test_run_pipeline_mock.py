from __future__ import annotations

import json
import os
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

from review_pipeline.orchestrator import run_pipeline as package_run_pipeline
from review_pipeline.validation.reference_consistency import extract_ids_from_text
from review_pipeline.validation.claim_citation import normalize_claim_payload
from scripts.run_pipeline import (
    _load_dotenv_if_exists,
    _normalize_comparison_matrix_payload,
    _normalize_outline_payload,
    _normalize_section_writer_payload,
    _parse_dotenv_lines,
    run_pipeline,
)
from tests.highlight_runtime_test_helper import cleanup_highlight_runtime_fixture, create_highlight_runtime_fixture


class TestRunPipelineMock(unittest.TestCase):
    def test_main_accepts_llm_profile_and_run_id_override(self) -> None:
        from review_pipeline.orchestrator import main as package_main

        root = Path(__file__).resolve().parents[1]
        fixture = create_highlight_runtime_fixture(root, name="test_run_pipeline_override")
        self.addCleanup(lambda: cleanup_highlight_runtime_fixture(fixture))

        result = package_main(
            [
                "--run-config",
                str(fixture.config_path),
                "--llm-profile",
                "glm",
                "--run-id",
                "exp__glm__ma_a__run01",
                "--mock",
            ]
        )

        self.assertIn("exp__glm__ma_a__run01", str(result["run_dir"]))
        manifest = json.loads(Path(result["artifacts"]["manifest"]).read_text(encoding="utf-8"))
        self.assertIn("exp__glm__ma_a__run01", str(manifest["project"]["run_id"]))
        self.assertEqual(manifest["runtime"]["llm"]["profile"], "glm")

    def test_mock_pipeline_with_llm_profile_does_not_require_profile_env(self) -> None:
        root = Path(__file__).resolve().parents[1]
        fixture = create_highlight_runtime_fixture(root, name="test_run_pipeline_profile_mock")
        self.addCleanup(lambda: cleanup_highlight_runtime_fixture(fixture))

        with patch("review_pipeline.agents.runtime.load_dotenv_if_exists", return_value=None):
            with patch.dict("os.environ", {}, clear=True):
                result = run_pipeline(
                    config_path=fixture.config_path,
                    use_mock=True,
                    llm_profile="glm",
                    run_id="exp__glm__ma_a__run02",
                )

        self.assertIn("exp__glm__ma_a__run02", result["run_id"])

    def test_package_cli_entrypoint_module_exists(self) -> None:
        self.assertIsNotNone(find_spec("review_pipeline.__main__"))

    def test_script_wrapper_reexports_package_run_pipeline(self) -> None:
        self.assertIs(run_pipeline, package_run_pipeline)

    def test_parse_dotenv_lines(self) -> None:
        text = """
        # comment
        A=1
        export B="two"
        C='three'
        """
        data = _parse_dotenv_lines(text)
        self.assertEqual(data["A"], "1")
        self.assertEqual(data["B"], "two")
        self.assertEqual(data["C"], "three")

    def test_load_dotenv_preserves_existing_env(self) -> None:
        root = Path(__file__).resolve().parents[1]
        dotenv = root / "runs" / "tmp_test.env"
        dotenv.write_text("KEEP_KEY=from_file\nNEW_KEY=from_file\n", encoding="utf-8")
        try:
            os.environ["KEEP_KEY"] = "from_system"
            _load_dotenv_if_exists(dotenv)
            self.assertEqual(os.environ.get("KEEP_KEY"), "from_system")
            self.assertEqual(os.environ.get("NEW_KEY"), "from_file")
        finally:
            dotenv.unlink(missing_ok=True)
            os.environ.pop("KEEP_KEY", None)
            os.environ.pop("NEW_KEY", None)

    def test_mock_pipeline_generates_artifacts(self) -> None:
        root = Path(__file__).resolve().parents[1]
        fixture = create_highlight_runtime_fixture(root, name="test_run_pipeline_mock")
        self.addCleanup(lambda: cleanup_highlight_runtime_fixture(fixture))
        result = run_pipeline(config_path=fixture.config_path, use_mock=True)

        run_dir = Path(result["run_dir"])
        self.assertTrue(run_dir.exists())
        run_dir_posix = run_dir.as_posix()
        self.assertIn("/runs/tmp/mock/topics/topic_001/multi_agent/", run_dir_posix)
        self.assertTrue(result["run_id"].endswith("__mock"))

        artifact_paths = result["artifacts"]
        for key, value in artifact_paths.items():
            self.assertTrue(Path(value).exists(), msg=f"{key} missing: {value}")

        self.assertTrue(artifact_paths["planner_outline"].endswith("/01_planner/outline_v1.json"))
        self.assertTrue(artifact_paths["comparison_matrix"].endswith("/02_comparator/comparison_matrix_v1.json"))
        self.assertTrue(artifact_paths["section_draft"].endswith("/03_sections/section_draft_v1.json"))
        self.assertTrue(artifact_paths["intro_conclusion_draft"].endswith("/04_intro_conclusion/intro_conclusion_draft_v1.json"))
        self.assertTrue(
            artifact_paths["review_structured_draft"].endswith("/04_intro_conclusion/review_structured_draft_v1.md")
        )
        self.assertTrue(artifact_paths["review_editor_draft"].endswith("/05_review_editor/review_editor_draft_v1.json"))
        self.assertTrue(artifact_paths["final_review"].endswith("/final/review_final.md"))
        self.assertTrue(artifact_paths["claim_citation"].endswith("/final/claim_citation_final.json"))
        self.assertTrue(artifact_paths["audit_summary"].endswith("/final/audit_summary.json"))
        self.assertIn("manifest", artifact_paths)
        manifest_path = Path(artifact_paths["manifest"])
        self.assertEqual(manifest_path, (run_dir / "manifest.json").resolve())
        self.assertTrue(manifest_path.exists())
        self.assertTrue((run_dir / "00_prepare" / "reference_registry_v1.json").exists())
        self.assertTrue((run_dir / "manifest.json").exists())
        self.assertTrue((run_dir / "final" / "reference_registry_final.json").exists())

        structured_review_text = Path(artifact_paths["review_structured_draft"]).read_text(encoding="utf-8")
        review_text = Path(artifact_paths["final_review"]).read_text(encoding="utf-8")
        self.assertTrue(review_text.startswith("# "))
        self.assertIn("## 引言\n", review_text)
        self.assertIn("## 比较分析\n", review_text)
        self.assertIn("## 结论\n", review_text)
        self.assertEqual(review_text.count("## 引言\n"), 1)
        self.assertEqual(review_text.count("## 结论\n"), 1)
        self.assertNotIn("## Comparison\n", review_text)
        self.assertIn("## 参考文献\n", review_text)
        self.assertIn("[1]", review_text)
        self.assertNotIn("@paper_", review_text)
        self.assertIn("@paper_", structured_review_text)

        section_draft_path = Path(artifact_paths["section_draft"])
        section_draft = json.loads(section_draft_path.read_text(encoding="utf-8"))

        planner_outline_path = Path(artifact_paths["planner_outline"])
        planner_outline = json.loads(planner_outline_path.read_text(encoding="utf-8"))
        self.assertEqual(
            planner_outline["constraints"]["required_body_sections"],
            ["比较分析", "研究空白", "未来方向"],
        )
        self.assertNotIn("required_sections", planner_outline["constraints"])
        self.assertEqual([section["title"] for section in planner_outline["sections"]], ["比较分析"])

        review_editor_path = Path(artifact_paths["review_editor_draft"])
        review_editor_data = json.loads(review_editor_path.read_text(encoding="utf-8"))
        self.assertIn("edited_review_markdown", review_editor_data)
        self.assertIn("edit_notes", review_editor_data)

        claim_citation_path = Path(artifact_paths["claim_citation"])
        claim_data = json.loads(claim_citation_path.read_text(encoding="utf-8"))
        self.assertNotIn("claim_citation", section_draft)
        self.assertIn("highlight_strategy", claim_data)
        self.assertEqual(claim_data["highlight_strategy"]["strategy_id"], result["strategy_id"])

        comparison_matrix_path = Path(artifact_paths["comparison_matrix"])
        comparison_matrix = json.loads(comparison_matrix_path.read_text(encoding="utf-8"))
        self.assertIn("section_matrices", comparison_matrix)
        self.assertNotIn("items", comparison_matrix)
        self.assertEqual(comparison_matrix["section_matrices"][0]["section_id"], "sec_1")

        reference_registry_path = Path(artifact_paths["reference_registry"])
        reference_registry = json.loads(reference_registry_path.read_text(encoding="utf-8"))
        valid_ids = set(reference_registry["entries"].keys())
        used_ids, unknown_ids = extract_ids_from_text(review_text, valid_ids, reference_registry=reference_registry)
        self.assertFalse(unknown_ids)
        self.assertTrue(used_ids)

        logs_dir = run_dir / "logs"
        request_logs = sorted(logs_dir.glob("*_request.txt"))
        response_logs = sorted(logs_dir.glob("*_response_raw.txt"))
        self.assertEqual(len(request_logs), 6)
        self.assertEqual(len(response_logs), 6)
        self.assertEqual(
            [path.name for path in request_logs],
            [
                "001_planner_request.txt",
                "002_comparator_request.txt",
                "003_section_writer_request.txt",
                "004_intro_conclusion_writer_request.txt",
                "005_review_editor_request.txt",
                "006_auditor_request.txt",
            ],
        )

    def test_mock_pipeline_passes_final_claim_citation_to_downstream_agents(self) -> None:
        root = Path(__file__).resolve().parents[1]
        fixture = create_highlight_runtime_fixture(root, name="test_run_pipeline_mock_downstream")
        self.addCleanup(lambda: cleanup_highlight_runtime_fixture(fixture))

        result = run_pipeline(config_path=fixture.config_path, use_mock=True)

        claim_citation_path = Path(result["artifacts"]["claim_citation"])
        claim_data = json.loads(claim_citation_path.read_text(encoding="utf-8"))
        intro_conclusion_path = Path(result["artifacts"]["intro_conclusion_draft"])
        self.assertTrue(intro_conclusion_path.exists())
        self.assertGreaterEqual(len(claim_data["claims"]), 1)
        self.assertEqual(len(normalize_claim_payload(claim_data)[1]), len(claim_data["claims"]))

    def test_mock_pipeline_supports_runtime_no_highlight_override(self) -> None:
        root = Path(__file__).resolve().parents[1]
        fixture = create_highlight_runtime_fixture(root, name="test_run_pipeline_mock_none")
        self.addCleanup(lambda: cleanup_highlight_runtime_fixture(fixture))

        config_text = fixture.config_path.read_text(encoding="utf-8")
        experiment_block = (
            "experiment:\n"
            "  highlight_strategy:\n"
            "    strategy_id: hs_r1_test_run_pipeline_mock_none\n"
            "    representation: r1\n"
            "    source: author_highlights\n"
            "    injection_mode: planner_and_section_writer\n"
            "    notes: test fixture for r1 + planner_and_section_writer.\n"
        )
        fixture.config_path.write_text(config_text.replace(experiment_block, ""), encoding="utf-8")

        result = run_pipeline(
            config_path=fixture.config_path,
            use_mock=True,
            highlight_representation_override="none",
            highlight_injection_mode_override="none",
        )

        manifest_path = Path(result["artifacts"]["manifest"])
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(result["strategy_id"], "hs_none_none_v1")
        self.assertEqual(manifest["experiment"]["highlight_strategy"]["representation"], "none")
        self.assertEqual(manifest["experiment"]["highlight_strategy"]["injection_mode"], "none")

    def test_normalize_outline_payload_only_dedupes_paper_ids(self) -> None:
        payload = {
            "coverage_plan": [
                {
                    "section_id": "sec_1",
                    "paper_ids": ["p1", "p2", "p1", " p2 ", "p3"],
                }
            ]
        }
        out = _normalize_outline_payload(payload)
        item = out["coverage_plan"][0]
        self.assertEqual(item["paper_ids"], ["p1", "p2", "p3"])

    def test_normalize_comparison_matrix_payload_groups_flat_lists_by_section(self) -> None:
        payload = {
            "dimensions": ["method_core", "evidence_strength", "method_core"],
            "items": [
                {
                    "section_id": "sec_1",
                    "supporting_paper_ids": ["p1", "p1", "p2"],
                }
            ],
            "claim_bank": [{"section_id": "sec_1", "source_paper_ids": ["p3", "p3", "p4"]}],
        }
        out = _normalize_comparison_matrix_payload(payload)
        self.assertEqual(out["section_matrices"][0]["dimensions"], ["method_core", "evidence_strength"])
        self.assertEqual(out["section_matrices"][0]["items"][0]["supporting_paper_ids"], ["p1", "p2"])
        self.assertEqual(out["section_matrices"][0]["claim_bank"][0]["source_paper_ids"], ["p3", "p4"])
        self.assertNotIn("section_id", out["section_matrices"][0]["items"][0])
        self.assertNotIn("section_id", out["section_matrices"][0]["claim_bank"][0])

    def test_normalize_section_writer_payload_dedupes_claim_citations(self) -> None:
        payload = {
            "section_drafts": [{"used_paper_ids": ["p1", "p2", "p1"]}],
            "claim_citation": {
                "claims": [
                    {
                        "claim_id": "c1",
                        "cited_paper_ids": ["p9", "p9", "p8"],
                    }
                ]
            },
        }
        out = _normalize_section_writer_payload(payload)
        self.assertEqual(out["section_drafts"][0]["used_paper_ids"], ["p1", "p2"])
        self.assertEqual(out["claim_citation"]["claims"][0]["cited_paper_ids"], ["p9", "p8"])


if __name__ == "__main__":
    unittest.main()
