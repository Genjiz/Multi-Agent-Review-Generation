"""通过稳定主题 ID 解析实验输入目录。"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class TopicPaths:
    """一个主题的稳定身份和标准输入路径。"""

    topic_id: str
    title: str
    directory: Path
    source_table: Path
    topic_manifest: Path
    papers: Path
    reference_registry: Path
    highlight_representations: Path


def load_topic(topic_id: str, *, project_root: Path) -> TopicPaths:
    """从主题索引加载路径，不根据主题 ID 猜测物理目录。"""

    normalized_topic_id = str(topic_id).strip()
    if not normalized_topic_id:
        raise ValueError("topic_id 不能为空")

    resolved_project_root = Path(project_root).resolve()
    topics_root = (resolved_project_root / "data" / "topics").resolve()
    index_path = topics_root / "index.json"
    payload = _load_index(index_path)
    topics = payload.get("topics")
    if not isinstance(topics, dict):
        raise ValueError(f"主题索引缺少 topics 对象：{index_path}")
    if normalized_topic_id not in topics:
        raise KeyError(f"主题索引中不存在 {normalized_topic_id}")

    entry = topics[normalized_topic_id]
    if not isinstance(entry, dict):
        raise ValueError(f"主题 {normalized_topic_id} 的索引项必须是对象")
    directory_name = _require_text(entry, "directory", normalized_topic_id)
    title = _require_text(entry, "title", normalized_topic_id)

    topic_directory = (topics_root / directory_name).resolve()
    try:
        topic_directory.relative_to(topics_root)
    except ValueError as exc:
        raise ValueError(
            f"主题 {normalized_topic_id} 的目录必须位于 data/topics 内"
        ) from exc
    if not topic_directory.is_dir():
        raise FileNotFoundError(f"主题目录不存在：{topic_directory}")

    source_table = topic_directory / "source_table.xlsx"
    if not source_table.is_file():
        raise FileNotFoundError(f"主题输入表不存在：{source_table}")

    return TopicPaths(
        topic_id=normalized_topic_id,
        title=title,
        directory=topic_directory,
        source_table=source_table,
        topic_manifest=topic_directory / "topic_manifest.json",
        papers=topic_directory / "papers.jsonl",
        reference_registry=topic_directory / "reference_registry.json",
        highlight_representations=topic_directory / "highlight_representations",
    )


def _load_index(index_path: Path) -> dict[str, Any]:
    if not index_path.is_file():
        raise FileNotFoundError(f"主题索引不存在：{index_path}")
    try:
        payload = json.loads(index_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"主题索引不是有效 JSON：{index_path}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"主题索引根节点必须是对象：{index_path}")
    return payload


def _require_text(entry: dict[str, Any], field_name: str, topic_id: str) -> str:
    value = entry.get(field_name)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"主题 {topic_id} 缺少非空字段 {field_name}")
    return value.strip()
