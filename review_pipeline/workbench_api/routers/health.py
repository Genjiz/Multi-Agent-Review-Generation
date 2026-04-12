from __future__ import annotations

from fastapi import APIRouter

from review_pipeline.workbench_api.models import HealthResponse


router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    return HealthResponse(ok=True)
