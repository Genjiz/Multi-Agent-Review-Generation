from __future__ import annotations

from fastapi import APIRouter

from review_pipeline.workbench_api.routers.health import router as health_router
from review_pipeline.workbench_api.routers.tasks import router as tasks_router


def build_api_router() -> APIRouter:
    router = APIRouter(prefix="/api")
    router.include_router(health_router)
    router.include_router(tasks_router)
    return router
