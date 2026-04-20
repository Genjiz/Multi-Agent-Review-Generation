from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

from review_pipeline.artifacts import save_json

if TYPE_CHECKING:
    from review_pipeline.agents.runtime import AgentRunRequest


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _task_history_stub(task_history_path: Path) -> dict[str, Any]:
    return {
        "run_id": task_history_path.parent.name,
        "updated_at_utc": _utc_now(),
        "tasks": [],
    }


def _run_dir_parts(run_dir: object) -> list[str]:
    return [part for part in str(run_dir or "").replace("\\", "/").strip("/").split("/") if part]


def _parts_after_runs(run_dir: object) -> list[str]:
    parts = _run_dir_parts(run_dir)
    if "runs" not in parts:
        return parts
    runs_index = len(parts) - 1 - parts[::-1].index("runs")
    return parts[runs_index + 1 :]


def is_formal_pipeline_run_payload(payload: dict[str, Any]) -> bool:
    """判断某条 run_index 是否属于正式 multi-agent pipeline 结果。"""
    parts = _parts_after_runs(payload.get("run_dir"))
    if not parts:
        return False
    if parts[0] == "topics":
        return len(parts) >= 3 and parts[2] == "multi_agent"
    if parts[0] in {"archive", "tmp", "_mock", "single_agent", "aggregated"}:
        return False
    if parts[0].startswith("_tmp"):
        return False
    return True


def build_run_index_payload(request: "AgentRunRequest", task_history_path: Path) -> dict[str, Any]:
    runtime_cfg = request.resolved_config.get("runtime", {}) or {}
    llm_cfg = runtime_cfg.get("llm", {}) if isinstance(runtime_cfg, dict) else {}
    audit_summary = request.stage_outputs.get("auditor_report", {}) or {}
    return {
        "run_id": request.run_id,
        "topic_id": request.topic_id,
        "run_dir": str(request.run_dir).replace("\\", "/"),
        "generated_at_utc": _utc_now(),
        "artifacts": {
            key: str(path).replace("\\", "/")
            for key, path in sorted(request.artifact_paths.items())
        },
        "task_history": {
            "path": str(task_history_path).replace("\\", "/"),
            "tasks": [],
        },
        "summary": {
            "highlight_strategy": dict(request.highlight_strategy),
            "enabled_agents": list(request.agent_order),
            "llm": {
                "provider": llm_cfg.get("provider"),
                "model": llm_cfg.get("model"),
            },
            "audit_ok": bool(audit_summary.get("ok")) if isinstance(audit_summary, dict) else None,
        },
    }


def write_run_index(request: "AgentRunRequest") -> Path:
    task_history_path = request.run_dir / "task_history.json"
    save_json(task_history_path, _task_history_stub(task_history_path))

    run_index_path = request.run_dir / "run_index.json"
    save_json(run_index_path, build_run_index_payload(request, task_history_path))
    request.artifact_paths["run_index"] = run_index_path
    return run_index_path


def list_run_indices(repo_root: Path) -> list[dict[str, Any]]:
    run_root = repo_root / "runs"
    records: list[dict[str, Any]] = []
    if not run_root.exists():
        return records

    for path in run_root.glob("**/run_index.json"):
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            records.append(payload)
    return sorted(records, key=lambda item: str(item.get("generated_at_utc", "")), reverse=True)


def get_run_index(repo_root: Path, run_id: str) -> dict[str, Any] | None:
    for record in list_run_indices(repo_root):
        if str(record.get("run_id")) == run_id:
            return record
    return None
