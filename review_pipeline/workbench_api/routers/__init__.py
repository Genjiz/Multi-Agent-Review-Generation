from __future__ import annotations

from fastapi import APIRouter

from review_pipeline.workbench_api.routers.artifacts import router as artifacts_router
from review_pipeline.workbench_api.routers.config import router as config_router
from review_pipeline.workbench_api.routers.health import router as health_router
from review_pipeline.workbench_api.routers.runs import router as runs_router
from review_pipeline.workbench_api.routers.tasks import router as tasks_router
from review_pipeline.workbench_api.routers.topics import router as topics_router


def build_api_router() -> APIRouter:
    router = APIRouter(prefix="/api")
    router.include_router(health_router)
    router.include_router(tasks_router)
    router.include_router(runs_router)
    router.include_router(artifacts_router)
    router.include_router(config_router)
    router.include_router(topics_router)
    return router
