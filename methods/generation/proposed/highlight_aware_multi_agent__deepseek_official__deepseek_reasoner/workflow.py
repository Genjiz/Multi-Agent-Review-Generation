"""固定 R1 注入的五阶段 proposed 生成流程。"""

from __future__ import annotations

import json
import hashlib
import os
import re
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from methods.generation.shared.record_identity import validate_record_id
from methods.generation.shared.topic_io import TopicPaths

from .agents import (
    run_comparator,
    run_intro_conclusion_writer,
    run_planner,
    run_review_editor,
    run_section_writer,
)
from .agents.runtime import LlmClient
from .artifacts import write_workflow_bundle
from .contracts import StageContractError, stage_output_json_schema, validate_stage_output


WorkflowContractError = StageContractError
METHOD_ID = "highlight_aware_multi_agent"
METHOD_KIND = "multi_agent"
USES_HIGHLIGHTS = True
AGENT_ORDER = (
    "planner",
    "comparator",
    "section_writer",
    "intro_conclusion_writer",
    "review_editor",
)
_CITATION_BLOCK_PATTERN = re.compile(r"\[([^\[\]\r\n]+)\]")
_CITATION_TOKEN_PATTERN = re.compile(r"@([A-Za-z0-9_.:-]+)")


@dataclass(frozen=True, slots=True)
class WorkflowBundle:
    """五阶段流程完成后可提交的正式内容。"""

    review_markdown: str
    reference_registry: dict[str, Any]
    claim_citation: dict[str, Any]
    citation_map: dict[str, Any]
    stages: dict[str, dict[str, Any]]


def run_workflow(
    *,
    topic: TopicPaths,
    record_id: str,
    client: LlmClient,
    resume_dir: Path,
) -> WorkflowBundle:
    """运行固定实验身份的五个 agent，并写入恢复 bundle。"""

    normalized_record_id = validate_record_id(record_id)
    papers = _load_papers(topic.papers)
    agent_papers = [_build_agent_paper(paper) for paper in papers]
    reference_registry = _load_json_object(topic.reference_registry, "reference_registry")
    highlight_payload = _load_r1_highlights(topic)
    prompts = _load_prompts()
    stages: dict[str, dict[str, Any]] = {}

    common_payload = {
        "topic_id": topic.topic_id,
        "topic_title": topic.title,
        "papers": agent_papers,
    }
    planner = _run_checkpointed_stage(
        resume_dir=resume_dir,
        agent_name="planner",
        runner=run_planner,
        client=client,
        prompt=prompts["planner"],
        payload={
            **common_payload,
            "reference_registry": reference_registry,
            "highlight_payload": highlight_payload,
        },
    )
    stages["planner"] = planner

    comparator = _run_checkpointed_stage(
        resume_dir=resume_dir,
        agent_name="comparator",
        runner=run_comparator,
        client=client,
        prompt=prompts["comparator"],
        payload={
            **common_payload,
            "planner_outline": planner,
            "highlight_payload": highlight_payload,
        },
    )
    stages["comparator"] = comparator

    allowed_citation_ids = list(reference_registry.get("ordered_paper_ids", []))
    section_writer_prompt = _build_section_writer_prompt(
        prompts["section_writer"],
        allowed_citation_ids,
    )
    section_writer_payload = {
        **common_payload,
        "planner_outline": planner,
        "comparison_matrix": comparator,
        "reference_registry": reference_registry,
        "allowed_citation_ids": allowed_citation_ids,
        "highlight_payload": highlight_payload,
    }
    section_writer = _run_checkpointed_stage(
        resume_dir=resume_dir,
        agent_name="section_writer",
        runner=run_section_writer,
        client=client,
        prompt=section_writer_prompt,
        payload=section_writer_payload,
    )
    section_writer = _normalize_ordinal_citation_ids(
        section_writer,
        allowed_citation_ids,
    )
    try:
        _validate_section_writer_quality(
            section_writer,
            paper_count=len(papers),
            allowed_paper_ids=allowed_citation_ids,
        )
    except WorkflowContractError as error:
        if "未登记 paper_id" not in str(error):
            raise
        section_writer = _run_checkpointed_stage(
            resume_dir=resume_dir,
            agent_name="section_writer",
            runner=run_section_writer,
            client=client,
            prompt=_build_section_writer_correction_prompt(section_writer_prompt, error),
            payload=section_writer_payload,
        )
        section_writer = _normalize_ordinal_citation_ids(
            section_writer,
            allowed_citation_ids,
        )
        _validate_section_writer_quality(
            section_writer,
            paper_count=len(papers),
            allowed_paper_ids=allowed_citation_ids,
        )
    stages["section_writer"] = section_writer
    claim_citation = dict(section_writer["claim_citation"])

    intro_conclusion = _run_checkpointed_stage(
        resume_dir=resume_dir,
        agent_name="intro_conclusion_writer",
        runner=run_intro_conclusion_writer,
        client=client,
        prompt=prompts["intro_conclusion_writer"],
        payload={
            **common_payload,
            "body_sections": section_writer["section_drafts"],
            "claim_citation": claim_citation,
            "reference_registry": reference_registry,
            "highlight_payload": highlight_payload,
        },
    )
    stages["intro_conclusion_writer"] = intro_conclusion
    draft_review = _compose_review(intro_conclusion, section_writer["section_drafts"])

    review_editor = _run_checkpointed_stage(
        resume_dir=resume_dir,
        agent_name="review_editor",
        runner=run_review_editor,
        client=client,
        prompt=prompts["review_editor"],
        payload={
            "topic_id": topic.topic_id,
            "review_markdown": draft_review,
            "claim_guardrails": claim_citation,
            "allowed_citation_ids": list(reference_registry.get("ordered_paper_ids", [])),
        },
    )
    review_markdown = str(review_editor["edited_review_markdown"])
    review_markdown, editor_normalizations = _normalize_markdown_citation_ordinals(
        review_markdown,
        allowed_citation_ids,
    )
    if editor_normalizations:
        review_editor = dict(review_editor)
        review_editor["edited_review_markdown"] = review_markdown
        review_editor["citation_id_normalizations"] = editor_normalizations
    stages["review_editor"] = review_editor
    if not review_markdown.strip():
        raise WorkflowContractError("review_editor 输出的 edited_review_markdown 不能为空")

    citation_map = _build_citation_map(review_markdown, reference_registry)
    if not citation_map["citations"]:
        raise WorkflowContractError("review_editor 移除了全部 @paper_id 引用，拒绝提交正式结果")
    minimum_review_chars = max(60, len(papers) * 25)
    if len(review_markdown.strip()) < minimum_review_chars:
        raise WorkflowContractError(
            f"review_editor 正文过短：{len(review_markdown.strip())} < {minimum_review_chars}"
        )
    bundle = WorkflowBundle(
        review_markdown=review_markdown,
        reference_registry=reference_registry,
        claim_citation=claim_citation,
        citation_map=citation_map,
        stages=stages,
    )
    write_workflow_bundle(
        resume_dir=resume_dir,
        record_id=normalized_record_id,
        review_markdown=bundle.review_markdown,
        reference_registry=bundle.reference_registry,
        claim_citation=bundle.claim_citation,
        citation_map=bundle.citation_map,
        stages=bundle.stages,
    )
    return bundle


def _run_checkpointed_stage(
    *,
    resume_dir: Path,
    agent_name: str,
    runner: Any,
    client: LlmClient,
    prompt: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """按 prompt、输入和合同指纹复用已校验的临时阶段输出。"""

    fingerprint_payload = {
        "agent_name": agent_name,
        "prompt": prompt,
        "payload": payload,
        "output_schema": stage_output_json_schema(agent_name),
    }
    fingerprint = hashlib.sha256(
        json.dumps(
            fingerprint_payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    checkpoint_path = Path(resume_dir) / "checkpoints" / f"{agent_name}.json"
    if checkpoint_path.is_file():
        try:
            checkpoint = _load_json_object(checkpoint_path, f"{agent_name} checkpoint")
            if checkpoint.get("input_sha256") == fingerprint:
                output = checkpoint.get("output")
                if isinstance(output, dict):
                    return validate_stage_output(agent_name, output)
        except (OSError, ValueError, json.JSONDecodeError):
            pass

    output = runner(client=client, prompt=prompt, payload=payload)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = checkpoint_path.with_suffix(".json.tmp")
    temporary_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "agent_name": agent_name,
                "input_sha256": fingerprint,
                "output": output,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    os.replace(temporary_path, checkpoint_path)
    return output


def _load_papers(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(f"papers.jsonl 不存在：{path}")
    papers: list[dict[str, Any]] = []
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw_line.strip():
            continue
        payload = json.loads(raw_line)
        if not isinstance(payload, dict) or not str(payload.get("paper_id", "")).strip():
            raise ValueError(f"papers.jsonl 第 {line_number} 行缺少 paper_id")
        papers.append(payload)
    if not papers:
        raise ValueError("papers.jsonl 不能为空")
    return papers


def _build_agent_paper(paper: Mapping[str, Any]) -> dict[str, Any]:
    """只向 agent 暴露基础论文视图，高亮由独立工件注入。"""

    allowed_fields = ("paper_id", "title", "abstract", "metadata", "reference_entry")
    return {field: paper[field] for field in allowed_fields if field in paper}


def _load_r1_highlights(topic: TopicPaths) -> dict[str, Any]:
    path = topic.highlight_representations / "r1_author_highlights.json"
    payload = _load_json_object(path, "R1 highlight representation")
    if payload.get("topic_id") != topic.topic_id or payload.get("representation") != "r1":
        raise ValueError(f"R1 highlight representation 与主题不匹配：{path}")
    return payload


def _load_prompts() -> dict[str, str]:
    prompt_root = Path(__file__).resolve().parent / "prompts"
    prompts: dict[str, str] = {}
    for agent_name in AGENT_ORDER:
        path = prompt_root / f"{agent_name}.md"
        content = path.read_text(encoding="utf-8")
        if not content.strip():
            raise ValueError(f"prompt 不能为空：{path}")
        prompts[agent_name] = content
    return prompts


def _compose_review(
    intro_conclusion: Mapping[str, Any],
    section_drafts: list[dict[str, Any]],
) -> str:
    blocks = [
        f"# {intro_conclusion['review_title']}",
        f"## 引言\n{intro_conclusion['intro_markdown']}",
    ]
    for section in section_drafts:
        blocks.append(f"## {section.get('title', '')}\n{section.get('markdown', '')}")
    blocks.append(f"## 结论\n{intro_conclusion['conclusion_markdown']}")
    return "\n\n".join(blocks).strip() + "\n"


def _build_section_writer_prompt(base_prompt: str, allowed_paper_ids: list[str]) -> str:
    """把稳定引用白名单放在模型指令中，避免将论文顺序误作引用 ID。"""

    rendered_ids = ", ".join(allowed_paper_ids)
    return (
        f"{base_prompt.strip()}\n\n"
        f"本次唯一允许引用的完整 ID：{rendered_ids}\n"
        "必须从上面这行逐字复制 ID；任何纯数字引用都属于无效输出。"
    )


def _build_section_writer_correction_prompt(
    base_prompt: str,
    error: WorkflowContractError,
) -> str:
    """要求模型基于证据重写语义不合规的完整阶段输出。"""

    return (
        f"{base_prompt.strip()}\n\n"
        f"上一次输出被拒绝：{error}\n"
        "请重新生成完整 JSON。逐项核对正文、used_paper_ids 和 cited_paper_ids；"
        "根据实际论文证据选择白名单 ID，不得按论文顺序机械替换数字。"
    )


def _normalize_ordinal_citation_ids(
    payload: Mapping[str, Any],
    allowed_paper_ids: list[str],
) -> dict[str, Any]:
    """将模型的范围内数字序号确定性映射为稳定 ID，并保留审计记录。"""

    normalized = deepcopy(dict(payload))
    ordinal_map = {
        str(index): paper_id
        for index, paper_id in enumerate(allowed_paper_ids, start=1)
    }
    applied: dict[str, str] = {}

    def normalize_id(raw_value: Any) -> str:
        value = str(raw_value)
        paper_id = ordinal_map.get(value)
        if paper_id is not None:
            applied[value] = paper_id
            return paper_id
        return value

    sections = normalized.get("section_drafts")
    if isinstance(sections, list):
        for section in sections:
            if not isinstance(section, dict):
                continue
            section["used_paper_ids"] = [
                normalize_id(value) for value in section.get("used_paper_ids", [])
            ]
            section["markdown"], markdown_normalizations = (
                _normalize_markdown_citation_ordinals(
                    str(section.get("markdown", "")),
                    allowed_paper_ids,
                )
            )
            for record in markdown_normalizations:
                applied[record["source_ordinal"]] = record["paper_id"]

    claim_citation = normalized.get("claim_citation")
    claims = claim_citation.get("claims") if isinstance(claim_citation, dict) else None
    if isinstance(claims, list):
        for claim in claims:
            if isinstance(claim, dict):
                claim["cited_paper_ids"] = [
                    normalize_id(value) for value in claim.get("cited_paper_ids", [])
                ]

    if applied:
        normalized["citation_id_normalizations"] = [
            {"source_ordinal": source, "paper_id": applied[source]}
            for source in sorted(applied, key=int)
        ]
    return normalized


def _normalize_markdown_citation_ordinals(
    markdown: str,
    allowed_paper_ids: list[str],
) -> tuple[str, list[dict[str, str]]]:
    """归一化最终正文中的范围内数字引用，并返回可持久化审计记录。"""

    ordinal_map = {
        str(index): paper_id
        for index, paper_id in enumerate(allowed_paper_ids, start=1)
    }
    applied: dict[str, str] = {}

    def replace(match: re.Match[str]) -> str:
        source = match.group(1)
        paper_id = ordinal_map.get(source)
        if paper_id is None:
            return match.group(0)
        applied[source] = paper_id
        return f"@{paper_id}"

    def replace_block(match: re.Match[str]) -> str:
        inner = match.group(1)
        if not inner.lstrip().startswith("@"):
            return match.group(0)
        return f"[{_CITATION_TOKEN_PATTERN.sub(replace, inner)}]"

    normalized = _CITATION_BLOCK_PATTERN.sub(replace_block, markdown)
    records = [
        {"source_ordinal": source, "paper_id": applied[source]}
        for source in sorted(applied, key=int)
    ]
    return normalized, records


def _extract_citation_ids(markdown: str) -> list[str]:
    """只从方括号引用块提取 ID，避免把 P@1 等评价指标误判为引用。"""

    citation_ids: list[str] = []
    for match in _CITATION_BLOCK_PATTERN.finditer(markdown):
        inner = match.group(1)
        if inner.lstrip().startswith("@"):
            citation_ids.extend(_CITATION_TOKEN_PATTERN.findall(inner))
    return citation_ids


def _build_citation_map(
    review_markdown: str,
    reference_registry: Mapping[str, Any],
) -> dict[str, Any]:
    ordered_ids = list(dict.fromkeys(_extract_citation_ids(review_markdown)))
    entries = reference_registry.get("entries")
    if not isinstance(entries, dict):
        raise WorkflowContractError("reference_registry 缺少 entries 对象")
    unknown = [paper_id for paper_id in ordered_ids if paper_id not in entries]
    if unknown:
        raise WorkflowContractError(f"正文包含未登记引用：{unknown}")
    return {
        "citations": [
            {
                "paper_id": paper_id,
                "reference_entry": entries[paper_id].get("reference_entry", ""),
            }
            for paper_id in ordered_ids
        ]
    }


def _validate_section_writer_quality(
    payload: Mapping[str, Any], *, paper_count: int, allowed_paper_ids: list[str]
) -> None:
    """在调用后续 agent 前阻止无效正文、主张和引用继续传播。"""

    sections = payload.get("section_drafts")
    if not isinstance(sections, list) or not sections:
        raise WorkflowContractError("section_writer 没有生成正文小节")
    empty_sections = [
        str(section.get("section_id", ""))
        for section in sections
        if not isinstance(section, dict) or len(str(section.get("markdown", "")).strip()) < 10
    ]
    if empty_sections:
        raise WorkflowContractError(f"section_writer 存在空正文小节：{empty_sections}")
    claim_citation = payload.get("claim_citation")
    claims = claim_citation.get("claims") if isinstance(claim_citation, dict) else None
    minimum_claims = min(5, max(1, paper_count // 10))
    if not isinstance(claims, list) or len(claims) < minimum_claims:
        raise WorkflowContractError(
            f"section_writer 可核查主张过少：{0 if not isinstance(claims, list) else len(claims)} < {minimum_claims}"
        )

    allowed = set(allowed_paper_ids)
    if not allowed:
        raise WorkflowContractError("reference_registry 没有可用的 ordered_paper_ids")
    referenced: set[str] = set()
    for section in sections:
        if not isinstance(section, dict):
            continue
        referenced.update(str(value) for value in section.get("used_paper_ids", []))
        referenced.update(_extract_citation_ids(str(section.get("markdown", ""))))
    for claim in claims:
        if isinstance(claim, dict):
            referenced.update(str(value) for value in claim.get("cited_paper_ids", []))
    unknown = sorted(referenced - allowed)
    if unknown:
        raise WorkflowContractError(f"section_writer 使用未登记 paper_id：{unknown}")


def _load_json_object(path: Path, label: str) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"{label} 不存在：{path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{label} 必须是 JSON 对象：{path}")
    return payload
