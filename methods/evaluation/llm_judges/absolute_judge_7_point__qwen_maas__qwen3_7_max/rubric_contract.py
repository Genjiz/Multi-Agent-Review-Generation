"""七分制六维综述质量绝对评分的严格输出合同。"""

from __future__ import annotations

from typing import Any


RUBRIC_ID = "llm_review_quality_7_point_v1"
DIMENSION_KEYS = (
    "content_coverage_and_representativeness",
    "evidence_fidelity_and_claim_calibration",
    "cross_paper_synthesis_and_explanatory_depth",
    "topic_focus_and_boundary_control",
    "critical_analysis_and_gap_validity",
    "structural_organization_and_academic_expression",
)


def validate_response(
    response: dict[str, Any],
    *,
    expected_review_id: str,
) -> dict[str, Any]:
    """校验六个七分制维度，并由代码确定性计算总体均值。"""

    _require_exact_keys(
        response,
        {"review_id", "dimensions", "overall_observation"},
        label="绝对评分响应",
    )
    _require_review_id(response.get("review_id"), expected_review_id)
    dimensions = response.get("dimensions")
    if not isinstance(dimensions, dict):
        raise ValueError("绝对评分响应 dimensions 必须是对象")
    _require_exact_keys(dimensions, set(DIMENSION_KEYS), label="dimensions")

    normalized_dimensions: dict[str, Any] = {}
    scores: list[int] = []
    for key in DIMENSION_KEYS:
        item = dimensions[key]
        if not isinstance(item, dict):
            raise ValueError(f"维度 {key} 必须是对象")
        _require_exact_keys(
            item,
            {"score", "rationale", "evidence_or_issues"},
            label=f"维度 {key}",
        )
        score = _score(item.get("score"), label=f"{key}.score")
        scores.append(score)
        normalized_dimensions[key] = {
            "score": score,
            "rationale": _text(item.get("rationale"), label=f"{key}.rationale"),
            "evidence_or_issues": _text(
                item.get("evidence_or_issues"),
                label=f"{key}.evidence_or_issues",
            ),
        }
    return {
        "rubric_id": RUBRIC_ID,
        "review_id": expected_review_id,
        "dimensions": normalized_dimensions,
        "overall_score": round(sum(scores) / len(scores), 4),
        "overall_observation": _text(
            response.get("overall_observation"),
            label="overall_observation",
        ),
    }


def _require_exact_keys(
    value: dict[str, Any],
    expected: set[str],
    *,
    label: str,
) -> None:
    actual = set(value)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise ValueError(f"{label} 字段不匹配；缺少={missing}；额外={extra}")


def _require_review_id(value: Any, expected_review_id: str) -> None:
    if value != expected_review_id:
        raise ValueError(
            f"评估响应 review_id 必须为 {expected_review_id}，实际为 {value}"
        )


def _score(value: Any, *, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 7:
        raise ValueError(f"{label} 必须是 1 到 7 的整数")
    return value


def _text(value: Any, *, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} 必须是非空字符串")
    return value.strip()
