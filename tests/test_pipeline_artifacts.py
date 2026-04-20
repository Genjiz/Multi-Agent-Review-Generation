from __future__ import annotations

import json
import unittest
from pathlib import Path

from review_pipeline.artifacts import resolve_run_output, save_json, save_markdown
from review_pipeline.run_layout import build_run_layout


class TestPipelineArtifacts(unittest.TestCase):
    def test_run_layout_builds_manifest_path(self) -> None:
        run_dir = Path("C:/tmp/example_run")
        layout = build_run_layout(run_dir, outputs_cfg={})

        self.assertEqual(layout.manifest, (run_dir / "manifest.json").resolve())

    def test_run_layout_builds_versioned_agent_paths(self) -> None:
        run_dir = Path("C:/tmp/example_run")
        layout = build_run_layout(run_dir, outputs_cfg={})

        self.assertEqual(layout.prepare_reference_registry, (run_dir / "00_prepare" / "reference_registry_v1.json").resolve())
        self.assertEqual(layout.planner_outline, (run_dir / "01_planner" / "outline_v1.json").resolve())
        self.assertEqual(layout.comparison_matrix, (run_dir / "02_comparator" / "comparison_matrix_v1.json").resolve())
        self.assertEqual(layout.section_draft, (run_dir / "03_sections" / "section_draft_v1.json").resolve())
        self.assertEqual(
            layout.intro_conclusion_draft,
            (run_dir / "04_intro_conclusion" / "intro_conclusion_draft_v1.json").resolve(),
        )
        self.assertEqual(
            layout.review_structured_draft,
            (run_dir / "04_intro_conclusion" / "review_structured_draft_v1.md").resolve(),
        )
        self.assertEqual(layout.review_editor_draft, (run_dir / "05_review_editor" / "review_editor_draft_v1.json").resolve())
        self.assertEqual(layout.auditor_report, (run_dir / "06_auditor" / "auditor_report_v1.json").resolve())
        self.assertEqual(layout.final_review, (run_dir / "final" / "review_final.md").resolve())
        self.assertEqual(layout.claim_citation, (run_dir / "final" / "claim_citation_final.json").resolve())
        self.assertEqual(layout.reference_registry, (run_dir / "final" / "reference_registry_final.json").resolve())
        self.assertEqual(layout.audit_summary, (run_dir / "final" / "audit_summary.json").resolve())

    def test_resolve_run_output_supports_relative_and_absolute_paths(self) -> None:
        run_dir = Path("C:/tmp/example_run")
        self.assertEqual(resolve_run_output(run_dir, "final/review.md"), (run_dir / "final/review.md").resolve())
        absolute = Path("C:/tmp/example_output.json").resolve()
        self.assertEqual(resolve_run_output(run_dir, str(absolute)), absolute)

    def test_save_json_creates_parent_and_writes_utf8(self) -> None:
        root = Path(__file__).resolve().parents[1]
        target = root / "runs" / "tmp" / "tests" / "pipeline_artifacts" / "sample.json"
        target.unlink(missing_ok=True)
        target.parent.mkdir(parents=True, exist_ok=True)

        save_json(target, {"name": "alpha", "value": 1})

        payload = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(payload["name"], "alpha")
        self.assertEqual(payload["value"], 1)
        target.unlink(missing_ok=True)

    def test_save_markdown_creates_parent_and_writes_text(self) -> None:
        root = Path(__file__).resolve().parents[1]
        target = root / "runs" / "tmp" / "tests" / "pipeline_artifacts" / "sample.md"
        target.unlink(missing_ok=True)
        target.parent.mkdir(parents=True, exist_ok=True)

        save_markdown(target, "# Title\n")

        self.assertEqual(target.read_text(encoding="utf-8"), "# Title\n")
        target.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
