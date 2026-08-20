"""生成流程的恢复区与正式结果提交。"""

from __future__ import annotations

import json
import os
import re
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping

from .record_identity import validate_record_id
from .validation import load_json_object, require_nonempty_text


_UNIT_ID_PATTERN = re.compile(
    r"^[a-z0-9]+(?:_[a-z0-9]+)*__[a-z0-9]+(?:_[a-z0-9]+)*__[a-z0-9]+(?:_[a-z0-9]+)*$"
)
_TOPIC_ID_PATTERN = re.compile(r"^topic_[0-9]{3}$")
_STAGE_NAME_PATTERN = re.compile(r"^[0-9]{2}_[a-z0-9_]+$")
_GENERATION_TYPES = {"proposed", "baselines", "ablations"}


class ResultStoreError(RuntimeError):
    """结果存储基础异常。"""


class ExistingResultError(ResultStoreError):
    """已有结果阻止本次写入。"""


class ResultValidationError(ResultStoreError):
    """恢复区或正式结果未通过校验。"""


@dataclass(frozen=True, slots=True)
class RecordInspection:
    """正式记录当前状态。"""

    decision: str
    issues: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Preparation:
    """一次记录执行前的目录决策。"""

    decision: str
    resume_dir: Path
    quarantine_dir: Path | None = None


@dataclass(frozen=True, slots=True)
class CommittedRecord:
    """已经提交的正式记录。"""

    status: str
    record_id: str
    record_path: Path


class GenerationResultStore:
    """以稳定实验身份管理一个 topic 的生成结果。"""

    def __init__(
        self,
        *,
        project_root: Path,
        generation_type: str,
        generation_unit_id: str,
        topic_id: str,
        json_artifact_names: tuple[str, ...] = (
            "claim_citation",
            "citation_map",
        ),
    ) -> None:
        self.project_root = Path(project_root).resolve()
        self.generation_type = _validate_generation_type(generation_type)
        self.generation_unit_id = _validate_unit_id(generation_unit_id)
        self.topic_id = _validate_topic_id(topic_id)
        self.json_artifact_names = _validate_json_artifact_names(
            json_artifact_names
        )
        self.artifact_keys = ("review", *self.json_artifact_names)
        self.result_root = (
            self.project_root
            / "results"
            / "generation"
            / self.generation_type
            / self.generation_unit_id
            / self.topic_id
        )
        self.resume_root = (
            self.project_root
            / "tmp"
            / "resume"
            / "generation"
            / self.generation_unit_id
            / self.topic_id
        )
        self.quarantine_root = (
            self.project_root
            / "tmp"
            / "debug"
            / "quarantine"
            / "generation"
            / self.generation_unit_id
            / self.topic_id
        )

    def inspect(self, record_id: str) -> RecordInspection:
        """判断正式记录应跳过、运行还是先隔离。"""

        normalized = validate_record_id(record_id)
        paths = self._formal_paths(normalized)
        existing_paths = [path for path in paths.values() if path.exists()]
        existing_paths.extend(
            path
            for path in (self.result_root / "stages").glob(f"{normalized}__*.json")
            if path.exists()
        )
        log_path = self.result_root / "logs" / f"{normalized}.log"
        if log_path.exists():
            existing_paths.append(log_path)
        if not existing_paths:
            return RecordInspection(decision="run")

        issues: list[str] = []
        try:
            record = load_json_object(paths["record"], label="record")
        except ValueError as exc:
            issues.append(str(exc))
            return RecordInspection(decision="damaged", issues=tuple(issues))

        expected_identity = {
            "status": "completed",
            "record_id": normalized,
            "topic_id": self.topic_id,
            "generation_type": self.generation_type,
            "generation_unit_id": self.generation_unit_id,
        }
        for field_name, expected in expected_identity.items():
            if record.get(field_name) != expected:
                issues.append(f"record 字段 {field_name} 不匹配")

        artifacts = record.get("artifacts")
        if not isinstance(artifacts, dict):
            issues.append("record 缺少 artifacts 对象")
        else:
            for name in self.artifact_keys:
                expected_path = paths[name].relative_to(self.result_root).as_posix()
                if artifacts.get(name) != expected_path:
                    issues.append(f"record artifact {name} 路径不匹配")

        issues.extend(self._validate_bundle_paths(paths))
        if issues:
            return RecordInspection(decision="damaged", issues=tuple(issues))
        return RecordInspection(decision="skip")

    def prepare(self, record_id: str, *, retry_failed: bool = False) -> Preparation:
        """准备恢复目录，并在显式重试时隔离损坏正式结果。"""

        normalized = validate_record_id(record_id)
        inspection = self.inspect(normalized)
        resume_dir = self.resume_root / normalized
        if inspection.decision == "skip":
            return Preparation(decision="skip", resume_dir=resume_dir)
        quarantine_dir: Path | None = None
        if inspection.decision == "damaged":
            if not retry_failed:
                raise ExistingResultError(
                    f"记录 {normalized} 已存在但未通过校验；使用 retry_failed 显式重试"
                )
            quarantine_dir = self._quarantine(normalized)
        resume_dir.mkdir(parents=True, exist_ok=True)
        return Preparation(
            decision="run",
            resume_dir=resume_dir,
            quarantine_dir=quarantine_dir,
        )

    def write_resume_bundle(
        self,
        record_id: str,
        *,
        review_markdown: str,
        claim_citation: Mapping[str, Any],
        citation_map: Mapping[str, Any],
        stages: Mapping[str, Mapping[str, Any]] | None = None,
    ) -> Path:
        """把一次完整生成写入可恢复目录。"""

        normalized = validate_record_id(record_id)
        resume_dir = self.resume_root / normalized
        resume_dir.mkdir(parents=True, exist_ok=True)
        paths = self._bundle_paths(resume_dir, normalized)
        paths["review"].parent.mkdir(parents=True, exist_ok=True)
        paths["review"].write_text(review_markdown, encoding="utf-8", newline="\n")
        artifact_payloads = {
            "claim_citation": claim_citation,
            "citation_map": citation_map,
        }
        for name in self.json_artifact_names:
            payload = artifact_payloads.get(name)
            if payload is None:
                raise ValueError(f"write_resume_bundle 缺少 JSON 工件：{name}")
            _write_json(paths[name], payload)
        for stage_name, payload in (stages or {}).items():
            if _STAGE_NAME_PATTERN.fullmatch(stage_name) is None:
                raise ValueError(f"无效 stage 名称：{stage_name}")
            _write_json(
                resume_dir / "stages" / f"{normalized}__{stage_name}.json",
                payload,
            )
        return resume_dir

    def commit_resume(self, record_id: str) -> CommittedRecord:
        """校验恢复 bundle，并以完成记录作为最后一步提交。"""

        normalized = validate_record_id(record_id)
        inspection = self.inspect(normalized)
        if inspection.decision != "run":
            raise ExistingResultError(f"正式记录 {normalized} 已存在，拒绝覆盖")

        resume_dir = self.resume_root / normalized
        source_paths = self._bundle_paths(resume_dir, normalized)
        issues = self._validate_bundle_paths(source_paths)
        if issues:
            raise ResultValidationError("；".join(issues))

        destination_paths = self._formal_paths(normalized)
        for name in self.artifact_keys:
            destination = destination_paths[name]
            destination.parent.mkdir(parents=True, exist_ok=True)
            os.replace(source_paths[name], destination)

        stage_sources = sorted((resume_dir / "stages").glob(f"{normalized}__*.json"))
        for source in stage_sources:
            destination = self.result_root / "stages" / source.name
            destination.parent.mkdir(parents=True, exist_ok=True)
            os.replace(source, destination)

        record_path = destination_paths["record"]
        record_path.parent.mkdir(parents=True, exist_ok=True)
        record_payload = {
            "schema_version": 1,
            "status": "completed",
            "record_id": normalized,
            "topic_id": self.topic_id,
            "generation_type": self.generation_type,
            "generation_unit_id": self.generation_unit_id,
            "completed_at": datetime.now(UTC).isoformat(),
            "artifacts": {
                name: destination_paths[name].relative_to(self.result_root).as_posix()
                for name in self.artifact_keys
            },
        }
        temporary_record = record_path.with_suffix(".json.tmp")
        _write_json(temporary_record, record_payload)
        os.replace(temporary_record, record_path)
        shutil.rmtree(resume_dir)
        return CommittedRecord(
            status="completed",
            record_id=normalized,
            record_path=record_path,
        )

    def _formal_paths(self, record_id: str) -> dict[str, Path]:
        paths = self._bundle_paths(self.result_root, record_id)
        paths["record"] = self.result_root / "records" / f"{record_id}.json"
        return paths

    def _bundle_paths(self, root: Path, record_id: str) -> dict[str, Path]:
        paths = {"review": root / "reviews" / f"{record_id}.md"}
        paths.update(
            {
                name: root / "artifacts" / f"{record_id}__{name}.json"
                for name in self.json_artifact_names
            }
        )
        return paths

    def _validate_bundle_paths(self, paths: Mapping[str, Path]) -> list[str]:
        issues: list[str] = []
        try:
            require_nonempty_text(paths["review"], label="review")
        except ValueError as exc:
            issues.append(str(exc))
        for name in self.json_artifact_names:
            try:
                load_json_object(paths[name], label=name)
            except ValueError as exc:
                issues.append(str(exc))
        return issues

    def _quarantine(self, record_id: str) -> Path:
        timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
        quarantine_dir = self.quarantine_root / f"{record_id}__{timestamp}"
        quarantine_dir.mkdir(parents=True, exist_ok=False)
        candidates = list(self._formal_paths(record_id).values())
        candidates.extend((self.result_root / "stages").glob(f"{record_id}__*.json"))
        candidates.append(self.result_root / "logs" / f"{record_id}.log")
        for source in candidates:
            if not source.exists():
                continue
            relative = source.relative_to(self.result_root)
            destination = quarantine_dir / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(source), str(destination))
        return quarantine_dir


_JSON_ARTIFACT_NAME_PATTERN = re.compile(r"^[a-z0-9]+(?:_[a-z0-9]+)*$")
_SUPPORTED_JSON_ARTIFACT_NAMES = {"claim_citation", "citation_map"}


def _validate_generation_type(value: str) -> str:
    normalized = str(value).strip()
    if normalized not in _GENERATION_TYPES:
        raise ValueError(f"无效 generation_type：{value}")
    return normalized


def _validate_unit_id(value: str) -> str:
    normalized = str(value).strip()
    if _UNIT_ID_PATTERN.fullmatch(normalized) is None:
        raise ValueError(f"无效 generation_unit_id：{value}")
    return normalized


def _validate_topic_id(value: str) -> str:
    normalized = str(value).strip()
    if _TOPIC_ID_PATTERN.fullmatch(normalized) is None:
        raise ValueError(f"无效 topic_id：{value}")
    return normalized


def _validate_json_artifact_names(values: tuple[str, ...]) -> tuple[str, ...]:
    """校验一个实验单元正式保留的 JSON 工件名称。"""

    normalized = tuple(str(value).strip() for value in values)
    if not normalized:
        raise ValueError("json_artifact_names 不能为空")
    if len(normalized) != len(set(normalized)):
        raise ValueError("json_artifact_names 不得重复")
    invalid = [
        value
        for value in normalized
        if (
            _JSON_ARTIFACT_NAME_PATTERN.fullmatch(value) is None
            or value not in _SUPPORTED_JSON_ARTIFACT_NAMES
        )
    ]
    if invalid:
        raise ValueError(f"无效 JSON 工件名称：{invalid}")
    return normalized


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(dict(payload), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
