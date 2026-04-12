from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from review_pipeline.workbench_api.run_index import get_run_index, list_run_indices


router = APIRouter(prefix="/runs", tags=["runs"])


def _repo_root(request: Request) -> Path:
    return Path(request.app.state.repo_root)


@router.get("")
def list_runs(request: Request) -> dict[str, Any]:
    return {"runs": list_run_indices(_repo_root(request))}


@router.get("/{run_id}")
def get_run(run_id: str, request: Request) -> dict[str, Any]:
    record = get_run_index(_repo_root(request), run_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Unknown run_id: {run_id}")
    return record
