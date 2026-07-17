"""从作者提供的 highlights 构建 R1 冻结实验输入。"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def build_r1_payload(*, topic_id: str, papers: list[dict[str, Any]]) -> dict[str, Any]:
    paper_payloads: list[dict[str, Any]] = []
    for paper in papers:
        paper_id = str(paper.get("paper_id", "")).strip()
        if not paper_id:
            raise ValueError("R1 输入中的每篇论文都必须包含 paper_id")
        raw_highlights = paper.get("author_highlights")
        if not isinstance(raw_highlights, list):
            raise ValueError(f"论文 {paper_id} 的 author_highlights 必须是数组")
        highlights = [str(item).strip() for item in raw_highlights if str(item).strip()]
        paper_payloads.append(
            {
                "paper_id": paper_id,
                "highlight_units": [
                    {
                        "highlight_id": f"{paper_id}_h{index}",
                        "text": text,
                    }
                    for index, text in enumerate(highlights, start=1)
                ],
            }
        )
    return {
        "topic_id": topic_id,
        "representation": "r1",
        "source": "author_highlights",
        "schema_version": "1",
        "papers": paper_payloads,
    }


def write_r1_bundle(
    *,
    output_dir: Path,
    papers_path: Path,
    payload: dict[str, Any],
) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = output_dir / "r1_author_highlights.json"
    artifact_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    manifest = {
        "topic_id": payload["topic_id"],
        "source": "author_highlights",
        "papers_file": papers_path.as_posix(),
        "schema_version": "1",
        "built_at": datetime.now(UTC).isoformat(),
        "artifacts": {"r1": artifact_path.name},
    }
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return artifact_path, manifest_path
