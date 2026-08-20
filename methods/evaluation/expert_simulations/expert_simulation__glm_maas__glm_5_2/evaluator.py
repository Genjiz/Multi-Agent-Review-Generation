"""五分制科研使用价值模拟专家评估器。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol

from methods.evaluation.shared.anonymous_review_input import (
    build_anonymous_review_payload,
)
from methods.evaluation.shared.candidate_identity import CandidateIdentity
from methods.evaluation.shared.rubric_contracts import validate_expert_response


EVALUATION_ID = "expert_simulation"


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
    """装配匿名证据输入，返回严格校验且排除辅助项的正式均分。"""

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
    normalized = validate_expert_response(
        response,
        expected_review_id=identity.record_id,
    )
    return normalized, request_payload
