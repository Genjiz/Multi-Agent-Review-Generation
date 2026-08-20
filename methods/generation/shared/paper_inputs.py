"""从唯一持久化主题输入构造生成流程所需的内存视图。"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class PaperInputs:
    """由 papers.jsonl 确定性派生的运行时论文索引。"""

    papers: list[dict[str, Any]]
    model_papers: list[dict[str, Any]]
    allowed_citation_ids: list[str]
    reference_entries: dict[str, str]
    author_highlights: dict[str, list[str]]


def load_paper_inputs(path: Path) -> PaperInputs:
    """加载并校验论文记录，不读取任何平行派生文件。"""

    if not path.is_file():
        raise FileNotFoundError(f"论文输入不存在：{path}")
    papers: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            paper = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"论文输入第 {line_number} 行不是有效 JSON：{path}") from exc
        if not isinstance(paper, dict):
            raise ValueError(f"论文输入第 {line_number} 行必须是对象：{path}")
        papers.append(paper)
    if not papers:
        raise ValueError(f"论文输入为空：{path}")

    model_papers: list[dict[str, Any]] = []
    allowed_citation_ids: list[str] = []
    reference_entries: dict[str, str] = {}
    author_highlights: dict[str, list[str]] = {}
    for paper in papers:
        paper_id = str(paper.get("paper_id", "")).strip()
        if not paper_id:
            raise ValueError("papers.jsonl 中的每篇论文都必须包含非空 paper_id")
        if paper_id in reference_entries:
            raise ValueError(f"papers.jsonl 包含重复 paper_id：{paper_id}")
        reference_entry = str(paper.get("reference_entry", "")).strip()
        if not reference_entry:
            raise ValueError(f"论文 {paper_id} 缺少非空 reference_entry")
        raw_highlights = paper.get("author_highlights")
        if not isinstance(raw_highlights, list):
            raise ValueError(f"论文 {paper_id} 的 author_highlights 必须是数组")
        highlights = [str(item).strip() for item in raw_highlights if str(item).strip()]
        if not highlights:
            raise ValueError(f"论文 {paper_id} 的 author_highlights 不能为空")

        allowed_citation_ids.append(paper_id)
        reference_entries[paper_id] = reference_entry
        author_highlights[paper_id] = highlights
        model_papers.append(
            {
                key: paper[key]
                for key in ("paper_id", "title", "abstract", "metadata", "reference_entry")
                if key in paper
            }
        )

    return PaperInputs(
        papers=papers,
        model_papers=model_papers,
        allowed_citation_ids=allowed_citation_ids,
        reference_entries=reference_entries,
        author_highlights=author_highlights,
    )
