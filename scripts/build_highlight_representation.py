"""构建高亮表征工件的命令行入口。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from review_pipeline.agent_contracts.common import HighlightRepresentation
from review_pipeline.highlight_representation.builder import (
    build_r1_payload,
    build_r3_payload_from_responses,
    build_r5_payload_from_responses,
    write_highlight_representation_bundle,
)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    """读取 papers.jsonl。"""

    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            text = line.strip()
            if not text:
                continue
            payload = json.loads(text)
            if not isinstance(payload, dict):
                raise ValueError(f"Invalid JSON object line in {path}")
            rows.append(payload)
    return rows


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build highlight representation artifacts")
    parser.add_argument("--topic-id", required=True, help="Topic id for the payload shell")
    parser.add_argument("--papers-file", required=True, help="Path to papers.jsonl")
    parser.add_argument("--output-dir", required=True, help="Output directory for artifacts")
    parser.add_argument(
        "--representations",
        nargs="+",
        choices=("r1", "r3", "r5"),
        default=["r1"],
        help="Representations to build. Defaults to r1.",
    )
    parser.add_argument(
        "--r3-response-dir",
        help="Directory containing offline R3 responses named <paper_id>.json",
    )
    parser.add_argument(
        "--r5-response-dir",
        help="Directory containing offline R5 responses named <paper_id>.json",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    papers_file = Path(args.papers_file).resolve()
    output_dir = Path(args.output_dir).resolve()
    papers = load_jsonl(papers_file)
    payloads = build_payloads(
        topic_id=args.topic_id,
        papers=papers,
        representations=_normalize_representations(args.representations),
        r3_response_dir=args.r3_response_dir,
        r5_response_dir=args.r5_response_dir,
    )
    manifest_path, artifact_paths = write_highlight_representation_bundle(
        output_dir=output_dir,
        papers_file=papers_file,
        payloads=payloads,
    )
    print(str(manifest_path).replace("\\", "/"))
    for path in artifact_paths.values():
        print(str(path).replace("\\", "/"))


def build_payloads(
    topic_id: str,
    papers: list[dict[str, Any]],
    representations: list[HighlightRepresentation],
    r3_response_dir: str | None,
    r5_response_dir: str | None,
) -> dict[str, dict[str, Any]]:
    payloads: dict[str, dict[str, Any]] = {}
    for representation in representations:
        if representation == "r1":
            payloads["r1"] = build_r1_payload(topic_id=topic_id, papers=papers)
        elif representation == "r3":
            payloads["r3"] = build_r3_payload_from_responses(
                topic_id=topic_id,
                papers=papers,
                response_dir=_require_response_dir(
                    response_dir=r3_response_dir,
                    flag_name="--r3-response-dir",
                    representation="r3",
                ),
            )
        elif representation == "r5":
            payloads["r5"] = build_r5_payload_from_responses(
                topic_id=topic_id,
                papers=papers,
                response_dir=_require_response_dir(
                    response_dir=r5_response_dir,
                    flag_name="--r5-response-dir",
                    representation="r5",
                ),
            )
    return payloads


def _normalize_representations(values: list[str]) -> list[HighlightRepresentation]:
    normalized: list[HighlightRepresentation] = []
    for value in values:
        representation = value.lower()
        if representation not in ("r1", "r3", "r5"):
            raise ValueError(f"Unsupported representation: {value}")
        if representation not in normalized:
            normalized.append(representation)
    return normalized


def _require_response_dir(response_dir: str | None, flag_name: str, representation: str) -> Path:
    if not response_dir:
        raise ValueError(f"{flag_name} is required when building {representation}")
    return Path(response_dir).resolve()


if __name__ == "__main__":
    main()
