"""两套五分制评价量表的严格输出合同。"""

from __future__ import annotations

from typing import Any


ABSOLUTE_RUBRIC_ID = "llm_review_quality_5_point_v1"
ABSOLUTE_DIMENSION_KEYS = (
    "content_coverage_and_representativeness",
    "evidence_fidelity_and_claim_calibration",
    "cross_paper_synthesis_and_explanatory_depth",
    "topic_focus_and_boundary_control",
    "critical_analysis_and_gap_validity",
    "structural_organization_and_academic_expression",
)

EXPERT_RUBRIC_ID = "expert_research_use_value_5_point_v1"
EXPERT_DIMENSION_KEYS = (
    "literature_understanding_support",
    "credible_research_inspiration",
    "research_use_reliability",
)


def validate_absolute_response(
    response: dict[str, Any],
    *,
    expected_review_id: str,
) -> dict[str, Any]:
    """校验六维综述质量评分，并由代码计算正式均值。"""

    _require_exact_keys(
        response,
        {"review_id", "dimensions", "overall_observation"},
        label="绝对评分响应",
    )
    _require_review_id(response.get("review_id"), expected_review_id)
    dimensions = response.get("dimensions")
    if not isinstance(dimensions, dict):
        raise ValueError("绝对评分响应 dimensions 必须是对象")
    _require_exact_keys(dimensions, set(ABSOLUTE_DIMENSION_KEYS), label="dimensions")

    normalized_dimensions: dict[str, Any] = {}
    scores: list[int] = []
    for key in ABSOLUTE_DIMENSION_KEYS:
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
        "rubric_id": ABSOLUTE_RUBRIC_ID,
        "review_id": expected_review_id,
        "dimensions": normalized_dimensions,
        "overall_score": round(sum(scores) / len(scores), 4),
        "overall_observation": _text(
            response.get("overall_observation"),
            label="overall_observation",
        ),
    }


def validate_expert_response(
    response: dict[str, Any],
    *,
    expected_review_id: str,
) -> dict[str, Any]:
    """校验三项正式维度与一项辅助分，并排除辅助分后计算均值。"""

    _require_exact_keys(
        response,
        {
            "review_id",
            "dimensions",
            "overall_use_willingness",
            "expert_overall_opinion",
        },
        label="模拟专家响应",
    )
    _require_review_id(response.get("review_id"), expected_review_id)
    dimensions = response.get("dimensions")
    if not isinstance(dimensions, dict):
        raise ValueError("模拟专家响应 dimensions 必须是对象")
    _require_exact_keys(dimensions, set(EXPERT_DIMENSION_KEYS), label="dimensions")

    normalized_dimensions: dict[str, Any] = {}
    scores: list[int] = []
    for key in EXPERT_DIMENSION_KEYS:
        item = dimensions[key]
        normalized = _score_and_rationale(item, label=f"维度 {key}")
        scores.append(normalized["score"])
        normalized_dimensions[key] = normalized

    auxiliary = _score_and_rationale(
        response.get("overall_use_willingness"),
        label="overall_use_willingness",
    )
    return {
        "rubric_id": EXPERT_RUBRIC_ID,
        "review_id": expected_review_id,
        "dimensions": normalized_dimensions,
        "overall_score": round(sum(scores) / len(scores), 4),
        "overall_use_willingness": auxiliary,
        "expert_overall_opinion": _text(
            response.get("expert_overall_opinion"),
            label="expert_overall_opinion",
        ),
    }


def _score_and_rationale(value: Any, *, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{label} 必须是对象")
    _require_exact_keys(value, {"score", "rationale"}, label=label)
    return {
        "score": _score(value.get("score"), label=f"{label}.score"),
        "rationale": _text(value.get("rationale"), label=f"{label}.rationale"),
    }


def _require_exact_keys(value: dict[str, Any], expected: set[str], *, label: str) -> None:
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
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 5:
        raise ValueError(f"{label} 必须是 1 到 5 的整数")
    return value


def _text(value: Any, *, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} 必须是非空字符串")
    return value.strip()
