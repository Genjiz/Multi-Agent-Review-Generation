from __future__ import annotations

from fastapi import FastAPI

from review_pipeline.workbench_api.routers import build_api_router


def create_app() -> FastAPI:
    app = FastAPI(title="Local Visual Workbench API")
    app.include_router(build_api_router())
    return app
