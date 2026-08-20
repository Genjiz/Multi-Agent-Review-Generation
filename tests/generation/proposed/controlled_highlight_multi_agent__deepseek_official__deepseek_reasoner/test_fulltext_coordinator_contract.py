from __future__ import annotations

import unittest
from copy import deepcopy

from pydantic import ValidationError

from methods.generation.proposed.controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.contracts.fulltext_coordinator import (
    FulltextCoordinatorInitialInput,
    FulltextCoordinatorInitialOutput,
    validate_fulltext_coordinator_initial_handoff,
    validate_fulltext_coordinator_input_against_upstream,
)
from methods.generation.proposed.controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.contracts.planner import (
    PlannerOutput,
)
from methods.generation.proposed.controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.contracts.section_writer import (
    SectionWriterOutput,
)
from tests.support.proposed_fixture import valid_responses


def valid_initial_input() -> dict[str, object]:
    responses = valid_responses()
    planner = responses["planner"]
    section_outputs = responses["section_writer"]
    assert isinstance(planner, dict)
    assert isinstance(section_outputs, list)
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
            "landscape": outline["landscape"],
            "cross_theme_synthesis": outline["cross_theme_synthesis"],
            "gaps_and_future": outline["gaps_and_future"],
        },
        "subtheme_drafts": [
            {
                "subtheme": subtheme,
                "section_markdown": section_output["markdown"],
            }
            for subtheme, section_output in zip(
                subthemes,
                section_outputs,
                strict=True,
            )
        ],
    }


def valid_initial_output() -> dict[str, object]:
    responses = valid_responses()
    section_outputs = responses["section_writer"]
    assert isinstance(section_outputs, list)
    return {
        "topic_id": "topic_001",
        "review_document": {
            "review_title": "测试综述",
            "intro_markdown": "本文界定测试主题并说明全文结构。",
            "landscape_markdown": "现有研究形成三个相互关联的方向。[@paper_001]",
            "subtheme_sections": [
                {
                    "subtheme_id": f"ST{index:02d}",
                    "markdown": section_output["markdown"],
                }
                for index, section_output in enumerate(section_outputs, start=1)
            ],
            "cross_theme_synthesis_markdown": (
                "跨主题比较显示三类研究具有互补关系。"
                "[@paper_001; @paper_002; @paper_003]"
            ),
            "gaps_and_future_markdown": (
                "现有证据提示仍需加强跨主题验证。[@paper_002; @paper_003]"
            ),
            "conclusion_markdown": "全文围绕既定主线形成了综合结论。",
        },
    }


def aggregate_section_writer_output() -> SectionWriterOutput:
    responses = valid_responses()
    planner_payload = responses["planner"]
    section_payloads = responses["section_writer"]
    assert isinstance(planner_payload, dict)
    assert isinstance(section_payloads, list)
    outline = planner_payload["outline"]
    assert isinstance(outline, dict)
    subthemes = outline["subthemes"]
    assert isinstance(subthemes, list)
    sections = []
    for subtheme, section in zip(subthemes, section_payloads, strict=True):
        markdown = str(section["markdown"])
        paper_id = f"paper_{int(str(subtheme['subtheme_id'])[-2:]):03d}"
        sections.append(
            {
                "subtheme_id": subtheme["subtheme_id"],
                "title": subtheme["title"],
                "markdown": markdown,
                "used_paper_ids": [paper_id],
            }
        )
    return SectionWriterOutput.model_validate(
        {"topic_id": "topic_001", "subtheme_sections": sections}
    )


class FulltextCoordinatorContractTests(unittest.TestCase):
    def test_initial_input_is_strict_and_contains_only_plan_and_section_drafts(self) -> None:
        model = FulltextCoordinatorInitialInput.model_validate(valid_initial_input())
        dumped = model.model_dump(mode="json")

        self.assertEqual(len(dumped["subtheme_drafts"]), 3)
        serialized = str(dumped)
        for forbidden in (
            "papers",
            "author_highlights",
            "comparison_findings",
            "claims",
            "used_paper_ids",
            "allowed_citation_ids",
            "reference_entry",
            "paper_assignments",
        ):
            self.assertNotIn(forbidden, serialized)

        invalid = valid_initial_input()
        invalid["papers"] = []
        with self.assertRaises(ValidationError):
            FulltextCoordinatorInitialInput.model_validate(invalid)

    def test_initial_output_is_complete_strict_review_document(self) -> None:
        model = FulltextCoordinatorInitialOutput.model_validate(valid_initial_output())
        document = model.review_document

        self.assertEqual(len(document.subtheme_sections), 3)
        self.assertTrue(document.landscape_markdown)
        self.assertTrue(document.cross_theme_synthesis_markdown)
        self.assertTrue(document.gaps_and_future_markdown)

        invalid = valid_initial_output()
        invalid["review_document"]["used_paper_ids"] = ["paper_001"]
        with self.assertRaises(ValidationError):
            FulltextCoordinatorInitialOutput.model_validate(invalid)

    def test_initial_input_must_exactly_match_planner_and_section_writer(self) -> None:
        responses = valid_responses()
        planner = PlannerOutput.model_validate(responses["planner"])
        section_writer = aggregate_section_writer_output()
        coordinator_input = FulltextCoordinatorInitialInput.model_validate(
            valid_initial_input()
        )

        validate_fulltext_coordinator_input_against_upstream(
            planner,
            section_writer,
            coordinator_input,
        )

        invalid = valid_initial_input()
        invalid["subtheme_drafts"][0]["section_markdown"] = (
            "这是一段被错误替换且长度足够的子主题正文。"
        )
        with self.assertRaisesRegex(ValueError, "Section Writer"):
            validate_fulltext_coordinator_input_against_upstream(
                planner,
                section_writer,
                FulltextCoordinatorInitialInput.model_validate(invalid),
            )

    def test_initial_handoff_preserves_subtheme_order_but_allows_citation_drift(self) -> None:
        responses = valid_responses()
        planner = PlannerOutput.model_validate(responses["planner"])
        coordinator_input = FulltextCoordinatorInitialInput.model_validate(
            valid_initial_input()
        )
        output = FulltextCoordinatorInitialOutput.model_validate(valid_initial_output())

        validate_fulltext_coordinator_initial_handoff(
            planner,
            coordinator_input,
            output,
        )

        reordered = valid_initial_output()
        reordered["review_document"]["subtheme_sections"].reverse()
        with self.assertRaisesRegex(ValueError, "顺序"):
            validate_fulltext_coordinator_initial_handoff(
                planner,
                coordinator_input,
                FulltextCoordinatorInitialOutput.model_validate(reordered),
            )

        lost = valid_initial_output()
        lost["review_document"]["subtheme_sections"][0]["markdown"] = (
            "这段修改后的正文删除了原有的稳定论文引用。"
        )
        validate_fulltext_coordinator_initial_handoff(
            planner,
            coordinator_input,
            FulltextCoordinatorInitialOutput.model_validate(lost),
        )

        added = valid_initial_output()
        added["review_document"]["subtheme_sections"][0]["markdown"] += "[@paper_002]"
        validate_fulltext_coordinator_initial_handoff(
            planner,
            coordinator_input,
            FulltextCoordinatorInitialOutput.model_validate(added),
        )

    def test_initial_handoff_allows_unknown_and_numeric_global_citations(self) -> None:
        responses = valid_responses()
        planner = PlannerOutput.model_validate(responses["planner"])
        coordinator_input = FulltextCoordinatorInitialInput.model_validate(
            valid_initial_input()
        )

        for bad_citation in ("[@missing_id]", "[@1]"):
            with self.subTest(bad_citation=bad_citation):
                invalid = deepcopy(valid_initial_output())
                invalid["review_document"]["landscape_markdown"] += bad_citation
                validate_fulltext_coordinator_initial_handoff(
                    planner,
                    coordinator_input,
                    FulltextCoordinatorInitialOutput.model_validate(invalid),
                )


if __name__ == "__main__":
    unittest.main()
