"""流水线共享的 payload 规范化与策略一致性辅助函数。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


MODEL_VISIBLE_STRATEGY_KEYS = ("representation", "source")
MODEL_HIDDEN_KEYS = {
    "artifact_path",
    "generated_at_utc",
    "highlight_payload_meta",
    "notes",
    "schema_version",
    "strategy_id",
    "version",
}


def dedupe_string_list(values: Any) -> list[str]:
    """对字符串列表去重、去空白，并忽略非字符串项。"""
    if not isinstance(values, list):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for item in values:
        if not isinstance(item, str):
            continue
        token = item.strip()
        if not token or token in seen:
            continue
        seen.add(token)
        out.append(token)
    return out


def normalize_outline_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """规范化 planner 输出中的列表字段，减少重复 paper_id。"""
    coverage_plan = payload.get("coverage_plan")
    if isinstance(coverage_plan, list):
        for item in coverage_plan:
            if not isinstance(item, dict):
                continue
            item["paper_ids"] = dedupe_string_list(item.get("paper_ids"))
    return payload


def _normalize_section_matrix_payload(section_matrix: dict[str, Any]) -> dict[str, Any]:
    """规范化单个 section_matrix 内部的列表字段。"""
    section_matrix["dimensions"] = dedupe_string_list(section_matrix.get("dimensions"))

    items = section_matrix.get("items")
    if isinstance(items, list):
        for item in items:
            if not isinstance(item, dict):
                continue
            item.pop("section_id", None)
            item["supporting_paper_ids"] = dedupe_string_list(item.get("supporting_paper_ids"))

    claim_bank = section_matrix.get("claim_bank")
    if isinstance(claim_bank, list):
        for claim in claim_bank:
            if not isinstance(claim, dict):
                continue
            claim.pop("section_id", None)
            if "source_paper_ids" in claim:
                claim["source_paper_ids"] = dedupe_string_list(claim.get("source_paper_ids"))
    return section_matrix


def _build_section_matrices_from_flat_payload(flat_payload: dict[str, Any]) -> list[dict[str, Any]]:
    """把旧的扁平 comparison_matrix 输出归一化为 section-scoped 结构。"""
    base_dimensions = dedupe_string_list(flat_payload.get("dimensions"))
    grouped: dict[str, dict[str, Any]] = {}
    ordered_section_ids: list[str] = []

    def _ensure_section(section_id: str) -> dict[str, Any]:
        if section_id not in grouped:
            grouped[section_id] = {
                "section_id": section_id,
                "dimensions": list(base_dimensions),
                "items": [],
                "claim_bank": [],
            }
            ordered_section_ids.append(section_id)
        return grouped[section_id]

    items = flat_payload.get("items")
    if isinstance(items, list):
        for item in items:
            if not isinstance(item, dict):
                continue
            section_id = str(item.get("section_id") or "").strip()
            if not section_id:
                continue
            scoped_item = dict(item)
            scoped_item.pop("section_id", None)
            _ensure_section(section_id)["items"].append(scoped_item)

    claim_bank = flat_payload.get("claim_bank")
    if isinstance(claim_bank, list):
        for claim in claim_bank:
            if not isinstance(claim, dict):
                continue
            section_id = str(claim.get("section_id") or "").strip()
            if not section_id:
                continue
            scoped_claim = dict(claim)
            scoped_claim.pop("section_id", None)
            _ensure_section(section_id)["claim_bank"].append(scoped_claim)

    return [_normalize_section_matrix_payload(grouped[section_id]) for section_id in ordered_section_ids]


def normalize_comparison_matrix_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """规范化 comparator 输出，并兼容旧的扁平 comparison_matrix 结构。"""
    section_matrices = payload.get("section_matrices")
    if isinstance(section_matrices, list):
        payload["section_matrices"] = [
            _normalize_section_matrix_payload(section_matrix)
            for section_matrix in section_matrices
            if isinstance(section_matrix, dict)
        ]
    else:
        payload["section_matrices"] = _build_section_matrices_from_flat_payload(payload)

    payload.pop("dimensions", None)
    payload.pop("items", None)
    payload.pop("claim_bank", None)
    return payload


def normalize_claim_citation_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """规范化 claim_citation 中每条 claim 的引用论文列表。"""
    claims = payload.get("claims")
    if isinstance(claims, list):
        for claim in claims:
            if not isinstance(claim, dict):
                continue
            claim["cited_paper_ids"] = dedupe_string_list(claim.get("cited_paper_ids"))
    return payload


def normalize_section_writer_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """规范化章节草稿与嵌套的 claim_citation 结构。"""
    section_drafts = payload.get("section_drafts")
    if isinstance(section_drafts, list):
        for section in section_drafts:
            if not isinstance(section, dict):
                continue
            if "used_paper_ids" in section:
                section["used_paper_ids"] = dedupe_string_list(section.get("used_paper_ids"))

    claim_citation = payload.get("claim_citation")
    if isinstance(claim_citation, dict):
        payload["claim_citation"] = normalize_claim_citation_payload(claim_citation)
    return payload


def normalize_intro_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """规范化引言/结论阶段产物中的论文集合字段。"""
    if "used_paper_ids" in payload:
        payload["used_paper_ids"] = dedupe_string_list(payload.get("used_paper_ids"))
    return payload


def build_model_visible_payload(payload: Any) -> Any:
    """递归裁剪模型可见输入，剥离 runtime 追踪元数据。"""

    if isinstance(payload, list):
        return [build_model_visible_payload(item) for item in payload]

    if not isinstance(payload, dict):
        return payload

    visible: dict[str, Any] = {}
    for key, value in payload.items():
        if key in MODEL_HIDDEN_KEYS:
            continue
        if key == "highlight_strategy" and isinstance(value, dict):
            visible_strategy = {
                strategy_key: value[strategy_key]
                for strategy_key in MODEL_VISIBLE_STRATEGY_KEYS
                if value.get(strategy_key) is not None
            }
            if visible_strategy:
                visible[key] = visible_strategy
            continue
        visible[key] = build_model_visible_payload(value)
    return visible


def build_comparator_visible_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """在 comparator 的模型可见视图中移除策略噪声字段。"""

    visible = build_model_visible_payload(payload)
    if not isinstance(visible, dict):
        return {}

    visible.pop("highlight_strategy", None)
    planner_outline = visible.get("planner_outline")
    if isinstance(planner_outline, dict):
        planner_outline.pop("highlight_strategy", None)
    return visible


def runtime_generated_at_utc() -> str:
    """生成 runtime 注入的 UTC 时间戳。"""

    return datetime.now(timezone.utc).isoformat()


def extract_strategy(payload: dict[str, Any], field_name: str = "highlight_strategy") -> dict[str, Any]:
    """提取并校验 payload 中的 highlight_strategy 对象。"""
    value = payload.get(field_name)
    if not isinstance(value, dict):
        raise ValueError(f"Missing or invalid {field_name}")
    return value


def assert_strategy_equal(actual: dict[str, Any], expected: dict[str, Any], where: str) -> None:
    """检查当前阶段透传出的 highlight_strategy 是否与运行配置一致。"""
    mismatches: list[str] = []
    for key, value in expected.items():
        if actual.get(key) != value:
            mismatches.append(f"{key} expected={value!r} actual={actual.get(key)!r}")
    if mismatches:
        raise ValueError(f"{where} highlight_strategy mismatch: {mismatches}")
