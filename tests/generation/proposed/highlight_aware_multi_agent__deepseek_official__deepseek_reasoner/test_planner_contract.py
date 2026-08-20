from __future__ import annotations

import unittest

from pydantic import ValidationError

from methods.generation.proposed.highlight_aware_multi_agent__deepseek_official__deepseek_reasoner.contracts.planner import (
    PlannerInput,
    PlannerOutput,
    validate_planner_handoff,
)


def valid_planner_input() -> dict[str, object]:
    return {
        "topic_id": "topic_001",
        "topic_title": "测试主题",
        "papers": [
            {
                "paper_id": f"paper_{index:03d}",
                "title": f"论文{index}",
                "abstract": f"摘要{index}",
                "metadata": {
                    "year": 2020 + index,
                    "journal": f"期刊{index}",
                    "keywords": "关键词",
                },
                "author_highlights": [f"亮点{index}"],
            }
            for index in range(1, 4)
        ],
    }


def valid_planner_output() -> dict[str, object]:
    subthemes = [
        {
            "subtheme_id": f"ST{index:02d}",
            "title": f"子主题{index}",
            "definition": f"定义{index}",
            "in_scope": [f"范围{index}"],
            "out_of_scope": [f"边界{index}"],
            "core_questions": [f"问题{index}"],
            "narrative_role": f"作用{index}",
        }
        for index in range(1, 4)
    ]
    global_section = {
        "title": "总体章节",
        "purpose": "章节功能",
        "core_questions": ["核心问题"],
    }
    return {
        "topic_id": "topic_001",
        "topic_scope": "测试范围",
        "organizing_logic": "按研究问题组织",
        "narrative_spine": "从总体格局推进到综合与空白",
        "outline": {
            "landscape": dict(global_section),
            "subthemes": subthemes,
            "cross_theme_synthesis": dict(global_section),
            "gaps_and_future": dict(global_section),
        },
        "paper_assignments": [
            {
                "paper_id": f"paper_{index:03d}",
                "status": "included",
                "primary_subtheme_id": f"ST{index:02d}",
                "secondary_subtheme_ids": [],
                "assignment_reason": f"归属理由{index}",
            }
            for index in range(1, 4)
        ],
    }


class PlannerContractTests(unittest.TestCase):
    def test_input_embeds_highlights_in_each_paper_and_forbids_top_level_mapping(self) -> None:
        model = PlannerInput.model_validate(valid_planner_input())

        dumped = model.model_dump(mode="json")
        self.assertNotIn("author_highlights", dumped)
        self.assertEqual(dumped["papers"][0]["author_highlights"], ["亮点1"])
        self.assertNotIn("reference_entry", dumped["papers"][0])

        invalid = valid_planner_input()
        invalid["author_highlights"] = {"paper_001": ["亮点1"]}
        with self.assertRaises(ValidationError):
            PlannerInput.model_validate(invalid)

    def test_input_rejects_duplicate_paper_ids(self) -> None:
        invalid = valid_planner_input()
        papers = invalid["papers"]
        assert isinstance(papers, list)
        papers[1]["paper_id"] = papers[0]["paper_id"]

        with self.assertRaisesRegex(ValidationError, "paper_id"):
            PlannerInput.model_validate(invalid)

    def test_output_schema_exposes_assignment_statuses_and_strict_outline(self) -> None:
        schema_text = str(PlannerOutput.model_json_schema())

        self.assertIn("included", schema_text)
        self.assertIn("excluded", schema_text)
        self.assertIn("paper_assignments", schema_text)
        self.assertIn("subthemes", schema_text)
        self.assertNotIn("coverage_summary", schema_text)

    def test_output_rejects_invalid_assignment_combinations(self) -> None:
        invalid = valid_planner_output()
        assignments = invalid["paper_assignments"]
        assert isinstance(assignments, list)
        assignments[0]["secondary_subtheme_ids"] = ["ST01"]

        with self.assertRaisesRegex(ValidationError, "次要子主题"):
            PlannerOutput.model_validate(invalid)

    def test_handoff_allows_unassigned_input_papers_for_quality_evaluation(self) -> None:
        input_payload = valid_planner_input()
        papers = input_payload["papers"]
        assert isinstance(papers, list)
        papers.append(
            {
                "paper_id": "paper_004",
                "title": "论文4",
                "abstract": "摘要4",
                "metadata": {"year": 2024, "journal": "期刊4", "keywords": "关键词"},
                "author_highlights": ["亮点4"],
            }
        )
        planner_input = PlannerInput.model_validate(input_payload)
        planner_output = PlannerOutput.model_validate(valid_planner_output())

        validate_planner_handoff(planner_input, planner_output)


if __name__ == "__main__":
    unittest.main()
