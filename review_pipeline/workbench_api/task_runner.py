from __future__ import annotations

import subprocess
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from review_pipeline.artifacts import save_json
from review_pipeline.workbench_api.task_catalog import TaskSpec


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class TaskRunRecord:
    id: str
    task_id: str
    title: str
    group: str
    params: dict[str, Any]
    command: list[str]
    command_preview: str
    cwd: str
    status: str
    started_at_utc: str
    finished_at_utc: str | None = None
    returncode: int | None = None
    stdout: str = ""
    stderr: str = ""
    error: str | None = None
    events: list[dict[str, Any]] = field(default_factory=list)
    _process: subprocess.Popen[str] | None = field(default=None, repr=False, compare=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "task_id": self.task_id,
            "title": self.title,
            "group": self.group,
            "params": dict(self.params),
            "command": list(self.command),
            "command_preview": self.command_preview,
            "cwd": self.cwd,
            "status": self.status,
            "started_at_utc": self.started_at_utc,
            "finished_at_utc": self.finished_at_utc,
            "returncode": self.returncode,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "error": self.error,
            "events": list(self.events),
        }


class InMemoryTaskRunner:
    def __init__(self, history_path: Path | None = None) -> None:
        self._lock = threading.Lock()
        self._event_condition = threading.Condition(self._lock)
        self._active_task_id: str | None = None
        self._tasks: dict[str, TaskRunRecord] = {}
        self._history_order: list[str] = []
        self._history_path = history_path or (
            Path(__file__).resolve().parents[2] / "runs" / "_workbench" / "task_history.json"
        )

    def start(self, task_spec: TaskSpec, params: dict[str, Any] | None = None) -> TaskRunRecord:
        with self._lock:
            if self.get_active() is not None:
                raise RuntimeError("Only one active task is allowed")

            command = task_spec.build_command(params)
            record = TaskRunRecord(
                id=uuid.uuid4().hex,
                task_id=task_spec.id,
                title=task_spec.title,
                group=task_spec.group,
                params=dict(params or {}),
                command=command,
                command_preview=task_spec.preview_command(params),
                cwd=str((task_spec.cwd or Path.cwd()).resolve()).replace("\\", "/"),
                status="running",
                started_at_utc=_utc_now(),
            )
            process = subprocess.Popen(
                command,
                cwd=task_spec.cwd or Path.cwd(),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
            )
            record._process = process
            self._tasks[record.id] = record
            self._history_order.append(record.id)
            self._active_task_id = record.id
            self._append_event_locked(record.id, {"type": "status", "status": "running"})
            self._persist_history()

        watcher = threading.Thread(target=self._finalize_task, args=(record.id,), daemon=True)
        watcher.start()
        return record

    def get_active(self) -> TaskRunRecord | None:
        if self._active_task_id is None:
            return None
        record = self._tasks.get(self._active_task_id)
        if record is None or record.status != "running":
            return None
        return record

    def get_history(self) -> list[TaskRunRecord]:
        return [self._tasks[task_id] for task_id in self._history_order]

    def get_task(self, task_id: str) -> TaskRunRecord | None:
        return self._tasks.get(task_id)

    def stream_events(self, task_id: str):
        cursor = 0
        while True:
            with self._event_condition:
                record = self._tasks.get(task_id)
                if record is None:
                    return
                while cursor >= len(record.events) and record.status == "running":
                    self._event_condition.wait(timeout=0.5)
                    record = self._tasks.get(task_id)
                    if record is None:
                        return
                while cursor < len(record.events):
                    event = record.events[cursor]
                    cursor += 1
                    yield event
                if record.status != "running" and cursor >= len(record.events):
                    return

    def _finalize_task(self, task_id: str) -> None:
        record = self._tasks[task_id]
        process = record._process
        try:
            if process is None:
                raise RuntimeError("Task process is missing")
            stdout, stderr = process.communicate()
            with self._lock:
                record.stdout = stdout
                record.stderr = stderr
                record.returncode = process.returncode
                record.finished_at_utc = _utc_now()
                record.status = "succeeded" if process.returncode == 0 else "failed"
                if stdout:
                    self._append_event_locked(task_id, {"type": "stdout", "text": stdout})
                if stderr:
                    self._append_event_locked(task_id, {"type": "stderr", "text": stderr})
                self._append_event_locked(task_id, {"type": "status", "status": record.status})
                if self._active_task_id == task_id:
                    self._active_task_id = None
                self._persist_history()
        except Exception as exc:
            with self._lock:
                record.error = str(exc)
                record.status = "failed"
                record.finished_at_utc = _utc_now()
                self._append_event_locked(task_id, {"type": "error", "message": str(exc)})
                if self._active_task_id == task_id:
                    self._active_task_id = None
                self._persist_history()

    def _append_event_locked(self, task_id: str, event: dict[str, Any]) -> None:
        record = self._tasks[task_id]
        payload = {
            "task_id": task_id,
            "timestamp_utc": _utc_now(),
            **event,
        }
        record.events.append(payload)
        self._event_condition.notify_all()

    def _persist_history(self) -> None:
        payload = {
            "updated_at_utc": _utc_now(),
            "tasks": [record.to_dict() for record in self.get_history()],
        }
        save_json(self._history_path, payload)
