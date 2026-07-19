"""单智能体 R1 高亮基线的完整生成流程。"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from methods.generation.shared.record_identity import validate_record_id
from methods.generation.shared.topic_io import TopicPaths

from .artifacts import write_workflow_bundle


METHOD_ID = "single_agent_with_highlight"
METHOD_KIND = "single_agent"
USES_HIGHLIGHTS = True
AGENT_ORDER = ("single_writer",)
_CITATION_PATTERN = re.compile(r"@([A-Za-z0-9_.:-]+)")


class LlmClient(Protocol):
    def invoke(
        self,
        *,
        agent_name: str,
        prompt: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]: ...


@dataclass(frozen=True, slots=True)
class WorkflowBundle:
    """单智能体完成后可提交的正式内容。"""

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
    """运行一次单智能体基线，固定注入 R1 作者高亮。"""

    normalized_record_id = validate_record_id(record_id)
    papers = _load_jsonl(topic.papers)
    registry = _load_json_object(topic.reference_registry)
    payload: dict[str, Any] = {
        "topic_id": topic.topic_id,
        "topic_title": topic.title,
        "papers": [_paper_without_highlights(paper) for paper in papers],
        "reference_registry": registry,
        "highlight_payload": _load_json_object(
            topic.highlight_representations / "r1_author_highlights.json"
        ),
    }
    response = client.invoke(
        agent_name="single_writer",
        prompt=(Path(__file__).resolve().parent / "prompts" / "single_writer.md").read_text(
            encoding="utf-8"
        ),
        payload=payload,
    )
    review_markdown = str(response.get("review_markdown", ""))
    if response.get("topic_id") != topic.topic_id or not review_markdown.strip():
        raise ValueError("single_writer 输出的 topic_id 或 review_markdown 不合法")
    claim_citation = response.get("claim_citation")
    if not isinstance(claim_citation, dict):
        raise ValueError("single_writer 输出缺少 claim_citation 对象")
    citation_map = _build_citation_map(review_markdown, registry)
    _validate_generation_quality(
        review_markdown=review_markdown,
        claim_citation=claim_citation,
        citation_map=citation_map,
        paper_count=len(papers),
    )
    bundle = WorkflowBundle(
        review_markdown=review_markdown,
        reference_registry=registry,
        claim_citation=claim_citation,
        citation_map=citation_map,
        stages={"single_writer": response},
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
    claim_citation: dict[str, Any],
    citation_map: dict[str, Any],
    paper_count: int,
) -> None:
    """用确定性门禁阻止过短、无主张或无引用结果进入正式存储。"""

    minimum_review_chars = max(60, paper_count * 25)
    if len(review_markdown.strip()) < minimum_review_chars:
        raise ValueError(
            f"single_writer 正文过短：{len(review_markdown.strip())} < {minimum_review_chars}"
        )
    claims = claim_citation.get("claims")
    minimum_claims = min(5, max(1, paper_count // 10))
    if not isinstance(claims, list) or len(claims) < minimum_claims:
        raise ValueError("single_writer 可核查主张过少")
    citations = citation_map.get("citations")
    if not isinstance(citations, list) or not citations:
        raise ValueError("single_writer 正文缺少合法引用")


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    papers = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not papers or not all(isinstance(paper, dict) for paper in papers):
        raise ValueError(f"papers.jsonl 必须包含 JSON 对象：{path}")
    return papers


def _load_json_object(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"JSON 根节点必须是对象：{path}")
    return payload


def _paper_without_highlights(paper: dict[str, Any]) -> dict[str, Any]:
    return {
        key: paper[key]
        for key in ("paper_id", "title", "abstract", "metadata", "reference_entry")
        if key in paper
    }


def _build_citation_map(review_markdown: str, registry: dict[str, Any]) -> dict[str, Any]:
    entries = registry.get("entries")
    if not isinstance(entries, dict):
        raise ValueError("reference_registry 缺少 entries")
    paper_ids = list(dict.fromkeys(_CITATION_PATTERN.findall(review_markdown)))
    unknown = [paper_id for paper_id in paper_ids if paper_id not in entries]
    if unknown:
        raise ValueError(f"正文包含未登记引用：{unknown}")
    return {
        "citations": [
            {
                "paper_id": paper_id,
                "reference_entry": entries[paper_id].get("reference_entry", ""),
            }
            for paper_id in paper_ids
        ]
    }
