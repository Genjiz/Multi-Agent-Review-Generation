from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from review_pipeline.config import load_run_config
from review_pipeline.config_parser import parse_simple_yaml
from review_pipeline.workbench_api.highlight_strategy import derive_strategy_id


EFFECTIVE_DOT_KEYS = [
    "project.run_id",
    "runtime.llm.model",
    "runtime.llm.base_url",
    "runtime.llm.api_key_env",
    "input.topic_id",
    "input.papers_file",
    "input.use_highlights",
    "input.highlight_field",
    "experiment.highlight_strategy.representation",
    "experiment.highlight_strategy.injection_mode",
    "validation.thresholds.min_claim_level_citation_coverage",
    "validation.thresholds.max_unsupported_claim_rate",
]

DIAGNOSTIC_DOT_KEYS = [
    "runtime.llm.provider",
    "runtime.llm.adapter",
    "runtime.llm.extra_body",
    "runtime.llm.stream",
    "runtime.llm.stream_print",
    "runtime.orchestrator.backend",
    "runtime.orchestrator.graph_profile",
    "runtime.orchestrator.checkpointing",
    "experiment.highlight_strategy.strategy_id",
    "experiment.highlight_strategy.source",
    "experiment.highlight_strategy.notes",
    "graph.enabled_agents",
    "graph.revision_loops",
    "validation.run_claim_citation_validator",
    "validation.run_reference_consistency_validator",
    "outputs",
]


@dataclass(frozen=True)
class ConfigProjection:
    effective: dict[str, Any]
    diagnostics: dict[str, Any]


def project_config(config_or_resolved: dict[str, Any]) -> ConfigProjection:
    raw_config = _extract_raw_config(config_or_resolved)
    runtime_llm = dict(((raw_config.get("runtime") or {}).get("llm")) or {})
    highlight_strategy = dict(((raw_config.get("experiment") or {}).get("highlight_strategy")) or {})
    input_cfg = dict(raw_config.get("input") or {})
    thresholds = dict(((raw_config.get("validation") or {}).get("thresholds")) or {})
    derived_strategy_id = derive_strategy_id(
        _string_or_none(highlight_strategy.get("representation")),
        _string_or_none(highlight_strategy.get("injection_mode")),
    )

    effective = {
        "project": {
            "run_id": ((raw_config.get("project") or {}).get("run_id")),
        },
        "runtime": {
            "llm": {
                "model": runtime_llm.get("model"),
                "base_url": runtime_llm.get("base_url"),
                "api_key_env": runtime_llm.get("api_key_env"),
            },
        },
        "input": {
            "topic_id": input_cfg.get("topic_id"),
            "papers_file": input_cfg.get("papers_file"),
            "use_highlights": input_cfg.get("use_highlights"),
            "highlight_field": input_cfg.get("highlight_field"),
        },
        "experiment": {
            "highlight_strategy": {
                "representation": highlight_strategy.get("representation"),
                "injection_mode": highlight_strategy.get("injection_mode"),
            },
        },
        "validation": {
            "thresholds": {
                "min_claim_level_citation_coverage": thresholds.get("min_claim_level_citation_coverage"),
                "max_unsupported_claim_rate": thresholds.get("max_unsupported_claim_rate"),
            },
        },
    }

    diagnostics = {
        "effective_keys": list(EFFECTIVE_DOT_KEYS),
        "diagnostic_keys": list(DIAGNOSTIC_DOT_KEYS),
        "items": {
            "runtime.llm.provider": _build_diagnostic_item(
                title="runtime.llm.provider",
                reason="provider 当前仅作为诊断标签保留，真实调用主要由 adapter、model、base_url 和 api_key_env 决定。",
                value=runtime_llm.get("provider"),
            ),
            "runtime.llm.adapter": _build_diagnostic_item(
                title="runtime.llm.adapter",
                reason="adapter 属于运行时实现绑定，当前不在可视化界面直接修改。",
                value=runtime_llm.get("adapter"),
            ),
            "runtime.llm.extra_body": _build_diagnostic_item(
                title="runtime.llm.extra_body",
                reason="extra_body 是传给底层模型 SDK 的附加参数，当前保留为只读诊断项。",
                value=runtime_llm.get("extra_body"),
            ),
            "runtime.llm.stream": _build_diagnostic_item(
                title="runtime.llm.stream",
                reason="stream 影响命令行运行时的输出方式，当前不在默认表单中直接编辑。",
                value=runtime_llm.get("stream"),
            ),
            "runtime.llm.stream_print": _build_diagnostic_item(
                title="runtime.llm.stream_print",
                reason="stream_print 影响命令行日志打印方式，当前不在默认表单中直接编辑。",
                value=runtime_llm.get("stream_print"),
            ),
            "runtime.orchestrator.backend": _build_diagnostic_item(
                title="runtime.orchestrator.backend",
                reason="backend 仍是目标态图编排声明，当前主流程还没有切到真实图编译执行。",
                value=_get_nested(raw_config, ["runtime", "orchestrator", "backend"]),
            ),
            "runtime.orchestrator.graph_profile": _build_diagnostic_item(
                title="runtime.orchestrator.graph_profile",
                reason="graph_profile 目前主要用于配置校验，还没有成为真实调度图的编译入口。",
                value=_get_nested(raw_config, ["runtime", "orchestrator", "graph_profile"]),
            ),
            "runtime.orchestrator.checkpointing": _build_diagnostic_item(
                title="runtime.orchestrator.checkpointing",
                reason="checkpointing 属于目标态编排能力，当前保留为只读诊断项。",
                value=_get_nested(raw_config, ["runtime", "orchestrator", "checkpointing"]),
            ),
            "experiment.highlight_strategy.strategy_id": _build_diagnostic_item(
                title="experiment.highlight_strategy.strategy_id",
                reason="strategy_id 会根据 representation 和 injection_mode 自动派生，不再作为手填字段暴露。",
                value=derived_strategy_id,
            ),
            "experiment.highlight_strategy.source": _build_diagnostic_item(
                title="experiment.highlight_strategy.source",
                reason="当前研究亮点 source 只支持 author_highlights，因此不在表单中单独暴露。",
                value=highlight_strategy.get("source"),
            ),
            "experiment.highlight_strategy.notes": _build_diagnostic_item(
                title="experiment.highlight_strategy.notes",
                reason="notes 仅用于策略备注，不参与当前主流程的核心运行逻辑。",
                value=highlight_strategy.get("notes"),
            ),
            "graph.enabled_agents": _build_diagnostic_item(
                title="graph.enabled_agents",
                reason="当前主流程仍按固定顺序执行 6 个 agent，这个字段还不是稳定可用的变体裁剪入口。",
                value=_get_nested(raw_config, ["graph", "enabled_agents"]),
            ),
            "graph.revision_loops": _build_diagnostic_item(
                title="graph.revision_loops",
                reason="revision_loops 属于目标态图循环配置，当前主流程不会自动执行这些回路。",
                value=_get_nested(raw_config, ["graph", "revision_loops"]),
            ),
            "validation.run_claim_citation_validator": _build_diagnostic_item(
                title="validation.run_claim_citation_validator",
                reason="这类开关当前主要用于离线校验链路说明，默认保持只读。",
                value=_get_nested(raw_config, ["validation", "run_claim_citation_validator"]),
            ),
            "validation.run_reference_consistency_validator": _build_diagnostic_item(
                title="validation.run_reference_consistency_validator",
                reason="这类开关当前主要用于离线校验链路说明，默认保持只读。",
                value=_get_nested(raw_config, ["validation", "run_reference_consistency_validator"]),
            ),
            "outputs": _build_diagnostic_item(
                title="outputs",
                reason="outputs 定义运行产物路径，当前保留为只读，避免误改后影响既有目录契约。",
                value=raw_config.get("outputs"),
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


def _string_or_none(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _get_nested(data: dict[str, Any], path: list[str]) -> Any:
    current: Any = data
    for key in path:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


def _build_diagnostic_item(*, title: str, reason: str, value: Any) -> dict[str, Any]:
    return {
        "title": title,
        "reason": reason,
        "value": value,
    }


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
        _update_allowed_keys(
            merged["runtime"]["llm"],
            runtime_updates["llm"],
            {"model", "base_url", "api_key_env"},
        )

    if isinstance(effective.get("input"), dict):
        merged.setdefault("input", {})
        _update_allowed_keys(
            merged["input"],
            effective["input"],
            {"topic_id", "papers_file", "use_highlights", "highlight_field"},
        )

    experiment_updates = effective.get("experiment")
    if isinstance(experiment_updates, dict) and isinstance(experiment_updates.get("highlight_strategy"), dict):
        merged.setdefault("experiment", {})
        merged["experiment"].setdefault("highlight_strategy", {})
        _update_allowed_keys(
            merged["experiment"]["highlight_strategy"],
            experiment_updates["highlight_strategy"],
            {"representation", "injection_mode"},
        )

    validation_updates = effective.get("validation")
    if isinstance(validation_updates, dict) and isinstance(validation_updates.get("thresholds"), dict):
        merged.setdefault("validation", {})
        merged["validation"].setdefault("thresholds", {})
        _update_allowed_keys(
            merged["validation"]["thresholds"],
            validation_updates["thresholds"],
            {"min_claim_level_citation_coverage", "max_unsupported_claim_rate"},
        )

    _synchronize_derived_strategy_id(merged)
    return merged


def _synchronize_derived_strategy_id(config: dict[str, Any]) -> None:
    experiment = config.setdefault("experiment", {})
    if not isinstance(experiment, dict):
        return
    highlight_strategy = experiment.setdefault("highlight_strategy", {})
    if not isinstance(highlight_strategy, dict):
        return

    strategy_id = derive_strategy_id(
        _string_or_none(highlight_strategy.get("representation")),
        _string_or_none(highlight_strategy.get("injection_mode")),
    )
    if strategy_id is not None:
        # strategy_id 是派生字段，保存前统一回写，避免 representation 与注入方式改动后出现陈旧值。
        highlight_strategy["strategy_id"] = strategy_id


def _update_allowed_keys(target: dict[str, Any], updates: dict[str, Any], allowed_keys: set[str]) -> None:
    for key in allowed_keys:
        if key in updates:
            target[key] = updates[key]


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
