"""最终综述的顺序编码制引用格式化辅助。"""

from __future__ import annotations

import re
from typing import Any

from review_pipeline.validation.reference_consistency import canonicalize_citation_paper_id


_PAPER_ID_PATTERN = re.compile(r"@([A-Za-z_][A-Za-z0-9_.:\-]*)")
_BRACKET_PATTERN = re.compile(r"\[([^\]]+)\]")
_ADJACENT_NUMERIC_PATTERN = re.compile(r"\[(\d+(?:,\d+)*)\]\s*\[(\d+(?:,\d+)*)\]")


def _dedupe_preserve_order(values: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in values:
        token = str(item).strip()
        if not token or token in seen:
            continue
        seen.add(token)
        out.append(token)
    return out


def _extract_cited_paper_ids(
    review_markdown: str,
    valid_ids: set[str],
) -> tuple[list[str], list[str]]:
    cited_ids: list[str] = []
    unknown_ids: list[str] = []
    for match in _PAPER_ID_PATTERN.finditer(review_markdown):
        token = match.group(1).strip()
        normalized_token = canonicalize_citation_paper_id(token, valid_ids)
        if normalized_token is not None:
            cited_ids.append(normalized_token)
        else:
            unknown_ids.append(token)
    return _dedupe_preserve_order(cited_ids), _dedupe_preserve_order(unknown_ids)


def _strip_reference_section(review_markdown: str) -> str:
    lines = str(review_markdown).splitlines()
    for index, line in enumerate(lines):
        if line.strip() == "## 参考文献":
            return "\n".join(lines[:index]).rstrip()
    return str(review_markdown).rstrip()


def _build_used_reference_registry(
    reference_registry: dict[str, Any],
    cited_paper_ids: list[str],
    unknown_cited_ids: list[str] | None = None,
) -> tuple[dict[str, int], dict[str, Any], list[dict[str, Any]]]:
    entries = reference_registry.get("entries")
    if not isinstance(entries, dict):
        raise ValueError("reference_registry.entries must be an object")

    ordered_cited_ids = _dedupe_preserve_order(cited_paper_ids)
    paper_id_to_index: dict[str, int] = {}
    formatted_entries: dict[str, Any] = {}
    citations: list[dict[str, Any]] = []
    registry_warnings = list(reference_registry.get("warnings", []))
    for paper_id in unknown_cited_ids or []:
        registry_warnings.append(f"Skipped unknown cited paper_id during formatting: {paper_id}")
    valid_cited_ids: list[str] = []

    for paper_id in ordered_cited_ids:
        entry = entries.get(paper_id)
        if not isinstance(entry, dict):
            # 真实 live 输出可能混入伪造 paper_id；这里保留合法引用并记录告警，避免整条 run 中断。
            registry_warnings.append(f"Skipped unknown cited paper_id during formatting: {paper_id}")
            continue

        valid_cited_ids.append(paper_id)

    for citation_index, paper_id in enumerate(valid_cited_ids, start=1):
        entry = entries[paper_id]

        paper_id_to_index[paper_id] = citation_index
        formatted_entry = dict(entry)
        formatted_entry["citation_index"] = citation_index
        formatted_entry["citation_tag_numeric"] = f"[{citation_index}]"
        formatted_entry["citation_tag_id"] = f"[@{paper_id}]"
        formatted_entries[paper_id] = formatted_entry
        citations.append(
            {
                "paper_id": paper_id,
                "citation_index": citation_index,
                "citation_tag_numeric": f"[{citation_index}]",
                "citation_tag_id": f"[@{paper_id}]",
                "reference_entry": str(formatted_entry.get("reference_entry", "")).strip(),
                "title": str(formatted_entry.get("title", "")).strip(),
            }
        )

    formatted_registry = {
        "registry_version": reference_registry.get("registry_version", 1),
        "source_papers_jsonl": reference_registry.get("source_papers_jsonl", ""),
        "count": len(valid_cited_ids),
        "ordered_paper_ids": valid_cited_ids,
        "entries": formatted_entries,
        "warnings": registry_warnings,
    }
    return paper_id_to_index, formatted_registry, citations


def _replace_bracket_citations(
    review_body: str,
    paper_id_to_index: dict[str, int],
    valid_ids: set[str],
) -> str:
    def _replace(match: re.Match[str]) -> str:
        inside = match.group(1)
        if "@" not in inside:
            return match.group(0)

        raw_tokens = re.split(r"[,\s;]+", inside)
        paper_ids = [token.lstrip("@").strip() for token in raw_tokens if token.strip()]
        numeric_tokens: list[str] = []
        for paper_id in paper_ids:
            normalized_paper_id = canonicalize_citation_paper_id(paper_id, valid_ids)
            if normalized_paper_id is None:
                continue
            citation_index = paper_id_to_index.get(normalized_paper_id)
            if citation_index is None:
                continue
            numeric_tokens.append(str(citation_index))
        if not numeric_tokens:
            return ""
        return f"[{','.join(_dedupe_preserve_order(numeric_tokens))}]"

    normalized = _BRACKET_PATTERN.sub(_replace, review_body)

    while True:
        merged = _ADJACENT_NUMERIC_PATTERN.sub(
            lambda match: (
                f"[{','.join(_dedupe_preserve_order(match.group(1).split(',') + match.group(2).split(',')))}]"
            ),
            normalized,
        )
        if merged == normalized:
            return merged
        normalized = merged


def _build_reference_lines(citations: list[dict[str, Any]]) -> list[str]:
    lines = ["## 参考文献"]
    for item in citations:
        citation_index = int(item["citation_index"])
        reference_entry = str(item.get("reference_entry", "")).strip()
        if not reference_entry:
            reference_entry = str(item.get("title", "")).strip() or str(item["paper_id"])
        lines.append(f"[{citation_index}] {reference_entry}")
    return lines


def format_review_markdown_for_jqxb(
    *,
    review_markdown: str,
    reference_registry: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    """把最终综述格式化为顺序编码制正文 + 文末参考文献列表。"""
    base_review = _strip_reference_section(review_markdown)
    entries = reference_registry.get("entries")
    valid_ids = set(entries.keys()) if isinstance(entries, dict) else set()
    cited_paper_ids, unknown_cited_ids = _extract_cited_paper_ids(base_review, valid_ids)

    if not cited_paper_ids:
        citation_map = {
            "citation_style": "jqxb_numeric",
            "citations": [],
            "reference_registry": {
                "registry_version": reference_registry.get("registry_version", 1),
                "source_papers_jsonl": reference_registry.get("source_papers_jsonl", ""),
                "count": 0,
                "ordered_paper_ids": [],
                "entries": {},
                "warnings": list(reference_registry.get("warnings", []))
                + [f"Skipped unknown cited paper_id during formatting: {paper_id}" for paper_id in unknown_cited_ids],
            },
        }
        return base_review.rstrip() + "\n", citation_map

    paper_id_to_index, formatted_reference_registry, citations = _build_used_reference_registry(
        reference_registry=reference_registry,
        cited_paper_ids=cited_paper_ids,
        unknown_cited_ids=unknown_cited_ids,
    )
    formatted_body = _replace_bracket_citations(base_review, paper_id_to_index, valid_ids).rstrip()
    formatted_review = formatted_body + "\n\n" + "\n".join(_build_reference_lines(citations)) + "\n"
    citation_map = {
        "citation_style": "jqxb_numeric",
        "citations": citations,
        "reference_registry": formatted_reference_registry,
    }
    return formatted_review, citation_map
