"""为外部评价模型装配匿名综述与统一参考材料。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .candidate_identity import CandidateIdentity


def build_anonymous_review_payload(
    *,
    project_root: Path,
    identity: CandidateIdentity,
) -> dict[str, Any]:
    """读取正式候选和主题论文，返回不暴露实验组身份的模型输入。"""

    root = Path(project_root).resolve()
    candidate_root = (
        root
        / "results"
        / "generation"
        / identity.generation_type
        / identity.generation_unit_id
        / identity.topic_id
    )
    review_path = candidate_root / "reviews" / f"{identity.record_id}.md"
    record_path = candidate_root / "records" / f"{identity.record_id}.json"
    if not review_path.is_file() or not record_path.is_file():
        raise FileNotFoundError(f"正式生成候选不完整：{identity.key}")
    record = _read_json_object(record_path, label="生成记录")
    if record.get("status") != "completed":
        raise ValueError(f"正式生成候选尚未完成：{identity.key}")

    topic_index_path = root / "data" / "topics" / "index.json"
    topic_index = _read_json_object(topic_index_path, label="topic 索引")
    topics = topic_index.get("topics")
    if not isinstance(topics, dict) or not isinstance(topics.get(identity.topic_id), dict):
        raise ValueError(f"topic 索引缺少 {identity.topic_id}")
    topic_entry = topics[identity.topic_id]
    directory = _nonempty_string(topic_entry.get("directory"), label="topic directory")
    topic_title = _nonempty_string(topic_entry.get("title"), label="topic title")

    topics_root = (root / "data" / "topics").resolve()
    topic_root = (topics_root / directory).resolve()
    if not topic_root.is_relative_to(topics_root):
        raise ValueError(f"topic directory 越出 data/topics：{directory}")
    papers_path = topic_root / "papers.jsonl"
    if not papers_path.is_file():
        raise FileNotFoundError(f"topic 缺少 papers.jsonl：{identity.topic_id}")

    reference_materials: list[dict[str, Any]] = []
    seen_paper_ids: set[str] = set()
    for line_number, line in enumerate(
        papers_path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        if not line.strip():
            continue
        try:
            paper = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"papers.jsonl 第 {line_number} 行不是有效 JSON") from exc
        if not isinstance(paper, dict):
            raise ValueError(f"papers.jsonl 第 {line_number} 行根节点必须是对象")
        paper_id = _nonempty_string(paper.get("paper_id"), label="paper_id")
        if paper_id in seen_paper_ids:
            raise ValueError(f"papers.jsonl 存在重复 paper_id：{paper_id}")
        seen_paper_ids.add(paper_id)
        highlights = paper.get("author_highlights")
        if (
            not isinstance(highlights, list)
            or not highlights
            or any(not isinstance(item, str) or not item.strip() for item in highlights)
        ):
            raise ValueError(f"论文 {paper_id} 的 author_highlights 必须是非空字符串列表")
        metadata = paper.get("metadata")
        year = metadata.get("year") if isinstance(metadata, dict) else None
        reference_materials.append(
            {
                "paper_id": paper_id,
                "title": _nonempty_string(paper.get("title"), label=f"{paper_id} title"),
                "abstract": _nonempty_string(
                    paper.get("abstract"), label=f"{paper_id} abstract"
                ),
                "author_highlights": [item.strip() for item in highlights],
                "year": year,
                "reference_entry": _nonempty_string(
                    paper.get("reference_entry"),
                    label=f"{paper_id} reference_entry",
                ),
            }
        )
    if not reference_materials:
        raise ValueError(f"topic 没有可评价论文：{identity.topic_id}")

    review_markdown = review_path.read_text(encoding="utf-8")
    if not review_markdown.strip():
        raise ValueError(f"待评价综述为空：{identity.key}")
    return {
        "review_id": identity.record_id,
        "topic": {
            "topic_id": identity.topic_id,
            "title": topic_title,
        },
        "reference_materials": reference_materials,
        "review_markdown": review_markdown,
    }


def _read_json_object(path: Path, *, label: str) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"{label}不存在：{path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{label}不是有效 JSON：{path}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"{label}根节点必须是对象：{path}")
    return payload


def _nonempty_string(value: Any, *, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} 必须是非空字符串")
    return value.strip()
