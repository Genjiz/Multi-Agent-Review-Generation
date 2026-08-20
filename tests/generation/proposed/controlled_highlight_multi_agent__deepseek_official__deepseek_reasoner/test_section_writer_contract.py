from __future__ import annotations

import unittest
from copy import deepcopy

from pydantic import ValidationError

from methods.generation.proposed.controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.contracts.comparator import (
    ComparatorSubthemeResult,
)
from methods.generation.proposed.controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.contracts.planner import (
    PlannerOutput,
)
from methods.generation.proposed.controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.contracts.section_writer import (
    SectionWriterOutput,
    SectionWriterSubthemeInput,
    SectionWriterSubthemeOutput,
    validate_section_writer_aggregate_handoff,
    validate_section_writer_input_against_upstream,
    validate_section_writer_subtheme_handoff,
)
from tests.support.proposed_fixture import valid_responses


def valid_section_input() -> dict[str, object]:
    planner = valid_responses()["planner"]
    assert isinstance(planner, dict)
    outline = planner["outline"]
    assert isinstance(outline, dict)
    subthemes = outline["subthemes"]
    assert isinstance(subthemes, list)
    comparator = valid_responses()["comparator"]
    assert isinstance(comparator, list)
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
                "title": "论文一",
                "abstract": "摘要一",
                "year": 2024,
                "controlled_highlights": [
                    {
                        "highlight_id": "H001",
                        "text": "亮点一",
                        "classification": "A",
                    }
                ],
                "assignment_role": "primary",
            },
            {
                "paper_id": "paper_002",
                "title": "论文二",
                "abstract": "摘要二",
                "year": 2023,
                "controlled_highlights": [
                    {
                        "highlight_id": "H001",
                        "text": "亮点二",
                        "classification": "B",
                    }
                ],
                "assignment_role": "secondary",
            },
        ],
        "comparison_findings": comparator[0]["comparison_findings"],
        "research_gaps": comparator[0]["research_gaps"],
    }


def valid_section_output(subtheme_id: str = "ST01") -> dict[str, object]:
    primary_id = {
        "ST01": "paper_001",
        "ST02": "paper_002",
        "ST03": "paper_003",
    }[subtheme_id]
    return {
        "markdown": (
            "本节围绕当前子主题展开。\n\n"
            f"该子主题形成了可核查的综合结论。[@{primary_id}]"
        ),
    }


def valid_aggregate_section(subtheme_id: str) -> dict[str, object]:
    output = valid_section_output(subtheme_id)
    paper_id = {
        "ST01": "paper_001",
        "ST02": "paper_002",
        "ST03": "paper_003",
    }[subtheme_id]
    return {
        "subtheme_id": subtheme_id,
        "title": f"子主题{int(subtheme_id[-2:])}",
        "markdown": output["markdown"],
        "used_paper_ids": [paper_id],
    }


class SectionWriterContractTests(unittest.TestCase):
    def test_input_is_minimal_strict_and_scoped_to_one_subtheme(self) -> None:
        model = SectionWriterSubthemeInput.model_validate(valid_section_input())
        dumped = model.model_dump(mode="json")

        self.assertEqual(dumped["planning_context"]["subtheme"]["subtheme_id"], "ST01")
        self.assertNotIn("organizing_logic", dumped["planning_context"])
        self.assertNotIn("planner_outline", dumped)
        self.assertNotIn("comparison_matrix", dumped)
        self.assertNotIn("allowed_citation_ids", dumped)
        self.assertNotIn("author_highlights", dumped)
        self.assertNotIn("author_highlights", dumped["papers"][0])
        self.assertEqual(
            dumped["papers"][1]["controlled_highlights"][0]["classification"],
            "B",
        )
        self.assertNotIn("reference_entry", dumped["papers"][0])
        self.assertNotIn("metadata", dumped["papers"][0])

        invalid = valid_section_input()
        invalid["allowed_citation_ids"] = ["paper_001"]
        with self.assertRaises(ValidationError):
            SectionWriterSubthemeInput.model_validate(invalid)

        leaked = valid_section_input()
        leaked_papers = leaked["papers"]
        assert isinstance(leaked_papers, list)
        leaked_papers[0]["controlled_highlights"][0]["classification"] = "C"
        with self.assertRaises(ValidationError):
            SectionWriterSubthemeInput.model_validate(leaked)

    def test_input_must_match_current_planner_and_comparator_subtheme(self) -> None:
        responses = valid_responses()
        planner = PlannerOutput.model_validate(responses["planner"])
        comparator_payloads = responses["comparator"]
        assert isinstance(comparator_payloads, list)
        comparator = ComparatorSubthemeResult.model_validate(
            {
                "topic_id": "topic_001",
                "subtheme_id": "ST01",
                **comparator_payloads[0],
            }
        )
        section_input = SectionWriterSubthemeInput.model_validate(valid_section_input())

        validate_section_writer_input_against_upstream(
            planner,
            comparator,
            section_input,
        )

        invalid_payload = valid_section_input()
        papers = invalid_payload["papers"]
        assert isinstance(papers, list)
        papers[1]["assignment_role"] = "primary"
        with self.assertRaisesRegex(ValueError, "归属角色"):
            validate_section_writer_input_against_upstream(
                planner,
                comparator,
                SectionWriterSubthemeInput.model_validate(invalid_payload),
            )

    def test_output_contains_only_subtheme_text(self) -> None:
        model = SectionWriterSubthemeOutput.model_validate(valid_section_output())
        self.assertEqual(
            set(model.model_dump(mode="json")),
            {"markdown"},
        )

        invalid = valid_section_output()
        invalid["title"] = "模型不应重复输出标题"
        with self.assertRaises(ValidationError):
            SectionWriterSubthemeOutput.model_validate(invalid)

        section_input = SectionWriterSubthemeInput.model_validate(valid_section_input())
        validate_section_writer_subtheme_handoff(section_input, model)

        obsolete = valid_section_output()
        obsolete["claims"] = [
            {"claim_markdown": "该子主题形成了可核查的综合结论。[@paper_001]"}
        ]
        with self.assertRaises(ValidationError):
            SectionWriterSubthemeOutput.model_validate(obsolete)

    def test_output_allows_unknown_and_numeric_citations_for_evaluation(self) -> None:
        section_input = SectionWriterSubthemeInput.model_validate(valid_section_input())

        for citation_id in ("missing_id", "1"):
            with self.subTest(citation_id=citation_id):
                invalid = valid_section_output()
                invalid["markdown"] = f"错误引用不应通过。[@{citation_id}]"
                validate_section_writer_subtheme_handoff(
                    section_input,
                    SectionWriterSubthemeOutput.model_validate(invalid),
                )

    def test_primary_coverage_does_not_block_generation(self) -> None:
        section_input = SectionWriterSubthemeInput.model_validate(valid_section_input())
        invalid = valid_section_output()
        invalid["markdown"] = "正文只引用次要归属论文。[@paper_002]"

        validate_section_writer_subtheme_handoff(
            section_input,
            SectionWriterSubthemeOutput.model_validate(invalid),
        )

    def test_aggregate_requires_all_planner_subthemes_in_order(self) -> None:
        responses = valid_responses()
        planner = PlannerOutput.model_validate(responses["planner"])
        aggregate = SectionWriterOutput.model_validate(
            {
                "topic_id": "topic_001",
                "subtheme_sections": [
                    valid_aggregate_section("ST01"),
                    valid_aggregate_section("ST02"),
                    valid_aggregate_section("ST03"),
                ],
            }
        )
        validate_section_writer_aggregate_handoff(planner, aggregate)

        reversed_payload = deepcopy(aggregate.model_dump(mode="json"))
        reversed_payload["subtheme_sections"].reverse()
        with self.assertRaisesRegex(ValueError, "顺序"):
            validate_section_writer_aggregate_handoff(
                planner,
                SectionWriterOutput.model_validate(reversed_payload),
            )


if __name__ == "__main__":
    unittest.main()
