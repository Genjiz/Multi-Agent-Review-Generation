"""模拟专家评审评估器。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Protocol

from methods.evaluation.shared.candidate_identity import CandidateIdentity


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
    """读取正式生成候选并返回校验后的评分及请求载荷。"""

    candidate_root = (
        Path(project_root).resolve()
        / "results"
        / "generation"
        / identity.generation_type
        / identity.generation_unit_id
        / identity.topic_id
    )
    review_path = candidate_root / "reviews" / f"{identity.record_id}.md"
    record_path = candidate_root / "records" / f"{identity.record_id}.json"
    if not review_path.is_file() or not record_path.is_file():
        raise FileNotFoundError(f"正式生成候选不完整：{identity.key}")
    request_payload = {
        "candidate_key": identity.key,
        "review_markdown": review_path.read_text(encoding="utf-8"),
        "generation_record": json.loads(record_path.read_text(encoding="utf-8")),
    }
    prompt = (Path(__file__).resolve().parent / "prompts" / "judge.md").read_text(
        encoding="utf-8"
    )
    response = client.invoke(
        agent_name=EVALUATION_ID,
        prompt=prompt,
        payload=request_payload,
    )
    score = response.get("overall_score")
    rationale = response.get("rationale")
    if not isinstance(score, (int, float)) or not 1 <= float(score) <= 5:
        raise ValueError("评估响应 overall_score 必须在 1 到 5 之间")
    if not isinstance(rationale, str) or not rationale.strip():
        raise ValueError("评估响应 rationale 不能为空")
    return response, request_payload
