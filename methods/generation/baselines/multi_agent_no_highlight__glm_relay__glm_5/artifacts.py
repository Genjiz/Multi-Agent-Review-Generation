"""本实验单元的恢复 bundle 写入。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from methods.generation.shared.record_identity import validate_record_id


def write_workflow_bundle(
    *,
    resume_dir: Path,
    record_id: str,
    review_markdown: str,
    reference_registry: Mapping[str, Any],
    claim_citation: Mapping[str, Any],
    citation_map: Mapping[str, Any],
    audit_summary: Mapping[str, Any],
    stages: Mapping[str, Mapping[str, Any]],
) -> None:
    """将六阶段输出写入稳定恢复目录。"""

    normalized_record_id = validate_record_id(record_id)
    resolved_resume_dir = Path(resume_dir).resolve()
    review_path = resolved_resume_dir / "reviews" / f"{normalized_record_id}.md"
    review_path.parent.mkdir(parents=True, exist_ok=True)
    review_path.write_text(review_markdown, encoding="utf-8", newline="\n")

    for name, payload in (
        ("reference_registry", reference_registry),
        ("claim_citation", claim_citation),
        ("citation_map", citation_map),
        ("audit_summary", audit_summary),
    ):
        _write_json(
            resolved_resume_dir / "artifacts" / f"{normalized_record_id}__{name}.json",
            payload,
        )

    for index, (agent_name, payload) in enumerate(stages.items(), start=1):
        _write_json(
            resolved_resume_dir
            / "stages"
            / f"{normalized_record_id}__{index:02d}_{agent_name}.json",
            payload,
        )


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(dict(payload), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
