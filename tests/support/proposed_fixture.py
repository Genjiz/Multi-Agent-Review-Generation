from __future__ import annotations

import json
from pathlib import Path

from methods.generation.shared.topic_io import TopicPaths


def build_topic(root: Path) -> TopicPaths:
    topic_dir = root / "data" / "topics" / "topic_001_测试主题"
    topic_dir.mkdir(parents=True)
    source_table = topic_dir / "source_table.xlsx"
    source_table.write_bytes(b"fixture")
    papers = [
        {
            "paper_id": "paper_001",
            "title": "论文一",
            "abstract": "摘要一",
            "author_highlights": ["亮点一"],
            "metadata": {"authors": "作者甲", "year": 2024, "journal": "期刊甲", "doi": "10.1/a", "keywords": ""},
            "reference_entry": "作者甲 (2024). 论文一. 期刊甲. https://doi.org/10.1/a",
        },
        {
            "paper_id": "paper_002",
            "title": "论文二",
            "abstract": "摘要二",
            "author_highlights": ["亮点二"],
            "metadata": {"authors": "作者乙", "year": 2023, "journal": "期刊乙", "doi": "10.1/b", "keywords": ""},
            "reference_entry": "作者乙 (2023). 论文二. 期刊乙. https://doi.org/10.1/b",
        },
        {
            "paper_id": "paper_003",
            "title": "论文三",
            "abstract": "摘要三",
            "author_highlights": ["亮点三"],
            "metadata": {"authors": "作者丙", "year": 2022, "journal": "期刊丙", "doi": "10.1/c", "keywords": ""},
            "reference_entry": "作者丙 (2022). 论文三. 期刊丙. https://doi.org/10.1/c",
        },
    ]
    papers_path = topic_dir / "papers.jsonl"
    papers_path.write_text(
        "\n".join(json.dumps(item, ensure_ascii=False) for item in papers) + "\n",
        encoding="utf-8",
    )
    return TopicPaths(
        topic_id="topic_001",
        title="测试主题",
        directory=topic_dir,
        source_table=source_table,
        papers=papers_path,
    )


def valid_responses(
    *,
    topic_id: str = "topic_001",
    paper_ids: tuple[str, ...] = ("paper_001", "paper_002", "paper_003"),
) -> dict[str, object]:
    if len(paper_ids) < 3:
        raise ValueError("planner fixture 至少需要三篇论文")
    first_paper_id, second_paper_id = paper_ids[:2]
    cited_all_papers = "; ".join(f"@{paper_id}" for paper_id in paper_ids)
    assignments = [
        {
            "paper_id": paper_id,
            "status": "included",
            "primary_subtheme_id": f"ST{index % 3 + 1:02d}",
            "secondary_subtheme_ids": ["ST01"] if index == 1 else [],
            "assignment_reason": "该论文与对应子主题直接相关",
        }
        for index, paper_id in enumerate(paper_ids)
    ]
    comparator_outputs = [
        {
            "comparison_findings": (
                [
                    {
                        "relation_type": "result_complement",
                        "statement": "两项研究形成互补结论",
                        "evidence": [
                            {"paper_id": first_paper_id, "basis": "论文一提供结果证据"},
                            {"paper_id": second_paper_id, "basis": "论文二提供补充证据"},
                        ],
                    }
                ]
                if index == 1
                else []
            ),
            "research_gaps": [],
        }
        for index in range(1, 4)
    ]
    comparator_control_outputs = []
    for subtheme_index in range(1, 4):
        subtheme_id = f"ST{subtheme_index:02d}"
        classifications = []
        for assignment in assignments:
            is_primary = assignment["primary_subtheme_id"] == subtheme_id
            is_secondary = subtheme_id in assignment["secondary_subtheme_ids"]
            if not is_primary and not is_secondary:
                continue
            classifications.append(
                {
                    "paper_id": assignment["paper_id"],
                    "highlight_id": "H001",
                    "classification": "A" if is_primary else "B",
                    "review_level_fit": "core" if is_primary else "adjacent",
                    "abstract_support": "full" if is_primary else "partial",
                    "cross_paper_comparability": (
                        "high" if is_primary else "limited"
                    ),
                    "rationale": (
                        "摘要完整支持且适合当前子主题核心比较"
                        if is_primary
                        else "与当前子主题相关但只适合拓展讨论"
                    ),
                }
            )
        comparator_control_outputs.append(
            {
                "classifications": classifications,
            }
        )
    primary_ids_by_subtheme = {
        f"ST{subtheme_index:02d}": [
            assignment["paper_id"]
            for assignment in assignments
            if assignment["primary_subtheme_id"] == f"ST{subtheme_index:02d}"
        ]
        for subtheme_index in range(1, 4)
    }
    section_writer_outputs = [
        {
            "markdown": (
                f"本节围绕子主题{index}展开。\n\n"
                "该子主题形成了可核查的综合结论。"
                "["
                + "; ".join(
                    f"@{paper_id}"
                    for paper_id in primary_ids_by_subtheme[f"ST{index:02d}"]
                )
                + "]"
            ),
        }
        for index in range(1, 4)
    ]
    coordinated_sections = [
        {
            "subtheme_id": f"ST{index:02d}",
            "markdown": str(section["markdown"]),
        }
        for index, section in enumerate(section_writer_outputs, start=1)
    ]
    return {
        "planner": {
            "topic_id": topic_id,
            "topic_scope": "测试主题的研究范围",
            "organizing_logic": "按研究问题组织",
            "narrative_spine": "从总体格局推进到跨主题综合和研究空白",
            "outline": {
                "landscape": {
                    "title": "总体格局",
                    "purpose": "建立分类框架",
                    "core_questions": ["研究总体格局是什么"],
                },
                "subthemes": [
                    {
                        "subtheme_id": f"ST{index:02d}",
                        "title": f"子主题{index}",
                        "definition": f"子主题{index}的定义",
                        "in_scope": [f"子主题{index}的范围"],
                        "out_of_scope": [f"子主题{index}的边界"],
                        "core_questions": [f"子主题{index}回答什么问题"],
                        "narrative_role": f"子主题{index}的叙述作用",
                    }
                    for index in range(1, 4)
                ],
                "cross_theme_synthesis": {
                    "title": "跨主题综合",
                    "purpose": "比较子主题关系",
                    "core_questions": ["子主题之间有什么关系"],
                },
                "gaps_and_future": {
                    "title": "研究空白与未来方向",
                    "purpose": "提炼总体空白",
                    "core_questions": ["未来研究应解决什么问题"],
                },
            },
            "paper_assignments": assignments,
        },
        "comparator_control": comparator_control_outputs,
        "comparator": comparator_outputs,
        "section_writer": section_writer_outputs,
        "fulltext_coordinator_initial": {
            "topic_id": topic_id,
            "review_document": {
                "review_title": "测试综述",
                "intro_markdown": "本文界定测试主题并说明全文结构。",
                "landscape_markdown": (
                    f"现有研究形成三个相互关联的方向。[@{first_paper_id}]"
                ),
                "subtheme_sections": coordinated_sections,
                "cross_theme_synthesis_markdown": (
                    f"三类研究具有互补关系。[{cited_all_papers}]"
                ),
                "gaps_and_future_markdown": (
                    "现有证据提示仍需加强跨主题验证。"
                    f"[@{paper_ids[1]}; @{paper_ids[2]}]"
                ),
                "conclusion_markdown": "全文围绕既定主线形成了综合结论。",
            },
        },
        "evidence_verifier_initial": {
            "topic_id": topic_id,
            "issues": [],
        },
    }


def legacy_multi_agent_responses(
    *,
    topic_id: str = "topic_001",
    paper_ids: tuple[str, ...] = ("paper_001", "paper_002", "paper_003"),
) -> dict[str, object]:
    """为尚未修改 Planner 合同的其他多智能体单元提供原合同响应。"""

    responses = valid_responses(topic_id=topic_id, paper_ids=paper_ids)
    first_paper_id, second_paper_id = paper_ids[:2]
    responses["intro_conclusion_writer"] = {
        "topic_id": topic_id,
        "review_title": "测试综述",
        "intro_markdown": "引言正文。",
        "conclusion_markdown": "结论正文。",
        "global_storyline": {"scope_statement": "测试范围"},
        "intro_conclusion_claim_links": [],
        "used_paper_ids": [first_paper_id, second_paper_id],
    }
    cited_all_papers = "; ".join(f"@{paper_id}" for paper_id in paper_ids)
    responses["review_editor"] = {
        "topic_id": topic_id,
        "edited_review_markdown": (
            "# 测试综述\n\n## 比较分析\n"
            "代表性研究形成了可核查的比较关系。"
            f"[{cited_all_papers}]\n\n"
            + "补充离线测试正文。" * 20
        ),
        "edit_notes": ["统一术语"],
    }
    responses["planner"] = {
        "topic_id": topic_id,
        "sections": [
            {
                "section_id": "sec_001",
                "title": "比较分析",
                "objective": "比较代表性方法",
            }
        ],
        "coverage_plan": [
            {"section_id": "sec_001", "paper_ids": list(paper_ids)}
        ],
        "constraints": {"required_body_sections": ["比较分析"]},
    }
    responses["comparator"] = {
        "topic_id": topic_id,
        "section_matrices": [
            {
                "section_id": "sec_001",
                "dimensions": ["method_core"],
                "items": [],
                "claim_bank": [],
            }
        ],
        "evidence_bank": [],
    }
    responses["section_writer"] = {
        "topic_id": topic_id,
        "section_drafts": [
            {
                "section_id": "sec_001",
                "title": "比较分析",
                "markdown": f"比较正文。[@{first_paper_id}; @{second_paper_id}]",
                "used_paper_ids": [first_paper_id, second_paper_id],
            }
        ],
        "claim_citation": {
            "claims": [
                {
                    "claim_id": "claim_001",
                    "section_id": "sec_001",
                    "claim_text": "比较正文。",
                    "cited_paper_ids": [first_paper_id, second_paper_id],
                }
            ]
        },
    }
    return responses
