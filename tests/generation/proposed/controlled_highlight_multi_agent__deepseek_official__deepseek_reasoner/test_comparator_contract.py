from __future__ import annotations

import unittest
from copy import deepcopy

from pydantic import ValidationError

from methods.generation.proposed.controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.contracts.comparator import (
    ComparatorOutput,
    ComparatorSubthemeInput,
    ComparatorSubthemeOutput,
    validate_comparator_aggregate_handoff,
    validate_comparator_input_against_planner,
    validate_comparator_subtheme_handoff,
)
from methods.generation.proposed.controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.contracts.planner import (
    PlannerOutput,
)
from tests.support.proposed_fixture import valid_responses


def planner_output_with_excluded() -> dict[str, object]:
    payload = deepcopy(
        valid_responses(
            paper_ids=("paper_001", "paper_002", "paper_003", "paper_004")
        )["planner"]
    )
    assignments = payload["paper_assignments"]
    assert isinstance(assignments, list)
    assignments[1]["secondary_subtheme_ids"] = ["ST01"]
    assignments[-1] = {
        "paper_id": "paper_004",
        "status": "excluded",
        "primary_subtheme_id": None,
        "secondary_subtheme_ids": [],
        "assignment_reason": "不属于本综述范围",
    }
    return payload


def valid_subtheme_input() -> dict[str, object]:
    planner = planner_output_with_excluded()
    outline = planner["outline"]
    assert isinstance(outline, dict)
    subthemes = outline["subthemes"]
    assert isinstance(subthemes, list)
    return {
        "topic_id": "topic_001",
        "topic_title": "测试主题",
        "planning_context": {
            "topic_scope": planner["topic_scope"],
            "organizing_logic": planner["organizing_logic"],
            "narrative_spine": planner["narrative_spine"],
            "subtheme": subthemes[0],
        },
        "papers": [
            {
                "paper_id": "paper_001",
                "title": "论文1",
                "abstract": "摘要1",
                "metadata": {
                    "year": 2021,
                    "journal": "期刊1",
                    "keywords": "关键词",
                },
                "controlled_highlights": [
                    {
                        "highlight_id": "H001",
                        "text": "亮点1",
                        "classification": "A",
                    }
                ],
                "assignment_role": "primary",
            },
            {
                "paper_id": "paper_002",
                "title": "论文2",
                "abstract": "摘要2",
                "metadata": {
                    "year": 2022,
                    "journal": "期刊2",
                    "keywords": "关键词",
                },
                "controlled_highlights": [
                    {
                        "highlight_id": "H001",
                        "text": "亮点2",
                        "classification": "B",
                    }
                ],
                "assignment_role": "secondary",
            },
        ],
    }


def valid_subtheme_output(
    subtheme_id: str = "ST01",
) -> dict[str, object]:
    findings: list[dict[str, object]] = []
    if subtheme_id == "ST01":
        findings = [
            {
                "relation_type": "result_complement",
                "statement": "两项研究从不同角度形成互补结论",
                "evidence": [
                    {"paper_id": "paper_001", "basis": "论文一提供结果证据"},
                    {"paper_id": "paper_002", "basis": "论文二提供补充证据"},
                ],
            }
        ]
    return {
        "comparison_findings": findings,
        "research_gaps": [],
    }


class ComparatorContractTests(unittest.TestCase):
    def test_input_is_scoped_to_one_subtheme_without_profile_fields(self) -> None:
        model = ComparatorSubthemeInput.model_validate(valid_subtheme_input())
        dumped = model.model_dump(mode="json")

        self.assertEqual(dumped["planning_context"]["subtheme"]["subtheme_id"], "ST01")
        self.assertNotIn("outline", dumped["planning_context"])
        self.assertEqual(dumped["papers"][0]["assignment_role"], "primary")
        self.assertNotIn("planner_assignment", dumped["papers"][0])
        self.assertNotIn("reference_entry", dumped["papers"][0])
        self.assertNotIn("author_highlights", dumped["papers"][0])
        self.assertEqual(
            dumped["papers"][0]["controlled_highlights"][0]["classification"],
            "A",
        )

        invalid = valid_subtheme_input()
        papers = invalid["papers"]
        assert isinstance(papers, list)
        papers[0]["reference_entry"] = "不应传入"
        with self.assertRaises(ValidationError):
            ComparatorSubthemeInput.model_validate(invalid)

        leaked = valid_subtheme_input()
        leaked_papers = leaked["papers"]
        assert isinstance(leaked_papers, list)
        leaked_papers[0]["controlled_highlights"][0]["classification"] = "C"
        with self.assertRaises(ValidationError):
            ComparatorSubthemeInput.model_validate(leaked)

    def test_input_set_and_roles_must_match_current_planner_subtheme(self) -> None:
        planner = PlannerOutput.model_validate(planner_output_with_excluded())
        comparator_input = ComparatorSubthemeInput.model_validate(valid_subtheme_input())

        validate_comparator_input_against_planner(planner, comparator_input)

        invalid_payload = valid_subtheme_input()
        papers = invalid_payload["papers"]
        assert isinstance(papers, list)
        papers[1]["assignment_role"] = "primary"
        invalid_input = ComparatorSubthemeInput.model_validate(invalid_payload)
        with self.assertRaisesRegex(ValueError, "归属角色"):
            validate_comparator_input_against_planner(planner, invalid_input)

        excluded_payload = valid_subtheme_input()
        excluded_papers = excluded_payload["papers"]
        assert isinstance(excluded_papers, list)
        excluded_papers.append(
            {
                "paper_id": "paper_004",
                "title": "排除论文",
                "abstract": "不应发送",
                "metadata": {"year": 2024, "journal": "期刊", "keywords": ""},
                "controlled_highlights": [],
                "assignment_role": "secondary",
            }
        )
        with self.assertRaisesRegex(ValueError, "多余"):
            validate_comparator_input_against_planner(
                planner,
                ComparatorSubthemeInput.model_validate(excluded_payload),
            )

    def test_subtheme_output_has_no_profiles_and_allows_empty_analysis(self) -> None:
        model = ComparatorSubthemeOutput.model_validate(valid_subtheme_output())
        dumped = model.model_dump(mode="json")

        self.assertEqual(
            set(dumped),
            {"comparison_findings", "research_gaps"},
        )
        self.assertNotIn("paper_profiles", dumped)
        self.assertNotIn("subtheme_ids", dumped["comparison_findings"][0])
        ComparatorSubthemeOutput.model_validate(valid_subtheme_output("ST02"))

        invalid = valid_subtheme_output()
        findings = invalid["comparison_findings"]
        assert isinstance(findings, list)
        findings[0]["relation_type"] = "模型自由命名的关系"
        with self.assertRaisesRegex(ValidationError, "relation_type"):
            ComparatorSubthemeOutput.model_validate(invalid)

    def test_subtheme_handoff_allows_evidence_errors_for_quality_evaluation(self) -> None:
        comparator_input = ComparatorSubthemeInput.model_validate(valid_subtheme_input())
        comparator_output = ComparatorSubthemeOutput.model_validate(valid_subtheme_output())
        validate_comparator_subtheme_handoff(comparator_input, comparator_output)

        invalid = valid_subtheme_output()
        findings = invalid["comparison_findings"]
        assert isinstance(findings, list)
        findings[0]["evidence"][1]["paper_id"] = "paper_003"
        validate_comparator_subtheme_handoff(
            comparator_input,
            ComparatorSubthemeOutput.model_validate(invalid),
        )

    def test_aggregate_handoff_requires_all_planner_subthemes_in_order(self) -> None:
        planner = PlannerOutput.model_validate(planner_output_with_excluded())
        aggregate = ComparatorOutput.model_validate(
            {
                "topic_id": "topic_001",
                "subtheme_comparisons": [
                    {
                        "topic_id": "topic_001",
                        "subtheme_id": subtheme_id,
                        **valid_subtheme_output(subtheme_id),
                    }
                    for subtheme_id in ("ST01", "ST02", "ST03")
                ],
            }
        )
        validate_comparator_aggregate_handoff(planner, aggregate)

        reversed_payload = aggregate.model_dump(mode="json")
        reversed_payload["subtheme_comparisons"].reverse()
        with self.assertRaisesRegex(ValueError, "顺序"):
            validate_comparator_aggregate_handoff(
                planner,
                ComparatorOutput.model_validate(reversed_payload),
            )


if __name__ == "__main__":
    unittest.main()
