"""单次综述流水线运行的高层编排模块。

该模块负责阶段顺序、运行时装配与产物落盘。
它本身不单独定义 agent 语义；真正的 agent 语义由
Python 代码、prompt 与 schema 共同约束。
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any, Callable

from review_pipeline.artifacts import resolve_run_output, save_json, save_markdown
from review_pipeline.agents.auditor import run_auditor_agent
from review_pipeline.agents.comparator import run_comparator_agent
from review_pipeline.agents.intro_conclusion_writer import compose_final_review, run_intro_conclusion_writer_agent
from review_pipeline.agents.planner import run_planner_agent
from review_pipeline.agents.review_editor import run_review_editor_agent
from review_pipeline.agents.runtime import build_agent_run_request
from review_pipeline.agents.section_writer import run_section_writer_agent
from review_pipeline.agent_contracts.common import HighlightStrategy
from review_pipeline.agent_contracts.comparator import ComparatorInput, ComparatorOutput
from review_pipeline.agent_contracts.format_instructions import render_model_instructions
from review_pipeline.agent_contracts.auditor import AuditorInput, AuditorOutput
from review_pipeline.agent_contracts.intro_conclusion_writer import (
    IntroConclusionWriterInput,
    IntroConclusionWriterOutput,
)
from review_pipeline.agent_contracts.planner import (
    DEFAULT_CANONICAL_SECTION_TITLES,
    PlannerInput,
    PlannerLLMOutput,
    PlannerOutput,
)
from review_pipeline.agent_contracts.review_editor import ReviewEditorOutput
from review_pipeline.agent_contracts.section_writer import SectionWriterInput, SectionWriterOutput
from review_pipeline.config import load_run_config
from review_pipeline.contracts import (
    assert_strategy_equal,
    build_comparator_visible_payload,
    extract_strategy,
    normalize_comparison_matrix_payload,
    normalize_intro_payload,
    normalize_outline_payload,
    normalize_section_writer_payload,
    runtime_generated_at_utc,
)
from review_pipeline.citation_formatting import format_review_markdown_for_jqxb
from review_pipeline.data.reference_registry import build_registry
from review_pipeline.llm.adapter import LLMRuntimeConfig, create_model, invoke_json, invoke_json_with_mock
from review_pipeline.llm.profiles import PROFILE_ENV_MAP
from review_pipeline.runtime_env import load_dotenv_if_exists
from review_pipeline.run_paths import resolve_multi_agent_run_dir
from review_pipeline.validation.schema_runtime import load_schema_file, validate_payload
from review_pipeline.workbench_api.run_index import write_run_index


REQUIRED_SECTION_TITLES = list(DEFAULT_CANONICAL_SECTION_TITLES)


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    """按 JSON Lines 格式读取论文输入文件，并要求每行都是 JSON 对象。"""
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for i, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            if not isinstance(obj, dict):
                raise ValueError(f"Line {i} in {path} is not a JSON object")
            rows.append(obj)
    return rows


def _resolve_path(project_root: Path, path_value: str) -> Path:
    """将配置中的相对路径解析为相对项目根目录的绝对路径。"""
    path = Path(path_value)
    if path.is_absolute():
        return path
    return (project_root / path).resolve()


def _load_text(path: Path) -> str:
    """读取文本文件内容；当前主要用于加载各 agent 的 prompt 文件。"""
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    return path.read_text(encoding="utf-8")


def _default_review_constraints() -> dict[str, Any]:
    """返回当前 planner 阶段共用的大纲约束。"""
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
    topic_id: str = "topic_001",
) -> tuple[str, Path]:
    """解析本次运行的 run id 与输出目录。

    mock 运行会被隔离到 `runs/tmp/mock/topics/<topic_id>/multi_agent/` 下，
    避免与正式结果混放。
    """
    base_run_id = str(project_cfg.get("run_id", "run"))
    run_id = base_run_id
    if use_mock:
        if not run_id.endswith("__mock"):
            run_id = f"{run_id}__mock"
    # 过渡兼容：保留 paths_cfg 形参给旧 helper 调用方，新目录解析统一由 run_paths 控制。
    _ = paths_cfg
    run_dir = resolve_multi_agent_run_dir(
        project_root=project_root,
        topic_id=topic_id,
        run_id=base_run_id,
        use_mock=use_mock,
    )
    return run_id, run_dir


def _require_highlight_strategy(strategy_cfg: dict[str, Any]) -> dict[str, Any]:
    """校验并规范化实验配置中的 highlight_strategy 区块。"""
    highlight_strategy = dict(strategy_cfg)
    required_strategy_keys = {"strategy_id", "representation", "source", "injection_mode"}
    missing_strategy = sorted(required_strategy_keys - set(highlight_strategy.keys()))
    if missing_strategy:
        raise ValueError(f"Missing highlight_strategy keys in run.yaml: {missing_strategy}")
    try:
        return HighlightStrategy.model_validate(highlight_strategy).model_dump(mode="json", exclude_none=True)
    except Exception as exc:
        raise ValueError(f"Invalid highlight_strategy in run.yaml: {exc}") from exc


def _load_agent_assets(
    project_root: Path,
    agents_cfg: dict[str, Any],
) -> tuple[dict[str, str], dict[str, Path], dict[str, dict[str, Any]]]:
    """加载 `agents.*` 中声明的 prompt 文本与输出 schema。

    schema_paths 的键仍然保留阶段化命名，因为下游校验逻辑
    目前仍沿用 `outline`、`comparison_matrix` 等历史名称。
    """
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
    """为非 mock 运行创建模型运行时与流式输出配置。"""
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
    prompt_texts: dict[str, str],
    format_instruction_texts: dict[str, str] | None,
    stream_enabled: bool,
    stream_print: bool,
) -> Callable[[str, dict[str, Any]], dict[str, Any]]:
    """返回阶段调用函数，统一封装 mock 与真实模型两种执行方式。"""

    def _invoke(agent_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        if use_mock:
            return invoke_json_with_mock(_mock_responder, agent_name, payload)

        prompt_text = prompt_texts[agent_name]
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
            format_instructions=(format_instruction_texts or {}).get(agent_name),
            stream=stream_enabled,
            stream_handler=stream_handler,
        )
        if stream_enabled and stream_print:
            print("", flush=True)
        return result

    return _invoke


def _compose_review_markdown(intro_out: dict[str, Any], section_drafts: list[dict[str, Any]]) -> str:
    """根据结构化字段装配最终综述。"""
    return compose_final_review(
        review_title=intro_out.get("review_title"),
        intro_markdown=intro_out.get("intro_markdown"),
        section_drafts=section_drafts,
        conclusion_markdown=intro_out.get("conclusion_markdown"),
    )


def _mock_responder(agent_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    """为 `--mock` 模式生成确定性的阶段输出。

    这些返回值主要用于离线冒烟测试与结构验证，目标是尽量模拟真实链路中
    各 agent 的输出外形，而不是模拟真实模型的推理质量。
    """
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
            "coverage_plan": [
                {
                    "section_id": "sec_1",
                    "paper_ids": [first_pid, second_pid],
                }
            ],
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
        return {
            "version": 1,
            "topic_id": topic_id,
            "highlight_strategy": strategy,
            "section_drafts": [
                {
                    "section_id": "sec_1",
                    "title": "比较分析",
                    "markdown": (
                        f"Representative methods differ in evidence strength [@{first_pid}; @{second_pid}]."
                    ),
                    "used_paper_ids": [first_pid, second_pid],
                }
            ],
            "claim_citation": {
                "version": 1,
                "topic_id": topic_id,
                "highlight_strategy": strategy,
                "claims": [
                    {
                        "claim_id": "sec_1_claim_1",
                        "section_id": "sec_1",
                        "claim_text": "Representative methods differ in evidence strength.",
                        "cited_paper_ids": [first_pid, second_pid],
                        "evidence_spans": [f"{first_pid}:abstract:1", f"{second_pid}:abstract:1"],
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
            "review_title": "面向主题的自动综述",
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

    if agent_name == "review_editor":
        return {
            "version": 1,
            "topic_id": topic_id,
            "highlight_strategy": strategy,
            "edited_review_markdown": str(payload.get("review_markdown", "")),
            "edit_notes": ["统一了全文术语与衔接语气。"],
        }

    raise ValueError(f"Unknown agent name for mock responder: {agent_name}")


def run_pipeline(config_path: Path, use_mock: bool = False) -> dict[str, Any]:
    """针对给定 topic 执行当前串行版主流程。

    尽管 `run.yaml` 已采用 `v2` 的图式配置外形，这里仍然刻意保持串行执行，
    直到后续真正接入 LangGraph 编排器为止。
    """
    # 阶段 0：加载规范化配置、环境变量与本次运行标识。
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
    run_dir.mkdir(parents=True, exist_ok=True)

    highlight_strategy = _require_highlight_strategy(experiment_cfg)

    # 阶段 1：读取 topic 输入，并生成可复现的 reference registry。
    papers_file = _resolve_path(project_root, str(input_cfg.get("papers_file")))
    papers = _load_jsonl(papers_file)
    topic_id = str(input_cfg.get("topic_id", "topic_001"))

    reference_registry = build_registry(papers=papers, source_path=papers_file)
    ref_path = resolve_run_output(run_dir, str(outputs_cfg.get("reference_registry_file", "final/reference_registry_final.json")))
    save_json(ref_path, reference_registry)

    # 阶段 2：绑定 `agents.*` 中声明的 prompt/schema，并构造统一调用器。
    agents_cfg = resolved_config["agents"]
    prompt_texts, schema_paths, schemas = _load_agent_assets(project_root, agents_cfg)
    model, stream_enabled, stream_print = _create_runtime_model(llm_cfg, use_mock=use_mock)
    invoke_stage = _build_invoker(
        use_mock=use_mock,
        model=model,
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

    # 过渡说明：当前 agent 顺序由 `graph.enabled_agents` 推导，
    # 但在真正的图编译器落地前，这里仍然按线性顺序执行。
    agent_order = resolved_config["agent_order"]

    # 阶段 3：按 planner -> comparator -> section writer -> intro/conclusion -> auditor 执行。
    planner_input = PlannerInput(
        topic_id=topic_id,
        highlight_strategy=highlight_strategy,
        papers=papers,
        constraints=_default_review_constraints(),
    )
    planner_payload = planner_input.model_dump(mode="json", exclude_none=True)
    planner_output = PlannerOutput.model_validate(invoke_stage("planner", planner_payload))
    planner_out = normalize_outline_payload(planner_output.model_dump(mode="json", exclude_none=True))
    assert_strategy_equal(extract_strategy(planner_out), highlight_strategy, "planner output")
    validate_payload(planner_out, schemas["outline"], schema_name=str(schema_paths["outline"]))
    save_json(resolve_run_output(run_dir, str(outputs_cfg.get("planner_outline_file", "intermediate/planner_outline.json"))), planner_out)

    comparator_input = ComparatorInput(
        topic_id=topic_id,
        planner_outline=planner_out,
        papers=papers,
    )
    comparator_payload = build_comparator_visible_payload(
        comparator_input.model_dump(mode="json", exclude_none=True)
    )
    comparator_candidate = normalize_comparison_matrix_payload(invoke_stage("comparator", comparator_payload))
    comparator_candidate["generated_at_utc"] = str(
        comparator_candidate.get("generated_at_utc") or runtime_generated_at_utc()
    )
    comparator_candidate["highlight_strategy"] = highlight_strategy
    comparator_output = ComparatorOutput.model_validate(comparator_candidate)
    comparator_out = normalize_comparison_matrix_payload(comparator_output.model_dump(mode="json", exclude_none=True))
    assert_strategy_equal(extract_strategy(comparator_out), highlight_strategy, "comparator output")
    validate_payload(comparator_out, schemas["comparison_matrix"], schema_name=str(schema_paths["comparison_matrix"]))
    save_json(
        resolve_run_output(run_dir, str(outputs_cfg.get("comparison_matrix_file", "intermediate/comparison_matrix.json"))),
        comparator_out,
    )

    section_input = SectionWriterInput(
        topic_id=topic_id,
        highlight_strategy=highlight_strategy,
        planner_outline=planner_out,
        comparison_matrix=comparator_out,
        reference_registry=reference_registry,
        papers=papers,
    )
    section_payload = section_input.model_dump(mode="json", exclude_none=True)
    section_writer_output = SectionWriterOutput.model_validate(invoke_stage("section_writer", section_payload))
    section_out = normalize_section_writer_payload(section_writer_output.model_dump(mode="json", exclude_none=True))
    assert_strategy_equal(extract_strategy(section_out), highlight_strategy, "section_writer output")
    claim_citation = section_out.get("claim_citation")
    if not isinstance(claim_citation, dict):
        raise ValueError("section_writer output missing claim_citation object")
    assert_strategy_equal(extract_strategy(claim_citation), highlight_strategy, "claim_citation output")
    validate_payload(claim_citation, schemas["claim_citation"], schema_name=str(schema_paths["claim_citation"]))
    save_json(resolve_run_output(run_dir, str(outputs_cfg.get("section_draft_file", "intermediate/section_draft.json"))), section_out)

    intro_input = IntroConclusionWriterInput(
        topic_id=topic_id,
        highlight_strategy=highlight_strategy,
        planner_outline=planner_out,
        section_drafts=section_out.get("section_drafts", []),
        claim_citation=claim_citation,
        reference_registry=reference_registry,
    )
    intro_payload = intro_input.model_dump(mode="json", exclude_none=True)
    intro_output = IntroConclusionWriterOutput.model_validate(invoke_stage("intro_conclusion_writer", intro_payload))
    intro_out = normalize_intro_payload(intro_output.model_dump(mode="json", exclude_none=True))
    assert_strategy_equal(extract_strategy(intro_out), highlight_strategy, "intro_conclusion_writer output")
    save_json(
        resolve_run_output(run_dir, str(outputs_cfg.get("intro_conclusion_draft_file", "intermediate/intro_conclusion_draft.json"))),
        intro_out,
    )

    # 阶段 4：组装审计器与后续校验器消费的最终产物。
    final_review_path = resolve_run_output(run_dir, str(outputs_cfg.get("final_review_file", "final/review_final.md")))
    raw_review_markdown = _compose_review_markdown(intro_out, section_out.get("section_drafts", []))
    review_markdown, citation_map = format_review_markdown_for_jqxb(
        review_markdown=raw_review_markdown,
        reference_registry=reference_registry,
    )
    formatted_reference_registry = citation_map["reference_registry"]
    save_markdown(final_review_path, review_markdown)
    save_json(resolve_run_output(run_dir, "final/reference_citation_map.json"), citation_map)
    save_json(ref_path, formatted_reference_registry)

    claim_output_path = resolve_run_output(run_dir, str(outputs_cfg.get("claim_citation_file", "final/claim_citation_final.json")))
    save_json(claim_output_path, claim_citation)

    auditor_input = AuditorInput(
        topic_id=topic_id,
        highlight_strategy=highlight_strategy,
        review_file=str(final_review_path).replace("\\", "/"),
        review_markdown=review_markdown,
        claim_citation_file=str(claim_output_path).replace("\\", "/"),
        claim_citation=claim_citation,
        reference_registry_file=str(ref_path).replace("\\", "/"),
        reference_registry=formatted_reference_registry,
        thresholds={
            "min_claim_level_citation_coverage": float(validation_cfg.get("min_claim_level_citation_coverage", 0.90)),
            "max_unsupported_claim_rate": float(validation_cfg.get("max_unsupported_claim_rate", 0.10)),
        },
    )
    auditor_payload = auditor_input.model_dump(mode="json", exclude_none=True)
    auditor_output = AuditorOutput.model_validate(invoke_stage("auditor", auditor_payload))
    auditor_out = auditor_output.model_dump(mode="json", exclude_none=True)
    assert_strategy_equal(extract_strategy(auditor_out), highlight_strategy, "auditor output")
    validate_payload(auditor_out, schemas["audit_report"], schema_name=str(schema_paths["audit_report"]))
    save_json(resolve_run_output(run_dir, str(outputs_cfg.get("auditor_report_file", "intermediate/auditor_report.json"))), auditor_out)

    # 返回紧凑的运行摘要，供 CLI、测试与后续 runner 复用。
    audit_summary_path = resolve_run_output(run_dir, str(outputs_cfg.get("audit_summary_file", "final/audit_summary.json")))
    save_json(audit_summary_path, auditor_out)

    return {
        "run_id": run_id,
        "run_dir": str(run_dir).replace("\\", "/"),
        "topic_id": topic_id,
        "strategy_id": highlight_strategy.get("strategy_id"),
        "agent_order": agent_order,
        "artifacts": {
            "reference_registry": str(ref_path).replace("\\", "/"),
            "planner_outline": str(resolve_run_output(run_dir, str(outputs_cfg.get("planner_outline_file")))).replace("\\", "/"),
            "comparison_matrix": str(resolve_run_output(run_dir, str(outputs_cfg.get("comparison_matrix_file")))).replace("\\", "/"),
            "section_draft": str(resolve_run_output(run_dir, str(outputs_cfg.get("section_draft_file")))).replace("\\", "/"),
            "intro_conclusion_draft": str(resolve_run_output(run_dir, str(outputs_cfg.get("intro_conclusion_draft_file")))).replace("\\", "/"),
            "final_review": str(final_review_path).replace("\\", "/"),
            "claim_citation": str(claim_output_path).replace("\\", "/"),
            "reference_citation_map": str(resolve_run_output(run_dir, "final/reference_citation_map.json")).replace("\\", "/"),
            "audit_summary": str(audit_summary_path).replace("\\", "/"),
        },
    }


def run_pipeline(
    config_path: Path,
    use_mock: bool = False,
    llm_profile: str | None = None,
    run_id: str | None = None,
    topic_id: str | None = None,
    papers_file: str | None = None,
    highlight_representation_override: str | None = None,
    highlight_injection_mode_override: str | None = None,
) -> dict[str, Any]:
    """执行当前主流程。

    当前 6 个 agent 都已经拆为独立运行模块。
    这里复用共享 request，并串行调用各阶段 runtime。
    """
    request = build_agent_run_request(
        config_path=config_path,
        use_mock=use_mock,
        llm_profile_override=llm_profile,
        run_id_override=run_id,
        topic_id_override=topic_id,
        papers_file_override=papers_file,
        highlight_representation_override=highlight_representation_override,
        highlight_injection_mode_override=highlight_injection_mode_override,
    )

    run_planner_agent(request)
    run_comparator_agent(request)
    run_section_writer_agent(request)
    run_intro_conclusion_writer_agent(request)
    run_review_editor_agent(request)
    run_auditor_agent(request)
    write_run_index(request)

    intro_path = request.artifact_paths["intro_conclusion_draft"]
    review_structured_draft_path = request.artifact_paths["review_structured_draft"]
    review_editor_path = request.artifact_paths["review_editor_draft"]
    final_review_path = request.artifact_paths["final_review"]
    claim_output_path = request.artifact_paths["claim_citation"]
    audit_summary_path = request.artifact_paths["audit_summary"]

    return {
        "run_id": request.run_id,
        "run_dir": str(request.run_dir).replace("\\", "/"),
        "topic_id": request.topic_id,
        "strategy_id": request.highlight_strategy.get("strategy_id"),
        "agent_order": request.agent_order,
        "artifacts": {
            "manifest": str(request.artifact_paths["manifest"]).replace("\\", "/"),
            "reference_registry": str(request.reference_registry_path).replace("\\", "/"),
            "planner_outline": str(request.artifact_paths["planner_outline"]).replace("\\", "/"),
            "comparison_matrix": str(request.artifact_paths["comparison_matrix"]).replace("\\", "/"),
            "section_draft": str(request.artifact_paths["section_draft"]).replace("\\", "/"),
            "intro_conclusion_draft": str(intro_path).replace("\\", "/"),
            "review_structured_draft": str(review_structured_draft_path).replace("\\", "/"),
            "review_editor_draft": str(review_editor_path).replace("\\", "/"),
            "final_review": str(final_review_path).replace("\\", "/"),
            "claim_citation": str(claim_output_path).replace("\\", "/"),
            "reference_citation_map": str(request.artifact_paths["reference_citation_map"]).replace("\\", "/"),
            "audit_summary": str(audit_summary_path).replace("\\", "/"),
        },
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """解析包内 CLI 入口的命令行参数。"""
    parser = argparse.ArgumentParser(description="Run highlight-aware multi-agent pipeline")
    parser.add_argument("--run-config", default="configs/run.yaml", help="Path to run.yaml")
    parser.add_argument("--llm-profile", default=None, choices=sorted(PROFILE_ENV_MAP))
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--topic-id", default=None)
    parser.add_argument("--papers-file", default=None)
    parser.add_argument(
        "--highlight-representation",
        default=None,
        choices=["none", "r1", "r3", "r5"],
        help="Optional runtime override for highlight representation.",
    )
    parser.add_argument(
        "--highlight-injection-mode",
        default=None,
        choices=[
            "none",
            "planner_only",
            "section_writer_only",
            "planner_and_section_writer",
            "all_highlight_consumers",
        ],
        help="Optional runtime override for highlight injection mode.",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Run with deterministic mock responder (no model/network calls).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> dict[str, Any]:
    """CLI 入口：解析参数、执行主流程，并打印紧凑运行摘要。"""
    args = parse_args(argv)
    config_path = Path(args.run_config).resolve()
    result = run_pipeline(
        config_path=config_path,
        use_mock=args.mock,
        llm_profile=args.llm_profile,
        run_id=args.run_id,
        topic_id=args.topic_id,
        papers_file=args.papers_file,
        highlight_representation_override=args.highlight_representation,
        highlight_injection_mode_override=args.highlight_injection_mode,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


if __name__ == "__main__":
    main()
