"""Freeze run.yaml into an immutable manifest for reproducibility.

This script intentionally avoids non-stdlib dependencies.
It supports the current project run.yaml style (nested mappings, inline lists,
and dashed string lists).
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _parse_scalar(token: str) -> Any:
    token = token.strip()
    if token in {"true", "True"}:
        return True
    if token in {"false", "False"}:
        return False
    if token in {"null", "None", "~"}:
        return None
    if token.startswith("[") and token.endswith("]"):
        inner = token[1:-1].strip()
        if not inner:
            return []
        parts = [p.strip() for p in inner.split(",")]
        return [_parse_scalar(p) for p in parts]
    if (
        (token.startswith('"') and token.endswith('"'))
        or (token.startswith("'") and token.endswith("'"))
    ):
        return token[1:-1]
    try:
        return int(token)
    except ValueError:
        pass
    try:
        return float(token)
    except ValueError:
        pass
    return token


def _next_non_empty(lines: list[str], start: int) -> tuple[int, str] | None:
    for idx in range(start, len(lines)):
        raw = lines[idx]
        if raw.strip():
            return idx, raw
    return None


def parse_simple_yaml(text: str) -> dict[str, Any]:
    """Parse a restricted subset of YAML used in this project."""
    lines = text.splitlines()
    root: dict[str, Any] = {}
    # stack items: (indent, container)
    stack: list[tuple[int, Any]] = [(-1, root)]

    for i, raw in enumerate(lines):
        if not raw.strip():
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()

        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]

        if stripped.startswith("- "):
            if not isinstance(parent, list):
                raise ValueError(f"Line {i + 1}: list item under non-list container")
            parent.append(_parse_scalar(stripped[2:].strip()))
            continue

        if ":" not in stripped:
            raise ValueError(f"Line {i + 1}: invalid mapping line: {stripped}")
        key, value = stripped.split(":", 1)
        key = key.strip()
        value = value.strip()

        if value:
            if not isinstance(parent, dict):
                raise ValueError(f"Line {i + 1}: key-value under non-dict container")
            parent[key] = _parse_scalar(value)
            continue

        # value is nested container; infer dict/list by next non-empty line
        lookahead = _next_non_empty(lines, i + 1)
        child: Any = {}
        if lookahead is not None:
            _, next_raw = lookahead
            next_indent = len(next_raw) - len(next_raw.lstrip(" "))
            next_stripped = next_raw.strip()
            if next_indent > indent and next_stripped.startswith("- "):
                child = []
        if not isinstance(parent, dict):
            raise ValueError(f"Line {i + 1}: nested key under non-dict container")
        parent[key] = child
        stack.append((indent, child))

    return root


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _safe_read_bytes(path: Path) -> bytes | None:
    if not path.exists() or not path.is_file():
        return None
    return path.read_bytes()


def _resolve_path(path_str: str, config_path: Path) -> Path:
    p = Path(path_str)
    return p if p.is_absolute() else (config_path.parent.parent / p).resolve()


def _collect_prompt_hashes(config: dict[str, Any], config_path: Path) -> tuple[dict[str, str | None], str]:
    prompts = ((config.get("paths") or {}).get("prompts") or {}) if isinstance(config, dict) else {}
    if not isinstance(prompts, dict):
        prompts = {}

    per_file: dict[str, str | None] = {}
    aggregate_items: list[str] = []
    for key in sorted(prompts.keys()):
        rel_path = str(prompts[key])
        abs_path = _resolve_path(rel_path, config_path)
        content = _safe_read_bytes(abs_path)
        if content is None:
            per_file[key] = None
            aggregate_items.append(f"{key}:{rel_path}:MISSING")
        else:
            h = _sha256_bytes(content)
            per_file[key] = h
            aggregate_items.append(f"{key}:{h}")

    prompt_hash = _sha256_bytes("|".join(aggregate_items).encode("utf-8"))
    return per_file, prompt_hash


def _build_manifest(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    raw_text = config_path.read_text(encoding="utf-8")
    config_hash = _sha256_bytes(raw_text.encode("utf-8"))
    prompt_file_hashes, prompt_hash = _collect_prompt_hashes(config, config_path)

    project = config.get("project", {}) if isinstance(config, dict) else {}
    runtime = config.get("runtime", {}) if isinstance(config, dict) else {}
    llm = runtime.get("llm", {}) if isinstance(runtime, dict) else {}
    experiment = config.get("experiment", {}) if isinstance(config, dict) else {}
    highlight_strategy = (
        experiment.get("highlight_strategy", {}) if isinstance(experiment, dict) else {}
    )
    outputs = config.get("outputs", {}) if isinstance(config, dict) else {}

    return {
        "manifest_version": 1,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_config": str(config_path).replace("\\", "/"),
        "project": {
            "name": project.get("name"),
            "run_id": project.get("run_id"),
        },
        "runtime": {
            "orchestrator": runtime.get("orchestrator"),
            "llm": {
                "adapter": llm.get("adapter"),
                "provider": llm.get("provider"),
                "model": llm.get("model"),
                "base_url": llm.get("base_url"),
                "temperature": llm.get("temperature"),
                "max_tokens": llm.get("max_tokens"),
                "stream": llm.get("stream"),
                "stream_print": llm.get("stream_print"),
                "extra_body": llm.get("extra_body"),
            },
            "seeds": runtime.get("seeds", []),
        },
        "experiment": {
            "highlight_strategy": {
                "strategy_id": highlight_strategy.get("strategy_id"),
                "representation": highlight_strategy.get("representation"),
                "source": highlight_strategy.get("source"),
                "injection_mode": highlight_strategy.get("injection_mode"),
                "planner_view": highlight_strategy.get("planner_view"),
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
            "auditor_report_file": outputs.get("auditor_report_file"),
        },
        "hashes": {
            "config_hash": config_hash,
            "prompt_hash": prompt_hash,
            "prompt_file_hashes": prompt_file_hashes,
        },
    }


def _default_output_path(config: dict[str, Any], config_path: Path) -> Path:
    paths = config.get("paths", {}) if isinstance(config, dict) else {}
    project = config.get("project", {}) if isinstance(config, dict) else {}
    run_root = paths.get("run_root", "runs")
    run_id = project.get("run_id", "run")
    return _resolve_path(f"{run_root}/{run_id}/manifest.json", config_path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Freeze run config into a manifest")
    parser.add_argument(
        "--run-config",
        default="configs/run.yaml",
        help="Path to run.yaml",
    )
    parser.add_argument(
        "--output-manifest",
        default=None,
        help="Path to output manifest.json (default: <run_root>/<run_id>/manifest.json)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config_path = Path(args.run_config).resolve()
    if not config_path.exists():
        raise FileNotFoundError(f"run config not found: {config_path}")

    config_text = config_path.read_text(encoding="utf-8")
    config = parse_simple_yaml(config_text)
    manifest = _build_manifest(config=config, config_path=config_path)

    out_path = Path(args.output_manifest).resolve() if args.output_manifest else _default_output_path(
        config, config_path
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        f"Done. output={out_path}, "
        f"config_hash={manifest['hashes']['config_hash'][:12]}..., "
        f"prompt_hash={manifest['hashes']['prompt_hash'][:12]}..."
    )


if __name__ == "__main__":
    main()
