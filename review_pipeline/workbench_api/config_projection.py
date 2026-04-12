from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from review_pipeline.config import load_run_config
from review_pipeline.config_parser import parse_simple_yaml


EFFECTIVE_DOT_KEYS = [
    "project.run_id",
    "runtime.llm",
    "input",
    "experiment.highlight_strategy",
    "graph.enabled_agents",
    "validation.thresholds",
    "outputs",
]

DIAGNOSTIC_DOT_KEYS = [
    "runtime.orchestrator.backend",
    "runtime.orchestrator.checkpointing",
    "graph.revision_loops",
    "validation.run_claim_citation_validator",
    "validation.run_reference_consistency_validator",
]


@dataclass(frozen=True)
class ConfigProjection:
    effective: dict[str, Any]
    diagnostics: dict[str, Any]


def project_config(config_or_resolved: dict[str, Any]) -> ConfigProjection:
    raw_config = _extract_raw_config(config_or_resolved)
    effective = {
        "project": {
            "run_id": ((raw_config.get("project") or {}).get("run_id")),
        },
        "runtime": {
            "llm": dict((raw_config.get("runtime") or {}).get("llm") or {}),
        },
        "input": dict(raw_config.get("input") or {}),
        "experiment": {
            "highlight_strategy": dict(((raw_config.get("experiment") or {}).get("highlight_strategy")) or {}),
        },
        "graph": {
            "enabled_agents": list(((raw_config.get("graph") or {}).get("enabled_agents")) or []),
        },
        "validation": {
            "thresholds": dict(((raw_config.get("validation") or {}).get("thresholds")) or {}),
        },
        "outputs": dict(raw_config.get("outputs") or {}),
    }
    diagnostics = {
        "effective_keys": list(EFFECTIVE_DOT_KEYS),
        "diagnostic_keys": list(DIAGNOSTIC_DOT_KEYS),
        "items": {
            "runtime.orchestrator.backend": _get_nested(raw_config, ["runtime", "orchestrator", "backend"]),
            "runtime.orchestrator.checkpointing": _get_nested(raw_config, ["runtime", "orchestrator", "checkpointing"]),
            "graph.revision_loops": _get_nested(raw_config, ["graph", "revision_loops"]),
            "validation.run_claim_citation_validator": _get_nested(
                raw_config,
                ["validation", "run_claim_citation_validator"],
            ),
            "validation.run_reference_consistency_validator": _get_nested(
                raw_config,
                ["validation", "run_reference_consistency_validator"],
            ),
        },
    }
    return ConfigProjection(effective=effective, diagnostics=diagnostics)


def load_config_projection(config_path: Path) -> ConfigProjection:
    return project_config(load_run_config(config_path))


def write_effective_config(config_path: Path, effective: dict[str, Any]) -> dict[str, Any]:
    raw_config = parse_simple_yaml(config_path.read_text(encoding="utf-8"))
    merged = _merge_effective_config(raw_config, effective)
    config_path.write_text(dump_simple_yaml(merged), encoding="utf-8")
    return merged


def _extract_raw_config(config_or_resolved: dict[str, Any]) -> dict[str, Any]:
    raw = config_or_resolved.get("raw") if isinstance(config_or_resolved, dict) else None
    if isinstance(raw, dict):
        return raw
    return config_or_resolved


def _get_nested(data: dict[str, Any], path: list[str]) -> Any:
    current: Any = data
    for key in path:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


def _merge_effective_config(raw_config: dict[str, Any], effective: dict[str, Any]) -> dict[str, Any]:
    merged = raw_config

    project_updates = effective.get("project")
    if isinstance(project_updates, dict):
        merged.setdefault("project", {})
        if "run_id" in project_updates:
            merged["project"]["run_id"] = project_updates["run_id"]

    runtime_updates = effective.get("runtime")
    if isinstance(runtime_updates, dict) and isinstance(runtime_updates.get("llm"), dict):
        merged.setdefault("runtime", {})
        merged["runtime"].setdefault("llm", {})
        merged["runtime"]["llm"].update(runtime_updates["llm"])

    if isinstance(effective.get("input"), dict):
        merged["input"] = dict(merged.get("input") or {}) | dict(effective["input"])

    experiment_updates = effective.get("experiment")
    if isinstance(experiment_updates, dict) and isinstance(experiment_updates.get("highlight_strategy"), dict):
        merged.setdefault("experiment", {})
        merged["experiment"].setdefault("highlight_strategy", {})
        merged["experiment"]["highlight_strategy"].update(experiment_updates["highlight_strategy"])

    graph_updates = effective.get("graph")
    if isinstance(graph_updates, dict) and "enabled_agents" in graph_updates:
        merged.setdefault("graph", {})
        merged["graph"]["enabled_agents"] = list(graph_updates["enabled_agents"] or [])

    validation_updates = effective.get("validation")
    if isinstance(validation_updates, dict) and isinstance(validation_updates.get("thresholds"), dict):
        merged.setdefault("validation", {})
        merged["validation"].setdefault("thresholds", {})
        merged["validation"]["thresholds"].update(validation_updates["thresholds"])

    if isinstance(effective.get("outputs"), dict):
        merged["outputs"] = dict(merged.get("outputs") or {}) | dict(effective["outputs"])

    return merged


def dump_simple_yaml(data: dict[str, Any]) -> str:
    lines: list[str] = []
    _render_mapping(data, 0, lines)
    return "\n".join(lines) + "\n"


def _render_mapping(data: dict[str, Any], indent: int, lines: list[str]) -> None:
    for key, value in data.items():
        prefix = " " * indent
        if isinstance(value, dict):
            lines.append(f"{prefix}{key}:")
            _render_mapping(value, indent + 2, lines)
            continue
        if isinstance(value, list):
            if not value:
                lines.append(f"{prefix}{key}: []")
                continue
            lines.append(f"{prefix}{key}:")
            _render_list(value, indent + 2, lines)
            continue
        lines.append(f"{prefix}{key}: {_render_scalar(value)}")


def _render_list(items: list[Any], indent: int, lines: list[str]) -> None:
    prefix = " " * indent
    for item in items:
        if isinstance(item, dict):
            lines.append(f"{prefix}-")
            _render_mapping(item, indent + 2, lines)
        elif isinstance(item, list):
            lines.append(f"{prefix}-")
            _render_list(item, indent + 2, lines)
        else:
            lines.append(f"{prefix}- {_render_scalar(item)}")


def _render_scalar(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "null"
    if isinstance(value, (int, float)):
        return str(value)
    text = str(value)
    if not text or any(ch in text for ch in [":", "#"]) or text != text.strip():
        escaped = text.replace("\\", "\\\\").replace('"', '\\"')
        return f"\"{escaped}\""
    return text
