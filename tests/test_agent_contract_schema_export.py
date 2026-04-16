from __future__ import annotations

import json
from pathlib import Path
from unittest import TestCase


class TestAgentContractSchemaExport(TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]

    def test_build_runtime_schema_bundle_contains_expected_aliases(self):
        from review_pipeline.agent_contracts.schema_export import build_runtime_schema_bundle

        bundle = build_runtime_schema_bundle()

        self.assertEqual(
            set(bundle.keys()),
            {"outline", "comparison_matrix", "claim_citation", "audit_report", "reference_registry"},
        )

    def test_comparison_matrix_schema_uses_section_scoped_shape(self):
        from review_pipeline.agent_contracts.schema_export import build_runtime_schema_bundle

        schema = build_runtime_schema_bundle()["comparison_matrix"]

        self.assertIn("section_matrices", schema["properties"])
        self.assertIn("section_claim_seeds", schema["properties"])
        self.assertNotIn("dimensions", schema["properties"])
        self.assertNotIn("items", schema["properties"])
        self.assertNotIn("claim_bank", schema["properties"])

    def test_repository_schema_snapshots_match_exported_bundle(self):
        from review_pipeline.agent_contracts.schema_export import build_runtime_schema_bundle

        bundle = build_runtime_schema_bundle()
        expected_files = {
            "outline": self.root / "schemas" / "outline.schema.json",
            "comparison_matrix": self.root / "schemas" / "comparison_matrix.schema.json",
            "claim_citation": self.root / "schemas" / "claim_citation.schema.json",
            "audit_report": self.root / "schemas" / "audit_report.schema.json",
            "reference_registry": self.root / "schemas" / "reference_registry.schema.json",
        }

        for alias, schema_path in expected_files.items():
            on_disk = json.loads(schema_path.read_text(encoding="utf-8"))
            self.assertEqual(on_disk, bundle[alias], msg=f"{alias} schema snapshot is out of sync")

    def test_section_writer_section_contract_is_separate_from_runtime_bundle(self):
        from review_pipeline.agent_contracts.schema_export import build_runtime_schema_bundle
        from review_pipeline.agent_contracts.section_writer import (
            SectionWriterOutput,
            SectionWriterSectionOutput,
        )

        bundle = build_runtime_schema_bundle()
        section_schema = SectionWriterSectionOutput.model_json_schema()
        stage_schema = SectionWriterOutput.model_json_schema()

        self.assertIn("claim_citation", bundle)
        self.assertIn("outline", bundle)
        self.assertIn("section_draft", section_schema["properties"])
        self.assertIn("section_claim_trace", section_schema["properties"])
        self.assertNotIn("section_drafts", section_schema["properties"])
        self.assertNotIn("claim_citation", section_schema["properties"])
        self.assertIn("section_drafts", stage_schema["properties"])
        self.assertIn("claim_citation", stage_schema["properties"])
        self.assertNotIn("section_draft", stage_schema["properties"])

    def test_intro_conclusion_output_schema_uses_storyline_fields(self):
        from review_pipeline.agent_contracts.intro_conclusion_writer import IntroConclusionWriterOutput

        schema = IntroConclusionWriterOutput.model_json_schema()

        self.assertIn("global_storyline", schema["properties"])
        self.assertIn("intro_conclusion_claim_links", schema["properties"])
        self.assertNotIn("future_directions", schema["properties"])
        self.assertNotIn("review_markdown", schema["properties"])

    def test_review_editor_input_schema_uses_guardrail_fields(self):
        from review_pipeline.agent_contracts.review_editor import ReviewEditorInput

        schema = ReviewEditorInput.model_json_schema()

        self.assertIn("review_structure", schema["properties"])
        self.assertIn("claim_guardrails", schema["properties"])
        self.assertIn("allowed_citation_ids", schema["properties"])
        self.assertNotIn("highlight_payload", schema["properties"])
        self.assertNotIn("highlight_payload_meta", schema["properties"])
        self.assertNotIn("planner_outline", schema["properties"])
