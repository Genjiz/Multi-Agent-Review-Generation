"""Review Editor 独立运行模块。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from review_pipeline.artifacts import save_json, save_markdown
from review_pipeline.agent_contracts.review_editor import ReviewEditorInput, ReviewEditorOutput
from review_pipeline.agents.intro_conclusion_writer import compose_final_review
from review_pipeline.agents.runtime import (
    AgentRunRequest,
    AgentRunResult,
    artifact_path_from_output_key,
    build_agent_run_request,
    load_json_artifact,
)
from review_pipeline.contracts import assert_strategy_equal, dedupe_string_list, extract_strategy
from review_pipeline.validation.reference_consistency import extract_ids_from_text


def _normalize_edit_notes(raw_notes: object) -> list[str]:
    """将编辑说明收口为紧凑字符串列表。"""
    if not isinstance(raw_notes, list):
        return []

    notes: list[str] = []
    for item in raw_notes:
        if isinstance(item, str):
            token = item.strip()
        elif isinstance(item, dict):
            token = str(item.get("description") or item.get("note") or item.get("text") or "").strip()
        else:
            token = str(item).strip() if item is not None else ""
        if token:
            notes.append(token)
    return dedupe_string_list(notes)


def _prepare_review_editor_raw_output(raw_payload: dict[str, object]) -> dict[str, object]:
    """在严格合同校验前，收口 review_editor 常见的宽松输出格式。"""
    prepared = dict(raw_payload)
    prepared["version"] = 1
    prepared["edit_notes"] = _normalize_edit_notes(prepared.get("edit_notes"))
    return prepared


def _fallback_review_markdown(
    intro_out: dict[str, Any],
    section_drafts: list[dict[str, Any]],
) -> str:
    """当上游最终稿文件不存在时，按结构化字段重建待编辑草稿。"""
    return compose_final_review(
        review_title=intro_out.get("review_title"),
        intro_markdown=intro_out.get("intro_markdown"),
        section_drafts=section_drafts,
        conclusion_markdown=intro_out.get("conclusion_markdown"),
    )


def _validate_review_editor_citations(
    original_review_markdown: str,
    edited_review_markdown: str,
    reference_registry: dict[str, Any],
) -> None:
    """阻止 review_editor 引入新的引用标识。"""
    entries = reference_registry.get("entries")
    valid_ids = set(entries.keys()) if isinstance(entries, dict) else set()
    original_ids, _ = extract_ids_from_text(original_review_markdown, valid_ids)
    edited_ids, unknown_ids = extract_ids_from_text(edited_review_markdown, valid_ids)
    if unknown_ids:
        raise ValueError(f"review_editor introduced unknown paper_id(s): {sorted(unknown_ids)}")

    new_ids = sorted(edited_ids - original_ids)
    if new_ids:
        raise ValueError(f"review_editor must not introduce new paper_id(s): {new_ids}")


def run_review_editor_agent(request: AgentRunRequest) -> AgentRunResult:
    """运行 review_editor，并写回编辑后全文与中间产物。"""
    planner_out = load_json_artifact(
        request,
        stage_key="planner_outline",
        output_cfg_key="planner_outline_file",
        default_relative_path="intermediate/planner_outline.json",
    )
    section_out = load_json_artifact(
        request,
        stage_key="section_draft",
        output_cfg_key="section_draft_file",
        default_relative_path="intermediate/section_draft.json",
    )
    claim_citation = load_json_artifact(
        request,
        stage_key="claim_citation",
        output_cfg_key="claim_citation_file",
        default_relative_path="final/claim_citation_final.json",
    )
    intro_out = load_json_artifact(
        request,
        stage_key="intro_conclusion_draft",
        output_cfg_key="intro_conclusion_draft_file",
        default_relative_path="intermediate/intro_conclusion_draft.json",
    )
    section_drafts = section_out.get("section_drafts", [])

    final_review_path = request.artifact_paths.get("final_review") or artifact_path_from_output_key(
        request,
        output_cfg_key="final_review_file",
        default_relative_path="final/review_final.md",
    )
    review_markdown = (
        final_review_path.read_text(encoding="utf-8")
        if final_review_path.exists()
        else _fallback_review_markdown(intro_out, section_drafts)
    )

    editor_input = ReviewEditorInput(
        topic_id=request.topic_id,
        highlight_strategy=request.highlight_strategy,
        review_markdown=review_markdown,
        planner_outline=planner_out,
        section_drafts=section_drafts,
        claim_citation=claim_citation,
        reference_registry=request.reference_registry,
        highlight_payload=request.highlight_payloads.get("review_editor"),
        highlight_payload_meta=request.highlight_payload_metas.get("review_editor"),
    )
    editor_payload = editor_input.model_dump(mode="json", exclude_none=True)
    editor_output = ReviewEditorOutput.model_validate(
        _prepare_review_editor_raw_output(request.invoke_stage("review_editor", editor_payload))
    )
    editor_out = editor_output.model_dump(mode="json", exclude_none=True)
    assert_strategy_equal(extract_strategy(editor_out), request.highlight_strategy, "review_editor output")
    _validate_review_editor_citations(
        original_review_markdown=review_markdown,
        edited_review_markdown=editor_out["edited_review_markdown"],
        reference_registry=request.reference_registry,
    )

    review_editor_path = artifact_path_from_output_key(
        request,
        output_cfg_key="review_editor_draft_file",
        default_relative_path="intermediate/review_editor_draft.json",
    )
    save_json(review_editor_path, editor_out)
    save_markdown(final_review_path, editor_out["edited_review_markdown"])

    request.stage_outputs["review_editor_draft"] = editor_out
    request.artifact_paths["review_editor_draft"] = review_editor_path
    request.artifact_paths["final_review"] = final_review_path
    return AgentRunResult(
        agent_name="review_editor",
        output=editor_out,
        artifacts={"review_editor_draft": review_editor_path, "final_review": final_review_path},
    )


def parse_args() -> argparse.Namespace:
    """解析 review_editor 独立运行命令行参数。"""
    parser = argparse.ArgumentParser(description="Run review_editor agent only")
    parser.add_argument("--run-config", default="configs/run.yaml", help="Path to run.yaml")
    parser.add_argument("--run-dir", required=True, help="Existing run directory to read upstream artifacts")
    parser.add_argument("--mock", action="store_true", help="Run with deterministic mock responder")
    return parser.parse_args()


def main() -> None:
    """CLI 入口：单独运行 review_editor。"""
    args = parse_args()
    request = build_agent_run_request(
        config_path=Path(args.run_config).resolve(),
        use_mock=args.mock,
        run_dir_override=Path(args.run_dir).resolve(),
    )
    result = run_review_editor_agent(request)
    print(
        json.dumps(
            {
                "agent_name": result.agent_name,
                "run_dir": str(request.run_dir).replace("\\", "/"),
                "artifacts": {key: str(path).replace("\\", "/") for key, path in result.artifacts.items()},
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
