"""按论文逐篇生成 R3/R5 离线高亮响应。"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from review_pipeline.config import load_run_config
from review_pipeline.highlight_representation.generator import (
    HighlightGeneratableRepresentation,
    generate_highlight_responses,
)
from review_pipeline.llm.adapter import LLMRuntimeConfig, create_model
from review_pipeline.runtime_env import load_dotenv_if_exists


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
    parser = argparse.ArgumentParser(description="Generate offline highlight responses")
    parser.add_argument(
        "--run-config",
        default="configs/run.yaml",
        help="Path to run.yaml used for LLM runtime settings",
    )
    parser.add_argument(
        "--representation",
        required=True,
        choices=("r3", "r5"),
        help="Highlight representation to generate",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Directory to write <paper_id>.json responses; defaults to highlight_representations/<representation>_responses",
    )
    parser.add_argument(
        "--papers-file",
        default=None,
        help="Optional override for papers.jsonl path; defaults to input.papers_file from run.yaml",
    )
    parser.add_argument(
        "--paper-id",
        action="append",
        default=None,
        help="Optional paper_id filter; may be repeated",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional max paper count after filtering",
    )
    parser.add_argument(
        "--overwrite-existing",
        action="store_true",
        help="Overwrite existing <paper_id>.json files instead of skipping them",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config_path = Path(args.run_config).resolve()
    resolved_config = load_run_config(config_path)
    load_dotenv_if_exists(PROJECT_ROOT / ".env")

    papers_file = _resolve_papers_file(
        config_path=config_path,
        configured_papers_file=resolved_config["input"].get("papers_file"),
        override_papers_file=args.papers_file,
    )
    papers = _select_papers(
        papers=load_jsonl(papers_file),
        paper_ids=args.paper_id or [],
        limit=args.limit,
    )
    output_dir = _resolve_output_dir(
        representation=args.representation,
        output_dir=args.output_dir,
        papers_file=papers_file,
    )

    model, stream_enabled, stream_print = _create_runtime_model(
        llm_cfg=resolved_config["runtime"].get("llm", {}) or {}
    )
    summary = generate_highlight_responses(
        model=model,
        representation=args.representation,
        papers=papers,
        output_dir=output_dir,
        skip_existing=not args.overwrite_existing,
        stream=stream_enabled,
        stream_print=stream_print,
    )

    print(str(output_dir).replace("\\", "/"))
    print(
        f"generated={summary['generated']} skipped={summary['skipped']} total={summary['total']}"
    )


def _resolve_papers_file(
    config_path: Path,
    configured_papers_file: Any,
    override_papers_file: str | None,
) -> Path:
    if override_papers_file:
        return Path(override_papers_file).resolve()
    if not configured_papers_file:
        raise ValueError("input.papers_file must be configured in run.yaml or passed via --papers-file")
    return _resolve_path(str(configured_papers_file), config_path)


def _select_papers(
    papers: list[dict[str, Any]],
    paper_ids: list[str],
    limit: int | None,
) -> list[dict[str, Any]]:
    requested_ids = {paper_id.strip() for paper_id in paper_ids if paper_id and paper_id.strip()}
    filtered = [
        paper
        for paper in papers
        if not requested_ids or str(paper.get("paper_id", "")).strip() in requested_ids
    ]
    if limit is not None:
        filtered = filtered[:limit]
    if not filtered:
        raise ValueError("No papers selected for highlight response generation")
    return filtered


def _resolve_output_dir(
    representation: HighlightGeneratableRepresentation,
    output_dir: str | None,
    papers_file: Path,
) -> Path:
    if output_dir:
        return Path(output_dir).resolve()
    return (papers_file.parent / "highlight_representations" / f"{representation}_responses").resolve()


def _resolve_path(path_str: str, config_path: Path) -> Path:
    path = Path(path_str)
    if path.is_absolute():
        return path.resolve()
    return (config_path.parent.parent / path).resolve()


def _create_runtime_model(llm_cfg: dict[str, Any]) -> tuple[Any, bool, bool]:
    api_key_env = llm_cfg.get("api_key_env")
    if not api_key_env:
        raise ValueError("runtime.llm.api_key_env must be configured in run.yaml")
    api_key = os.getenv(str(api_key_env))
    if not api_key:
        raise ValueError(
            f"Missing API key for env var '{api_key_env}'. "
            "Set it in system env or project .env file."
        )

    temperature_raw = llm_cfg.get("temperature")
    max_tokens_raw = llm_cfg.get("max_tokens")
    extra_body_raw = llm_cfg.get("extra_body")
    stream_enabled = bool(llm_cfg.get("stream", False))
    stream_print = bool(llm_cfg.get("stream_print", True))
    if extra_body_raw is not None and not isinstance(extra_body_raw, dict):
        raise ValueError("runtime.llm.extra_body must be an object in run.yaml")

    runtime_cfg = LLMRuntimeConfig(
        adapter=str(llm_cfg.get("adapter")),
        model=str(llm_cfg.get("model")),
        base_url=str(llm_cfg.get("base_url")) if llm_cfg.get("base_url") else None,
        api_key=api_key,
        temperature=float(temperature_raw) if temperature_raw is not None else None,
        max_tokens=int(max_tokens_raw) if max_tokens_raw is not None else None,
        extra_body=dict(extra_body_raw) if isinstance(extra_body_raw, dict) else None,
    )
    return create_model(runtime_cfg), stream_enabled, stream_print


if __name__ == "__main__":
    main()
