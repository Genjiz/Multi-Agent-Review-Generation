from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request


router = APIRouter(prefix="/artifacts", tags=["artifacts"])


def _repo_root(request: Request) -> Path:
    return Path(request.app.state.repo_root).resolve()


def _resolve_repo_path(request: Request, raw_path: str) -> Path:
    path = Path(raw_path)
    resolved = path.resolve() if path.is_absolute() else (_repo_root(request) / path).resolve()
    try:
        resolved.relative_to(_repo_root(request))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Artifact path must stay within repository") from exc
    return resolved


def _build_tree(path: Path) -> dict[str, Any]:
    return {
        "name": path.name,
        "path": str(path).replace("\\", "/"),
        "is_dir": path.is_dir(),
        "children": [_build_tree(child) for child in sorted(path.iterdir(), key=lambda item: (not item.is_dir(), item.name))]
        if path.is_dir()
        else [],
    }


@router.get("/tree")
def get_artifact_tree(request: Request, path: str = Query(...)) -> dict[str, Any]:
    resolved = _resolve_repo_path(request, path)
    if not resolved.exists():
        raise HTTPException(status_code=404, detail=f"Artifact path not found: {resolved}")
    return {"tree": _build_tree(resolved)}


@router.get("/content")
def get_artifact_content(request: Request, path: str = Query(...)) -> dict[str, Any]:
    resolved = _resolve_repo_path(request, path)
    if not resolved.exists() or not resolved.is_file():
        raise HTTPException(status_code=404, detail=f"Artifact file not found: {resolved}")

    suffix = resolved.suffix.lower()
    text = resolved.read_text(encoding="utf-8")
    if suffix == ".json":
        return {"kind": "json", "path": str(resolved).replace("\\", "/"), "content": json.loads(text)}
    if suffix in {".md", ".markdown"}:
        return {"kind": "markdown", "path": str(resolved).replace("\\", "/"), "content": text}
    return {"kind": "text", "path": str(resolved).replace("\\", "/"), "content": text}
