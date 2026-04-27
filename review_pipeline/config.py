"""加载并规范化项目的 `run.yaml v2` 配置。"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

from review_pipeline.config_parser import parse_simple_yaml
from review_pipeline.llm.profiles import apply_runtime_llm_profile_override, resolve_runtime_llm_config


CANONICAL_AGENT_ORDER = [
    "planner",
    "comparator",
    "section_writer",
    "intro_conclusion_writer",
    "review_editor",
    "auditor",
]
HIGHLIGHT_INJECTION_MODE_TOKENS = {
    "none": "none",
    "planner_only": "po",
    "section_writer_only": "swo",
    "planner_and_section_writer": "psw",
    "all_highlight_consumers": "ahc",
}
DEFAULT_HIGHLIGHT_SOURCE = "author_highlights"
DEFAULT_HIGHLIGHT_INJECTION_MODE = "planner_and_section_writer"
DEFAULT_HIGHLIGHT_VERSION = "v1"


def derive_highlight_strategy_id(
    representation: str | None,
    injection_mode: str | None,
    *,
    version: str = DEFAULT_HIGHLIGHT_VERSION,
) -> str | None:
    """根据表征方式与注入模式派生稳定 strategy_id。"""
    if not representation or not injection_mode:
        return None

    if representation == "none" or injection_mode == "none":
        if representation == "none" and injection_mode == "none":
            return f"hs_none_none_{version}"
        return None

    mode_token = HIGHLIGHT_INJECTION_MODE_TOKENS.get(injection_mode)
    if mode_token is None:
        return None
    return f"hs_{representation}_{mode_token}_{version}"


def resolve_runtime_experiment_config(
    experiment: dict[str, Any] | None,
    *,
    highlight_representation_override: str | None = None,
    highlight_injection_mode_override: str | None = None,
) -> dict[str, Any]:
    """解析运行时实验配置，并在需要时根据 CLI 覆盖派生 highlight_strategy。"""
    experiment_cfg = dict(experiment or {})
    base_strategy = dict(experiment_cfg.get("highlight_strategy") or {})

    representation = highlight_representation_override or base_strategy.get("representation")
    injection_mode = highlight_injection_mode_override or base_strategy.get("injection_mode")
    source = str(base_strategy.get("source") or DEFAULT_HIGHLIGHT_SOURCE)

    if representation is None and injection_mode is None:
        if not base_strategy:
            raise ValueError(
                "Missing experiment.highlight_strategy in run.yaml; "
                "provide runtime highlight overrides instead."
            )
        return {"highlight_strategy": base_strategy}

    if representation is None or injection_mode is None:
        raise ValueError(
            "highlight_representation 与 highlight_injection_mode 必须同时可确定；"
            "请同时提供 CLI 覆盖或在 run.yaml 中补全 highlight_strategy。"
        )

    strategy_id = derive_highlight_strategy_id(str(representation), str(injection_mode))
    if strategy_id is None:
        raise ValueError(
            "Invalid highlight runtime combination: "
            f"representation={representation}, injection_mode={injection_mode}"
        )

    notes = base_strategy.get("notes")
    if highlight_representation_override is not None or highlight_injection_mode_override is not None or not base_strategy:
        notes = f"Derived from runtime overrides: {representation} + {injection_mode}."

    return {
        "highlight_strategy": {
            "strategy_id": strategy_id,
            "representation": str(representation),
            "source": source,
            "injection_mode": str(injection_mode),
            "notes": notes,
        }
    }


def load_run_config(config_path: Path) -> dict[str, Any]:
    """读取 `run.yaml`，并返回当前主流程可直接消费的规范化配置。

    当前仍通过受限的 `parse_simple_yaml` 解析配置，因此这里会提前收口
    最关键的结构约束，避免把错误拖到编排阶段才暴露。
    """
    config_text = config_path.read_text(encoding="utf-8")
    config = parse_simple_yaml(config_text)

    if config.get("version") != 2:
        raise ValueError("configs/run.yaml must use version: 2")

    runtime = config.get("runtime", {}) or {}
    orchestrator = runtime.get("orchestrator", {}) or {}
    if not isinstance(orchestrator, dict):
        raise ValueError("runtime.orchestrator must be an object in run.yaml")
    if orchestrator.get("backend") != "langgraph":
        raise ValueError("runtime.orchestrator.backend must be 'langgraph'")
    if not orchestrator.get("graph_profile"):
        raise ValueError("runtime.orchestrator.graph_profile must be configured")

    execution = dict(config.get("execution", {}) or {})
    execution.pop("seeds", None)
    graph = config.get("graph", {}) or {}
    agents = config.get("agents", {}) or {}

    enabled_agents = graph.get("enabled_agents", [])
    if not isinstance(enabled_agents, list) or not enabled_agents:
        raise ValueError("graph.enabled_agents must be a non-empty list")

    # 当前仍是串行编排，因此这里只按既定 agent 顺序过滤启用集合，
    # 而不根据图边关系动态计算执行路径。
    resolved_agent_order = [name for name in CANONICAL_AGENT_ORDER if name in enabled_agents]
    if not resolved_agent_order:
        raise ValueError("graph.enabled_agents does not enable any supported agent")

    for agent_name in resolved_agent_order:
        binding = agents.get(agent_name, {}) or {}
        if not isinstance(binding, dict):
            raise ValueError(f"agents.{agent_name} must be an object")
        if not binding.get("prompt"):
            raise ValueError(f"agents.{agent_name}.prompt must be configured")

    return {
        "raw": config,
        "runtime": runtime,
        "orchestrator": orchestrator,
        "execution": execution,
        "input": config.get("input", {}) or {},
        "experiment": config.get("experiment", {}) or {},
        "graph": graph,
        "agents": agents,
        "paths": config.get("paths", {}) or {},
        "outputs": config.get("outputs", {}) or {},
        "validation": config.get("validation", {}) or {},
        "agent_order": resolved_agent_order,
    }


def apply_runtime_experiment_overrides(
    resolved_config: dict[str, Any],
    *,
    llm_profile_override: str | None = None,
    run_id_override: str | None = None,
    topic_id_override: str | None = None,
    papers_file_override: str | None = None,
    highlight_representation_override: str | None = None,
    highlight_injection_mode_override: str | None = None,
    resolve_llm_profile: bool = True,
) -> dict[str, Any]:
    """基于已解析配置叠加运行时覆盖，返回新的 resolved_config。"""
    next_config = deepcopy(resolved_config)
    if resolve_llm_profile:
        next_config["runtime"]["llm"] = resolve_runtime_llm_config(
            next_config["runtime"].get("llm"),
            profile_override=llm_profile_override,
        )
    else:
        next_config["runtime"]["llm"] = apply_runtime_llm_profile_override(
            next_config["runtime"].get("llm"),
            profile_override=llm_profile_override,
        )
    if run_id_override is not None:
        next_config["raw"].setdefault("project", {})
        next_config["raw"]["project"]["run_id"] = str(run_id_override)
    if topic_id_override is not None:
        topic_id = str(topic_id_override)
        papers_file = str(papers_file_override or f"data/topics/{topic_id}/papers.jsonl")
        # Workbench 的任务级 topic 选择只作用于本次运行，不能反向改写稳定 run.yaml。
        next_config.setdefault("input", {})
        next_config["input"]["topic_id"] = topic_id
        next_config["input"]["papers_file"] = papers_file
        next_config["raw"].setdefault("input", {})
        next_config["raw"]["input"]["topic_id"] = topic_id
        next_config["raw"]["input"]["papers_file"] = papers_file
    next_config["experiment"] = resolve_runtime_experiment_config(
        resolved_config.get("experiment"),
        highlight_representation_override=highlight_representation_override,
        highlight_injection_mode_override=highlight_injection_mode_override,
    )
    return next_config
