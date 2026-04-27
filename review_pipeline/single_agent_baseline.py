"""单智能体基线运行入口。"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from review_pipeline.agent_contracts.common import AgentPaperContext
from review_pipeline.artifacts import save_json, save_markdown
from review_pipeline.citation_formatting import format_review_markdown_for_jqxb
from review_pipeline.config import load_run_config
from review_pipeline.data.reference_registry import build_registry
from review_pipeline.highlight_representation.loader import load_highlight_payload_bundle
from review_pipeline.llm.adapter import build_json_request, create_model, invoke_json
from review_pipeline.llm.profiles import (
    PROFILE_ENV_MAP,
    apply_runtime_llm_profile_override,
    build_llm_runtime_config,
    resolve_runtime_llm_config,
)
from review_pipeline.run_paths import resolve_single_agent_run_dir
from review_pipeline.runtime_env import load_dotenv_if_exists


REQUIRED_SECTIONS = ["引言", "比较分析", "研究空白", "未来方向", "结论"]
SUPPORTED_REPRESENTATIONS = {"none", "r1", "r3", "r5"}


def load_papers_jsonl(path: Path) -> list[dict[str, Any]]:
    """读取单智能体基线消费的论文输入。"""
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            payload = json.loads(line)
            if not isinstance(payload, dict):
                raise ValueError(f"Each line in {path} must be a JSON object")
            rows.append(payload)
    return rows


def _resolve_path(project_root: Path, path_value: str) -> Path:
    path = Path(path_value)
    if path.is_absolute():
        return path.resolve()
    return (project_root / path).resolve()


def _normalize_representation(representation: str) -> str:
    token = str(representation).strip().lower()
    if token not in SUPPORTED_REPRESENTATIONS:
        raise ValueError(f"Unsupported single-agent representation: {representation}")
    return token


def _build_agent_papers(papers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """单智能体与多智能体统一使用不含原始 highlights 的基础论文视图。"""
    return [
        AgentPaperContext.model_validate(paper).model_dump(mode="json", exclude_none=True)
        for paper in papers
    ]


def load_single_agent_highlight_context(
    *,
    project_root: Path,
    papers_file: Path,
    topic_id: str,
    representation: str,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """按 representation 加载单智能体可选消费的统一 highlight payload。"""
    normalized_representation = _normalize_representation(representation)
    if normalized_representation == "none":
        return None, None

    output_dir = papers_file.parent / "highlight_representations"
    highlight_payload, highlight_payload_meta = load_highlight_payload_bundle(
        output_dir=output_dir,
        representation=normalized_representation,
        source="author_highlights",
        project_root=project_root,
    )
    if str(highlight_payload.get("topic_id")) != topic_id:
        raise ValueError(
            "Loaded single-agent highlight payload topic_id does not match input topic_id: "
            f"payload={highlight_payload.get('topic_id')}, expected={topic_id}"
        )
    return highlight_payload, highlight_payload_meta


def build_single_agent_input(
    *,
    topic_id: str,
    topic_title: str,
    papers: list[dict[str, Any]],
    representation: str,
    highlight_payload: dict[str, Any] | None = None,
    highlight_payload_meta: dict[str, Any] | None = None,
    target_words_min: int = 3000,
    target_words_max: int = 5000,
) -> dict[str, Any]:
    """构造单智能体基线统一输入包。"""
    normalized_representation = _normalize_representation(representation)
    payload: dict[str, Any] = {
        "topic_id": topic_id,
        "topic_title": topic_title,
        "representation": normalized_representation,
        "language": "zh-CN",
        "target_word_count": {"min": target_words_min, "max": target_words_max},
        "required_sections": list(REQUIRED_SECTIONS),
        "papers": _build_agent_papers(papers),
    }
    if highlight_payload is not None:
        payload["highlight_payload"] = highlight_payload
    if highlight_payload_meta is not None:
        payload["highlight_payload_meta"] = highlight_payload_meta
    return payload


def _normalize_required_section_headings(review_markdown: str) -> str:
    normalized = str(review_markdown)
    for section in REQUIRED_SECTIONS:
        normalized = re.sub(
            rf"(?m)^[ \t]*#+[ \t]*{re.escape(section)}[ \t]*$",
            f"## {section}",
            normalized,
        )
    return normalized


def parse_single_agent_output(payload: dict[str, Any]) -> dict[str, Any]:
    """校验并规范化单智能体输出。"""
    if not isinstance(payload, dict):
        raise ValueError("Single-agent output must be a JSON object")
    review_title = payload.get("review_title")
    review_markdown = payload.get("review_markdown")
    if not isinstance(review_title, str) or not review_title.strip():
        raise ValueError("Single-agent output must include non-empty review_title")
    if not isinstance(review_markdown, str) or not review_markdown.strip():
        raise ValueError("Single-agent output must include non-empty review_markdown")
    normalized_payload = dict(payload)
    normalized_payload["review_markdown"] = _normalize_required_section_headings(review_markdown)
    for section in REQUIRED_SECTIONS:
        heading = f"## {section}"
        if heading not in normalized_payload["review_markdown"]:
            raise ValueError(f"Single-agent output is missing required section heading: {heading}")

    section_order = normalized_payload.get("section_order")
    if not isinstance(section_order, list) or [str(item) for item in section_order] != REQUIRED_SECTIONS:
        raise ValueError("Single-agent output must include fixed section_order")
    used_paper_ids = normalized_payload.get("global_used_paper_ids")
    if not isinstance(used_paper_ids, list):
        raise ValueError("Single-agent output must include global_used_paper_ids list")
    notes = normalized_payload.get("generation_notes")
    if not isinstance(notes, list):
        raise ValueError("Single-agent output must include generation_notes list")
    return normalized_payload


def ensure_review_title_heading(review_title: str, review_markdown: str) -> str:
    """当模型未输出一级标题时，补齐与 review_title 一致的标题行。"""
    title = str(review_title).strip()
    markdown = str(review_markdown).lstrip()
    if markdown.startswith("# "):
        return markdown
    return f"# {title}\n\n{markdown}"


def _build_runtime_model(llm_cfg: dict[str, Any]) -> Any:
    runtime_cfg, _ = build_llm_runtime_config(llm_cfg)
    return create_model(runtime_cfg)


def _resolve_single_agent_run_dir(
    *,
    project_root: Path,
    resolved_config: dict[str, Any],
    representation: str,
    use_mock: bool,
    run_id: str | None = None,
) -> Path:
    project_cfg = resolved_config["raw"].get("project", {}) or {}
    input_cfg = resolved_config.get("input", {}) or {}
    base_run_id = str(run_id or project_cfg.get("run_id", "run"))
    topic_id = str(input_cfg.get("topic_id", "topic_001"))
    # 过渡兼容：单智能体 run_id 仍保留历史 "__<representation>" 命名，但目录层级统一切到 topic 作用域。
    return resolve_single_agent_run_dir(
        project_root=project_root,
        topic_id=topic_id,
        run_id=base_run_id,
        representation=representation,
        use_mock=use_mock,
    )


def _mock_single_agent_response(input_payload: dict[str, Any]) -> dict[str, Any]:
    paper_ids = [str(paper.get("paper_id", "")) for paper in input_payload.get("papers", []) if paper.get("paper_id")]
    first_id = paper_ids[0] if paper_ids else "paper_001"
    second_id = paper_ids[1] if len(paper_ids) > 1 else first_id
    review_title = f"{input_payload.get('topic_title', input_payload.get('topic_id', 'topic'))}综述"
    review_markdown = (
        f"# {review_title}\n\n"
        f"## 引言\n本综述围绕给定论文集合展开，总结其研究主题与整体演进脉络 [@{first_id}]。\n\n"
        f"## 比较分析\n现有研究在方法路径和目标侧重点上表现出差异，同时也存在若干共同趋势 [@{first_id}][@{second_id}]。\n\n"
        f"## 研究空白\n当前研究仍在证据组织与跨文献综合上存在不足，需要进一步提升比较深度 [@{second_id}]。\n\n"
        f"## 未来方向\n未来可围绕更强的结构化表达和更稳定的综述生成机制继续推进 [@{first_id}]。\n\n"
        f"## 结论\n总体而言，该主题已形成较清晰的发展脉络，但仍存在进一步整合空间 [@{second_id}]。\n"
    )
    return {
        "review_title": review_title,
        "review_markdown": review_markdown,
        "section_order": list(REQUIRED_SECTIONS),
        "global_used_paper_ids": paper_ids,
        "generation_notes": [f"mock response for representation={input_payload.get('representation', 'none')}"],
    }


def run_single_agent_baseline(
    *,
    config_path: Path,
    representation: str,
    use_mock: bool = False,
    run_dir_override: Path | None = None,
    llm_profile: str | None = None,
    run_id: str | None = None,
    topic_id: str | None = None,
    papers_file: str | None = None,
    topic_title: str | None = None,
) -> dict[str, Any]:
    """运行单智能体基线并落盘产物。"""
    project_root = config_path.parent.parent
    resolved_config = load_run_config(config_path)
    load_dotenv_if_exists(project_root / ".env")
    if use_mock:
        resolved_config["runtime"]["llm"] = apply_runtime_llm_profile_override(
            resolved_config["runtime"].get("llm"),
            profile_override=llm_profile,
        )
    else:
        resolved_config["runtime"]["llm"] = resolve_runtime_llm_config(
            resolved_config["runtime"].get("llm"),
            profile_override=llm_profile,
        )
    if run_id is not None:
        resolved_config["raw"].setdefault("project", {})
        resolved_config["raw"]["project"]["run_id"] = str(run_id)
    if topic_id is not None:
        topic_token = str(topic_id)
        resolved_papers_file = str(papers_file or f"data/topics/{topic_token}/papers.jsonl")
        # Workbench 单次运行的 topic 覆盖只影响当前命令，不回写稳定配置。
        resolved_config.setdefault("input", {})
        resolved_config["input"]["topic_id"] = topic_token
        resolved_config["input"]["papers_file"] = resolved_papers_file
        resolved_config["raw"].setdefault("input", {})
        resolved_config["raw"]["input"]["topic_id"] = topic_token
        resolved_config["raw"]["input"]["papers_file"] = resolved_papers_file

    normalized_representation = _normalize_representation(representation)
    input_cfg = resolved_config["input"]
    llm_cfg = resolved_config["runtime"].get("llm", {})
    papers_file = _resolve_path(project_root, str(input_cfg.get("papers_file")))
    papers = load_papers_jsonl(papers_file)
    topic_id = str(input_cfg.get("topic_id", "topic_001"))
    highlight_payload, highlight_payload_meta = load_single_agent_highlight_context(
        project_root=project_root,
        papers_file=papers_file,
        topic_id=topic_id,
        representation=normalized_representation,
    )
    payload = build_single_agent_input(
        topic_id=topic_id,
        topic_title=topic_title or topic_id,
        papers=papers,
        representation=normalized_representation,
        highlight_payload=highlight_payload,
        highlight_payload_meta=highlight_payload_meta,
    )

    run_dir = Path(run_dir_override).resolve() if run_dir_override is not None else _resolve_single_agent_run_dir(
        project_root=project_root,
        resolved_config=resolved_config,
        representation=normalized_representation,
        use_mock=use_mock,
        run_id=run_id,
    )
    run_dir.mkdir(parents=True, exist_ok=True)

    input_payload_path = run_dir / "input_payload.json"
    prompt_path = run_dir / "prompt.txt"
    raw_output_path = run_dir / "output_raw.txt"
    parsed_output_path = run_dir / "output_parsed.json"
    review_final_path = run_dir / "review_final.md"
    reference_registry_path = run_dir / "reference_registry.json"
    reference_citation_map_path = run_dir / "reference_citation_map.json"

    save_json(input_payload_path, payload)
    prompt_text = (project_root / "prompts" / "single_agent_review.md").read_text(encoding="utf-8")

    if use_mock:
        request_text = build_json_request(
            agent_name="single_agent_review",
            prompt_text=prompt_text,
            payload=payload,
            format_instructions=f"Representation: {normalized_representation}",
        )
        prompt_path.write_text(request_text, encoding="utf-8")
        parsed = _mock_single_agent_response(payload)
        raw_output_path.write_text(json.dumps(parsed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        model = _build_runtime_model(llm_cfg)
        stream_enabled = bool(llm_cfg.get("stream", False))
        stream_print = bool(llm_cfg.get("stream_print", True))
        stream_handler = None
        # 单智能体基线与多智能体 runtime 保持同一 streaming 调用路径，避免两条链路行为分叉。
        if stream_enabled and stream_print:
            print("\n[single_agent_review] ", end="", flush=True)
            stream_handler = lambda piece: print(piece, end="", flush=True)
        parsed = invoke_json(
            model=model,
            agent_name="single_agent_review",
            prompt_text=prompt_text,
            payload=payload,
            format_instructions=f"Representation: {normalized_representation}",
            stream=stream_enabled,
            stream_handler=stream_handler,
            request_dump_path=prompt_path,
            response_dump_path=raw_output_path,
        )
        if stream_enabled and stream_print:
            print("", flush=True)

    normalized = parse_single_agent_output(parsed)
    normalized["review_markdown"] = ensure_review_title_heading(
        review_title=str(normalized["review_title"]),
        review_markdown=str(normalized["review_markdown"]),
    )
    reference_registry = build_registry(papers=papers, source_path=papers_file)
    formatted_review_markdown, citation_map = format_review_markdown_for_jqxb(
        review_markdown=str(normalized["review_markdown"]),
        reference_registry=reference_registry,
    )
    save_json(parsed_output_path, normalized)
    save_json(reference_registry_path, citation_map["reference_registry"])
    save_json(reference_citation_map_path, citation_map)
    save_markdown(review_final_path, formatted_review_markdown)
    normalized["run_id"] = run_dir.name
    normalized["run_dir"] = run_dir
    normalized["_artifacts"] = {
        "input_payload": input_payload_path,
        "prompt": prompt_path,
        "output_raw": raw_output_path,
        "output_parsed": parsed_output_path,
        "reference_registry": reference_registry_path,
        "reference_citation_map": reference_citation_map_path,
        "review_final": review_final_path,
    }
    return normalized


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run single-agent baseline review generation")
    parser.add_argument("--run-config", required=True, type=Path)
    parser.add_argument("--representation", required=True, choices=sorted(SUPPORTED_REPRESENTATIONS))
    parser.add_argument("--llm-profile", default=None, choices=sorted(PROFILE_ENV_MAP))
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--topic-id", default=None)
    parser.add_argument("--papers-file", default=None)
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--run-dir", type=Path, default=None)
    parser.add_argument("--topic-title", default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> dict[str, Any]:
    args = parse_args(argv)
    return run_single_agent_baseline(
        config_path=args.run_config,
        representation=args.representation,
        use_mock=args.mock,
        run_dir_override=args.run_dir,
        llm_profile=args.llm_profile,
        run_id=args.run_id,
        topic_id=args.topic_id,
        papers_file=args.papers_file,
        topic_title=args.topic_title,
    )
