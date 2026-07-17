"""按稳定 topic ID 准备一个主题的全部标准实验输入。"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Sequence

from methods.generation.shared.topic_io import load_topic

from .build_highlight_representation import build_r1_payload, write_r1_bundle
from .build_reference_registry import build_reference_registry, write_reference_registry
from .convert_xlsx_to_papers_jsonl import load_records


@dataclass(frozen=True, slots=True)
class PreparationSummary:
    """主题数据准备完成后的数量摘要。"""

    topic_id: str
    topic_directory: Path
    paper_count: int
    skipped_blank_rows: int


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="按 topic ID 准备标准主题输入")
    parser.add_argument("--topic-id", required=True)
    return parser


def prepare_topic(*, project_root: Path, topic_id: str) -> PreparationSummary:
    """只写入索引解析出的 data/topics 主题目录，不接受自由输出路径。"""

    topic = load_topic(topic_id, project_root=Path(project_root).resolve())
    papers, skipped = load_records(xlsx_path=topic.source_table)
    topic.papers.write_text(
        "".join(json.dumps(paper, ensure_ascii=False) + "\n" for paper in papers),
        encoding="utf-8",
        newline="\n",
    )
    registry = build_reference_registry(papers=papers, source_path=topic.papers)
    write_reference_registry(topic.reference_registry, registry)
    r1_payload = build_r1_payload(topic_id=topic.topic_id, papers=papers)
    write_r1_bundle(
        output_dir=topic.highlight_representations,
        papers_path=topic.papers,
        payload=r1_payload,
    )
    topic.topic_manifest.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "topic_id": topic.topic_id,
                "title": topic.title,
                "paper_count": len(papers),
                "source_table": topic.source_table.name,
                "papers_file": topic.papers.name,
                "reference_registry": topic.reference_registry.name,
                "highlight_representations": {
                    "r1": "highlight_representations/r1_author_highlights.json"
                },
                "prepared_at": datetime.now(UTC).isoformat(),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return PreparationSummary(
        topic_id=topic.topic_id,
        topic_directory=topic.directory,
        paper_count=len(papers),
        skipped_blank_rows=skipped,
    )


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    project_root = Path(__file__).resolve().parents[2]
    summary = prepare_topic(project_root=project_root, topic_id=arguments.topic_id)
    print(
        f"prepared: {summary.topic_id}, papers={summary.paper_count}, "
        f"skipped={summary.skipped_blank_rows}, directory={summary.topic_directory}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
