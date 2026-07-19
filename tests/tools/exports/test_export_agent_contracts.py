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

    def test_rendered_contracts_cover_all_five_stages(self) -> None:
        rendered = render_agent_contracts()
        for stage in (
            "planner",
            "comparator",
            "section_writer",
            "intro_conclusion_writer",
            "review_editor",
        ):
            self.assertIn(f"## `{stage}`", rendered)
        self.assertNotIn("## `auditor`", rendered)


if __name__ == "__main__":
    unittest.main()
