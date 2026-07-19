from __future__ import annotations

import json
import unittest
from pathlib import Path


UNIT_ROOT = (
    Path(__file__).resolve().parents[4]
    / "methods"
    / "generation"
    / "proposed"
    / "highlight_aware_multi_agent__deepseek_official__deepseek_reasoner"
)
AGENT_NAMES = (
    "planner",
    "comparator",
    "section_writer",
    "intro_conclusion_writer",
    "review_editor",
)
SCHEMA_NAMES = (
    "outline",
    "comparison_matrix",
    "claim_citation",
    "reference_registry",
)


class AssetTests(unittest.TestCase):
    def test_prompts_are_nonempty_and_bound_to_each_agent(self) -> None:
        missing_or_empty = []
        for agent_name in AGENT_NAMES:
            prompt_path = UNIT_ROOT / "prompts" / f"{agent_name}.md"
            if not prompt_path.is_file() or not prompt_path.read_text(encoding="utf-8").strip():
                missing_or_empty.append(agent_name)

        self.assertEqual(missing_or_empty, [])
        self.assertFalse((UNIT_ROOT / "prompts" / "auditor.md").exists())

    def test_schema_snapshots_are_valid_json_objects(self) -> None:
        invalid = []
        for schema_name in SCHEMA_NAMES:
            schema_path = UNIT_ROOT / "schemas" / f"{schema_name}.schema.json"
            if not schema_path.is_file():
                invalid.append(schema_name)
                continue
            payload = json.loads(schema_path.read_text(encoding="utf-8"))
            if not isinstance(payload, dict) or payload.get("type") != "object":
                invalid.append(schema_name)

        self.assertEqual(invalid, [])
        self.assertFalse((UNIT_ROOT / "schemas" / "audit_report.schema.json").exists())


if __name__ == "__main__":
    unittest.main()
