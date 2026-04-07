"""高亮离线响应生成器。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from review_pipeline.llm.adapter import invoke_json

from .builder import (
    build_r3_prompt,
    build_r5_prompt,
    parse_r3_response,
    parse_r5_response,
)


HighlightGeneratableRepresentation = Literal["r3", "r5"]


def generate_highlight_responses(
    model: Any,
    representation: HighlightGeneratableRepresentation,
    papers: list[dict[str, Any]],
    output_dir: Path,
    *,
    skip_existing: bool = True,
    stream: bool = False,
    stream_print: bool = False,
) -> dict[str, int]:
    """按论文逐篇调用模型，生成离线高亮响应文件。"""

    output_dir.mkdir(parents=True, exist_ok=True)
    logs_dir = output_dir / "_logs"
    logs_dir.mkdir(parents=True, exist_ok=True)

    generated = 0
    skipped = 0
    for index, paper in enumerate(papers, start=1):
        paper_id = _require_paper_id(paper)
        output_path = output_dir / f"{paper_id}.json"
        if skip_existing and output_path.exists():
            skipped += 1
            continue

        stream_handler = None
        if stream and stream_print:
            print(f"\n[{representation}:{paper_id}] ", end="", flush=True)
            stream_handler = lambda piece: print(piece, end="", flush=True)

        normalized_payload = _generate_validated_response(
            model=model,
            representation=representation,
            paper=paper,
            paper_id=paper_id,
            stream=stream,
            stream_handler=stream_handler,
            request_dump_path=logs_dir / f"{index:03d}_{paper_id}_{representation}_request.txt",
            response_dump_path=logs_dir / f"{index:03d}_{paper_id}_{representation}_response_raw.txt",
        )
        if stream and stream_print:
            print("", flush=True)

        output_path.write_text(
            json.dumps(normalized_payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        generated += 1

    return {
        "generated": generated,
        "skipped": skipped,
        "total": len(papers),
    }


def normalize_generated_response(
    representation: HighlightGeneratableRepresentation,
    paper_id: str,
    raw_payload: dict[str, Any],
) -> dict[str, Any]:
    """将模型响应规范化为可落盘的离线响应对象。"""

    if representation == "r3":
        response_text = json.dumps(raw_payload, ensure_ascii=False)
        parsed = parse_r3_response(paper_id=paper_id, response_text=response_text)
        return {
            "highlight_units": [
                unit.model_dump(mode="json")
                for unit in parsed["highlight_units"]
            ]
        }

    response_text = json.dumps(raw_payload, ensure_ascii=False)
    parsed = parse_r5_response(paper_id=paper_id, response_text=response_text)
    return {
        "claim_cards": [
            card.model_dump(mode="json")
            for card in parsed["claim_cards"]
        ]
    }


def _build_prompt(representation: HighlightGeneratableRepresentation, paper: dict[str, Any]) -> str:
    if representation == "r3":
        return build_r3_prompt(paper)
    return build_r5_prompt(paper)


def _generate_validated_response(
    model: Any,
    representation: HighlightGeneratableRepresentation,
    paper: dict[str, Any],
    paper_id: str,
    *,
    max_retries: int = 2,
    stream: bool = False,
    stream_handler: Any = None,
    request_dump_path: Path | None = None,
    response_dump_path: Path | None = None,
) -> dict[str, Any]:
    last_error: Exception | None = None
    for _ in range(max_retries + 1):
        try:
            # 真实模型输出只要不满足约定合同，就按失败重试，而不是做形状兼容。
            raw_payload = invoke_json(
                model=model,
                agent_name=f"highlight_{representation}",
                prompt_text=_build_prompt(representation, paper),
                payload={},
                max_retries=0,
                stream=stream,
                stream_handler=stream_handler,
                request_dump_path=request_dump_path,
                response_dump_path=response_dump_path,
            )
            return normalize_generated_response(
                representation=representation,
                paper_id=paper_id,
                raw_payload=raw_payload,
            )
        except Exception as exc:  # pragma: no cover
            last_error = exc
    raise RuntimeError(
        f"highlight_{representation} failed contract validation after retries: {last_error}"
    )


def _require_paper_id(paper: dict[str, Any]) -> str:
    paper_id = str(paper.get("paper_id", "")).strip()
    if not paper_id:
        raise ValueError("Each paper must include a non-empty paper_id")
    return paper_id
