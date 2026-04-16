from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


LEGACY_OUTPUT_DEFAULTS = {
    "final_review_file": "final/review_final.md",
    "claim_citation_file": "final/claim_citation_final.json",
    "reference_registry_file": "final/reference_registry_final.json",
    "audit_summary_file": "final/audit_summary.json",
    "planner_outline_file": "intermediate/planner_outline.json",
    "comparison_matrix_file": "intermediate/comparison_matrix.json",
    "section_draft_file": "intermediate/section_draft.json",
    "intro_conclusion_draft_file": "intermediate/intro_conclusion_draft.json",
    "review_structured_draft_file": "intermediate/review_structured_draft.md",
    "review_editor_draft_file": "intermediate/review_editor_draft.json",
    "auditor_report_file": "intermediate/auditor_report.json",
}

LAYOUT_OUTPUT_DEFAULTS = {
    "final_review_file": "final/review_final.md",
    "claim_citation_file": "final/claim_citation_final.json",
    "reference_registry_file": "final/reference_registry_final.json",
    "audit_summary_file": "final/audit_summary.json",
    "planner_outline_file": "01_planner/outline_v1.json",
    "comparison_matrix_file": "02_comparator/comparison_matrix_v1.json",
    "section_draft_file": "03_sections/section_draft_v1.json",
    "intro_conclusion_draft_file": "04_intro_conclusion/intro_conclusion_draft_v1.json",
    "review_structured_draft_file": "04_intro_conclusion/review_structured_draft_v1.md",
    "review_editor_draft_file": "05_review_editor/review_editor_draft_v1.json",
    "auditor_report_file": "06_auditor/auditor_report_v1.json",
}

OUTPUT_CFG_KEY_TO_LAYOUT_FIELD = {
    "final_review_file": "final_review",
    "claim_citation_file": "claim_citation",
    "reference_registry_file": "reference_registry",
    "audit_summary_file": "audit_summary",
    "planner_outline_file": "planner_outline",
    "comparison_matrix_file": "comparison_matrix",
    "section_draft_file": "section_draft",
    "intro_conclusion_draft_file": "intro_conclusion_draft",
    "review_structured_draft_file": "review_structured_draft",
    "review_editor_draft_file": "review_editor_draft",
    "auditor_report_file": "auditor_report",
}


@dataclass(frozen=True)
class RunLayout:
    run_dir: Path
    manifest: Path
    logs_dir: Path
    prepare_resolved_config: Path
    prepare_reference_registry: Path
    planner_outline: Path
    comparison_matrix: Path
    section_draft: Path
    intro_conclusion_draft: Path
    review_structured_draft: Path
    review_editor_draft: Path
    auditor_report: Path
    final_review: Path
    claim_citation: Path
    reference_registry: Path
    audit_summary: Path


def _resolve_relative_to_run(run_dir: Path, relative_or_absolute: str) -> Path:
    path = Path(relative_or_absolute)
    if path.is_absolute():
        return path.resolve()
    return (run_dir / path).resolve()


def _resolve_layout_path(
    run_dir: Path,
    outputs_cfg: dict[str, Any],
    output_cfg_key: str,
) -> Path:
    configured_value = outputs_cfg.get(output_cfg_key)
    if isinstance(configured_value, str):
        normalized = configured_value.strip()
        if normalized and normalized != LEGACY_OUTPUT_DEFAULTS.get(output_cfg_key):
            return _resolve_relative_to_run(run_dir, normalized)
    return _resolve_relative_to_run(run_dir, LAYOUT_OUTPUT_DEFAULTS[output_cfg_key])


def build_run_layout(run_dir: Path, outputs_cfg: dict[str, Any] | None) -> RunLayout:
    resolved_run_dir = run_dir.resolve()
    normalized_outputs = outputs_cfg or {}
    return RunLayout(
        run_dir=resolved_run_dir,
        manifest=(resolved_run_dir / "manifest.json").resolve(),
        logs_dir=(resolved_run_dir / "logs").resolve(),
        prepare_resolved_config=(resolved_run_dir / "00_prepare" / "resolved_config.json").resolve(),
        prepare_reference_registry=(resolved_run_dir / "00_prepare" / "reference_registry_v1.json").resolve(),
        planner_outline=_resolve_layout_path(resolved_run_dir, normalized_outputs, "planner_outline_file"),
        comparison_matrix=_resolve_layout_path(resolved_run_dir, normalized_outputs, "comparison_matrix_file"),
        section_draft=_resolve_layout_path(resolved_run_dir, normalized_outputs, "section_draft_file"),
        intro_conclusion_draft=_resolve_layout_path(
            resolved_run_dir,
            normalized_outputs,
            "intro_conclusion_draft_file",
        ),
        review_structured_draft=_resolve_layout_path(
            resolved_run_dir,
            normalized_outputs,
            "review_structured_draft_file",
        ),
        review_editor_draft=_resolve_layout_path(
            resolved_run_dir,
            normalized_outputs,
            "review_editor_draft_file",
        ),
        auditor_report=_resolve_layout_path(resolved_run_dir, normalized_outputs, "auditor_report_file"),
        final_review=_resolve_layout_path(resolved_run_dir, normalized_outputs, "final_review_file"),
        claim_citation=_resolve_layout_path(resolved_run_dir, normalized_outputs, "claim_citation_file"),
        reference_registry=_resolve_layout_path(resolved_run_dir, normalized_outputs, "reference_registry_file"),
        audit_summary=_resolve_layout_path(resolved_run_dir, normalized_outputs, "audit_summary_file"),
    )
