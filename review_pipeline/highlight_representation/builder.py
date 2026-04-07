"""高亮表征工件构建与离线响应解析。"""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from review_pipeline.agent_contracts.common import (
    HighlightEvidenceRef,
    HighlightFacet,
    HighlightPayload,
    HighlightRepresentation,
    R1HighlightUnit,
    R3HighlightUnit,
    R5ClaimCard,
)
from review_pipeline.highlight_representation.models import (
    DEFAULT_HIGHLIGHT_SOURCE,
    DEFAULT_SCHEMA_VERSION,
    DEFAULT_TAGSET_VERSION,
    HighlightRepresentationManifest,
    artifact_filename,
)


TAGSET: tuple[HighlightFacet, ...] = (
    "research_object",
    "proposed_idea",
    "technical_key",
    "empirical_gain",
    "practical_value",
    "limitation",
    "other",
)


def build_r1_payload(topic_id: str, papers: list[dict[str, Any]]) -> dict[str, Any]:
    """从原始论文记录中提取 R1 表征。"""

    payload = {
        "topic_id": topic_id,
        "representation": "r1",
        "source": DEFAULT_HIGHLIGHT_SOURCE,
        "schema_version": DEFAULT_SCHEMA_VERSION,
        "papers": [
            {
                "paper_id": paper_id,
                "highlight_units": [
                    R1HighlightUnit(highlight_id=f"{paper_id}_h{index}", text=text).model_dump(mode="json")
                    for index, text in enumerate(_extract_author_highlights(paper), start=1)
                ],
            }
            for paper in papers
            for paper_id in [_require_paper_id(paper)]
        ],
    }
    return HighlightPayload.model_validate(payload).model_dump(mode="json")


def build_r3_payload_from_responses(topic_id: str, papers: list[dict[str, Any]], response_dir: Path) -> dict[str, Any]:
    """按论文顺序聚合离线 R3 响应。"""

    return _build_payload_from_response_dir(
        topic_id=topic_id,
        representation="r3",
        papers=papers,
        response_dir=response_dir,
        parser=parse_r3_response,
    )


def build_r3_prompt(paper: dict[str, Any]) -> str:
    """构造 R3 facet 标注 prompt。"""

    paper_id = _require_paper_id(paper)
    title = str(paper.get("title", "")).strip()
    abstract = str(paper.get("abstract", "")).strip()
    highlights = _extract_author_highlights(paper)
    numbered_highlights = "\n".join(
        f"- author_highlights[{index}]: {text}"
        for index, text in enumerate(highlights, start=1)
    )
    tagset_text = ", ".join(TAGSET)
    return (
        f"你正在为论文 {paper_id} 生成 R3 facet-tagged highlights。\n"
        f"标题: {title}\n"
        f"摘要: {abstract}\n"
        f"作者高亮:\n{numbered_highlights}\n"
        f"可用 facet 标签: {tagset_text}\n"
        "请严格返回一个 JSON 对象，顶层唯一键必须是 highlight_units。\n"
        "返回格式示例:\n"
        '{\n  "highlight_units": [\n    {\n      "highlight_id": "author_highlights[1]",\n      "text": "示例高亮",\n      "facet": "technical_key"\n    }\n  ]\n}\n'
        "要求:\n"
        "1. 不要返回数组。\n"
        "2. 不要使用 highlights 等其他顶层键名。\n"
        "3. highlight_id 必须直接使用 author_highlights[n] 字符串。\n"
        "4. facet 必须是单个字符串，且只能从给定标签集中选一个。\n"
        "5. 不要输出 Markdown、代码块、解释文本或额外字段。"
    )


def parse_r3_response(paper_id: str, response_text: str) -> dict[str, Any]:
    """解析 R3 离线响应。"""

    payload = _load_json_object(response_text)
    units = payload.get("highlight_units")
    if not isinstance(units, list):
        raise ValueError("R3 response must contain highlight_units")
    return {
        "paper_id": paper_id,
        "highlight_units": [R3HighlightUnit.model_validate(unit) for unit in units],
    }


def build_r5_payload_from_responses(topic_id: str, papers: list[dict[str, Any]], response_dir: Path) -> dict[str, Any]:
    """按论文顺序聚合离线 R5 响应。"""

    return _build_payload_from_response_dir(
        topic_id=topic_id,
        representation="r5",
        papers=papers,
        response_dir=response_dir,
        parser=parse_r5_response,
    )


def build_r5_prompt(paper: dict[str, Any]) -> str:
    """构造 R5 claim card prompt。"""

    paper_id = _require_paper_id(paper)
    title = str(paper.get("title", "")).strip()
    abstract = str(paper.get("abstract", "")).strip()
    highlights = _extract_author_highlights(paper)
    numbered_highlights = "\n".join(
        f"- author_highlights[{index}]: {text}"
        for index, text in enumerate(highlights, start=1)
    )
    tagset_text = ", ".join(TAGSET)
    return (
        f"你正在为论文 {paper_id} 生成 R5 claim cards。\n"
        f"标题: {title}\n"
        f"摘要: {abstract}\n"
        f"作者高亮:\n{numbered_highlights}\n"
        f"claim_type 必须来自: {tagset_text}\n"
        "请严格返回一个 JSON 对象，顶层唯一键必须是 claim_cards。\n"
        "返回格式示例:\n"
        '{\n  "claim_cards": [\n    {\n      "claim_id": "paper_001_c1",\n      "claim_text": "示例陈述",\n      "claim_type": "technical_key",\n      "evidence_refs": [\n        {\n          "source": "author_highlights",\n          "ref": "author_highlights[1]",\n          "text": "示例证据"\n        }\n      ]\n    }\n  ]\n}\n'
        "要求:\n"
        "1. 不要返回数组。\n"
        "2. 不要使用 claims 等其他顶层键名。\n"
        "3. claim_id 必须是字符串。\n"
        "4. claim_type 必须是单个字符串，且只能从给定标签集中选一个。\n"
        "5. evidence_refs 必须是对象数组。\n"
        "6. 不要输出 Markdown、代码块、解释文本或额外字段。"
    )


def parse_r5_response(paper_id: str, response_text: str) -> dict[str, Any]:
    """解析 R5 离线响应。"""

    payload = _load_json_object(response_text)
    claim_cards = payload.get("claim_cards")
    if not isinstance(claim_cards, list):
        raise ValueError("R5 response must contain claim_cards")

    normalized_claim_cards: list[R5ClaimCard] = []
    for card in claim_cards:
        if not isinstance(card, dict):
            raise ValueError("R5 claim_cards must be objects")
        evidence_refs = card.get("evidence_refs")
        if not isinstance(evidence_refs, list):
            raise ValueError("R5 claim_cards must contain evidence_refs")
        normalized_claim_cards.append(
            R5ClaimCard(
                claim_id=str(card.get("claim_id", "")).strip(),
                claim_text=str(card.get("claim_text", "")).strip(),
                claim_type=card.get("claim_type"),
                evidence_refs=[HighlightEvidenceRef.model_validate(item) for item in evidence_refs],
            )
        )

    return {
        "paper_id": paper_id,
        "claim_cards": normalized_claim_cards,
    }


def write_highlight_representation_bundle(
    output_dir: Path,
    papers_file: Path,
    payloads: dict[str, dict[str, Any]],
    builder_model: str | None = None,
    builder_prompt_version: str | None = None,
    tagset_version: str = DEFAULT_TAGSET_VERSION,
) -> tuple[Path, dict[str, Path]]:
    """将一组表征工件与 manifest 落盘。"""

    output_dir.mkdir(parents=True, exist_ok=True)
    artifact_paths: dict[str, Path] = {}
    topic_id: str | None = None

    for representation, payload in payloads.items():
        validated_payload = HighlightPayload.model_validate(payload).model_dump(mode="json")
        topic_id = topic_id or str(validated_payload["topic_id"])
        filename = artifact_filename(representation)
        artifact_path = output_dir / filename
        artifact_path.write_text(json.dumps(validated_payload, ensure_ascii=False, indent=2), encoding="utf-8")
        artifact_paths[representation] = artifact_path

    if topic_id is None:
        raise ValueError("payloads must not be empty")

    manifest = HighlightRepresentationManifest(
        topic_id=topic_id,
        source=DEFAULT_HIGHLIGHT_SOURCE,
        papers_file=str(papers_file).replace("\\", "/"),
        schema_version=DEFAULT_SCHEMA_VERSION,
        tagset_version=tagset_version,
        builder_model=builder_model,
        builder_prompt_version=builder_prompt_version,
        built_at=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        artifacts={representation: path.name for representation, path in artifact_paths.items()},
    )
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest.model_dump(mode="json"), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return manifest_path, artifact_paths


def _load_json_object(response_text: str) -> dict[str, Any]:
    payload = json.loads(response_text)
    if not isinstance(payload, dict):
        raise ValueError("Response payload must be a JSON object")
    return payload


def _build_payload_from_response_dir(
    topic_id: str,
    representation: HighlightRepresentation,
    papers: list[dict[str, Any]],
    response_dir: Path,
    parser: Callable[[str, str], dict[str, Any]],
) -> dict[str, Any]:
    response_dir = response_dir.resolve()
    paper_payloads = [
        parser(paper_id, _load_response_text(response_dir=response_dir, paper_id=paper_id))
        for paper in papers
        for paper_id in [_require_paper_id(paper)]
    ]
    payload = {
        "topic_id": topic_id,
        "representation": representation,
        "source": DEFAULT_HIGHLIGHT_SOURCE,
        "schema_version": DEFAULT_SCHEMA_VERSION,
        "papers": paper_payloads,
    }
    return HighlightPayload.model_validate(payload).model_dump(mode="json")


def _load_response_text(response_dir: Path, paper_id: str) -> str:
    response_path = response_dir / f"{paper_id}.json"
    if not response_path.exists():
        raise FileNotFoundError(f"Offline response file not found: {response_path}")
    return response_path.read_text(encoding="utf-8")


def _require_paper_id(paper: dict[str, Any]) -> str:
    paper_id = str(paper.get("paper_id", "")).strip()
    if not paper_id:
        raise ValueError("Each paper must include a non-empty paper_id")
    return paper_id


def _extract_author_highlights(paper: dict[str, Any]) -> list[str]:
    highlights = paper.get("author_highlights")
    if not isinstance(highlights, list):
        raise ValueError(
            f"Paper {paper.get('paper_id', '<unknown>')} is missing author_highlights required by the new plan"
        )

    normalized = [str(item).strip() for item in highlights if str(item).strip()]
    if not normalized:
        raise ValueError(f"Paper {paper.get('paper_id', '<unknown>')} has no usable author_highlights")
    return normalized
