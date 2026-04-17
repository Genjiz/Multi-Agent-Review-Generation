"""agent 运行时共享上下文、输入准备与中间产物复用辅助。"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from review_pipeline.artifacts import save_json
from review_pipeline.agent_contracts.auditor import AuditorOutput
from review_pipeline.agent_contracts.common import AgentPaperContext, HighlightStrategy
from review_pipeline.agent_contracts.comparator import ComparatorOutput
from review_pipeline.agent_contracts.format_instructions import render_model_instructions
from review_pipeline.agent_contracts.intro_conclusion_writer import IntroConclusionWriterOutput
from review_pipeline.agent_contracts.planner import (
    DEFAULT_CANONICAL_SECTION_TITLES,
    PlannerLLMOutput,
    PlannerOutput,
)
from review_pipeline.agent_contracts.review_editor import ReviewEditorOutput
from review_pipeline.agent_contracts.section_writer import SectionWriterOutput
from review_pipeline.config import apply_runtime_experiment_overrides, load_run_config
from review_pipeline.data.reference_registry import build_registry
from review_pipeline.llm.adapter import (
    LLMRuntimeConfig,
    build_json_request,
    create_model,
    invoke_json,
    invoke_json_with_mock,
)
from review_pipeline.highlight_representation.loader import load_highlight_payload_bundle
from review_pipeline.highlight_representation.policy import build_agent_visibility
from review_pipeline.run_layout import RunLayout, build_run_layout
from review_pipeline.run_manifest import write_run_manifest
from review_pipeline.runtime_env import load_dotenv_if_exists
from review_pipeline.validation.schema_runtime import load_schema_file


REQUIRED_SECTION_TITLES = list(DEFAULT_CANONICAL_SECTION_TITLES)

CANONICAL_SECTION_TITLE_ALIASES = {
    "introduction": "引言",
    "comparison": "比较分析",
    "research gaps": "研究空白",
    "future directions": "未来方向",
    "conclusion": "结论",
    "引言": "引言",
    "比较分析": "比较分析",
    "研究空白": "研究空白",
    "未来方向": "未来方向",
    "结论": "结论",
}


@dataclass
class AgentRunRequest:
    """描述单个 agent 运行所需的共享上下文。"""

    config_path: Path
    project_root: Path
    resolved_config: dict[str, Any]
    run_id: str
    run_dir: Path
    run_layout: RunLayout
    use_mock: bool
    topic_id: str
    agent_order: list[str]
    highlight_strategy: dict[str, Any]
    papers_file: Path
    papers: list[dict[str, Any]]
    agent_papers: list[dict[str, Any]]
    highlight_payload: dict[str, Any] | None
    highlight_payload_meta: dict[str, Any] | None
    highlight_payloads: dict[str, dict[str, Any] | None]
    highlight_payload_metas: dict[str, dict[str, Any] | None]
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
        "required_body_sections": list(REQUIRED_SECTION_TITLES),
    }


def canonicalize_section_title(title: object) -> str:
    """将章节标题收口到当前约定的中文 canonical title。"""
    token = str(title or "").strip()
    if not token:
        return token
    return CANONICAL_SECTION_TITLE_ALIASES.get(token.casefold(), token)


def is_body_section_title(title: object) -> bool:
    """判断当前标题是否属于 planner / section_writer 负责的正文章节。"""
    return canonicalize_section_title(title) in REQUIRED_SECTION_TITLES


def canonicalize_required_body_sections(required_sections: object) -> list[str]:
    """规范化 planner 约束中的 required_body_sections 列表。"""
    if not isinstance(required_sections, list):
        return list(REQUIRED_SECTION_TITLES)

    normalized: list[str] = []
    for item in required_sections:
        title = canonicalize_section_title(item)
        if title and is_body_section_title(title) and title not in normalized:
            normalized.append(title)
    return normalized or list(REQUIRED_SECTION_TITLES)


def normalize_planner_canonical_titles(payload: dict[str, Any]) -> dict[str, Any]:
    """将 planner 输出中的 canonical title 与约束统一收口到中文。"""
    sections = payload.get("sections")
    allowed_section_ids: set[str] = set()
    if isinstance(sections, list):
        body_sections: list[dict[str, Any]] = []
        for section in sections:
            if not isinstance(section, dict):
                continue
            section["title"] = canonicalize_section_title(section.get("title"))
            if not is_body_section_title(section.get("title")):
                continue
            body_sections.append(section)
            section_id = str(section.get("section_id") or "").strip()
            if section_id:
                allowed_section_ids.add(section_id)
        payload["sections"] = body_sections

    coverage_plan = payload.get("coverage_plan")
    if isinstance(coverage_plan, list):
        payload["coverage_plan"] = [
            item
            for item in coverage_plan
            if isinstance(item, dict) and str(item.get("section_id") or "").strip() in allowed_section_ids
        ]

    constraints = payload.get("constraints")
    if isinstance(constraints, dict):
        required_sections = constraints.get("required_body_sections")
        if required_sections is None and "required_sections" in constraints:
            required_sections = constraints.get("required_sections")
        constraints["required_body_sections"] = canonicalize_required_body_sections(required_sections)
        constraints.pop("required_sections", None)
    return payload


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
    try:
        return HighlightStrategy.model_validate(highlight_strategy).model_dump(mode="json", exclude_none=True)
    except Exception as exc:
        raise ValueError(f"Invalid highlight_strategy in run.yaml: {exc}") from exc


def build_agent_papers(papers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """将原始论文记录裁剪为不含 highlights 的基础 agent 视图。"""

    return [
        AgentPaperContext.model_validate(paper).model_dump(mode="json", exclude_none=True)
        for paper in papers
    ]


def build_agent_highlight_views(
    injection_mode: str,
    highlight_payload: dict[str, Any] | None,
    highlight_payload_meta: dict[str, Any] | None,
) -> tuple[dict[str, dict[str, Any] | None], dict[str, dict[str, Any] | None]]:
    """按注入策略为各 agent 构造 highlight payload 可见性映射。"""

    visibility = build_agent_visibility(injection_mode)
    payloads = {
        agent: highlight_payload if is_visible else None
        for agent, is_visible in visibility.items()
    }
    payload_metas = {
        agent: highlight_payload_meta if is_visible else None
        for agent, is_visible in visibility.items()
    }
    return payloads, payload_metas


def load_runtime_highlight_context(
    project_root: Path,
    papers_file: Path,
    topic_id: str,
    highlight_strategy: dict[str, Any],
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """根据当前实验条件加载预计算高亮工件与附加元数据。"""

    # 无高亮基线不应依赖任何预计算工件；这里直接短路，避免把“基线”退化成隐式耦合。
    if (
        str(highlight_strategy.get("representation")) == "none"
        or str(highlight_strategy.get("injection_mode")) == "none"
    ):
        return None, None

    highlight_output_dir = papers_file.parent / "highlight_representations"
    highlight_payload, highlight_payload_meta = load_highlight_payload_bundle(
        output_dir=highlight_output_dir,
        representation=str(highlight_strategy["representation"]),
        source=str(highlight_strategy["source"]),
        strategy_id=str(highlight_strategy.get("strategy_id") or ""),
        project_root=project_root,
    )
    if str(highlight_payload.get("topic_id")) != topic_id:
        raise ValueError(
            "Loaded highlight payload topic_id does not match run config: "
            f"payload={highlight_payload.get('topic_id')}, expected={topic_id}"
        )
    return highlight_payload, highlight_payload_meta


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
    logs_dir: Path,
    prompt_texts: dict[str, str],
    format_instruction_texts: dict[str, str] | None,
    stream_enabled: bool,
    stream_print: bool,
) -> Callable[[str, dict[str, Any]], dict[str, Any]]:
    """统一封装 mock 与真实模型调用。"""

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
    strategy = payload.get("highlight_strategy", {})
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
                    "title": "比较分析",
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
                "required_body_sections": list(REQUIRED_SECTION_TITLES),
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
        section_title = str(target_section.get("title", "比较分析"))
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
        body = payload.get("body_sections", [{}])[0].get("markdown", "")
        return {
            "version": 1,
            "topic_id": topic_id,
            "highlight_strategy": strategy,
            "review_title": "面向主题的自动综述",
            "global_storyline": {
                "scope_statement": "围绕正文既有主线组织整篇综述。",
                "organizing_principle": "按正文章节组织首尾叙事。",
                "major_takeaways": ["总结代表性方法与证据模式。"],
                "open_tensions": ["不同方法的证据强度仍不均衡。"],
            },
            "intro_markdown": "This review summarizes representative methods and evidence patterns.",
            "conclusion_markdown": "Evidence strength varies across methods and motivates future work.",
            "intro_conclusion_claim_links": [
                {
                    "link_id": "intro_link_1",
                    "location": "conclusion",
                    "claim_text": "Evidence strength varies across methods and motivates future work.",
                    "source_claim_ids": [],
                }
            ],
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

    if agent_name == "review_editor":
        return {
            "version": 1,
            "topic_id": topic_id,
            "highlight_strategy": strategy,
            "edited_review_markdown": str(payload.get("review_markdown", "")),
            "edit_notes": ["统一了全文术语与衔接语气。"],
        }

    raise ValueError(f"Unknown agent name for mock responder: {agent_name}")


def build_agent_run_request(
    config_path: Path,
    use_mock: bool = False,
    run_dir_override: Path | None = None,
    highlight_representation_override: str | None = None,
    highlight_injection_mode_override: str | None = None,
) -> AgentRunRequest:
    """构建单个 agent 或 orchestrator 复用的共享运行请求。"""
    project_root = config_path.parent.parent
    resolved_config = apply_runtime_experiment_overrides(
        load_run_config(config_path),
        highlight_representation_override=highlight_representation_override,
        highlight_injection_mode_override=highlight_injection_mode_override,
    )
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
    run_layout = build_run_layout(run_dir, outputs_cfg=outputs_cfg)

    highlight_strategy = _require_highlight_strategy(experiment_cfg)
    topic_id = str(input_cfg.get("topic_id", "topic_001"))
    papers_file = _resolve_path(project_root, str(input_cfg.get("papers_file")))
    papers = _load_jsonl(papers_file)
    agent_papers = build_agent_papers(papers)
    highlight_payload, highlight_payload_meta = load_runtime_highlight_context(
        project_root=project_root,
        papers_file=papers_file,
        topic_id=topic_id,
        highlight_strategy=highlight_strategy,
    )
    highlight_payloads, highlight_payload_metas = build_agent_highlight_views(
        str(highlight_strategy["injection_mode"]),
        highlight_payload=highlight_payload,
        highlight_payload_meta=highlight_payload_meta,
    )

    reference_registry = build_registry(papers=papers, source_path=papers_file)
    save_json(run_layout.prepare_resolved_config, resolved_config)
    save_json(run_layout.prepare_reference_registry, reference_registry)
    save_json(run_layout.reference_registry, reference_registry)

    agents_cfg = resolved_config["agents"]
    prompt_texts, schema_paths, schemas = _load_agent_assets(project_root, agents_cfg)
    write_run_manifest(
        raw_config=config,
        resolved_config=resolved_config,
        config_path=config_path,
        output_path=run_layout.manifest,
    )
    model, stream_enabled, stream_print = _create_runtime_model(llm_cfg, use_mock=use_mock)
    invoke_stage = _build_invoker(
        use_mock=use_mock,
        model=model,
        logs_dir=run_layout.logs_dir,
        prompt_texts=prompt_texts,
        format_instruction_texts={
            "planner": render_model_instructions(PlannerLLMOutput),
            "comparator": render_model_instructions(ComparatorOutput),
            "section_writer": render_model_instructions(SectionWriterOutput),
            "intro_conclusion_writer": render_model_instructions(IntroConclusionWriterOutput),
            "review_editor": render_model_instructions(ReviewEditorOutput),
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
        run_layout=run_layout,
        use_mock=use_mock,
        topic_id=topic_id,
        agent_order=list(resolved_config["agent_order"]),
        highlight_strategy=highlight_strategy,
        papers_file=papers_file,
        papers=papers,
        agent_papers=agent_papers,
        highlight_payload=highlight_payload,
        highlight_payload_meta=highlight_payload_meta,
        highlight_payloads=highlight_payloads,
        highlight_payload_metas=highlight_payload_metas,
        reference_registry=reference_registry,
        reference_registry_path=run_layout.reference_registry,
        prompt_texts=prompt_texts,
        schema_paths=schema_paths,
        schemas=schemas,
        outputs_cfg=outputs_cfg,
        validation_thresholds=validation_cfg,
        invoke_stage=invoke_stage,
        stage_outputs={"reference_registry": reference_registry},
        artifact_paths={
            "prepare_resolved_config": run_layout.prepare_resolved_config,
            "prepare_reference_registry": run_layout.prepare_reference_registry,
            "reference_registry": run_layout.reference_registry,
            "manifest": run_layout.manifest,
        },
    )


def artifact_path_for(
    request: AgentRunRequest,
    artifact_key: str,
) -> Path:
    """根据输出配置键解析某个运行产物的路径。"""
    return getattr(request.run_layout, artifact_key)


def load_json_artifact(
    request: AgentRunRequest,
    stage_key: str,
    artifact_key: str,
) -> dict[str, Any]:
    """优先复用内存中的上游产物，否则从 run_dir 读取。"""
    if stage_key in request.stage_outputs:
        return request.stage_outputs[stage_key]

    path = request.artifact_paths.get(stage_key) or artifact_path_for(request, artifact_key)
    if not path.exists():
        raise FileNotFoundError(f"Required upstream artifact is missing for {stage_key}: {path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Artifact {path} must contain a JSON object")
    request.stage_outputs[stage_key] = payload
    request.artifact_paths[stage_key] = path
    return payload
