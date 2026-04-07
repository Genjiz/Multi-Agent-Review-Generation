"""高亮表征工件加载。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from review_pipeline.agent_contracts.common import HighlightPayload, HighlightPayloadMeta
from review_pipeline.highlight_representation.models import HighlightRepresentationManifest, artifact_filename


def load_highlight_payload(output_dir: Path, representation: str, source: str = "author_highlights") -> dict[str, Any]:
    """从指定目录读取某个 representation 对应的高亮工件。"""

    artifact_path = output_dir / artifact_filename(representation, source)
    if not artifact_path.exists():
        raise FileNotFoundError(f"Highlight representation artifact not found: {artifact_path}")

    payload = json.loads(artifact_path.read_text(encoding="utf-8"))
    return HighlightPayload.model_validate(payload).model_dump(mode="json")


def load_highlight_payload_bundle(
    output_dir: Path,
    representation: str,
    source: str = "author_highlights",
    *,
    strategy_id: str | None = None,
    project_root: Path | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """加载工件本体与 runtime 注入所需的附加元数据。"""

    manifest_path = output_dir / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Highlight representation manifest not found: {manifest_path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest_obj = HighlightRepresentationManifest.model_validate(manifest)
    artifact_name = artifact_filename(representation, source)
    manifest_artifact_name = manifest_obj.artifacts.get(representation)
    if manifest_artifact_name != artifact_name:
        raise ValueError(
            "Highlight representation manifest does not match the requested artifact: "
            f"representation={representation}, manifest={manifest_artifact_name}, expected={artifact_name}"
        )

    artifact_path = output_dir / artifact_name
    payload = load_highlight_payload(output_dir=output_dir, representation=representation, source=source)
    meta = HighlightPayloadMeta(
        representation=representation,
        source=source,
        schema_version=str(payload["schema_version"]),
        strategy_id=strategy_id,
        artifact_path=_normalize_artifact_path(artifact_path, project_root),
    ).model_dump(mode="json", exclude_none=True)
    return payload, meta


def _normalize_artifact_path(path: Path, project_root: Path | None) -> str:
    resolved_path = path.resolve()
    if project_root is None:
        return resolved_path.as_posix()

    try:
        return resolved_path.relative_to(project_root.resolve()).as_posix()
    except ValueError:
        return resolved_path.as_posix()
