from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from review_pipeline.workbench_api.config_projection import load_config_projection, write_effective_config


router = APIRouter(prefix="/config", tags=["config"])


class EffectiveConfigUpdateRequest(BaseModel):
    effective: dict[str, Any] = Field(default_factory=dict)


@router.get("/effective")
def get_effective_config(request: Request) -> dict[str, Any]:
    projection = load_config_projection(request.app.state.config_path)
    return {"effective": projection.effective}


@router.get("/diagnostics")
def get_config_diagnostics(request: Request) -> dict[str, Any]:
    projection = load_config_projection(request.app.state.config_path)
    return {"diagnostics": projection.diagnostics}


@router.put("/effective")
def update_effective_config(payload: EffectiveConfigUpdateRequest, request: Request) -> dict[str, Any]:
    write_effective_config(request.app.state.config_path, payload.effective)
    projection = load_config_projection(request.app.state.config_path)
    return {"effective": projection.effective}
