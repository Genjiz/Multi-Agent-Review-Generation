"""固定 R1 注入的五阶段 proposed 生成流程。"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from methods.generation.shared.record_identity import validate_record_id
from methods.generation.shared.topic_io import TopicPaths

from .agents import (
    run_comparator,
    run_intro_conclusion_writer,
    run_planner,
    run_review_editor,
    run_section_writer,
)
from .agents.runtime import LlmClient
from .artifacts import write_workflow_bundle
from .contracts import StageContractError


WorkflowContractError = StageContractError
METHOD_ID = "highlight_aware_multi_agent"
METHOD_KIND = "multi_agent"
USES_HIGHLIGHTS = True
AGENT_ORDER = (
    "planner",
    "comparator",
    "section_writer",
    "intro_conclusion_writer",
    "review_editor",
)
_CITATION_PATTERN = re.compile(r"@([A-Za-z0-9_.:-]+)")


@dataclass(frozen=True, slots=True)
class WorkflowBundle:
    """五阶段流程完成后可提交的正式内容。"""

    review_markdown: str
    reference_registry: dict[str, Any]
    claim_citation: dict[str, Any]
    citation_map: dict[str, Any]
    stages: dict[str, dict[str, Any]]


def run_workflow(
    *,
    topic: TopicPaths,
    record_id: str,
    client: LlmClient,
    resume_dir: Path,
) -> WorkflowBundle:
    """运行固定实验身份的五个 agent，并写入恢复 bundle。"""

    normalized_record_id = validate_record_id(record_id)
    papers = _load_papers(topic.papers)
    agent_papers = [_build_agent_paper(paper) for paper in papers]
    reference_registry = _load_json_object(topic.reference_registry, "reference_registry")
    highlight_payload = _load_r1_highlights(topic)
    prompts = _load_prompts()
    stages: dict[str, dict[str, Any]] = {}

    common_payload = {
        "topic_id": topic.topic_id,
        "topic_title": topic.title,
        "papers": agent_papers,
    }
    planner = run_planner(
        client=client,
        prompt=prompts["planner"],
        payload={
            **common_payload,
            "reference_registry": reference_registry,
            "highlight_payload": highlight_payload,
        },
    )
    stages["planner"] = planner

    comparator = run_comparator(
        client=client,
        prompt=prompts["comparator"],
        payload={
            **common_payload,
            "planner_outline": planner,
            "highlight_payload": highlight_payload,
        },
    )
    stages["comparator"] = comparator

    section_writer = run_section_writer(
        client=client,
        prompt=prompts["section_writer"],
        payload={
            **common_payload,
            "planner_outline": planner,
            "comparison_matrix": comparator,
            "reference_registry": reference_registry,
            "highlight_payload": highlight_payload,
        },
    )
    stages["section_writer"] = section_writer
    claim_citation = dict(section_writer["claim_citation"])

    intro_conclusion = run_intro_conclusion_writer(
        client=client,
        prompt=prompts["intro_conclusion_writer"],
        payload={
            **common_payload,
            "body_sections": section_writer["section_drafts"],
            "claim_citation": claim_citation,
            "reference_registry": reference_registry,
            "highlight_payload": highlight_payload,
        },
    )
    stages["intro_conclusion_writer"] = intro_conclusion
    draft_review = _compose_review(intro_conclusion, section_writer["section_drafts"])

    review_editor = run_review_editor(
        client=client,
        prompt=prompts["review_editor"],
        payload={
            "topic_id": topic.topic_id,
            "review_markdown": draft_review,
            "claim_guardrails": claim_citation,
            "allowed_citation_ids": list(reference_registry.get("ordered_paper_ids", [])),
        },
    )
    stages["review_editor"] = review_editor
    review_markdown = str(review_editor["edited_review_markdown"])
    if not review_markdown.strip():
        raise WorkflowContractError("review_editor 输出的 edited_review_markdown 不能为空")

    citation_map = _build_citation_map(review_markdown, reference_registry)
    _validate_generation_quality(
        review_markdown=review_markdown,
        claim_citation=claim_citation,
        citation_map=citation_map,
        paper_count=len(papers),
    )

    bundle = WorkflowBundle(
        review_markdown=review_markdown,
        reference_registry=reference_registry,
        claim_citation=claim_citation,
        citation_map=citation_map,
        stages=stages,
    )
    write_workflow_bundle(
        resume_dir=resume_dir,
        record_id=normalized_record_id,
        review_markdown=bundle.review_markdown,
        reference_registry=bundle.reference_registry,
        claim_citation=bundle.claim_citation,
        citation_map=bundle.citation_map,
        stages=bundle.stages,
    )
    return bundle


def _validate_generation_quality(
    *,
    review_markdown: str,
    claim_citation: Mapping[str, Any],
    citation_map: Mapping[str, Any],
    paper_count: int,
) -> None:
    """用确定性门禁阻止过短、无主张或无引用结果进入正式存储。"""

    minimum_review_chars = max(60, paper_count * 25)
    if len(review_markdown.strip()) < minimum_review_chars:
        raise WorkflowContractError(
            f"review_editor 正文过短：{len(review_markdown.strip())} < {minimum_review_chars}"
        )
    claims = claim_citation.get("claims")
    minimum_claims = min(5, max(1, paper_count // 10))
    if not isinstance(claims, list) or len(claims) < minimum_claims:
        raise WorkflowContractError("section_writer 可核查主张过少")
    citations = citation_map.get("citations")
    if not isinstance(citations, list) or not citations:
        raise WorkflowContractError("review_editor 正文缺少合法引用")


def _load_papers(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(f"papers.jsonl 不存在：{path}")
    papers: list[dict[str, Any]] = []
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw_line.strip():
            continue
        payload = json.loads(raw_line)
        if not isinstance(payload, dict) or not str(payload.get("paper_id", "")).strip():
            raise ValueError(f"papers.jsonl 第 {line_number} 行缺少 paper_id")
        papers.append(payload)
    if not papers:
        raise ValueError("papers.jsonl 不能为空")
    return papers


def _build_agent_paper(paper: Mapping[str, Any]) -> dict[str, Any]:
    """只向 agent 暴露基础论文视图，高亮由独立工件注入。"""

    allowed_fields = ("paper_id", "title", "abstract", "metadata", "reference_entry")
    return {field: paper[field] for field in allowed_fields if field in paper}


def _load_r1_highlights(topic: TopicPaths) -> dict[str, Any]:
    path = topic.highlight_representations / "r1_author_highlights.json"
    payload = _load_json_object(path, "R1 highlight representation")
    if payload.get("topic_id") != topic.topic_id or payload.get("representation") != "r1":
        raise ValueError(f"R1 highlight representation 与主题不匹配：{path}")
    return payload


def _load_prompts() -> dict[str, str]:
    prompt_root = Path(__file__).resolve().parent / "prompts"
    prompts: dict[str, str] = {}
    for agent_name in AGENT_ORDER:
        path = prompt_root / f"{agent_name}.md"
        content = path.read_text(encoding="utf-8")
        if not content.strip():
            raise ValueError(f"prompt 不能为空：{path}")
        prompts[agent_name] = content
    return prompts


def _compose_review(
    intro_conclusion: Mapping[str, Any],
    section_drafts: list[dict[str, Any]],
) -> str:
    blocks = [
        f"# {intro_conclusion['review_title']}",
        f"## 引言\n{intro_conclusion['intro_markdown']}",
    ]
    for section in section_drafts:
        blocks.append(f"## {section.get('title', '')}\n{section.get('markdown', '')}")
    blocks.append(f"## 结论\n{intro_conclusion['conclusion_markdown']}")
    return "\n\n".join(blocks).strip() + "\n"


def _build_citation_map(
    review_markdown: str,
    reference_registry: Mapping[str, Any],
) -> dict[str, Any]:
    ordered_ids = list(dict.fromkeys(_CITATION_PATTERN.findall(review_markdown)))
    entries = reference_registry.get("entries")
    if not isinstance(entries, dict):
        raise WorkflowContractError("reference_registry 缺少 entries 对象")
    unknown = [paper_id for paper_id in ordered_ids if paper_id not in entries]
    if unknown:
        raise WorkflowContractError(f"正文包含未登记引用：{unknown}")
    return {
        "citations": [
            {
                "paper_id": paper_id,
                "reference_entry": entries[paper_id].get("reference_entry", ""),
            }
            for paper_id in ordered_ids
        ]
    }


def _load_json_object(path: Path, label: str) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"{label} 不存在：{path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{label} 必须是 JSON 对象：{path}")
    return payload
