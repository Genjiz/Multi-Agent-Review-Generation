from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile

from review_pipeline.workbench_api.topic_store import activate_topic, create_topic_from_upload, list_topics


router = APIRouter(prefix="/topics", tags=["topics"])


@router.get("")
def get_topics(request: Request) -> dict[str, Any]:
    repo_root = Path(request.app.state.repo_root)
    config_path = Path(request.app.state.config_path)
    topics = list_topics(repo_root, config_path)
    current_topic = next((topic.topic_id for topic in topics if topic.is_current), None)
    return {
        "current_topic_id": current_topic,
        "topics": [topic.to_dict() for topic in topics],
    }


@router.post("/upload")
async def upload_topic_file(
    request: Request,
    file: UploadFile = File(...),
    sheet_name: str | None = Form(default=None),
) -> dict[str, Any]:
    repo_root = Path(request.app.state.repo_root)
    config_path = Path(request.app.state.config_path)
    try:
        topic = create_topic_from_upload(
            repo_root,
            config_path,
            source_file_name=file.filename or "",
            source_bytes=await file.read(),
            sheet_name=sheet_name,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "current_topic_id": next((item.topic_id for item in list_topics(repo_root, config_path) if item.is_current), None),
        "topic": topic.to_dict(),
    }


@router.post("/{topic_id}/activate")
def activate_topic_input(topic_id: str, request: Request) -> dict[str, Any]:
    repo_root = Path(request.app.state.repo_root)
    config_path = Path(request.app.state.config_path)
    try:
        topic = activate_topic(repo_root, config_path, topic_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "current_topic_id": topic.topic_id,
        "topic": topic.to_dict(),
    }
