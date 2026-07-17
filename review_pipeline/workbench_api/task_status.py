from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from review_pipeline.workbench_api.run_index import is_formal_pipeline_run_payload, list_run_indices
from review_pipeline.workbench_api.task_catalog import build_task_catalog
from review_pipeline.workbench_api.task_runner import InMemoryTaskRunner, TaskRunRecord
from review_pipeline.workbench_api.topic_store import _read_current_input


@dataclass(frozen=True)
class TopicPaths:
    topic_id: str
    topic_dir: Path
    source_table_path: Path
    papers_path: Path
    highlight_dir: Path
    highlight_manifest_path: Path
    r3_response_dir: Path
    r5_response_dir: Path


def _topic_paths(repo_root: Path, topic_id: str) -> TopicPaths:
    topic_dir = repo_root / "data" / "topics" / topic_id
    highlight_dir = topic_dir / "highlight_representations"
    return TopicPaths(
        topic_id=topic_id,
        topic_dir=topic_dir,
        source_table_path=topic_dir / "source_table.xlsx",
        papers_path=topic_dir / "papers.jsonl",
        highlight_dir=highlight_dir,
        highlight_manifest_path=highlight_dir / "manifest.json",
        r3_response_dir=highlight_dir / "r3_responses",
        r5_response_dir=highlight_dir / "r5_responses",
    )


def _relative_to_repo(repo_root: Path, path: Path | None) -> str | None:
    if path is None:
        return None
    try:
        return str(path.relative_to(repo_root)).replace("\\", "/")
    except ValueError:
        return str(path).replace("\\", "/")


def _mtime(path: Path | None) -> float | None:
    if path is None or not path.exists():
        return None
    return path.stat().st_mtime


def _iso_from_mtime(path: Path | None) -> str | None:
    timestamp = _mtime(path)
    if timestamp is None:
        return None
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat()


def _count_jsonl_rows(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(1 for line in path.read_text(encoding="utf-8").splitlines() if line.strip())


def _json_file_count(directory: Path) -> int:
    if not directory.exists():
        return 0
    return sum(1 for item in directory.glob("*.json") if item.is_file())


def _latest_json_mtime(directory: Path) -> float | None:
    if not directory.exists():
        return None
    mtimes = [item.stat().st_mtime for item in directory.glob("*.json") if item.is_file()]
    return max(mtimes) if mtimes else None


def _latest_task_record(
    task_runner: InMemoryTaskRunner,
    *,
    task_id: str,
    topic_id: str,
    representation: str | None = None,
) -> TaskRunRecord | None:
    for record in reversed(task_runner.get_history()):
        if record.task_id != task_id:
            continue
        if str(record.params.get("topic_id", "")).strip() != topic_id:
            continue
        if representation is not None and str(record.params.get("representation", "")).strip() != representation:
            continue
        return record
    return None


def _record_status_payload(record: TaskRunRecord) -> dict[str, Any] | None:
    if record.status == "running":
        return {
            "status": "running",
            "summary": "当前正在执行。",
            "updated_at_utc": record.started_at_utc,
        }
    if record.status == "failed":
        return {
            "status": "failed",
            "summary": "最近一次执行失败，请查看日志。",
            "updated_at_utc": record.finished_at_utc or record.started_at_utc,
        }
    return None


def _xlsx_status(repo_root: Path, task_runner: InMemoryTaskRunner, paths: TopicPaths) -> dict[str, Any]:
    record = _latest_task_record(task_runner, task_id="xlsx_to_papers", topic_id=paths.topic_id)
    record_payload = _record_status_payload(record) if record is not None else None
    if record_payload is not None:
        return {
            "task_id": "xlsx_to_papers",
            **record_payload,
            "input_path": _relative_to_repo(repo_root, paths.source_table_path),
            "output_path": _relative_to_repo(repo_root, paths.papers_path),
        }

    source_exists = paths.source_table_path.exists()
    papers_exists = paths.papers_path.exists()
    source_mtime = _mtime(paths.source_table_path)
    papers_mtime = _mtime(paths.papers_path)

    if papers_exists and (source_mtime is None or (papers_mtime is not None and papers_mtime >= source_mtime)):
        status = "completed"
        summary = "papers.jsonl 已就绪。"
        updated_at = _iso_from_mtime(paths.papers_path)
    elif papers_exists:
        status = "stale"
        summary = "source_table.xlsx 更新后尚未重新生成标准论文语料。"
        updated_at = _iso_from_mtime(paths.papers_path)
    elif source_exists:
        status = "pending"
        summary = "已托管 source_table.xlsx，尚未生成 papers.jsonl。"
        updated_at = _iso_from_mtime(paths.source_table_path)
    else:
        status = "pending"
        summary = "当前 topic 缺少 source_table.xlsx。"
        updated_at = None

    return {
        "task_id": "xlsx_to_papers",
        "status": status,
        "summary": summary,
        "updated_at_utc": updated_at,
        "input_path": _relative_to_repo(repo_root, paths.source_table_path),
        "output_path": _relative_to_repo(repo_root, paths.papers_path),
    }


def _highlight_build_status(repo_root: Path, task_runner: InMemoryTaskRunner, paths: TopicPaths) -> dict[str, Any]:
    record = _latest_task_record(task_runner, task_id="highlight_build", topic_id=paths.topic_id)
    record_payload = _record_status_payload(record) if record is not None else None
    if record_payload is not None:
        return {
            "task_id": "highlight_build",
            **record_payload,
            "input_path": _relative_to_repo(repo_root, paths.papers_path),
            "output_path": _relative_to_repo(repo_root, paths.highlight_manifest_path),
        }

    papers_mtime = _mtime(paths.papers_path)
    manifest_mtime = _mtime(paths.highlight_manifest_path)
    if manifest_mtime is not None and papers_mtime is not None and manifest_mtime < papers_mtime:
        status = "stale"
        summary = "papers.jsonl 更新后尚未重建研究亮点表征包。"
        updated_at = _iso_from_mtime(paths.highlight_manifest_path)
    elif manifest_mtime is not None:
        status = "completed"
        summary = "研究亮点表征包已就绪。"
        updated_at = _iso_from_mtime(paths.highlight_manifest_path)
    elif paths.papers_path.exists():
        status = "pending"
        summary = "尚未构建研究亮点表征包。"
        updated_at = _iso_from_mtime(paths.papers_path)
    else:
        status = "pending"
        summary = "缺少 papers.jsonl，暂时无法构建研究亮点表征包。"
        updated_at = None

    return {
        "task_id": "highlight_build",
        "status": status,
        "summary": summary,
        "updated_at_utc": updated_at,
        "input_path": _relative_to_repo(repo_root, paths.papers_path),
        "output_path": _relative_to_repo(repo_root, paths.highlight_manifest_path),
    }


def _response_variant_status(
    repo_root: Path,
    task_runner: InMemoryTaskRunner,
    paths: TopicPaths,
    *,
    representation: str,
    output_dir: Path,
) -> dict[str, Any]:
    record = _latest_task_record(
        task_runner,
        task_id="highlight_response_generate",
        topic_id=paths.topic_id,
        representation=representation,
    )
    record_payload = _record_status_payload(record) if record is not None else None
    if record_payload is not None:
        return {
            "representation": representation,
            **record_payload,
            "input_path": _relative_to_repo(repo_root, paths.papers_path),
            "output_path": _relative_to_repo(repo_root, output_dir),
            "generated_count": _json_file_count(output_dir),
            "total_papers": _count_jsonl_rows(paths.papers_path),
        }

    if not paths.papers_path.exists():
        return {
            "representation": representation,
            "status": "pending",
            "summary": "缺少 papers.jsonl，暂时无法生成逐篇表征缓存。",
            "updated_at_utc": None,
            "input_path": _relative_to_repo(repo_root, paths.papers_path),
            "output_path": _relative_to_repo(repo_root, output_dir),
            "generated_count": 0,
            "total_papers": 0,
        }

    total_papers = _count_jsonl_rows(paths.papers_path)
    generated_count = _json_file_count(output_dir)
    output_mtime = _latest_json_mtime(output_dir)
    papers_mtime = _mtime(paths.papers_path)

    if generated_count == 0:
        status = "pending"
        summary = f"{representation.upper()} 逐篇表征缓存尚未生成。"
        updated_at = None
    elif total_papers > 0 and generated_count < total_papers:
        status = "pending"
        summary = f"{representation.upper()} 逐篇表征缓存未完成：{generated_count}/{total_papers}。"
        updated_at = datetime.fromtimestamp(output_mtime, tz=timezone.utc).isoformat() if output_mtime else None
    elif output_mtime is not None and papers_mtime is not None and output_mtime < papers_mtime:
        status = "stale"
        summary = f"{representation.upper()} 逐篇表征缓存早于当前 papers.jsonl，需要重跑。"
        updated_at = datetime.fromtimestamp(output_mtime, tz=timezone.utc).isoformat()
    else:
        status = "completed"
        summary = f"{representation.upper()} 逐篇表征缓存已生成完成。"
        updated_at = datetime.fromtimestamp(output_mtime, tz=timezone.utc).isoformat() if output_mtime else None

    return {
        "representation": representation,
        "status": status,
        "summary": summary,
        "updated_at_utc": updated_at,
        "input_path": _relative_to_repo(repo_root, paths.papers_path),
        "output_path": _relative_to_repo(repo_root, output_dir),
        "generated_count": generated_count,
        "total_papers": total_papers,
    }


def _aggregate_status(statuses: list[str]) -> str:
    for candidate in ("running", "failed", "stale", "pending"):
        if candidate in statuses:
            return candidate
    return "completed"


def _highlight_response_status(repo_root: Path, task_runner: InMemoryTaskRunner, paths: TopicPaths) -> dict[str, Any]:
    r3_status = _response_variant_status(
        repo_root,
        task_runner,
        paths,
        representation="r3",
        output_dir=paths.r3_response_dir,
    )
    r5_status = _response_variant_status(
        repo_root,
        task_runner,
        paths,
        representation="r5",
        output_dir=paths.r5_response_dir,
    )
    status = _aggregate_status([r3_status["status"], r5_status["status"]])
    summary_map = {
        "running": "当前正在生成研究亮点逐篇表征缓存。",
        "failed": "最近一次研究亮点逐篇表征缓存生成失败，请查看日志。",
        "stale": "至少有一个研究亮点逐篇表征缓存已过期，需要重跑。",
        "pending": "仍有研究亮点逐篇表征缓存未生成完成。",
        "completed": "R3/R5 逐篇表征缓存已就绪。",
    }

    updated_times = [value for value in [r3_status["updated_at_utc"], r5_status["updated_at_utc"]] if value]
    return {
        "task_id": "highlight_response_generate",
        "status": status,
        "summary": summary_map[status],
        "updated_at_utc": max(updated_times) if updated_times else None,
        "variants": {
            "r3": r3_status,
            "r5": r5_status,
        },
    }


def _latest_run_payload(repo_root: Path, topic_id: str) -> dict[str, Any] | None:
    fallback_payload: dict[str, Any] | None = None
    for payload in list_run_indices(repo_root):
        if str(payload.get("topic_id", "")).strip() == topic_id:
            if fallback_payload is None:
                fallback_payload = payload
            # 过渡兼容：runs/archive 与 runs/tmp 不属于正式统计树；topic 状态优先返回正式 pipeline run。
            if is_formal_pipeline_run_payload(payload):
                return payload
    return fallback_payload


def _run_index_path(repo_root: Path, payload: dict[str, Any] | None) -> Path | None:
    if payload is None:
        return None
    run_dir = str(payload.get("run_dir", "")).strip()
    if not run_dir:
        return None
    candidate = Path(run_dir)
    if candidate.is_absolute():
        return candidate / "run_index.json"
    return repo_root / candidate / "run_index.json"


def _pipeline_status(repo_root: Path, task_runner: InMemoryTaskRunner, paths: TopicPaths) -> dict[str, Any]:
    record = _latest_task_record(task_runner, task_id="pipeline_run", topic_id=paths.topic_id)
    record_payload = _record_status_payload(record) if record is not None else None
    latest_run = _latest_run_payload(repo_root, paths.topic_id)
    run_index_path = _run_index_path(repo_root, latest_run)

    if record_payload is not None:
        return {
            "task_id": "pipeline_run",
            **record_payload,
            "input_path": _relative_to_repo(repo_root, paths.papers_path),
            "run_id": latest_run.get("run_id") if latest_run else None,
            "run_dir": latest_run.get("run_dir") if latest_run else None,
            "output_path": _relative_to_repo(repo_root, run_index_path),
        }

    if latest_run is None or run_index_path is None or not run_index_path.exists():
        status = "pending"
        summary = "当前 topic 尚未产出主流程运行结果。"
        updated_at = None
    else:
        papers_mtime = _mtime(paths.papers_path)
        run_index_mtime = _mtime(run_index_path)
        if papers_mtime is not None and run_index_mtime is not None and run_index_mtime < papers_mtime:
            status = "stale"
            summary = "当前 topic 的主流程结果早于 papers.jsonl，需要重跑。"
        else:
            status = "completed"
            summary = "当前 topic 已有主流程运行结果。"
        updated_at = str(latest_run.get("generated_at_utc")) or _iso_from_mtime(run_index_path)

    return {
        "task_id": "pipeline_run",
        "status": status,
        "summary": summary,
        "updated_at_utc": updated_at,
        "input_path": _relative_to_repo(repo_root, paths.papers_path),
        "output_path": _relative_to_repo(repo_root, run_index_path),
        "run_id": latest_run.get("run_id") if latest_run else None,
        "run_dir": latest_run.get("run_dir") if latest_run else None,
    }


def _generic_task_status(task_runner: InMemoryTaskRunner, *, task_id: str, topic_id: str) -> dict[str, Any]:
    record = _latest_task_record(task_runner, task_id=task_id, topic_id=topic_id)
    record_payload = _record_status_payload(record) if record is not None else None
    if record_payload is not None:
        return {
            "task_id": task_id,
            **record_payload,
        }
    if record is not None and record.status == "succeeded":
        return {
            "task_id": task_id,
            "status": "completed",
            "summary": "最近一次执行已完成。",
            "updated_at_utc": record.finished_at_utc or record.started_at_utc,
        }
    return {
        "task_id": task_id,
        "status": "pending",
        "summary": "尚未在当前 topic 下执行。",
        "updated_at_utc": None,
    }


def resolve_task_statuses(
    repo_root: Path,
    config_path: Path,
    task_runner: InMemoryTaskRunner,
    *,
    topic_id: str | None = None,
) -> dict[str, Any]:
    resolved_topic_id = topic_id or str(_read_current_input(config_path).get("topic_id") or "topic_001")
    paths = _topic_paths(repo_root, resolved_topic_id)
    statuses = {
        "xlsx_to_papers": _xlsx_status(repo_root, task_runner, paths),
        "highlight_build": _highlight_build_status(repo_root, task_runner, paths),
        "highlight_response_generate": _highlight_response_status(repo_root, task_runner, paths),
        "pipeline_run": _pipeline_status(repo_root, task_runner, paths),
    }
    for task_id in build_task_catalog().ids():
        statuses.setdefault(
            task_id,
            _generic_task_status(task_runner, task_id=task_id, topic_id=resolved_topic_id),
        )
    return {
        "topic_id": resolved_topic_id,
        "tasks": statuses,
    }
