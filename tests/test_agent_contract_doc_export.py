from __future__ import annotations

from pathlib import Path
from unittest import TestCase


class TestAgentContractDocExport(TestCase):
    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parents[1]

    def test_render_agent_contracts_doc_contains_expected_sections(self) -> None:
        from review_pipeline.agent_contracts.doc_export import render_agent_contracts_doc

        markdown = render_agent_contracts_doc(self.root)

        self.assertIn("# Agent I/O Contracts", markdown)
        self.assertIn("## 1. 文档定位", markdown)
        self.assertIn("## 2. 共享对象", markdown)
        self.assertIn("## 3. Agent 合同总览", markdown)
        self.assertIn("## 4. Planner", markdown)
        self.assertIn("## 5. Comparator", markdown)
        self.assertIn("## 6. Section Writer", markdown)
        self.assertIn("## 7. Intro / Conclusion Writer", markdown)
        self.assertIn("## 8. Review Editor", markdown)
        self.assertIn("## 9. Auditor", markdown)
        self.assertIn("[planner.md](", markdown)
        self.assertIn("[review_editor.md](", markdown)
        self.assertIn("[outline.schema.json](", markdown)
        self.assertIn("`coverage_plan[].paper_ids`", markdown)
        self.assertIn("`constraints.required_body_sections`", markdown)
        self.assertNotIn("`constraints.required_sections`", markdown)
        self.assertIn("`section_matrices[].section_id`", markdown)
        self.assertIn("`section_matrices[].items[].supporting_paper_ids`", markdown)
        self.assertIn("`section_claim_seeds[].claim_id`", markdown)
        self.assertNotIn("`items[].section_id`", markdown)
        self.assertNotIn("`claim_bank_seed`", markdown)
        self.assertNotIn("`claim_slots[].description`", markdown)
        self.assertIn("`highlight_strategy.representation`", markdown)
        self.assertIn("`edited_review_markdown`", markdown)
        self.assertIn("`section_task.section_id`", markdown)
        self.assertIn("`section_claim_seed[].claim_id`", markdown)
        self.assertIn("`section_claim_trace.claims[].source_claim_ids`", markdown)
        self.assertNotIn("当前实现中由 section_writer 首次生成", markdown)
        self.assertNotIn("继续传给 intro_conclusion_writer、review_editor 与 auditor", markdown)

        intro_section = markdown.split("## 7. Intro / Conclusion Writer", maxsplit=1)[1].split(
            "## 8. Review Editor",
            maxsplit=1,
        )[0]
        self.assertIn("`storyline_seed.review_scope`", intro_section)
        self.assertIn("`body_sections[].key_claims[].claim_id`", intro_section)
        self.assertIn("`global_storyline.scope_statement`", intro_section)
        self.assertIn("`intro_conclusion_claim_links[].source_claim_ids`", intro_section)
        self.assertNotIn("`future_directions`", intro_section)
        self.assertNotIn("`review_markdown`", intro_section)

        review_editor_section = markdown.split("## 8. Review Editor", maxsplit=1)[1].split(
            "## 9. Auditor",
            maxsplit=1,
        )[0]
        self.assertIn("`review_structure.required_headings`", review_editor_section)
        self.assertIn("`claim_guardrails[].source_claim_ids`", review_editor_section)
        self.assertIn("`allowed_citation_ids`", review_editor_section)
        self.assertNotIn("`highlight_payload`", review_editor_section)
        self.assertNotIn("`highlight_payload_meta`", review_editor_section)

    def test_repository_agent_contract_doc_matches_generated_output(self) -> None:
        from review_pipeline.agent_contracts.doc_export import render_agent_contracts_doc

        generated = render_agent_contracts_doc(self.root)
        on_disk = (self.root / "docs" / "architecture" / "agent-io-contracts.md").read_text(encoding="utf-8")
        self.assertEqual(on_disk, generated)

    def test_rendered_links_use_doc_relative_paths(self) -> None:
        from review_pipeline.agent_contracts.doc_export import render_agent_contracts_doc

        markdown = render_agent_contracts_doc(self.root)

        self.assertNotIn(self.root.as_posix(), markdown)
        self.assertIn("[planner.md](../../prompts/planner.md)", markdown)
        self.assertIn("[outline.schema.json](../../schemas/outline.schema.json)", markdown)
