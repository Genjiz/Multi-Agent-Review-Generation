"""单智能体基线运行入口。"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from review_pipeline.artifacts import save_json, save_markdown
from review_pipeline.config import load_run_config
from review_pipeline.llm.adapter import LLMRuntimeConfig, build_json_request, create_model, invoke_json
from review_pipeline.runtime_env import load_dotenv_if_exists


REQUIRED_SECTIONS = ["引言", "比较分析", "研究空白", "未来方向", "结论"]
SUPPORTED_CONDITIONS = {"SA-A", "SA-H"}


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


def build_single_agent_input(
    *,
    topic_id: str,
    topic_title: str,
    papers: list[dict[str, Any]],
    condition: str,
    target_words_min: int = 3000,
    target_words_max: int = 5000,
) -> dict[str, Any]:
    """构造单智能体基线统一输入包。"""
    if condition not in SUPPORTED_CONDITIONS:
        raise ValueError(f"Unsupported single-agent condition: {condition}")

    include_highlights = condition == "SA-H"
    normalized_papers: list[dict[str, Any]] = []
    for paper in papers:
        item = {
            "paper_id": paper["paper_id"],
            "title": paper.get("title", ""),
            "abstract": paper.get("abstract", ""),
            "metadata": paper.get("metadata", {}),
            "reference_entry": paper.get("reference_entry", ""),
        }
        if include_highlights and paper.get("author_highlights") is not None:
            item["author_highlights"] = paper.get("author_highlights", [])
        normalized_papers.append(item)

    return {
        "topic_id": topic_id,
        "topic_title": topic_title,
        "condition_id": condition,
        "language": "zh-CN",
        "target_word_count": {"min": target_words_min, "max": target_words_max},
        "required_sections": list(REQUIRED_SECTIONS),
        "papers": normalized_papers,
    }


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
    for section in REQUIRED_SECTIONS:
        heading = f"## {section}"
        if heading not in review_markdown:
            raise ValueError(f"Single-agent output is missing required section heading: {heading}")

    section_order = payload.get("section_order")
    if not isinstance(section_order, list) or [str(item) for item in section_order] != REQUIRED_SECTIONS:
        raise ValueError("Single-agent output must include fixed section_order")
    used_paper_ids = payload.get("global_used_paper_ids")
    if not isinstance(used_paper_ids, list):
        raise ValueError("Single-agent output must include global_used_paper_ids list")
    notes = payload.get("generation_notes")
    if not isinstance(notes, list):
        raise ValueError("Single-agent output must include generation_notes list")
    return payload


def _build_runtime_model(llm_cfg: dict[str, Any]) -> Any:
    api_key_env = llm_cfg.get("api_key_env")
    if not api_key_env:
        raise ValueError("runtime.llm.api_key_env must be configured in run.yaml")
    api_key = os.getenv(str(api_key_env))
    if not api_key:
        raise ValueError(
            f"Missing API key for env var '{api_key_env}'. Set it in system env or project .env file."
        )
    runtime_cfg = LLMRuntimeConfig(
        adapter=str(llm_cfg.get("adapter")),
        model=str(llm_cfg.get("model")),
        base_url=str(llm_cfg.get("base_url")) if llm_cfg.get("base_url") else None,
        api_key=api_key,
        temperature=float(llm_cfg["temperature"]) if llm_cfg.get("temperature") is not None else None,
        max_tokens=int(llm_cfg["max_tokens"]) if llm_cfg.get("max_tokens") is not None else None,
        extra_body=dict(llm_cfg["extra_body"]) if isinstance(llm_cfg.get("extra_body"), dict) else None,
    )
    return create_model(runtime_cfg)


def _resolve_single_agent_run_dir(
    *,
    project_root: Path,
    resolved_config: dict[str, Any],
    condition: str,
    use_mock: bool,
) -> Path:
    project_cfg = resolved_config["raw"].get("project", {}) or {}
    base_run_id = str(project_cfg.get("run_id", "run"))
    run_id = f"{base_run_id}__{condition.lower()}"
    if use_mock:
        run_id = f"{run_id}__mock"
    return (project_root / "runs" / "single_agent" / run_id).resolve()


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
        "generation_notes": [f"mock response for {input_payload.get('condition_id', 'SA')}"],
    }


def run_single_agent_baseline(
    *,
    config_path: Path,
    condition: str,
    use_mock: bool = False,
    run_dir_override: Path | None = None,
    topic_title: str | None = None,
) -> dict[str, Any]:
    """运行单智能体基线并落盘产物。"""
    project_root = config_path.parent.parent
    resolved_config = load_run_config(config_path)
    load_dotenv_if_exists(project_root / ".env")

    input_cfg = resolved_config["input"]
    llm_cfg = resolved_config["runtime"].get("llm", {})
    papers_file = (project_root / str(input_cfg.get("papers_file"))).resolve()
    papers = load_papers_jsonl(papers_file)
    topic_id = str(input_cfg.get("topic_id", "topic_001"))
    payload = build_single_agent_input(
        topic_id=topic_id,
        topic_title=topic_title or topic_id,
        papers=papers,
        condition=condition,
    )

    run_dir = Path(run_dir_override).resolve() if run_dir_override is not None else _resolve_single_agent_run_dir(
        project_root=project_root,
        resolved_config=resolved_config,
        condition=condition,
        use_mock=use_mock,
    )
    run_dir.mkdir(parents=True, exist_ok=True)

    input_payload_path = run_dir / "input_payload.json"
    prompt_path = run_dir / "prompt.txt"
    raw_output_path = run_dir / "output_raw.txt"
    parsed_output_path = run_dir / "output_parsed.json"
    review_final_path = run_dir / "review_final.md"

    save_json(input_payload_path, payload)
    prompt_text = (project_root / "prompts" / "single_agent_review.md").read_text(encoding="utf-8")

    if use_mock:
        request_text = build_json_request(
            agent_name="single_agent_review",
            prompt_text=prompt_text,
            payload=payload,
            format_instructions=f"Condition: {condition}",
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
            format_instructions=f"Condition: {condition}",
            stream=stream_enabled,
            stream_handler=stream_handler,
            request_dump_path=prompt_path,
            response_dump_path=raw_output_path,
        )
        if stream_enabled and stream_print:
            print("", flush=True)

    normalized = parse_single_agent_output(parsed)
    save_json(parsed_output_path, normalized)
    save_markdown(review_final_path, str(normalized["review_markdown"]))
    normalized["_artifacts"] = {
        "input_payload": input_payload_path,
        "prompt": prompt_path,
        "output_raw": raw_output_path,
        "output_parsed": parsed_output_path,
        "review_final": review_final_path,
    }
    return normalized


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run single-agent baseline review generation")
    parser.add_argument("--run-config", required=True, type=Path)
    parser.add_argument("--condition", required=True, choices=sorted(SUPPORTED_CONDITIONS))
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--run-dir", type=Path, default=None)
    parser.add_argument("--topic-title", default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> dict[str, Any]:
    args = parse_args(argv)
    return run_single_agent_baseline(
        config_path=args.run_config,
        condition=args.condition,
        use_mock=args.mock,
        run_dir_override=args.run_dir,
        topic_title=args.topic_title,
    )
