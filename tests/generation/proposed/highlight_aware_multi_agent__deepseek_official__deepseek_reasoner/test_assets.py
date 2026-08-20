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
PROMPT_NAMES = (
    "planner",
    "comparator",
    "section_writer",
    "fulltext_coordinator_initial",
    "evidence_verifier_initial",
    "fulltext_coordinator_revision",
    "evidence_verifier_recheck",
)
SCHEMA_NAMES: tuple[str, ...] = ()


class AssetTests(unittest.TestCase):
    def test_prompts_are_nonempty_and_bound_to_each_agent(self) -> None:
        missing_or_empty = []
        for agent_name in PROMPT_NAMES:
            prompt_path = UNIT_ROOT / "prompts" / f"{agent_name}.md"
            if not prompt_path.is_file() or not prompt_path.read_text(encoding="utf-8").strip():
                missing_or_empty.append(agent_name)

        self.assertEqual(missing_or_empty, [])
        self.assertFalse((UNIT_ROOT / "prompts" / "auditor.md").exists())
        self.assertFalse((UNIT_ROOT / "prompts" / "review_editor.md").exists())

    def test_planner_prompt_defines_complete_highlight_planning_task(self) -> None:
        prompt = (UNIT_ROOT / "prompts" / "planner.md").read_text(encoding="utf-8")
        required_phrases = (
            "3—5个子主题",
            "子主题边界",
            "全文叙述主线",
            "核心问题",
            "全部论文",
            "禁止静默遗漏",
            "primary_subtheme_id",
            "secondary_subtheme_ids",
            '"included"',
            '"excluded"',
            "author_highlights",
            "所有自然语言字段使用中文",
            "稳定标识",
            "不写正文",
        )

        missing = [phrase for phrase in required_phrases if phrase not in prompt]
        forbidden_phrases = (
            "原始研究亮点",
            "预先分级",
            "筛选",
            "重写",
            "按角色路由",
            "受控",
            "A/B/C",
        )
        present = [phrase for phrase in forbidden_phrases if phrase in prompt]

        self.assertEqual(missing, [])
        self.assertEqual(present, [])
        self.assertNotIn("```json", prompt)
        self.assertNotIn("coverage_summary", prompt)

    def test_comparator_prompt_defines_subtheme_relations_and_evidence_rules(self) -> None:
        prompt = (UNIT_ROOT / "prompts" / "comparator.md").read_text(encoding="utf-8")
        required_phrases = (
            "当前子主题",
            "comparison_findings",
            "relation_type",
            "至少两篇",
            "evidence",
            "research_gaps",
            "允许为空",
            "所有自然语言字段使用中文",
            "稳定标识",
            "不写正文",
        )

        self.assertEqual(
            [phrase for phrase in required_phrases if phrase not in prompt],
            [],
        )
        self.assertNotIn("```json", prompt)
        self.assertNotIn("paper_profiles", prompt)
        self.assertNotIn("文献画像", prompt)
        self.assertNotIn("section_matrices", prompt)
        self.assertNotIn("evidence_bank", prompt)

    def test_section_writer_prompt_defines_subtheme_scope_and_stable_citations(self) -> None:
        prompt = (UNIT_ROOT / "prompts" / "section_writer.md").read_text(
            encoding="utf-8"
        )
        required_phrases = (
            "当前子主题",
            "primary",
            "只输出当前子主题正文",
            "[@paper_id]",
            "数字引用无效",
            "自然语言内容使用中文",
        )

        self.assertEqual(
            [phrase for phrase in required_phrases if phrase not in prompt],
            [],
        )
        self.assertNotIn("```json", prompt)
        self.assertNotIn("section_drafts", prompt)
        self.assertNotIn("used_paper_ids", prompt)
        self.assertNotIn("cited_paper_ids", prompt)
        self.assertNotIn("claims", prompt)

    def test_fulltext_coordinator_prompt_defines_rewrite_and_evidence_boundaries(self) -> None:
        prompt = (UNIT_ROOT / "prompts" / "fulltext_coordinator_initial.md").read_text(
            encoding="utf-8"
        )
        required_phrases = (
            "完整初稿",
            "允许改写",
            "保持每个子主题原有的引用集合",
            "不得引入新的论文标识",
            "所有自然语言内容使用中文",
            "review_document",
        )

        self.assertEqual(
            [phrase for phrase in required_phrases if phrase not in prompt],
            [],
        )
        self.assertNotIn("author_highlights", prompt)
        self.assertNotIn("claim_citation", prompt)
        self.assertNotIn("paper_assignments", prompt)

    def test_evidence_verifier_prompt_reports_only_material_issues(self) -> None:
        prompt = (UNIT_ROOT / "prompts" / "evidence_verifier_initial.md").read_text(
            encoding="utf-8"
        )
        required_phrases = (
            "实质性证据问题",
            "允许为空",
            "target_text",
            "逐字",
            "不报告",
            "纯表达偏好",
            "所有自然语言内容使用中文",
        )
        self.assertEqual(
            [phrase for phrase in required_phrases if phrase not in prompt],
            [],
        )
        for redundant in ("severity", "verdict", "recommended_action"):
            self.assertNotIn(redundant, prompt)

    def test_revision_and_recheck_prompts_define_single_round_boundaries(self) -> None:
        revision = (
            UNIT_ROOT / "prompts" / "fulltext_coordinator_revision.md"
        ).read_text(encoding="utf-8")
        recheck = (
            UNIT_ROOT / "prompts" / "evidence_verifier_recheck.md"
        ).read_text(encoding="utf-8")

        self.assertIn("只修订一次", revision)
        self.assertIn("not_addressed", revision)
        self.assertIn("所有自然语言内容使用中文", revision)
        self.assertIn("简化复核", recheck)
        self.assertIn("不重新进行全面挑错", recheck)
        self.assertIn("所有自然语言内容使用中文", recheck)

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
        self.assertFalse((UNIT_ROOT / "schemas" / "outline.schema.json").exists())
        self.assertFalse((UNIT_ROOT / "schemas" / "comparison_matrix.schema.json").exists())
        self.assertFalse((UNIT_ROOT / "schemas" / "reference_registry.schema.json").exists())
        self.assertFalse((UNIT_ROOT / "schemas" / "audit_report.schema.json").exists())
        self.assertFalse((UNIT_ROOT / "schemas" / "claim_citation.schema.json").exists())


if __name__ == "__main__":
    unittest.main()
