"""从标准论文记录构建稳定引用注册表。"""

from __future__ import annotations

import json
from collections import OrderedDict
from pathlib import Path
from typing import Any


def build_reference_registry(
    *,
    papers: list[dict[str, Any]],
    source_path: Path,
) -> dict[str, Any]:
    entries: OrderedDict[str, dict[str, Any]] = OrderedDict()
    warnings: list[str] = []
    for paper in papers:
        paper_id = str(paper.get("paper_id", "")).strip()
        if not paper_id:
            warnings.append("跳过一条缺少 paper_id 的记录")
            continue
        if paper_id in entries:
            warnings.append(f"paper_id 重复，保留首条：{paper_id}")
            continue
        metadata = paper.get("metadata")
        if not isinstance(metadata, dict):
            metadata = {}
        citation_index = len(entries) + 1
        entries[paper_id] = {
            "paper_id": paper_id,
            "citation_index": citation_index,
            "citation_tag_numeric": f"[{citation_index}]",
            "citation_tag_id": f"[@{paper_id}]",
            "reference_entry": str(paper.get("reference_entry", "")).strip(),
            "title": str(paper.get("title", "")).strip(),
            "metadata": {
                "year": metadata.get("year"),
                "venue": metadata.get("venue", ""),
                "doi": metadata.get("doi", ""),
                "authors": metadata.get("authors", ""),
                "keywords": metadata.get("keywords", ""),
            },
        }
    if not entries:
        raise ValueError("无法从论文记录构建非空引用注册表")
    return {
        "registry_version": 1,
        "source_papers_jsonl": source_path.as_posix(),
        "count": len(entries),
        "ordered_paper_ids": list(entries),
        "entries": entries,
        "warnings": warnings,
    }


def write_reference_registry(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
