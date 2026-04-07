"""共享的 agent 上下文裁剪 helper。"""

from __future__ import annotations

from typing import Any

from review_pipeline.agent_contracts.common import HighlightPayload, ReferenceRegistry
from review_pipeline.contracts import dedupe_string_list


def _normalize_allowed_paper_ids(allowed_paper_ids: list[str]) -> list[str]:
    """规范化允许透传的 paper_id 集合，并在空集合时直接报错。"""
    normalized_ids = dedupe_string_list(allowed_paper_ids)
    if not normalized_ids:
        raise ValueError("allowed_paper_ids must not be empty when pruning agent context")
    return normalized_ids


def scope_highlight_payload(
    highlight_payload: dict[str, Any],
    *,
    allowed_paper_ids: list[str],
) -> dict[str, Any]:
    """按论文子集裁剪注入给 agent 的 highlight payload。"""
    normalized_payload = HighlightPayload.model_validate(highlight_payload).model_dump(
        mode="json",
        exclude_none=True,
    )
    allowed_ids = set(_normalize_allowed_paper_ids(allowed_paper_ids))
    scoped_papers = [
        paper
        for paper in normalized_payload["papers"]
        if isinstance(paper, dict) and str(paper.get("paper_id")) in allowed_ids
    ]
    if not scoped_papers:
        raise ValueError("highlight_payload pruning removed all papers")

    normalized_payload["papers"] = scoped_papers
    return HighlightPayload.model_validate(normalized_payload).model_dump(
        mode="json",
        exclude_none=True,
    )


def scope_reference_registry(
    reference_registry: dict[str, Any],
    *,
    allowed_paper_ids: list[str],
) -> dict[str, Any]:
    """按论文子集裁剪 reference_registry，同时保留原有引用条目内容。"""
    normalized_registry = ReferenceRegistry.model_validate(reference_registry).model_dump(
        mode="json",
        exclude_none=True,
    )
    allowed_ids = set(_normalize_allowed_paper_ids(allowed_paper_ids))
    ordered_paper_ids = [
        paper_id
        for paper_id in normalized_registry["ordered_paper_ids"]
        if paper_id in allowed_ids and paper_id in normalized_registry["entries"]
    ]
    if not ordered_paper_ids:
        raise ValueError("reference_registry pruning removed all papers")

    normalized_registry["ordered_paper_ids"] = ordered_paper_ids
    normalized_registry["entries"] = {
        paper_id: normalized_registry["entries"][paper_id]
        for paper_id in ordered_paper_ids
    }
    normalized_registry["count"] = len(ordered_paper_ids)
    return ReferenceRegistry.model_validate(normalized_registry).model_dump(
        mode="json",
        exclude_none=True,
    )
