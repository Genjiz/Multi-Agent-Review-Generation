"""Build reference_registry from papers.jsonl."""

from __future__ import annotations

import argparse
import json
from collections import OrderedDict
from pathlib import Path
from typing import Any

from review_pipeline.validation.schema_runtime import load_schema_file, validate_payload


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"papers.jsonl not found: {path}")
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for index, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON at line {index}: {exc}") from exc
            if not isinstance(obj, dict):
                raise ValueError(f"Line {index} is not a JSON object")
            rows.append(obj)
    return rows


def entry_from_paper(paper: dict[str, Any], citation_index: int) -> dict[str, Any]:
    paper_id = str(paper.get("paper_id", "")).strip()
    title = str(paper.get("title", "")).strip()
    metadata = paper.get("metadata", {}) or {}
    if not isinstance(metadata, dict):
        metadata = {}

    return {
        "paper_id": paper_id,
        "citation_index": citation_index,
        "citation_tag_numeric": f"[{citation_index}]",
        "citation_tag_id": f"[@{paper_id}]",
        "reference_entry": str(paper.get("reference_entry", "")).strip(),
        "title": title,
        "metadata": {
            "year": metadata.get("year"),
            "venue": metadata.get("venue", ""),
            "doi": metadata.get("doi", ""),
            "authors": metadata.get("authors", ""),
            "keywords": metadata.get("keywords", ""),
        },
    }


def build_registry(papers: list[dict[str, Any]], source_path: Path) -> dict[str, Any]:
    entries: "OrderedDict[str, dict[str, Any]]" = OrderedDict()
    warnings: list[str] = []

    for paper in papers:
        paper_id = str(paper.get("paper_id", "")).strip()
        if not paper_id:
            warnings.append("Skipped one row with empty paper_id.")
            continue
        if paper_id in entries:
            warnings.append(f"Duplicate paper_id found, kept first occurrence: {paper_id}")
            continue

        citation_index = len(entries) + 1
        entry = entry_from_paper(paper, citation_index)
        if not entry["reference_entry"]:
            warnings.append(f"paper_id={paper_id} has empty reference_entry.")
        entries[paper_id] = entry

    return {
        "registry_version": 1,
        "source_papers_jsonl": str(source_path).replace("\\", "/"),
        "count": len(entries),
        "ordered_paper_ids": list(entries.keys()),
        "entries": entries,
        "warnings": warnings,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build reference_registry from papers.jsonl")
    parser.add_argument("--papers-jsonl", default="data/topics/topic_001/papers.jsonl", help="Path to papers.jsonl")
    parser.add_argument(
        "--output-json",
        default="data/topics/topic_001/reference_registry.json",
        help="Path to output reference_registry.json",
    )
    parser.add_argument(
        "--schema-reference-registry",
        default="schemas/reference_registry.schema.json",
        help="Path to reference_registry schema JSON",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    papers_path = Path(args.papers_jsonl)
    output_path = Path(args.output_json)
    schema_path = Path(args.schema_reference_registry)

    papers = load_jsonl(papers_path)
    registry = build_registry(papers=papers, source_path=papers_path)
    schema = load_schema_file(schema_path)
    validate_payload(registry, schema, schema_name=str(schema_path))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(registry, handle, ensure_ascii=False, indent=2)
        handle.write("\n")

    print(
        f"Done. entries={registry['count']}, warnings={len(registry['warnings'])}, "
        f"schema_validated={schema_path}, output={output_path}"
    )


if __name__ == "__main__":
    main()
