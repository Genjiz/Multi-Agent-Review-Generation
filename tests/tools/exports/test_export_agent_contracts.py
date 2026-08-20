from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.exports.export_agent_contracts import render_agent_contracts


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class AgentContractExportTests(unittest.TestCase):
    def test_committed_snapshot_matches_generated_contracts(self) -> None:
        expected = render_agent_contracts()
        committed = (PROJECT_ROOT / "docs" / "architecture" / "agent-io-contracts.md").read_text(encoding="utf-8")
        self.assertEqual(committed, expected)

    def test_rendered_contracts_distinguish_raw_and_controlled_units(self) -> None:
        rendered = render_agent_contracts()
        raw_unit = "highlight_aware_multi_agent__deepseek_official__deepseek_reasoner"
        controlled_unit = (
            "controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner"
        )
        self.assertIn(f"## `{raw_unit}`", rendered)
        self.assertIn(f"## `{controlled_unit}`", rendered)
        raw_section, controlled_section = rendered.split(f"## `{controlled_unit}`", 1)
        self.assertIn("### 输入合同", raw_section)
        self.assertIn("#### `planner`", raw_section)
        self.assertIn("`PlannerInput`", rendered)
        self.assertIn('"author_highlights"', raw_section)
        self.assertIn("#### `comparator`", raw_section)
        self.assertIn("`ComparatorSubthemeInput`", rendered)
        self.assertIn('"assignment_role"', rendered)
        self.assertIn("`ComparatorSubthemeOutput`", rendered)
        self.assertNotIn('"paper_profiles"', rendered)
        self.assertIn("`SectionWriterSubthemeInput`", rendered)
        self.assertIn('"assignment_role"', rendered)
        self.assertIn("`SectionWriterSubthemeOutput`", rendered)
        self.assertNotIn('"claim_markdown"', rendered)
        self.assertNotIn('"section_drafts"', rendered)
        self.assertIn("### 输出合同", raw_section)
        for stage in (
            "planner",
            "comparator",
            "section_writer",
            "fulltext_coordinator_initial",
            "evidence_verifier_initial",
            "fulltext_coordinator_revision",
            "evidence_verifier_recheck",
        ):
            self.assertIn(f"#### `{stage}`", raw_section)
        self.assertIn("`FulltextCoordinatorInitialInput`", rendered)
        self.assertIn("`FulltextCoordinatorInitialOutput`", rendered)
        self.assertIn("`EvidenceVerifierInitialInput`", rendered)
        self.assertIn("`EvidenceVerifierRecheckOutput`", rendered)
        self.assertIn("`FulltextCoordinatorRevisionOutput`", rendered)
        self.assertNotIn("#### `intro_conclusion_writer`", rendered)
        self.assertNotIn("#### `review_editor`", rendered)
        self.assertNotIn("#### `auditor`", rendered)

        self.assertIn("### 输入合同", controlled_section)
        self.assertIn("#### `comparator_control`", controlled_section)
        self.assertIn("`HighlightControlSubthemeInput`", controlled_section)
        self.assertIn("`HighlightControlSubthemeOutput`", controlled_section)
        self.assertIn('"controlled_highlights"', controlled_section)
        self.assertIn('"highlight_controls"', controlled_section)
        planner_contract = controlled_section.split("#### `comparator_control`", 1)[0]
        self.assertNotIn('"author_highlights"', planner_contract)

    def test_rendered_contracts_include_canonical_baseline_units(self) -> None:
        rendered = render_agent_contracts()
        for unit_id in (
            "multi_agent_no_highlight__deepseek_official__deepseek_reasoner",
            "single_agent_no_highlight__deepseek_official__deepseek_reasoner",
            "single_agent_with_highlight__deepseek_official__deepseek_reasoner",
        ):
            self.assertIn(f"## `{unit_id}`", rendered)

        ma_a = rendered.split(
            "## `multi_agent_no_highlight__deepseek_official__deepseek_reasoner`",
            1,
        )[1].split(
            "## `single_agent_no_highlight__deepseek_official__deepseek_reasoner`",
            1,
        )[0]
        self.assertNotIn('"author_highlights"', ma_a)

        sa_a, sa_h = rendered.split(
            "## `single_agent_with_highlight__deepseek_official__deepseek_reasoner`",
            1,
        )
        sa_a = sa_a.split(
            "## `single_agent_no_highlight__deepseek_official__deepseek_reasoner`",
            1,
        )[1]
        self.assertNotIn('"author_highlights"', sa_a)
        self.assertIn('"author_highlights"', sa_h)
        self.assertNotIn('"claim_citation"', sa_a)
        self.assertNotIn('"claim_citation"', sa_h)


if __name__ == "__main__":
    unittest.main()
