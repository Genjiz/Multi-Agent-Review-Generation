from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from review_pipeline.workbench_api.task_status import resolve_task_statuses


router = APIRouter(prefix="/tasks", tags=["tasks"])


class TaskActionRequest(BaseModel):
    task_id: str
    params: dict[str, Any] = Field(default_factory=dict)


@router.get("/catalog")
def get_task_catalog(request: Request) -> dict[str, Any]:
    return request.app.state.task_catalog.to_dict()


@router.post("/preview")
def preview_task_command(payload: TaskActionRequest, request: Request) -> dict[str, Any]:
    try:
        task = request.app.state.task_catalog.get(payload.task_id)
        command = task.build_command(payload.params)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "task_id": task.id,
        "command": command,
        "command_preview": task.preview_command(payload.params),
    }


@router.post("/start")
def start_task(payload: TaskActionRequest, request: Request) -> dict[str, Any]:
    try:
        task = request.app.state.task_catalog.get(payload.task_id)
        record = request.app.state.task_runner.start(task, payload.params)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return record.to_dict()


@router.get("/active")
def get_active_task(request: Request) -> dict[str, Any]:
    active = request.app.state.task_runner.get_active()
    return {"task": active.to_dict() if active else None}


@router.get("/status")
def get_task_status(request: Request, topic_id: str | None = None) -> dict[str, Any]:
    repo_root = Path(request.app.state.repo_root)
    config_path = Path(request.app.state.config_path)
    return resolve_task_statuses(
        repo_root,
        config_path,
        request.app.state.task_runner,
        topic_id=topic_id,
    )


@router.get("/history")
def get_task_history(request: Request) -> dict[str, Any]:
    return {
        "tasks": [record.to_dict() for record in request.app.state.task_runner.get_history()],
    }


@router.get("/stream/{task_id}")
def stream_task_events(task_id: str, request: Request) -> StreamingResponse:
    if request.app.state.task_runner.get_task(task_id) is None:
        raise HTTPException(status_code=404, detail=f"Unknown task_id: {task_id}")

    def _event_stream():
        for event in request.app.state.task_runner.stream_events(task_id):
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(_event_stream(), media_type="text/event-stream")
