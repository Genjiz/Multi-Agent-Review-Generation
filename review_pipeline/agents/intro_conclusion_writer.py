"""Intro / Conclusion Writer 独立运行模块。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from review_pipeline.artifacts import save_json, save_markdown
from review_pipeline.agent_contracts.intro_conclusion_writer import (
    IntroConclusionWriterInput,
    IntroConclusionWriterOutput,
)
from review_pipeline.agents.context_pruning import scope_highlight_payload, scope_reference_registry
from review_pipeline.agents.runtime import (
    AgentRunRequest,
    AgentRunResult,
    artifact_path_from_output_key,
    build_agent_run_request,
    load_json_artifact,
)
from review_pipeline.contracts import (
    assert_strategy_equal,
    dedupe_string_list,
    extract_strategy,
    normalize_intro_payload,
)


def _normalize_future_directions(raw_future_directions: object) -> list[str]:
    """将模型返回的未来方向对象列表收口为合同要求的字符串列表。"""
    if not isinstance(raw_future_directions, list):
        return []

    normalized: list[str] = []
    for item in raw_future_directions:
        if isinstance(item, str):
            token = item.strip()
            if token:
                normalized.append(token)
            continue
        if isinstance(item, dict):
            token = str(item.get("description") or item.get("text") or item.get("title") or "").strip()
            if token:
                normalized.append(token)
            continue
        if item is not None:
            token = str(item).strip()
            if token:
                normalized.append(token)
    return normalized


def _prepare_intro_conclusion_raw_output(raw_payload: dict[str, object]) -> dict[str, object]:
    """在严格合同校验前，收口 intro_conclusion_writer 常见的宽松输出格式。"""
    prepared = dict(raw_payload)
    prepared["version"] = 1
    prepared["future_directions"] = _normalize_future_directions(prepared.get("future_directions"))
    return prepared


def _strip_leading_heading(markdown: object, expected_heading: str | None = None) -> str:
    """去掉正文开头重复出现的标题行，避免 runtime 装配时双重 heading。"""
    text = str(markdown or "").strip()
    if not text:
        return ""

    lines = text.splitlines()
    first_line = lines[0].strip()
    if first_line.startswith("#"):
        heading_text = first_line.lstrip("#").strip()
        if expected_heading is None or heading_text == expected_heading:
            lines = lines[1:]
            while lines and not lines[0].strip():
                lines = lines[1:]
            return "\n".join(lines).strip()
    return text


def compose_final_review(
    review_title: object,
    intro_markdown: object,
    section_drafts: list[dict[str, Any]],
    conclusion_markdown: object,
) -> str:
    """根据结构化字段组装最终综述，避免直接信任自由生成的整篇 markdown。"""
    normalized_title = str(review_title or "").strip() or "自动综述"
    blocks = [
        f"# {normalized_title}",
        f"## 引言\n{_strip_leading_heading(intro_markdown, expected_heading='引言')}".rstrip(),
    ]

    for section in section_drafts:
        if not isinstance(section, dict):
            continue
        section_title = str(section.get("title") or "").strip()
        section_markdown = _strip_leading_heading(section.get("markdown"), expected_heading=section_title)
        if not section_title and not section_markdown:
            continue
        if section_title:
            blocks.append(f"## {section_title}\n{section_markdown}".rstrip())
        elif section_markdown:
            blocks.append(section_markdown)

    blocks.append(f"## 结论\n{_strip_leading_heading(conclusion_markdown, expected_heading='结论')}".rstrip())
    return "\n\n".join(blocks).strip() + "\n"


def _compose_review_markdown(
    intro_out: dict[str, object],
    section_drafts: list[dict[str, Any]],
) -> str:
    """用结构化字段装配最终综述正文。"""
    return (
        compose_final_review(
            review_title=intro_out.get("review_title"),
            intro_markdown=intro_out.get("intro_markdown"),
            section_drafts=section_drafts,
            conclusion_markdown=intro_out.get("conclusion_markdown"),
        )
    )


def _collect_intro_conclusion_paper_ids(
    section_drafts: list[dict[str, Any]],
    claim_citation: dict[str, Any],
) -> list[str]:
    """汇总正文实际使用与引用到的论文集合。"""
    paper_ids: list[str] = []
    for section_draft in section_drafts:
        if not isinstance(section_draft, dict):
            continue
        paper_ids.extend(section_draft.get("used_paper_ids", []))

    claims = claim_citation.get("claims")
    if isinstance(claims, list):
        for claim in claims:
            if not isinstance(claim, dict):
                continue
            paper_ids.extend(claim.get("cited_paper_ids", []))
    return dedupe_string_list(paper_ids)


def run_intro_conclusion_writer_agent(request: AgentRunRequest) -> AgentRunResult:
    """运行 intro_conclusion_writer，并写回引言/结论产物。"""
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
    section_drafts = section_out.get("section_drafts", [])
    scoped_paper_ids = _collect_intro_conclusion_paper_ids(section_drafts, claim_citation)
    scoped_reference_registry = scope_reference_registry(
        request.reference_registry,
        allowed_paper_ids=scoped_paper_ids,
    )
    scoped_highlight_payload = None
    if request.highlight_payloads.get("intro_conclusion_writer") is not None:
        scoped_highlight_payload = scope_highlight_payload(
            request.highlight_payloads["intro_conclusion_writer"],
            allowed_paper_ids=scoped_paper_ids,
        )

    intro_input = IntroConclusionWriterInput(
        topic_id=request.topic_id,
        highlight_strategy=request.highlight_strategy,
        planner_outline=planner_out,
        section_drafts=section_drafts,
        claim_citation=claim_citation,
        reference_registry=scoped_reference_registry,
        highlight_payload=scoped_highlight_payload,
        highlight_payload_meta=request.highlight_payload_metas.get("intro_conclusion_writer"),
    )
    intro_payload = intro_input.model_dump(mode="json", exclude_none=True)
    intro_output = IntroConclusionWriterOutput.model_validate(
        _prepare_intro_conclusion_raw_output(request.invoke_stage("intro_conclusion_writer", intro_payload))
    )
    intro_out = normalize_intro_payload(intro_output.model_dump(mode="json", exclude_none=True))
    assert_strategy_equal(extract_strategy(intro_out), request.highlight_strategy, "intro_conclusion_writer output")

    intro_path = artifact_path_from_output_key(
        request,
        output_cfg_key="intro_conclusion_draft_file",
        default_relative_path="intermediate/intro_conclusion_draft.json",
    )
    final_review_path = artifact_path_from_output_key(
        request,
        output_cfg_key="final_review_file",
        default_relative_path="final/review_final.md",
    )
    review_markdown = _compose_review_markdown(intro_out, section_drafts)

    save_json(intro_path, intro_out)
    save_markdown(final_review_path, review_markdown)

    request.stage_outputs["intro_conclusion_draft"] = intro_out
    request.artifact_paths["intro_conclusion_draft"] = intro_path
    request.artifact_paths["final_review"] = final_review_path
    return AgentRunResult(
        agent_name="intro_conclusion_writer",
        output=intro_out,
        artifacts={"intro_conclusion_draft": intro_path, "final_review": final_review_path},
    )


def parse_args() -> argparse.Namespace:
    """解析 intro_conclusion_writer 独立运行命令行参数。"""
    parser = argparse.ArgumentParser(description="Run intro_conclusion_writer agent only")
    parser.add_argument("--run-config", default="configs/run.yaml", help="Path to run.yaml")
    parser.add_argument("--run-dir", required=True, help="Existing run directory to read upstream artifacts")
    parser.add_argument("--mock", action="store_true", help="Run with deterministic mock responder")
    return parser.parse_args()


def main() -> None:
    """CLI 入口：单独运行 intro_conclusion_writer。"""
    args = parse_args()
    request = build_agent_run_request(
        config_path=Path(args.run_config).resolve(),
        use_mock=args.mock,
        run_dir_override=Path(args.run_dir).resolve(),
    )
    result = run_intro_conclusion_writer_agent(request)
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
