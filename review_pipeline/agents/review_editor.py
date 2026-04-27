"""Review Editor 独立运行模块。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from review_pipeline.artifacts import save_json, save_markdown
from review_pipeline.agent_contracts.review_editor import ReviewEditorInput, ReviewEditorOutput
from review_pipeline.citation_formatting import format_review_markdown_for_jqxb
from review_pipeline.agents.intro_conclusion_writer import compose_final_review
from review_pipeline.agents.runtime import (
    AgentRunRequest,
    AgentRunResult,
    artifact_path_for,
    build_agent_run_request,
    load_json_artifact,
)
from review_pipeline.contracts import (
    assert_strategy_equal,
    build_allowed_citation_ids,
    build_model_visible_payload,
    build_review_editor_claim_guardrails,
    build_review_editor_structure,
    dedupe_string_list,
    extract_strategy,
)
from review_pipeline.llm.profiles import PROFILE_ENV_MAP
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
    original_ids, _ = extract_ids_from_text(
        original_review_markdown,
        valid_ids,
        reference_registry=reference_registry,
    )
    edited_ids, unknown_ids = extract_ids_from_text(
        edited_review_markdown,
        valid_ids,
        reference_registry=reference_registry,
    )
    if unknown_ids:
        raise ValueError(f"review_editor introduced unknown paper_id(s): {sorted(unknown_ids)}")

    new_ids = sorted(edited_ids - original_ids)
    if new_ids:
        raise ValueError(f"review_editor must not introduce new paper_id(s): {new_ids}")


def _parse_review_sections(review_markdown: str) -> tuple[str, list[str], dict[str, str]]:
    """解析综述标题、二级标题顺序与对应正文，供结构/claim 护栏复用。"""
    review_title = ""
    section_order: list[str] = []
    current_section: str | None = None
    section_lines: dict[str, list[str]] = {}

    for raw_line in str(review_markdown or "").splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if stripped.startswith("# ") and not review_title:
            review_title = stripped[2:].strip()
            current_section = None
            continue
        if stripped.startswith("##"):
            heading_level = len(stripped) - len(stripped.lstrip("#"))
            if heading_level >= 2 and stripped[heading_level:heading_level + 1] == " ":
                current_section = stripped[heading_level + 1 :].strip()
            else:
                current_section = None
            if current_section:
                section_order.append(current_section)
                section_lines.setdefault(current_section, [])
            continue
        if current_section:
            section_lines.setdefault(current_section, []).append(line)

    return (
        review_title,
        section_order,
        {
            title: "\n".join(lines).strip()
            for title, lines in section_lines.items()
        },
    )


def _collect_guardrail_section_bodies(
    review_markdown: str,
    anchor_titles: list[str],
) -> dict[str, str]:
    """按护栏目标章节聚合正文，允许其下包含同级子标题。"""
    anchors = {title for title in anchor_titles if title}
    current_anchor: str | None = None
    section_lines: dict[str, list[str]] = {title: [] for title in anchor_titles if title}

    for raw_line in str(review_markdown or "").splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if stripped.startswith("# "):
            current_anchor = None
            continue
        if stripped.startswith("## "):
            heading = stripped[3:].strip()
            if heading in anchors:
                current_anchor = heading
                section_lines.setdefault(heading, [])
                continue
            if current_anchor:
                section_lines.setdefault(current_anchor, []).append(line)
            continue
        if current_anchor:
            section_lines.setdefault(current_anchor, []).append(line)

    return {
        title: "\n".join(lines).strip()
        for title, lines in section_lines.items()
    }


def _validate_review_editor_structure(
    edited_review_markdown: str,
    review_structure: dict[str, Any],
) -> None:
    """确保 review_editor 没有改坏标题与章节骨架。"""
    actual_title, actual_sections, _ = _parse_review_sections(edited_review_markdown)
    expected_title = str(review_structure.get("review_title") or "").strip()
    expected_sections = dedupe_string_list(review_structure.get("required_headings"))

    if expected_title and actual_title != expected_title:
        raise ValueError(
            "review_editor introduced heading drift: "
            f"expected review title '{expected_title}', got '{actual_title}'"
        )
    cursor = 0
    for heading in actual_sections:
        if cursor < len(expected_sections) and heading == expected_sections[cursor]:
            cursor += 1
    if cursor != len(expected_sections):
        raise ValueError(
            "review_editor introduced heading drift: "
            f"expected headings {expected_sections}, got {actual_sections}"
        )


def _validate_review_editor_claim_guardrails(
    original_review_markdown: str,
    edited_review_markdown: str,
    claim_guardrails: list[dict[str, Any]],
    reference_registry: dict[str, Any],
) -> None:
    """确保正文 claim 所在章节仍保留原有证据引用。"""
    anchor_titles = [str(item.get("location") or "").strip() for item in claim_guardrails if isinstance(item, dict)]
    original_section_bodies = _collect_guardrail_section_bodies(
        original_review_markdown,
        anchor_titles,
    )
    edited_section_bodies = _collect_guardrail_section_bodies(
        edited_review_markdown,
        anchor_titles,
    )

    for guardrail in claim_guardrails:
        if not isinstance(guardrail, dict):
            continue
        if str(guardrail.get("status") or "").strip() == "linked":
            continue

        claim_id = str(guardrail.get("claim_id") or "").strip()
        location = str(guardrail.get("location") or "").strip()
        if not claim_id or not location:
            continue

        edited_section_body = edited_section_bodies.get(location)
        if edited_section_body is None:
            raise ValueError(
                "review_editor violated claim guardrail: "
                f"missing section body for claim_id={claim_id}, location={location}"
            )

        cited_paper_ids = dedupe_string_list(guardrail.get("cited_paper_ids"))
        if not cited_paper_ids:
            continue

        original_section_body = original_section_bodies.get(location, "")
        original_citation_ids, _ = extract_ids_from_text(
            original_section_body,
            set(cited_paper_ids),
            reference_registry=reference_registry,
        )
        expected_citation_ids = [paper_id for paper_id in cited_paper_ids if paper_id in original_citation_ids]
        if not expected_citation_ids:
            continue

        edited_citation_ids, _ = extract_ids_from_text(
            edited_section_body,
            set(expected_citation_ids),
            reference_registry=reference_registry,
        )
        missing_ids = [paper_id for paper_id in expected_citation_ids if paper_id not in edited_citation_ids]
        if missing_ids:
            raise ValueError(
                "review_editor violated claim guardrail: "
                f"claim_id={claim_id} is missing citation(s) {missing_ids} in section '{location}'"
            )


def run_review_editor_agent(request: AgentRunRequest) -> AgentRunResult:
    """运行 review_editor，并写回编辑后全文与中间产物。"""
    section_out = load_json_artifact(
        request,
        stage_key="section_draft",
        artifact_key="section_draft",
    )
    claim_citation = load_json_artifact(
        request,
        stage_key="claim_citation",
        artifact_key="claim_citation",
    )
    intro_out = load_json_artifact(
        request,
        stage_key="intro_conclusion_draft",
        artifact_key="intro_conclusion_draft",
    )
    section_drafts = section_out.get("section_drafts", [])

    review_structured_draft_path = request.artifact_paths.get("review_structured_draft") or artifact_path_for(
        request,
        "review_structured_draft",
    )
    final_review_path = request.artifact_paths.get("final_review") or artifact_path_for(request, "final_review")
    if review_structured_draft_path.exists():
        review_markdown = review_structured_draft_path.read_text(encoding="utf-8")
    elif final_review_path.exists():
        review_markdown = final_review_path.read_text(encoding="utf-8")
    else:
        review_markdown = _fallback_review_markdown(intro_out, section_drafts)

    editor_input = ReviewEditorInput(
        topic_id=request.topic_id,
        highlight_strategy=request.highlight_strategy,
        review_markdown=review_markdown,
        review_structure=build_review_editor_structure(review_markdown),
        claim_guardrails=build_review_editor_claim_guardrails(
            claim_citation,
            intro_out,
            section_drafts=section_drafts,
        ),
        allowed_citation_ids=build_allowed_citation_ids(request.reference_registry),
    )
    editor_payload = build_model_visible_payload(editor_input.model_dump(mode="json", exclude_none=True))
    if isinstance(editor_payload, dict):
        editor_payload.pop("highlight_strategy", None)
    editor_candidate = _prepare_review_editor_raw_output(request.invoke_stage("review_editor", editor_payload))
    editor_candidate["highlight_strategy"] = request.highlight_strategy
    editor_output = ReviewEditorOutput.model_validate(editor_candidate)
    editor_out = editor_output.model_dump(mode="json", exclude_none=True)
    assert_strategy_equal(extract_strategy(editor_out), request.highlight_strategy, "review_editor output")
    _validate_review_editor_citations(
        original_review_markdown=review_markdown,
        edited_review_markdown=editor_out["edited_review_markdown"],
        reference_registry=request.reference_registry,
    )
    _validate_review_editor_structure(
        edited_review_markdown=editor_out["edited_review_markdown"],
        review_structure=editor_input.review_structure.model_dump(mode="json", exclude_none=True),
    )
    _validate_review_editor_claim_guardrails(
        original_review_markdown=review_markdown,
        edited_review_markdown=editor_out["edited_review_markdown"],
        claim_guardrails=[
            item.model_dump(mode="json", exclude_none=True)
            for item in editor_input.claim_guardrails
        ],
        reference_registry=request.reference_registry,
    )

    review_editor_path = artifact_path_for(request, "review_editor_draft")
    formatted_review_markdown, citation_map = format_review_markdown_for_jqxb(
        review_markdown=editor_out["edited_review_markdown"],
        reference_registry=request.reference_registry,
    )
    formatted_reference_registry = citation_map["reference_registry"]
    reference_citation_map_path = request.run_dir / "final" / "reference_citation_map.json"
    save_json(review_editor_path, editor_out)
    save_markdown(final_review_path, formatted_review_markdown)
    save_json(reference_citation_map_path, citation_map)
    save_json(request.reference_registry_path, formatted_reference_registry)

    request.reference_registry = formatted_reference_registry
    request.stage_outputs["reference_registry"] = formatted_reference_registry

    request.stage_outputs["review_editor_draft"] = editor_out
    request.artifact_paths["review_structured_draft"] = review_structured_draft_path
    request.artifact_paths["review_editor_draft"] = review_editor_path
    request.artifact_paths["final_review"] = final_review_path
    request.artifact_paths["reference_citation_map"] = reference_citation_map_path
    return AgentRunResult(
        agent_name="review_editor",
        output=editor_out,
        artifacts={
            "review_structured_draft": review_structured_draft_path,
            "review_editor_draft": review_editor_path,
            "final_review": final_review_path,
            "reference_citation_map": reference_citation_map_path,
        },
    )


def parse_args() -> argparse.Namespace:
    """解析 review_editor 独立运行命令行参数。"""
    parser = argparse.ArgumentParser(description="Run review_editor agent only")
    parser.add_argument("--run-config", default="configs/run.yaml", help="Path to run.yaml")
    parser.add_argument("--run-dir", required=True, help="Existing run directory to read upstream artifacts")
    parser.add_argument("--topic-id", default=None)
    parser.add_argument("--llm-profile", default=None, choices=sorted(PROFILE_ENV_MAP))
    parser.add_argument("--mock", action="store_true", help="Run with deterministic mock responder")
    return parser.parse_args()


def main() -> None:
    """CLI 入口：单独运行 review_editor。"""
    args = parse_args()
    request = build_agent_run_request(
        config_path=Path(args.run_config).resolve(),
        use_mock=args.mock,
        run_dir_override=Path(args.run_dir).resolve(),
        topic_id_override=args.topic_id,
        llm_profile_override=args.llm_profile,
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
