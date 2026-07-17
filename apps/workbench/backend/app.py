"""Workbench 的只读目录与命令预览 API。"""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .catalog import (
    build_generation_command,
    discover_generation_units,
    load_topics,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
app = FastAPI(title="AutoReview Workbench")


class PreviewRequest(BaseModel):
    generation_type: str
    unit_id: str
    topic_id: str
    record_id: str = "review_001"


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/topics")
def topics() -> list[dict[str, str]]:
    return [asdict(topic) for topic in load_topics(project_root=PROJECT_ROOT)]


@app.get("/api/generation-units")
def generation_units() -> list[dict[str, str]]:
    return [
        asdict(unit) for unit in discover_generation_units(project_root=PROJECT_ROOT)
    ]


@app.post("/api/generation-preview")
def generation_preview(request: PreviewRequest) -> dict[str, list[str]]:
    units = discover_generation_units(project_root=PROJECT_ROOT)
    selected = next(
        (
            unit
            for unit in units
            if unit.generation_type == request.generation_type
            and unit.unit_id == request.unit_id
        ),
        None,
    )
    if selected is None:
        raise HTTPException(status_code=404, detail="未登记的生成实验单元")
    return {
        "command": build_generation_command(
            unit=selected,
            topic_id=request.topic_id,
            record_id=request.record_id,
        )
    }
