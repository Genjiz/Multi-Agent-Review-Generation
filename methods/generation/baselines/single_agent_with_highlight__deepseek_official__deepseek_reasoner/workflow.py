"""严格合同约束的单智能体原始作者亮点基线流程。"""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from methods.generation.shared.paper_inputs import load_paper_inputs
from methods.generation.shared.record_identity import validate_record_id
from methods.generation.shared.topic_io import TopicPaths

from .artifacts import write_workflow_bundle
from .contracts import (
    StageContractError,
    stage_output_json_schema,
    validate_stage_input,
    validate_stage_output,
)
from .llm_client import ModelResponseError


CONTENT_RETRY_LIMIT = 3
METHOD_ID = "single_agent_with_highlight"
METHOD_KIND = "single_agent"
USES_HIGHLIGHTS = True
AGENT_ORDER = ("single_writer",)
_CITATION_BLOCK_PATTERN = re.compile(r"\[([^\[\]\r\n]+)\]")
_CITATION_TOKEN_PATTERN = re.compile(r"@([A-Za-z0-9_.:-]+)")


class LlmClient(Protocol):
    def invoke(
        self,
        *,
        agent_name: str,
        prompt: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]: ...


@dataclass(frozen=True, slots=True)
class WorkflowBundle:
    """单智能体完成后可提交的正式内容。"""

    review_markdown: str
    citation_map: dict[str, Any]
    stages: dict[str, dict[str, Any]]


def run_workflow(
    *,
    topic: TopicPaths,
    record_id: str,
    client: LlmClient,
    resume_dir: Path,
) -> WorkflowBundle:
    """从固定论文集合与原始作者亮点生成一次 SA-H 综述。"""

    normalized_record_id = validate_record_id(record_id)
    paper_inputs = load_paper_inputs(topic.papers)
    payload = validate_stage_input(
        "single_writer",
        _build_single_writer_input(topic, paper_inputs.papers),
    )
    prompt = _load_prompt()

    for attempt in range(CONTENT_RETRY_LIMIT + 1):
        try:
            response = _run_checkpointed_single_writer(
                resume_dir=resume_dir,
                client=client,
                prompt=prompt,
                payload=payload,
                force_refresh=attempt > 0,
            )
            citation_map = _validate_handoff_and_quality(
                topic=topic,
                response=response,
                reference_entries=paper_inputs.reference_entries,
                paper_count=len(paper_inputs.papers),
            )
            break
        except (StageContractError, ModelResponseError):
            if attempt >= CONTENT_RETRY_LIMIT:
                raise

    review_markdown = str(response["review_markdown"])
    bundle = WorkflowBundle(
        review_markdown=review_markdown,
        citation_map=citation_map,
        stages={"single_writer": response},
    )
    write_workflow_bundle(
        resume_dir=resume_dir,
        record_id=normalized_record_id,
        review_markdown=bundle.review_markdown,
        citation_map=bundle.citation_map,
        stages=bundle.stages,
    )
    return bundle


def _build_single_writer_input(
    topic: TopicPaths,
    papers: list[dict[str, Any]],
) -> dict[str, Any]:
    """构造逐论文携带原始作者亮点的自包含输入。"""

    model_papers: list[dict[str, Any]] = []
    for paper in papers:
        metadata = paper.get("metadata")
        metadata = metadata if isinstance(metadata, dict) else {}
        model_papers.append(
            {
                "paper_id": paper.get("paper_id"),
                "title": paper.get("title"),
                "abstract": paper.get("abstract"),
                "metadata": {
                    "year": metadata.get("year"),
                    "journal": metadata.get("journal") or metadata.get("venue"),
                    "keywords": metadata.get("keywords") or "",
                },
                "author_highlights": paper.get("author_highlights"),
            }
        )
    return {
        "topic_id": topic.topic_id,
        "topic_title": topic.title,
        "papers": model_papers,
    }


def _run_checkpointed_single_writer(
    *,
    resume_dir: Path,
    client: LlmClient,
    prompt: str,
    payload: dict[str, Any],
    force_refresh: bool = False,
) -> dict[str, Any]:
    """按 prompt、输入和输出合同指纹恢复已校验结果。"""

    schema = stage_output_json_schema("single_writer")
    schema_prompt = (
        f"{prompt.strip()}\n\n"
        "输出必须直接匹配下面的 JSON Schema，所有 required 字段都必须出现，"
        "不得添加合同外字段或使用 Markdown 代码块。\n"
        "JSON Schema:\n"
        f"{json.dumps(schema, ensure_ascii=False, separators=(',', ':'))}"
    )
    fingerprint = hashlib.sha256(
        json.dumps(
            {
                "agent_name": "single_writer",
                "prompt": schema_prompt,
                "payload": payload,
                "output_schema": schema,
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    checkpoint_path = Path(resume_dir) / "checkpoints" / "single_writer.json"
    if checkpoint_path.is_file() and not force_refresh:
        try:
            checkpoint = json.loads(checkpoint_path.read_text(encoding="utf-8"))
            if (
                isinstance(checkpoint, dict)
                and checkpoint.get("input_sha256") == fingerprint
                and isinstance(checkpoint.get("output"), dict)
            ):
                return validate_stage_output("single_writer", checkpoint["output"])
        except (OSError, ValueError, json.JSONDecodeError):
            pass

    raw_output = client.invoke(
        agent_name="single_writer",
        prompt=schema_prompt,
        payload=payload,
    )
    if not isinstance(raw_output, dict):
        raise StageContractError("single_writer 输出必须是对象")
    output = validate_stage_output("single_writer", raw_output)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = checkpoint_path.with_suffix(".json.tmp")
    temporary_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "agent_name": "single_writer",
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


def _validate_handoff_and_quality(
    *,
    topic: TopicPaths,
    response: dict[str, Any],
    reference_entries: dict[str, str],
    paper_count: int,
) -> dict[str, Any]:
    """只为正文中能够解析的稳定引用构造映射。"""

    review_markdown = str(response["review_markdown"])
    citation_ids = _extract_citation_ids(review_markdown)
    return {
        "citations": [
            {
                "paper_id": paper_id,
                "reference_entry": reference_entries[paper_id],
            }
            for paper_id in dict.fromkeys(citation_ids)
            if paper_id in reference_entries
        ]
    }


def _extract_citation_ids(markdown: str) -> list[str]:
    """只提取方括号引用块中的稳定论文标识。"""

    citation_ids: list[str] = []
    for match in _CITATION_BLOCK_PATTERN.finditer(markdown):
        if match.group(1).lstrip().startswith("@"):
            citation_ids.extend(_CITATION_TOKEN_PATTERN.findall(match.group(1)))
    return citation_ids


def _load_prompt() -> str:
    path = Path(__file__).resolve().parent / "prompts" / "single_writer.md"
    content = path.read_text(encoding="utf-8")
    if not content.strip():
        raise ValueError(f"prompt 不能为空：{path}")
    return content
