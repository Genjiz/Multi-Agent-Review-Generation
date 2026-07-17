from __future__ import annotations

import json
from pathlib import Path

from methods.generation.shared.topic_io import TopicPaths


def build_topic(root: Path) -> TopicPaths:
    topic_dir = root / "data" / "topics" / "topic_001_测试主题"
    highlights_dir = topic_dir / "highlight_representations"
    highlights_dir.mkdir(parents=True)
    source_table = topic_dir / "source_table.xlsx"
    source_table.write_bytes(b"fixture")
    papers = [
        {
            "paper_id": "paper_001",
            "title": "论文一",
            "abstract": "摘要一",
            "author_highlights": ["亮点一"],
            "auto_highlights": ["自动亮点一"],
        },
        {
            "paper_id": "paper_002",
            "title": "论文二",
            "abstract": "摘要二",
            "author_highlights": ["亮点二"],
        },
    ]
    papers_path = topic_dir / "papers.jsonl"
    papers_path.write_text(
        "\n".join(json.dumps(item, ensure_ascii=False) for item in papers) + "\n",
        encoding="utf-8",
    )
    registry_path = topic_dir / "reference_registry.json"
    registry_path.write_text(
        json.dumps(
            {
                "ordered_paper_ids": ["paper_001", "paper_002"],
                "entries": {
                    "paper_001": {"reference_entry": "论文一"},
                    "paper_002": {"reference_entry": "论文二"},
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (highlights_dir / "r1_author_highlights.json").write_text(
        json.dumps(
            {
                "topic_id": "topic_001",
                "representation": "r1",
                "source": "author_highlights",
                "schema_version": "1",
                "papers": [
                    {
                        "paper_id": "paper_001",
                        "highlight_units": [{"highlight_id": "h1", "text": "亮点一"}],
                    }
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return TopicPaths(
        topic_id="topic_001",
        title="测试主题",
        directory=topic_dir,
        source_table=source_table,
        topic_manifest=topic_dir / "topic_manifest.json",
        papers=papers_path,
        reference_registry=registry_path,
        highlight_representations=highlights_dir,
    )


def valid_responses(
    *,
    topic_id: str = "topic_001",
    paper_ids: tuple[str, str] = ("paper_001", "paper_002"),
) -> dict[str, dict[str, object]]:
    first_paper_id, second_paper_id = paper_ids
    edited_review = (
        "# 测试综述\n\n## 引言\n引言正文。\n\n"
        f"## 比较分析\n比较正文。[@{first_paper_id}; @{second_paper_id}]\n\n"
        "## 结论\n结论正文。\n"
    )
    return {
        "planner": {
            "topic_id": topic_id,
            "sections": [
                {
                    "section_id": "sec_001",
                    "title": "比较分析",
                    "objective": "比较代表性方法",
                }
            ],
            "coverage_plan": [
                {"section_id": "sec_001", "paper_ids": [first_paper_id, second_paper_id]}
            ],
            "constraints": {"required_body_sections": ["比较分析"]},
        },
        "comparator": {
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
        },
        "section_writer": {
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
        },
        "intro_conclusion_writer": {
            "topic_id": topic_id,
            "review_title": "测试综述",
            "intro_markdown": "引言正文。",
            "conclusion_markdown": "结论正文。",
            "global_storyline": {"scope_statement": "测试范围"},
            "intro_conclusion_claim_links": [],
            "used_paper_ids": [first_paper_id, second_paper_id],
        },
        "review_editor": {
            "topic_id": topic_id,
            "edited_review_markdown": edited_review,
            "edit_notes": ["统一术语"],
        },
        "auditor": {
            "topic_id": topic_id,
            "passed": True,
            "issues": [],
            "stats": {"coverage": 1.0, "unsupported_rate": 0.0},
        },
    }
