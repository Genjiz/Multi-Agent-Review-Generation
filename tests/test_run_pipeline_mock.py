from __future__ import annotations

import json
import os
import unittest
from importlib.util import find_spec
from pathlib import Path

from review_pipeline.orchestrator import run_pipeline as package_run_pipeline
from scripts.run_pipeline import (
    _load_dotenv_if_exists,
    _normalize_comparison_matrix_payload,
    _normalize_outline_payload,
    _normalize_section_writer_payload,
    _parse_dotenv_lines,
    run_pipeline,
)


class TestRunPipelineMock(unittest.TestCase):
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
        config_path = root / "configs" / "run.yaml"
        result = run_pipeline(config_path=config_path, use_mock=True)

        run_dir = Path(result["run_dir"])
        self.assertTrue(run_dir.exists())
        run_dir_posix = run_dir.as_posix()
        self.assertIn("/runs/_mock/", run_dir_posix)
        self.assertTrue(result["run_id"].endswith("__mock"))

        artifact_paths = result["artifacts"]
        for key, value in artifact_paths.items():
            self.assertTrue(Path(value).exists(), msg=f"{key} missing: {value}")

        claim_citation_path = Path(artifact_paths["claim_citation"])
        claim_data = json.loads(claim_citation_path.read_text(encoding="utf-8"))
        self.assertIn("highlight_strategy", claim_data)
        self.assertEqual(claim_data["highlight_strategy"]["strategy_id"], "hs_rb_paw_v1")

        logs_dir = run_dir / "logs"
        request_logs = sorted(logs_dir.glob("*_request.txt"))
        response_logs = sorted(logs_dir.glob("*_response_raw.txt"))
        self.assertEqual(len(request_logs), 5)
        self.assertEqual(len(response_logs), 5)
        self.assertEqual(
            [path.name for path in request_logs],
            [
                "001_planner_request.txt",
                "002_comparator_request.txt",
                "003_section_writer_request.txt",
                "004_intro_conclusion_writer_request.txt",
                "005_auditor_request.txt",
            ],
        )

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

    def test_normalize_comparison_matrix_payload_dedupes_lists(self) -> None:
        payload = {
            "dimensions": ["method_core", "evidence_strength", "method_core"],
            "items": [
                {
                    "supporting_paper_ids": ["p1", "p1", "p2"],
                }
            ],
            "claim_bank": [{"source_paper_ids": ["p3", "p3", "p4"]}],
        }
        out = _normalize_comparison_matrix_payload(payload)
        self.assertEqual(out["dimensions"], ["method_core", "evidence_strength"])
        self.assertEqual(out["items"][0]["supporting_paper_ids"], ["p1", "p2"])
        self.assertEqual(out["claim_bank"][0]["source_paper_ids"], ["p3", "p4"])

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
