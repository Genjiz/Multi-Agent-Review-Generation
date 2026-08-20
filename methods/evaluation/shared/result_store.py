"""逐生成单元、逐记录保存评估结果与原始请求响应。"""

from __future__ import annotations

import json
import re
import shutil
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping

from .candidate_identity import CandidateIdentity


_REPLICATION_PATTERN = re.compile(r"^replication_[0-9]{3,}$")


class EvaluationResultStore:
    """一个评估单元下按生成身份分层的长期结果存储。"""

    def __init__(
        self,
        *,
        project_root: Path,
        evaluation_type: str,
        evaluation_unit_id: str,
        topic_id: str,
        replication_id: str | None = None,
    ) -> None:
        self.result_root = (
            Path(project_root).resolve()
            / "results"
            / "evaluation"
            / evaluation_type
            / evaluation_unit_id
        )
        self.topic_id = topic_id
        if (
            replication_id is not None
            and _REPLICATION_PATTERN.fullmatch(replication_id) is None
        ):
            raise ValueError(f"无效 replication_id：{replication_id}")
        self.replication_id = replication_id

    def inspect(self, identity: CandidateIdentity) -> str:
        record_root = _as_io_path(self._record_root(identity))
        if not record_root.exists():
            return "run"
        if not record_root.is_dir():
            raise ValueError(f"候选 {identity.key} 的结果路径不是目录")
        required_paths = tuple(
            record_root / filename
            for filename in ("request.json", "response.json", "score.json")
        )
        if not all(path.is_file() for path in required_paths):
            raise ValueError(f"候选 {identity.key} 的正式评价结果不完整")
        row = _read_json(required_paths[-1], label="score.json")
        expected_identity = {
            "candidate_key": identity.key,
            "generation_type": identity.generation_type,
            "generation_unit_id": identity.generation_unit_id,
            "topic_id": identity.topic_id,
            "record_id": identity.record_id,
        }
        if self.replication_id is not None:
            expected_identity["replication_id"] = self.replication_id
        if any(row.get(key) != value for key, value in expected_identity.items()):
            raise ValueError(f"候选 {identity.key} 的 score.json 身份不一致")
        if row.get("status") != "completed" or not isinstance(row.get("score"), dict):
            raise ValueError(f"候选 {identity.key} 已存在但未完成")
        return "skip"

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
        record_root = self._record_root(identity)
        record_root_io = _as_io_path(record_root)
        record_root_io.parent.mkdir(parents=True, exist_ok=True)
        staging_parent = self.result_root / ".tmp"
        staging_root = staging_parent / uuid.uuid4().hex
        staging_root = _as_io_path(staging_root)
        staging_root.parent.mkdir(parents=True, exist_ok=True)
        staging_root.mkdir()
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
        if self.replication_id is not None:
            row["replication_id"] = self.replication_id
        try:
            _write_json(staging_root / "request.json", request_payload)
            _write_json(staging_root / "response.json", response_payload)
            # score.json 最后写入，并随整个暂存目录一次提交为 completed 记录。
            _write_json(staging_root / "score.json", row)
            _replace_directory_with_retry(staging_root, record_root_io)
            try:
                staging_root.parent.rmdir()
            except OSError:
                pass
        except Exception:
            if staging_root.exists():
                shutil.rmtree(staging_root)
            raise
        return "completed"

    def _record_root(self, identity: CandidateIdentity) -> Path:
        if identity.topic_id != self.topic_id:
            raise ValueError(
                f"结果存储 topic_id={self.topic_id} 与候选 {identity.topic_id} 不一致"
            )
        record_root = (
            self.result_root
            / identity.generation_type
            / identity.generation_unit_id
            / identity.topic_id
            / identity.record_id
        )
        if self.replication_id is not None:
            return record_root / self.replication_id
        return record_root


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(dict(payload), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def _read_json(path: Path, *, label: str) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{label} 不是有效 JSON：{path}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"{label} 根节点必须是对象：{path}")
    return payload


def _replace_directory_with_retry(
    source: Path,
    target: Path,
    *,
    attempts: int = 4,
) -> None:
    """缓解 Windows 杀毒扫描或索引器造成的短暂目录占用。"""

    for attempt in range(1, attempts + 1):
        try:
            source.replace(target)
            return
        except PermissionError:
            if attempt == attempts:
                raise
            time.sleep(0.2 * attempt)


def _as_io_path(path: Path) -> Path:
    """在 Windows 上为超长绝对路径增加扩展路径前缀。"""

    resolved = str(path.resolve())
    if not resolved.startswith("\\\\?\\"):
        resolved = "\\\\?\\" + resolved
    return Path(resolved)
