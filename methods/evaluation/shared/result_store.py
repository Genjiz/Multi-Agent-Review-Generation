"""评估记录的增量追加与原始请求响应留存。"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping

from .candidate_identity import CandidateIdentity


class EvaluationResultStore:
    """一个评估单元在单一 topic 下的长期结果存储。"""

    def __init__(
        self,
        *,
        project_root: Path,
        evaluation_type: str,
        evaluation_unit_id: str,
        topic_id: str,
    ) -> None:
        self.result_root = (
            Path(project_root).resolve()
            / "results"
            / "evaluation"
            / evaluation_type
            / evaluation_unit_id
            / topic_id
        )

    def inspect(self, identity: CandidateIdentity) -> str:
        scores_path = self.result_root / "scores.jsonl"
        if not scores_path.is_file():
            return "run"
        for line_number, line in enumerate(
            scores_path.read_text(encoding="utf-8").splitlines(), start=1
        ):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"scores.jsonl 第 {line_number} 行损坏") from exc
            if row.get("candidate_key") == identity.key:
                if row.get("status") == "completed" and isinstance(row.get("score"), dict):
                    return "skip"
                raise ValueError(f"候选 {identity.key} 已存在但未完成")
        return "run"

    def append_completed(
        self,
        *,
        identity: CandidateIdentity,
        score: Mapping[str, Any],
        request_payload: Mapping[str, Any],
        response_payload: Mapping[str, Any],
    ) -> str:
        if self.inspect(identity) == "skip":
            return "skipped"
        self.result_root.mkdir(parents=True, exist_ok=True)
        token = hashlib.sha256(identity.key.encode("utf-8")).hexdigest()[:16]
        _write_json(self.result_root / "requests" / f"{token}.json", request_payload)
        _write_json(self.result_root / "responses" / f"{token}.json", response_payload)
        row = {
            "status": "completed",
            "candidate_key": identity.key,
            "generation_type": identity.generation_type,
            "generation_unit_id": identity.generation_unit_id,
            "topic_id": identity.topic_id,
            "record_id": identity.record_id,
            "score": dict(score),
            "completed_at": datetime.now(UTC).isoformat(),
        }
        scores_path = self.result_root / "scores.jsonl"
        with scores_path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        return "completed"


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(dict(payload), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
