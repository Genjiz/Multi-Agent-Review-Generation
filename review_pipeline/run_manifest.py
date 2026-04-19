from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from review_pipeline.artifacts import save_json


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _safe_read_bytes(path: Path) -> bytes | None:
    if not path.exists() or not path.is_file():
        return None
    return path.read_bytes()


def _project_root_from_config(config_path: Path) -> Path:
    return config_path.resolve().parent.parent


def resolve_project_path(path_str: str, config_path: Path) -> Path:
    path = Path(path_str)
    if path.is_absolute():
        return path.resolve()
    return (_project_root_from_config(config_path) / path).resolve()


def collect_prompt_hashes(
    config: dict[str, Any],
    config_path: Path,
) -> tuple[dict[str, str | None], str]:
    agents = config.get("agents", {}) if isinstance(config, dict) else {}
    if not isinstance(agents, dict):
        agents = {}

    prompt_file_hashes: dict[str, str | None] = {}
    aggregate_items: list[str] = []
    for agent_name in sorted(agents.keys()):
        binding = agents.get(agent_name)
        if not isinstance(binding, dict) or not binding.get("prompt"):
            continue

        prompt_path = resolve_project_path(str(binding["prompt"]), config_path)
        prompt_bytes = _safe_read_bytes(prompt_path)
        if prompt_bytes is None:
            prompt_file_hashes[agent_name] = None
            aggregate_items.append(f"{agent_name}:{binding['prompt']}:MISSING")
            continue

        prompt_hash = _sha256_bytes(prompt_bytes)
        prompt_file_hashes[agent_name] = prompt_hash
        aggregate_items.append(f"{agent_name}:{prompt_hash}")

    aggregate_prompt_hash = _sha256_bytes("|".join(aggregate_items).encode("utf-8"))
    return prompt_file_hashes, aggregate_prompt_hash


def default_run_manifest_path(config: dict[str, Any], config_path: Path) -> Path:
    paths = config.get("paths", {}) if isinstance(config, dict) else {}
    project = config.get("project", {}) if isinstance(config, dict) else {}
    run_root = str(paths.get("run_root", "runs"))
    run_id = str(project.get("run_id", "run"))
    return resolve_project_path(f"{run_root}/{run_id}/manifest.json", config_path)


def build_run_manifest(
    *,
    raw_config: dict[str, Any],
    resolved_config: dict[str, Any],
    config_path: Path,
    output_path: Path,
) -> dict[str, Any]:
    config_text = config_path.read_text(encoding="utf-8")
    prompt_file_hashes, prompt_hash = collect_prompt_hashes(config=raw_config, config_path=config_path)

    project = raw_config.get("project", {}) if isinstance(raw_config, dict) else {}
    runtime = resolved_config.get("runtime", {}) if isinstance(resolved_config, dict) else {}
    llm = runtime.get("llm", {}) if isinstance(runtime, dict) else {}
    experiment = resolved_config.get("experiment", {}) if isinstance(resolved_config, dict) else {}
    highlight_strategy = experiment.get("highlight_strategy", {}) if isinstance(experiment, dict) else {}
    outputs = resolved_config.get("outputs", {}) if isinstance(resolved_config, dict) else {}

    # 先解析目标路径，确保调用方传入的是可归一化的 manifest 落盘位置。
    output_path.resolve()

    return {
        "manifest_version": 1,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_config": str(config_path.resolve()).replace("\\", "/"),
        "project": {
            "name": project.get("name"),
            "run_id": project.get("run_id"),
        },
        "runtime": {
            "orchestrator": runtime.get("orchestrator"),
            "llm": {
                "adapter": llm.get("adapter"),
                "provider": llm.get("provider"),
                "profile": llm.get("profile"),
                "model": llm.get("model"),
                "base_url": llm.get("base_url"),
                "temperature": llm.get("temperature"),
                "max_tokens": llm.get("max_tokens"),
                "stream": llm.get("stream"),
                "stream_print": llm.get("stream_print"),
                "extra_body": llm.get("extra_body"),
            },
        },
        "experiment": {
            "highlight_strategy": {
                "strategy_id": highlight_strategy.get("strategy_id"),
                "representation": highlight_strategy.get("representation"),
                "source": highlight_strategy.get("source"),
                "injection_mode": highlight_strategy.get("injection_mode"),
                "notes": highlight_strategy.get("notes"),
            }
        },
        "outputs": {
            "final_review_file": outputs.get("final_review_file"),
            "claim_citation_file": outputs.get("claim_citation_file"),
            "reference_registry_file": outputs.get("reference_registry_file"),
            "audit_summary_file": outputs.get("audit_summary_file"),
            "planner_outline_file": outputs.get("planner_outline_file"),
            "comparison_matrix_file": outputs.get("comparison_matrix_file"),
            "section_draft_file": outputs.get("section_draft_file"),
            "intro_conclusion_draft_file": outputs.get("intro_conclusion_draft_file"),
            "review_structured_draft_file": outputs.get("review_structured_draft_file"),
            "review_editor_draft_file": outputs.get("review_editor_draft_file"),
            "auditor_report_file": outputs.get("auditor_report_file"),
        },
        "hashes": {
            "config_hash": _sha256_bytes(config_text.encode("utf-8")),
            "prompt_hash": prompt_hash,
            "prompt_file_hashes": prompt_file_hashes,
        },
    }


def write_run_manifest(
    *,
    raw_config: dict[str, Any],
    resolved_config: dict[str, Any],
    config_path: Path,
    output_path: Path,
) -> dict[str, Any]:
    manifest = build_run_manifest(
        raw_config=raw_config,
        resolved_config=resolved_config,
        config_path=config_path,
        output_path=output_path,
    )
    save_json(output_path.resolve(), manifest)
    return manifest
