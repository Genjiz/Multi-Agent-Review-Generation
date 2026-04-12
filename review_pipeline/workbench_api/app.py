from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI

from review_pipeline.workbench_api.routers import build_api_router
from review_pipeline.workbench_api.task_catalog import build_task_catalog
from review_pipeline.workbench_api.task_runner import InMemoryTaskRunner


def create_app(config_path: Path | None = None) -> FastAPI:
    app = FastAPI(title="Local Visual Workbench API")
    repo_root = Path(__file__).resolve().parents[2]
    app.state.repo_root = str(repo_root)
    app.state.config_path = (config_path or (repo_root / "configs" / "run.yaml")).resolve()
    app.state.task_catalog = build_task_catalog()
    app.state.task_runner = InMemoryTaskRunner(
        history_path=repo_root / "runs" / "_workbench" / "task_history.json"
    )
    app.include_router(build_api_router())
    return app
