from __future__ import annotations

import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from review_pipeline.artifacts import save_json
from review_pipeline.workbench_api.config_projection import write_effective_config
from scripts.convert_xlsx_to_papers_jsonl import convert


TOPIC_PREFIX = "topic_"
TOPIC_MANIFEST_NAME = "topic_manifest.json"
SOURCE_TABLE_NAME = "source_table.xlsx"
PAPERS_JSONL_NAME = "papers.jsonl"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _topics_root(repo_root: Path) -> Path:
    return repo_root / "data" / "topics"


def _relative_to_repo(repo_root: Path, path: Path | None) -> str | None:
    if path is None:
        return None
    return str(path.relative_to(repo_root)).replace("\\", "/")


def _read_current_input(config_path: Path) -> dict[str, str | None]:
    raw_text = config_path.read_text(encoding="utf-8")
    topic_id: str | None = None
    papers_file: str | None = None
    in_input_block = False

    for raw_line in raw_text.splitlines():
        if not raw_line.strip():
            continue
        stripped = raw_line.strip()
        if not raw_line.startswith(" ") and stripped.endswith(":"):
            in_input_block = stripped[:-1] == "input"
            continue
        if not in_input_block:
            continue
        if raw_line.startswith("  topic_id:"):
            topic_id = raw_line.split(":", 1)[1].strip().strip('"')
        if raw_line.startswith("  papers_file:"):
            papers_file = raw_line.split(":", 1)[1].strip().strip('"')

    return {
        "topic_id": topic_id,
        "papers_file": papers_file,
    }


def _parse_topic_number(topic_id: str) -> int | None:
    if not topic_id.startswith(TOPIC_PREFIX):
        return None
    suffix = topic_id[len(TOPIC_PREFIX) :]
    if not suffix.isdigit():
        return None
    return int(suffix)


def _next_topic_id(repo_root: Path) -> str:
    topics_root = _topics_root(repo_root)
    topics_root.mkdir(parents=True, exist_ok=True)
    topic_numbers = [
        number
        for number in (
            _parse_topic_number(path.name)
            for path in topics_root.iterdir()
            if path.is_dir()
        )
        if number is not None
    ]
    next_number = (max(topic_numbers) if topic_numbers else 0) + 1
    return f"{TOPIC_PREFIX}{next_number:03d}"


def _count_jsonl_lines(path: Path | None) -> int | None:
    if path is None or not path.exists():
        return None
    return sum(1 for line in path.read_text(encoding="utf-8").splitlines() if line.strip())


def _load_manifest(topic_dir: Path) -> dict[str, Any]:
    manifest_path = topic_dir / TOPIC_MANIFEST_NAME
    if not manifest_path.exists():
        return {}
    import json

    return json.loads(manifest_path.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class TopicSummary:
    topic_id: str
    source_file_name: str | None
    source_table_file: str | None
    papers_file: str | None
    paper_count: int | None
    skipped_blank_rows: int | None
    created_at_utc: str | None
    processed_at_utc: str | None
    status: str
    is_current: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "topic_id": self.topic_id,
            "source_file_name": self.source_file_name,
            "source_table_file": self.source_table_file,
            "papers_file": self.papers_file,
            "paper_count": self.paper_count,
            "skipped_blank_rows": self.skipped_blank_rows,
            "created_at_utc": self.created_at_utc,
            "processed_at_utc": self.processed_at_utc,
            "status": self.status,
            "is_current": self.is_current,
        }


def _build_topic_summary(repo_root: Path, topic_dir: Path, current_topic_id: str | None) -> TopicSummary:
    manifest = _load_manifest(topic_dir)
    source_table_path = topic_dir / SOURCE_TABLE_NAME
    papers_path = topic_dir / PAPERS_JSONL_NAME
    source_exists = source_table_path.exists()
    papers_exists = papers_path.exists()

    if papers_exists:
        status = "papers_ready"
    elif source_exists:
        status = "source_uploaded"
    else:
        status = "legacy_topic"

    return TopicSummary(
        topic_id=topic_dir.name,
        source_file_name=manifest.get("source_file_name"),
        source_table_file=_relative_to_repo(repo_root, source_table_path if source_exists else None),
        papers_file=_relative_to_repo(repo_root, papers_path if papers_exists else None),
        paper_count=manifest.get("paper_count", _count_jsonl_lines(papers_path if papers_exists else None)),
        skipped_blank_rows=manifest.get("skipped_blank_rows"),
        created_at_utc=manifest.get("created_at_utc"),
        processed_at_utc=manifest.get("processed_at_utc"),
        status=status,
        is_current=topic_dir.name == current_topic_id,
    )


def list_topics(repo_root: Path, config_path: Path) -> list[TopicSummary]:
    current_input = _read_current_input(config_path)
    topics_root = _topics_root(repo_root)
    topics_root.mkdir(parents=True, exist_ok=True)

    topic_dirs = [path for path in topics_root.iterdir() if path.is_dir()]
    topic_dirs.sort(
        key=lambda path: (_parse_topic_number(path.name) or 0, path.name),
        reverse=True,
    )
    return [_build_topic_summary(repo_root, topic_dir, current_input["topic_id"]) for topic_dir in topic_dirs]


def create_topic_from_upload(
    repo_root: Path,
    config_path: Path,
    *,
    source_file_name: str,
    source_bytes: bytes,
    sheet_name: str | None = None,
) -> TopicSummary:
    normalized_name = source_file_name.strip()
    if not normalized_name:
        raise ValueError("上传文件缺少文件名")
    if Path(normalized_name).suffix.lower() != ".xlsx":
        raise ValueError("当前仅支持上传 .xlsx 表格文件")

    topic_id = _next_topic_id(repo_root)
    topic_dir = _topics_root(repo_root) / topic_id
    source_table_path = topic_dir / SOURCE_TABLE_NAME
    papers_path = topic_dir / PAPERS_JSONL_NAME
    created_at = _utc_now()
    topic_dir.mkdir(parents=True, exist_ok=False)

    try:
        source_table_path.write_bytes(source_bytes)
        written, skipped = convert(source_table_path, papers_path, sheet_name=sheet_name)
        save_json(
            topic_dir / TOPIC_MANIFEST_NAME,
            {
                "topic_id": topic_id,
                "source_file_name": normalized_name,
                "source_table_file": _relative_to_repo(repo_root, source_table_path),
                "papers_file": _relative_to_repo(repo_root, papers_path),
                "paper_count": written,
                "skipped_blank_rows": skipped,
                "created_at_utc": created_at,
                "processed_at_utc": _utc_now(),
            },
        )
    except Exception:
        # 转换失败时回滚整个 topic，避免留下半成品目录误导后续操作。
        shutil.rmtree(topic_dir, ignore_errors=True)
        raise

    current_input = _read_current_input(config_path)
    return _build_topic_summary(repo_root, topic_dir, current_input["topic_id"])


def activate_topic(repo_root: Path, config_path: Path, topic_id: str) -> TopicSummary:
    topic_dir = _topics_root(repo_root) / topic_id
    if not topic_dir.exists():
        raise FileNotFoundError(f"Topic not found: {topic_id}")

    papers_path = topic_dir / PAPERS_JSONL_NAME
    if not papers_path.exists():
        raise FileNotFoundError(f"papers.jsonl not found for topic: {topic_id}")

    write_effective_config(
        config_path,
        {
            "input": {
                "topic_id": topic_id,
                "papers_file": _relative_to_repo(repo_root, papers_path),
            }
        },
    )
    return _build_topic_summary(repo_root, topic_dir, topic_id)
