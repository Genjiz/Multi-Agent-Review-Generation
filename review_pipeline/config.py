"""加载并规范化项目的 `run.yaml v2` 配置。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from review_pipeline.config_parser import parse_simple_yaml


CANONICAL_AGENT_ORDER = [
    "planner",
    "comparator",
    "section_writer",
    "intro_conclusion_writer",
    "review_editor",
    "auditor",
]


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
