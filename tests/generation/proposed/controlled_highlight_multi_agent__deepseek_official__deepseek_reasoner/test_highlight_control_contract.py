from __future__ import annotations

import unittest
from copy import deepcopy

from pydantic import ValidationError

from methods.generation.proposed.controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.contracts.highlight_control import (
    HighlightControlSubthemeInput,
    HighlightControlSubthemeOutput,
    derive_controlled_highlight_map,
    validate_highlight_control_subtheme_handoff,
)
from tests.generation.proposed.controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.test_planner_contract import (
    valid_planner_output,
)


def valid_control_input() -> dict[str, object]:
    planner = valid_planner_output()
    outline = planner["outline"]
    assert isinstance(outline, dict)
    subthemes = outline["subthemes"]
    assert isinstance(subthemes, list)
    return {
        "topic_id": "topic_001",
        "topic_title": "测试主题",
        "planning_context": {
            "topic_scope": planner["topic_scope"],
            "narrative_spine": planner["narrative_spine"],
            "subtheme": subthemes[0],
        },
        "papers": [
            {
                "paper_id": "paper_001",
                "title": "论文1",
                "abstract": "摘要明确支持亮点1，但不支持亮点2。",
                "year": 2021,
                "assignment_role": "primary",
                "source_highlights": [
                    {"highlight_id": "H001", "text": "亮点1"},
                    {"highlight_id": "H002", "text": "亮点2"},
                ],
            },
            {
                "paper_id": "paper_002",
                "title": "论文2",
                "abstract": "摘要2",
                "year": 2022,
                "assignment_role": "secondary",
                "source_highlights": [
                    {"highlight_id": "H001", "text": "亮点3"},
                ],
            },
        ],
    }


def valid_control_output() -> dict[str, object]:
    return {
        "classifications": [
            {
                "paper_id": "paper_001",
                "highlight_id": "H001",
                "classification": "A",
                "review_level_fit": "core",
                "abstract_support": "full",
                "cross_paper_comparability": "high",
                "rationale": "摘要明确支持且可与当前子主题论文比较。",
            },
            {
                "paper_id": "paper_001",
                "highlight_id": "H002",
                "classification": "C",
                "review_level_fit": "off_scope",
                "abstract_support": "insufficient",
                "cross_paper_comparability": "none",
                "rationale": "摘要支持不足且偏离当前子主题。",
            },
            {
                "paper_id": "paper_002",
                "highlight_id": "H001",
                "classification": "B",
                "review_level_fit": "adjacent",
                "abstract_support": "partial",
                "cross_paper_comparability": "limited",
                "rationale": "与主题相关但只适合边界讨论。",
            },
        ],
    }


class HighlightControlContractTests(unittest.TestCase):
    def test_code_derives_a_b_views_and_filters_c_without_rewriting_text(self) -> None:
        control_input = HighlightControlSubthemeInput.model_validate(
            valid_control_input()
        )
        control_output = HighlightControlSubthemeOutput.model_validate(
            valid_control_output()
        )

        controlled = derive_controlled_highlight_map(control_input, control_output)

        self.assertEqual(
            [item.model_dump(mode="json") for item in controlled["paper_001"]],
            [
                {
                    "highlight_id": "H001",
                    "text": "亮点1",
                    "classification": "A",
                }
            ],
        )
        self.assertEqual(
            [item.model_dump(mode="json") for item in controlled["paper_002"]],
            [
                {
                    "highlight_id": "H001",
                    "text": "亮点3",
                    "classification": "B",
                }
            ],
        )

    def test_missing_classification_is_conservatively_not_routed(self) -> None:
        control_input = HighlightControlSubthemeInput.model_validate(
            valid_control_input()
        )
        control_output = HighlightControlSubthemeOutput.model_validate(
            valid_control_output()
        )

        validate_highlight_control_subtheme_handoff(control_input, control_output)

        missing = valid_control_output()
        classifications = missing["classifications"]
        assert isinstance(classifications, list)
        classifications.pop()
        missing_output = HighlightControlSubthemeOutput.model_validate(missing)
        validate_highlight_control_subtheme_handoff(control_input, missing_output)
        controlled = derive_controlled_highlight_map(control_input, missing_output)
        self.assertEqual(controlled["paper_002"], [])

    def test_input_rejects_duplicate_stable_highlight_ids_within_paper(self) -> None:
        invalid = valid_control_input()
        papers = invalid["papers"]
        assert isinstance(papers, list)
        highlights = papers[0]["source_highlights"]
        assert isinstance(highlights, list)
        highlights[1]["highlight_id"] = "H001"

        with self.assertRaisesRegex(ValidationError, "highlight_id"):
            HighlightControlSubthemeInput.model_validate(invalid)

    def test_output_rejects_duplicate_classification_identity(self) -> None:
        invalid = valid_control_output()
        classifications = invalid["classifications"]
        assert isinstance(classifications, list)
        classifications[1] = deepcopy(classifications[0])

        with self.assertRaisesRegex(ValidationError, "重复"):
            HighlightControlSubthemeOutput.model_validate(invalid)

    def test_a_and_b_dimension_inconsistencies_do_not_block_generation(self) -> None:
        invalid_a = valid_control_output()
        classifications = invalid_a["classifications"]
        assert isinstance(classifications, list)
        classifications[0]["abstract_support"] = "partial"
        HighlightControlSubthemeOutput.model_validate(invalid_a)

        invalid_b = valid_control_output()
        classifications = invalid_b["classifications"]
        assert isinstance(classifications, list)
        classifications[2]["review_level_fit"] = "core"
        HighlightControlSubthemeOutput.model_validate(invalid_b)


if __name__ == "__main__":
    unittest.main()
