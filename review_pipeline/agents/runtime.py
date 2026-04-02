"""agent 运行时共享上下文、输入准备与中间产物复用辅助。"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from review_pipeline.artifacts import resolve_run_output, save_json
from review_pipeline.agent_contracts.auditor import AuditorOutput
from review_pipeline.agent_contracts.comparator import ComparatorOutput
from review_pipeline.agent_contracts.format_instructions import render_model_instructions
from review_pipeline.agent_contracts.intro_conclusion_writer import IntroConclusionWriterOutput
from review_pipeline.agent_contracts.planner import PlannerLLMOutput, PlannerOutput
from review_pipeline.agent_contracts.section_writer import SectionWriterOutput
from review_pipeline.config import load_run_config
from review_pipeline.data.reference_registry import build_registry
from review_pipeline.llm.adapter import (
    LLMRuntimeConfig,
    build_json_request,
    create_model,
    invoke_json,
    invoke_json_with_mock,
)
from review_pipeline.runtime_env import load_dotenv_if_exists
from review_pipeline.validation.schema_runtime import load_schema_file


REQUIRED_SECTION_TITLES = [
    "Introduction",
    "Comparison",
    "Research Gaps",
    "Future Directions",
    "Conclusion",
]


@dataclass
class AgentRunRequest:
    """描述单个 agent 运行所需的共享上下文。"""

    config_path: Path
    project_root: Path
    resolved_config: dict[str, Any]
    run_id: str
    run_dir: Path
    use_mock: bool
    topic_id: str
    agent_order: list[str]
    highlight_strategy: dict[str, Any]
    papers_file: Path
    papers: list[dict[str, Any]]
    reference_registry: dict[str, Any]
    reference_registry_path: Path
    prompt_texts: dict[str, str]
    schema_paths: dict[str, Path]
    schemas: dict[str, dict[str, Any]]
    outputs_cfg: dict[str, Any]
    validation_thresholds: dict[str, Any]
    invoke_stage: Callable[[str, dict[str, Any]], dict[str, Any]]
    stage_outputs: dict[str, dict[str, Any]] = field(default_factory=dict)
    artifact_paths: dict[str, Path] = field(default_factory=dict)


@dataclass
class AgentRunResult:
    """描述单个 agent 一次运行的核心结果。"""

    agent_name: str
    output: dict[str, Any]
    artifacts: dict[str, Path]


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    """按 JSON Lines 格式读取输入文件。"""
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for i, line in enumerate(handle, start=1):
            text = line.strip()
            if not text:
                continue
            obj = json.loads(text)
            if not isinstance(obj, dict):
                raise ValueError(f"Line {i} in {path} is not a JSON object")
            rows.append(obj)
    return rows


def _resolve_path(project_root: Path, path_value: str) -> Path:
    """将配置中的相对路径统一解析为绝对路径。"""
    path = Path(path_value)
    if path.is_absolute():
        return path
    return (project_root / path).resolve()


def _load_text(path: Path) -> str:
    """读取文本文件内容。"""
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    return path.read_text(encoding="utf-8")


def _default_review_constraints() -> dict[str, Any]:
    """返回当前 planner 阶段使用的默认大纲约束。"""
    return {
        "target_words_min": 3000,
        "target_words_max": 5000,
        "required_sections": list(REQUIRED_SECTION_TITLES),
    }


def _resolve_run_identity(
    project_root: Path,
    project_cfg: dict[str, Any],
    paths_cfg: dict[str, Any],
    use_mock: bool,
) -> tuple[str, Path]:
    """解析本次运行的 run_id 与 run_dir。"""
    base_run_id = str(project_cfg.get("run_id", "run"))
    run_id = base_run_id
    run_root = str(paths_cfg.get("run_root", "runs"))
    if use_mock:
        run_root = str(Path(run_root) / "_mock")
        if not run_id.endswith("__mock"):
            run_id = f"{run_id}__mock"
    run_dir = _resolve_path(project_root, str(Path(run_root) / run_id))
    return run_id, run_dir


def _require_highlight_strategy(strategy_cfg: dict[str, Any]) -> dict[str, Any]:
    """校验 highlight_strategy 的核心字段。"""
    highlight_strategy = dict(strategy_cfg)
    required_strategy_keys = {"strategy_id", "representation", "source", "injection_mode"}
    missing_strategy = sorted(required_strategy_keys - set(highlight_strategy.keys()))
    if missing_strategy:
        raise ValueError(f"Missing highlight_strategy keys in run.yaml: {missing_strategy}")
    return highlight_strategy


def _load_agent_assets(
    project_root: Path,
    agents_cfg: dict[str, Any],
) -> tuple[dict[str, str], dict[str, Path], dict[str, dict[str, Any]]]:
    """加载各 agent 的 prompt 文本与 schema 快照。"""
    prompt_texts = {
        name: _load_text(_resolve_path(project_root, str(binding["prompt"])))
        for name, binding in agents_cfg.items()
        if isinstance(binding, dict) and binding.get("prompt")
    }
    schema_paths = {
        "outline": _resolve_path(project_root, str(agents_cfg["planner"]["output_schema"])),
        "comparison_matrix": _resolve_path(project_root, str(agents_cfg["comparator"]["output_schema"])),
        "claim_citation": _resolve_path(project_root, str(agents_cfg["section_writer"]["output_schema"])),
        "audit_report": _resolve_path(project_root, str(agents_cfg["auditor"]["output_schema"])),
    }
    schemas = {name: load_schema_file(path) for name, path in schema_paths.items()}
    return prompt_texts, schema_paths, schemas


def _create_runtime_model(llm_cfg: dict[str, Any], use_mock: bool) -> tuple[Any | None, bool, bool]:
    """创建真实模型运行时；mock 模式下直接返回空模型。"""
    model = None
    stream_enabled = False
    stream_print = True
    if use_mock:
        return model, stream_enabled, stream_print

    api_key_env = llm_cfg.get("api_key_env")
    if not api_key_env:
        raise ValueError("runtime.llm.api_key_env must be configured in run.yaml")
    api_key = os.getenv(str(api_key_env))
    if not api_key:
        raise ValueError(
            f"Missing API key for env var '{api_key_env}'. "
            "Set it in system env or project .env file."
        )

    temperature_raw = llm_cfg.get("temperature")
    max_tokens_raw = llm_cfg.get("max_tokens")
    extra_body_raw = llm_cfg.get("extra_body")
    stream_enabled = bool(llm_cfg.get("stream", False))
    stream_print = bool(llm_cfg.get("stream_print", True))
    if extra_body_raw is not None and not isinstance(extra_body_raw, dict):
        raise ValueError("runtime.llm.extra_body must be an object in run.yaml")

    runtime_cfg = LLMRuntimeConfig(
        adapter=str(llm_cfg.get("adapter")),
        model=str(llm_cfg.get("model")),
        base_url=str(llm_cfg.get("base_url")) if llm_cfg.get("base_url") else None,
        api_key=api_key,
        temperature=float(temperature_raw) if temperature_raw is not None else None,
        max_tokens=int(max_tokens_raw) if max_tokens_raw is not None else None,
        extra_body=dict(extra_body_raw) if isinstance(extra_body_raw, dict) else None,
    )
    model = create_model(runtime_cfg)
    return model, stream_enabled, stream_print


def _build_invoker(
    use_mock: bool,
    model: Any | None,
    run_dir: Path,
    prompt_texts: dict[str, str],
    format_instruction_texts: dict[str, str] | None,
    stream_enabled: bool,
    stream_print: bool,
) -> Callable[[str, dict[str, Any]], dict[str, Any]]:
    """统一封装 mock 与真实模型调用。"""

    logs_dir = run_dir / "logs"
    call_index = 0

    def _next_log_paths(agent_name: str) -> tuple[Path, Path]:
        nonlocal call_index
        call_index += 1
        file_stem = f"{call_index:03d}_{agent_name}"
        return (
            logs_dir / f"{file_stem}_request.txt",
            logs_dir / f"{file_stem}_response_raw.txt",
        )

    def _invoke(agent_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        prompt_text = prompt_texts[agent_name]
        format_instructions = (format_instruction_texts or {}).get(agent_name)
        request_dump_path, response_dump_path = _next_log_paths(agent_name)
        if use_mock:
            request_text = build_json_request(
                agent_name=agent_name,
                prompt_text=prompt_text,
                payload=payload,
                format_instructions=format_instructions,
            )
            request_dump_path.parent.mkdir(parents=True, exist_ok=True)
            request_dump_path.write_text(request_text, encoding="utf-8")
            result = invoke_json_with_mock(_mock_responder, agent_name, payload)
            response_dump_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            return result

        assert model is not None
        stream_handler: Callable[[str], None] | None = None
        if stream_enabled and stream_print:
            print(f"\n[{agent_name}] ", end="", flush=True)
            stream_handler = lambda piece: print(piece, end="", flush=True)
        result = invoke_json(
            model,
            agent_name,
            prompt_text,
            payload,
            format_instructions=format_instructions,
            stream=stream_enabled,
            stream_handler=stream_handler,
            request_dump_path=request_dump_path,
            response_dump_path=response_dump_path,
        )
        if stream_enabled and stream_print:
            print("", flush=True)
        return result

    return _invoke


def _compose_review_markdown(intro_out: dict[str, Any]) -> str:
    """优先使用完整 review_markdown，否则退化为最小骨架。"""
    review_markdown = str(intro_out.get("review_markdown", ""))
    if review_markdown.strip():
        return review_markdown
    return (
        "# Auto Review Draft\n\n"
        f"## Introduction\n{intro_out.get('intro_markdown', '')}\n\n"
        f"## Conclusion\n{intro_out.get('conclusion_markdown', '')}\n"
    )


def _mock_responder(agent_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    """在 mock 模式下生成确定性的阶段输出。"""
    topic_id = payload["topic_id"]
    strategy = payload["highlight_strategy"]
    papers = payload.get("papers", [])
    first_pid = papers[0]["paper_id"] if papers else "paper_001"
    second_pid = papers[1]["paper_id"] if len(papers) > 1 else first_pid

    if agent_name == "planner":
        return {
            "version": 1,
            "topic_id": topic_id,
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": strategy,
            "sections": [
                {
                    "section_id": "sec_1",
                    "title": "Thematic Comparison",
                    "objective": "Compare representative approaches",
                    "subsections": [
                        {
                            "subsection_id": "sec_1_1",
                            "title": "Method contrast",
                            "objective": "Explain method differences",
                        }
                    ],
                }
            ],
            "coverage_plan": [{"section_id": "sec_1", "paper_ids": [first_pid, second_pid]}],
            "constraints": {
                "target_words_min": 3000,
                "target_words_max": 5000,
                "required_sections": list(REQUIRED_SECTION_TITLES),
            },
        }

    if agent_name == "comparator":
        return {
            "version": 1,
            "topic_id": topic_id,
            "generated_at_utc": "2026-01-01T00:00:00Z",
            "highlight_strategy": strategy,
            "dimensions": ["problem_scope", "method_core", "evidence_strength", "limitation"],
            "items": [
                {
                    "item_id": "cmp_1",
                    "section_id": "sec_1",
                    "normalized_statement": "Two representative methods show different evidence strengths.",
                    "dimension_values": {
                        "problem_scope": "similar",
                        "method_core": "different",
                        "evidence_strength": "different",
                        "limitation": "partially reported",
                    },
                    "supporting_paper_ids": [first_pid, second_pid],
                    "evidence_spans": [f"{first_pid}:abstract:1", f"{second_pid}:abstract:1"],
                    "confidence": 0.8,
                }
            ],
            "claim_bank": [
                {
                    "claim_id": "cb_1",
                    "section_id": "sec_1",
                    "claim_text": "Representative methods differ in evidence strength.",
                    "source_paper_ids": [first_pid, second_pid],
                }
            ],
            "evidence_bank": [
                {
                    "evidence_id": "ev_1",
                    "paper_id": first_pid,
                    "span": "abstract:1",
                    "text": "Example evidence text.",
                }
            ],
        }

    if agent_name == "section_writer":
        planner_outline = payload.get("planner_outline", {})
        sections = planner_outline.get("sections", []) if isinstance(planner_outline, dict) else []
        target_section = sections[0] if isinstance(sections, list) and sections and isinstance(sections[0], dict) else {}
        section_id = str(target_section.get("section_id", "sec_1"))
        section_title = str(target_section.get("title", "Thematic Comparison"))
        used_paper_ids = [
            paper["paper_id"]
            for paper in papers[:2]
            if isinstance(paper, dict) and isinstance(paper.get("paper_id"), str)
        ]
        if not used_paper_ids:
            used_paper_ids = [first_pid]
        citation_text = "; ".join(f"@{paper_id}" for paper_id in used_paper_ids)
        return {
            "version": 1,
            "topic_id": topic_id,
            "highlight_strategy": strategy,
            "section_drafts": [
                {
                    "section_id": section_id,
                    "title": section_title,
                    "markdown": f"{section_title} highlights representative evidence patterns [{citation_text}].",
                    "used_paper_ids": used_paper_ids,
                }
            ],
            "claim_citation": {
                "version": 1,
                "topic_id": topic_id,
                "highlight_strategy": strategy,
                "claims": [
                    {
                        "claim_id": f"{section_id}_claim_1",
                        "section_id": section_id,
                        "claim_text": f"{section_title} highlights representative evidence patterns.",
                        "cited_paper_ids": used_paper_ids,
                        "evidence_spans": [f"{paper_id}:abstract:1" for paper_id in used_paper_ids],
                        "support_level": "strong",
                        "status": "supported",
                        "evidence_source": "mixed",
                    }
                ],
            },
        }

    if agent_name == "intro_conclusion_writer":
        body = payload.get("section_drafts", [{}])[0].get("markdown", "")
        return {
            "version": 1,
            "topic_id": topic_id,
            "highlight_strategy": strategy,
            "intro_markdown": "This review summarizes representative methods and evidence patterns.",
            "conclusion_markdown": "Evidence strength varies across methods and motivates future work.",
            "future_directions": ["Stronger evaluation protocols", "Better reporting of limitations"],
            "review_markdown": (
                "# Auto Review Draft\n\n"
                "## Introduction\n"
                "This review summarizes representative methods and evidence patterns.\n\n"
                "## Comparison\n"
                f"{body}\n\n"
                "## Conclusion\n"
                "Evidence strength varies across methods and motivates future work.\n"
            ),
            "used_paper_ids": [first_pid, second_pid],
        }

    if agent_name == "auditor":
        return {
            "ok": True,
            "review_file": str(payload.get("review_file", "runs/dev_topic001/final/review_final.md")),
            "claim_citation_file": str(payload.get("claim_citation_file", "runs/dev_topic001/final/claim_citation_final.json")),
            "reference_registry": str(payload.get("reference_registry_file", "data/topics/topic_001/reference_registry.json")),
            "highlight_strategy": strategy,
            "thresholds": {
                "min_claim_level_citation_coverage": payload["thresholds"]["min_claim_level_citation_coverage"],
                "max_unsupported_claim_rate": payload["thresholds"]["max_unsupported_claim_rate"],
            },
            "stats": {
                "total_claims": 1,
                "covered_claims": 1,
                "unsupported_claims": 0,
                "coverage": 1.0,
                "unsupported_rate": 0.0,
                "unknown_cited_paper_ids": 0,
                "strategy_mismatches": 0,
            },
            "errors": [],
            "warnings": [],
            "details": {
                "strategy_mismatches": [],
                "unknown_in_text_ids": [],
                "missing_registry_for_claim_ids": [],
                "claim_ids_missing_in_text": [],
            },
        }

    raise ValueError(f"Unknown agent name for mock responder: {agent_name}")


def build_agent_run_request(
    config_path: Path,
    use_mock: bool = False,
    run_dir_override: Path | None = None,
) -> AgentRunRequest:
    """构建单个 agent 或 orchestrator 复用的共享运行请求。"""
    project_root = config_path.parent.parent
    resolved_config = load_run_config(config_path)
    config = resolved_config["raw"]
    load_dotenv_if_exists(project_root / ".env")

    project = config.get("project", {})
    runtime = resolved_config["runtime"]
    llm_cfg = runtime.get("llm", {})
    paths_cfg = resolved_config["paths"]
    outputs_cfg = resolved_config["outputs"]
    input_cfg = resolved_config["input"]
    validation_cfg = (resolved_config["validation"] or {}).get("thresholds", {})
    experiment_cfg = (resolved_config["experiment"] or {}).get("highlight_strategy", {})

    run_id, run_dir = _resolve_run_identity(
        project_root=project_root,
        project_cfg=project,
        paths_cfg=paths_cfg,
        use_mock=use_mock,
    )
    if run_dir_override is not None:
        run_dir = Path(run_dir_override).resolve()
    run_dir.mkdir(parents=True, exist_ok=True)

    highlight_strategy = _require_highlight_strategy(experiment_cfg)
    papers_file = _resolve_path(project_root, str(input_cfg.get("papers_file")))
    papers = _load_jsonl(papers_file)
    topic_id = str(input_cfg.get("topic_id", "topic_001"))

    reference_registry = build_registry(papers=papers, source_path=papers_file)
    ref_path = resolve_run_output(run_dir, str(outputs_cfg.get("reference_registry_file", "final/reference_registry_final.json")))
    save_json(ref_path, reference_registry)

    agents_cfg = resolved_config["agents"]
    prompt_texts, schema_paths, schemas = _load_agent_assets(project_root, agents_cfg)
    model, stream_enabled, stream_print = _create_runtime_model(llm_cfg, use_mock=use_mock)
    invoke_stage = _build_invoker(
        use_mock=use_mock,
        model=model,
        run_dir=run_dir,
        prompt_texts=prompt_texts,
        format_instruction_texts={
            "planner": render_model_instructions(PlannerLLMOutput),
            "comparator": render_model_instructions(ComparatorOutput),
            "section_writer": render_model_instructions(SectionWriterOutput),
            "intro_conclusion_writer": render_model_instructions(IntroConclusionWriterOutput),
            "auditor": render_model_instructions(AuditorOutput),
        },
        stream_enabled=stream_enabled,
        stream_print=stream_print,
    )

    return AgentRunRequest(
        config_path=config_path.resolve(),
        project_root=project_root,
        resolved_config=resolved_config,
        run_id=run_id,
        run_dir=run_dir,
        use_mock=use_mock,
        topic_id=topic_id,
        agent_order=list(resolved_config["agent_order"]),
        highlight_strategy=highlight_strategy,
        papers_file=papers_file,
        papers=papers,
        reference_registry=reference_registry,
        reference_registry_path=ref_path,
        prompt_texts=prompt_texts,
        schema_paths=schema_paths,
        schemas=schemas,
        outputs_cfg=outputs_cfg,
        validation_thresholds=validation_cfg,
        invoke_stage=invoke_stage,
        stage_outputs={"reference_registry": reference_registry},
        artifact_paths={"reference_registry": ref_path},
    )


def artifact_path_from_output_key(
    request: AgentRunRequest,
    output_cfg_key: str,
    default_relative_path: str,
) -> Path:
    """根据输出配置键解析某个运行产物的路径。"""
    return resolve_run_output(request.run_dir, str(request.outputs_cfg.get(output_cfg_key, default_relative_path)))


def load_json_artifact(
    request: AgentRunRequest,
    stage_key: str,
    output_cfg_key: str,
    default_relative_path: str,
) -> dict[str, Any]:
    """优先复用内存中的上游产物，否则从 run_dir 读取。"""
    if stage_key in request.stage_outputs:
        return request.stage_outputs[stage_key]

    path = request.artifact_paths.get(stage_key) or artifact_path_from_output_key(
        request,
        output_cfg_key=output_cfg_key,
        default_relative_path=default_relative_path,
    )
    if not path.exists():
        raise FileNotFoundError(f"Required upstream artifact is missing for {stage_key}: {path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Artifact {path} must contain a JSON object")
    request.stage_outputs[stage_key] = payload
    request.artifact_paths[stage_key] = path
    return payload
