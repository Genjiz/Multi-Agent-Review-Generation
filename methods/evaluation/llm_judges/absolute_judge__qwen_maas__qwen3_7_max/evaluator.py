"""五分制六维综述质量绝对评分评估器。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol

from methods.evaluation.shared.anonymous_review_input import (
    build_anonymous_review_payload,
)
from methods.evaluation.shared.candidate_identity import CandidateIdentity
from methods.evaluation.shared.rubric_contracts import validate_absolute_response


EVALUATION_ID = "absolute_judge"


class LlmClient(Protocol):
    def invoke(
        self,
        *,
        agent_name: str,
        prompt: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]: ...


def evaluate(
    *,
    project_root: Path,
    identity: CandidateIdentity,
    client: LlmClient,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """装配匿名证据输入，返回严格校验并确定性计算均值的评分。"""

    request_payload = build_anonymous_review_payload(
        project_root=project_root,
        identity=identity,
    )
    prompt = (Path(__file__).resolve().parent / "prompts" / "judge.md").read_text(
        encoding="utf-8"
    )
    response = client.invoke(
        agent_name=EVALUATION_ID,
        prompt=prompt,
        payload=request_payload,
    )
    normalized = validate_absolute_response(
        response,
        expected_review_id=identity.record_id,
    )
    return normalized, request_payload
