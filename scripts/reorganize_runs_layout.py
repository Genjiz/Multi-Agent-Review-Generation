"""一次性整理 runs 目录结构到 topic-scoped 新布局。"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from typing import Any


FORMAL_MULTI_AGENT_PREFIX = "exp__"
FORMAL_SINGLE_AGENT_PREFIX = "exp__"
ARCHIVE_PREFIX = "dev_"
ARCHIVE_SUFFIX = "_live"
ROOT_SUMMARY_FILES = (
    "experiment_run_registry.csv",
    "judge_absolute_scores.csv",
    "judge_absolute_scores.json",
    "llm_expert_simulation_scores.csv",
    "llm_expert_simulation_scores.json",
)
ROOT_LOG_PATTERNS = (
    "generation_matrix_*.log",
    "judge_matrix_*.log",
    "expert_simulation_*.log",
)
RECOVERY_FILE_PATTERNS = (
    "live_resume*.ps1",
    "live_resume*.log",
    "resume_recovery*.log",
)
TEMP_DIR_NAMES = (
    "_mock",
    "tmp_artifacts",
    "_tmp_tests",
    "_tmp_schema_runtime",
    "_tmp_manifest_tests",
)


def _normalize_path(path: Path) -> Path:
    return Path(path).resolve()


def _ensure_within(root: Path, target: Path) -> Path:
    resolved_root = _normalize_path(root)
    resolved_target = _normalize_path(target)
    try:
        resolved_target.relative_to(resolved_root)
    except ValueError as exc:
        raise ValueError(f"Refusing to operate outside runs root: {resolved_target}") from exc
    return resolved_target


def _repo_root(default_repo_root: Path | None = None) -> Path:
    if default_repo_root is not None:
        return _normalize_path(default_repo_root)
    return Path(__file__).resolve().parents[1]


def _runs_root(repo_root: Path) -> Path:
    return (_normalize_path(repo_root) / "runs").resolve()


def _topic_root(runs_root: Path, topic_id: str) -> Path:
    return (runs_root / "topics" / topic_id).resolve()


def _topic_multi_agent_root(runs_root: Path, topic_id: str) -> Path:
    return (_topic_root(runs_root, topic_id) / "multi_agent").resolve()


def _topic_single_agent_root(runs_root: Path, topic_id: str) -> Path:
    return (_topic_root(runs_root, topic_id) / "single_agent").resolve()


def _topic_logs_root(runs_root: Path, topic_id: str) -> Path:
    return (_topic_root(runs_root, topic_id) / "summaries" / "logs").resolve()


def _archive_root(runs_root: Path) -> Path:
    return (runs_root / "archive").resolve()


def _tmp_root(runs_root: Path) -> Path:
    return (runs_root / "tmp").resolve()


def _tmp_bucket(runs_root: Path, bucket_name: str) -> Path:
    return (_tmp_root(runs_root) / bucket_name).resolve()


def _iter_formal_multi_agent_dirs(runs_root: Path) -> list[Path]:
    directories: list[Path] = []
    for child in runs_root.iterdir():
        if not child.is_dir():
            continue
        if child.name in {"topics", "archive", "tmp", "single_agent", "aggregated"}:
            continue
        if child.name.startswith(FORMAL_MULTI_AGENT_PREFIX) and "__ma_" in child.name:
            directories.append(child)
    return sorted(directories)


def _iter_formal_single_agent_dirs(runs_root: Path) -> list[Path]:
    directories: list[Path] = []
    single_agent_root = runs_root / "single_agent"
    if not single_agent_root.exists():
        return directories
    for child in single_agent_root.iterdir():
        if not child.is_dir():
            continue
        if child.name.startswith(FORMAL_SINGLE_AGENT_PREFIX) and "__sa_" in child.name and not child.name.endswith("__mock"):
            directories.append(child)
    return sorted(directories)


def _iter_archive_candidates(runs_root: Path) -> list[Path]:
    candidates: list[Path] = []
    single_agent_root = runs_root / "single_agent"
    for child in runs_root.iterdir():
        if child.is_dir() and child.name.startswith(ARCHIVE_PREFIX) and child.name.endswith(ARCHIVE_SUFFIX):
            candidates.append(child)
    if single_agent_root.exists():
        for child in single_agent_root.iterdir():
            if child.is_dir() and child.name.startswith(ARCHIVE_PREFIX) and child.name.endswith(ARCHIVE_SUFFIX):
                candidates.append(child)
    return sorted(candidates)


def _move_path(source: Path, target: Path, runs_root: Path) -> bool:
    if not source.exists():
        return False
    _ensure_within(runs_root, source)
    _ensure_within(runs_root, target)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError(f"Target already exists: {target}")
    shutil.move(str(source), str(target))
    return True


def _remove_path(target: Path, runs_root: Path) -> bool:
    if not target.exists():
        return False
    _ensure_within(runs_root, target)
    if target.is_dir():
        shutil.rmtree(target)
    else:
        target.unlink()
    return True


def _safe_remove_path(
    target: Path,
    runs_root: Path,
    *,
    cleanup_failures: list[str],
    label: str,
    rehome_blocked_paths: list[str] | None = None,
) -> bool:
    try:
        return _remove_path(target, runs_root)
    except OSError:
        if rehome_blocked_paths is not None and target.exists() and target.parent == runs_root:
            blocked_name = f"blocked__{target.name.lstrip('_')}"
            blocked_target = _tmp_root(runs_root) / blocked_name
            try:
                if blocked_target.exists():
                    _remove_path(blocked_target, runs_root)
                _move_path(target, blocked_target, runs_root)
                rehome_blocked_paths.append(label)
                return False
            except OSError:
                pass
        cleanup_failures.append(label)
        return False


def _replace_path_tokens(value: Any, replacements: list[tuple[str, str]]) -> Any:
    if isinstance(value, str):
        normalized = value.replace("\\", "/")
        for old_prefix, new_prefix in replacements:
            if normalized.startswith(old_prefix):
                return f"{new_prefix}{normalized[len(old_prefix):]}"
        return normalized
    if isinstance(value, list):
        return [_replace_path_tokens(item, replacements) for item in value]
    if isinstance(value, dict):
        return {key: _replace_path_tokens(item, replacements) for key, item in value.items()}
    return value


def _rewrite_run_index_paths(repo_root: Path, old_dir: Path, new_dir: Path) -> None:
    run_index_path = new_dir / "run_index.json"
    if not run_index_path.exists():
        return

    payload = json.loads(run_index_path.read_text(encoding="utf-8"))
    old_abs = _normalize_path(old_dir).as_posix()
    new_abs = _normalize_path(new_dir).as_posix()
    replacements = [(old_abs, new_abs)]
    try:
        old_rel = _normalize_path(old_dir).relative_to(_normalize_path(repo_root)).as_posix()
        new_rel = _normalize_path(new_dir).relative_to(_normalize_path(repo_root)).as_posix()
        replacements.append((old_rel, new_rel))
    except ValueError:
        pass

    rewritten = _replace_path_tokens(payload, replacements)
    run_index_path.write_text(
        json.dumps(rewritten, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _cleanup_legacy_evaluation_dirs(runs_root: Path, cleanup_failures: list[str]) -> list[str]:
    removed: list[str] = []
    for evaluation_dir in sorted(runs_root.glob("**/evaluation/*")):
        if not evaluation_dir.is_dir():
            continue
        if evaluation_dir.name.endswith("_absolute") or evaluation_dir.name.endswith("_expert_simulation"):
            label = str(evaluation_dir.relative_to(runs_root)).replace("\\", "/")
            if _safe_remove_path(evaluation_dir, runs_root, cleanup_failures=cleanup_failures, label=label):
                removed.append(label)

    for evaluation_root in sorted(runs_root.glob("**/evaluation"), reverse=True):
        if evaluation_root.is_dir() and not any(evaluation_root.iterdir()):
            label = str(evaluation_root.relative_to(runs_root)).replace("\\", "/")
            _safe_remove_path(evaluation_root, runs_root, cleanup_failures=cleanup_failures, label=label)
    return removed


def _cleanup_root_summaries(runs_root: Path, cleanup_failures: list[str]) -> list[str]:
    removed: list[str] = []
    for file_name in ROOT_SUMMARY_FILES:
        target = runs_root / file_name
        if _safe_remove_path(target, runs_root, cleanup_failures=cleanup_failures, label=file_name):
            removed.append(file_name)
    if _safe_remove_path(runs_root / "aggregated", runs_root, cleanup_failures=cleanup_failures, label="aggregated"):
        removed.append("aggregated")
    return removed


def _cleanup_temp_paths(
    runs_root: Path,
    cleanup_failures: list[str],
    rehome_blocked_paths: list[str],
) -> list[str]:
    removed: list[str] = []
    for dir_name in TEMP_DIR_NAMES:
        target = runs_root / dir_name
        if _safe_remove_path(
            target,
            runs_root,
            cleanup_failures=cleanup_failures,
            label=dir_name,
            rehome_blocked_paths=rehome_blocked_paths,
        ):
            removed.append(dir_name)

    for target in (
        _tmp_bucket(runs_root, "mock"),
        _tmp_bucket(runs_root, "tests"),
        _tmp_bucket(runs_root, "schema_runtime"),
    ):
        label = str(target.relative_to(runs_root)).replace("\\", "/")
        if _safe_remove_path(target, runs_root, cleanup_failures=cleanup_failures, label=label):
            removed.append(label)

    single_agent_root = runs_root / "single_agent"
    if single_agent_root.exists():
        for child in sorted(single_agent_root.iterdir()):
            if child.is_dir() and child.name.endswith("__mock"):
                label = str(child.relative_to(runs_root)).replace("\\", "/")
                if _safe_remove_path(child, runs_root, cleanup_failures=cleanup_failures, label=label):
                    removed.append(label)
    return removed


def _move_root_logs(runs_root: Path, topic_id: str) -> list[str]:
    moved: list[str] = []
    logs_root = _topic_logs_root(runs_root, topic_id)
    logs_root.mkdir(parents=True, exist_ok=True)
    for pattern in ROOT_LOG_PATTERNS:
        for source in sorted(runs_root.glob(pattern)):
            target = logs_root / source.name
            if _move_path(source, target, runs_root):
                moved.append(source.name)
    return moved


def _move_recovery_files(runs_root: Path) -> list[str]:
    moved: list[str] = []
    recovery_root = _tmp_bucket(runs_root, "recovery")
    recovery_root.mkdir(parents=True, exist_ok=True)
    for pattern in RECOVERY_FILE_PATTERNS:
        for source in sorted(runs_root.glob(pattern)):
            target = recovery_root / source.name
            if _move_path(source, target, runs_root):
                moved.append(source.name)

    workbench_dir = runs_root / "_workbench"
    if workbench_dir.exists():
        target = _tmp_bucket(runs_root, "workbench")
        if target.exists():
            shutil.rmtree(target)
        if _move_path(workbench_dir, target, runs_root):
            moved.append("_workbench")
    return moved


def _remove_empty_single_agent_root(runs_root: Path) -> None:
    single_agent_root = runs_root / "single_agent"
    if single_agent_root.exists() and not any(single_agent_root.iterdir()):
        _remove_path(single_agent_root, runs_root)


def reorganize_runs_layout(*, repo_root: Path | None = None, topic_id: str = "topic_001") -> dict[str, Any]:
    """执行一次性 runs 目录迁移与清理。"""
    resolved_repo_root = _repo_root(repo_root)
    runs_root = _runs_root(resolved_repo_root)
    runs_root.mkdir(parents=True, exist_ok=True)
    _topic_multi_agent_root(runs_root, topic_id).mkdir(parents=True, exist_ok=True)
    _topic_single_agent_root(runs_root, topic_id).mkdir(parents=True, exist_ok=True)
    _topic_logs_root(runs_root, topic_id).mkdir(parents=True, exist_ok=True)
    _archive_root(runs_root).mkdir(parents=True, exist_ok=True)
    _tmp_root(runs_root).mkdir(parents=True, exist_ok=True)

    cleanup_failures: list[str] = []
    rehome_blocked_paths: list[str] = []
    moved_multi_agent_runs: list[str] = []
    for source in _iter_formal_multi_agent_dirs(runs_root):
        target = _topic_multi_agent_root(runs_root, topic_id) / source.name
        if _move_path(source, target, runs_root):
            _rewrite_run_index_paths(resolved_repo_root, source, target)
            moved_multi_agent_runs.append(source.name)

    moved_single_agent_runs: list[str] = []
    for source in _iter_formal_single_agent_dirs(runs_root):
        target = _topic_single_agent_root(runs_root, topic_id) / source.name
        if _move_path(source, target, runs_root):
            _rewrite_run_index_paths(resolved_repo_root, source, target)
            moved_single_agent_runs.append(source.name)

    archived_runs: list[str] = []
    for source in _iter_archive_candidates(runs_root):
        target = _archive_root(runs_root) / source.name
        if _move_path(source, target, runs_root):
            archived_runs.append(source.name)

    moved_logs = _move_root_logs(runs_root, topic_id)
    moved_recovery = _move_recovery_files(runs_root)
    removed_evaluation_dirs = _cleanup_legacy_evaluation_dirs(runs_root, cleanup_failures)
    removed_root_summaries = _cleanup_root_summaries(runs_root, cleanup_failures)
    removed_temp_paths = _cleanup_temp_paths(runs_root, cleanup_failures, rehome_blocked_paths)
    _remove_empty_single_agent_root(runs_root)

    return {
        "topic_id": topic_id,
        "runs_root": runs_root.as_posix(),
        "moved_multi_agent_runs": moved_multi_agent_runs,
        "moved_single_agent_runs": moved_single_agent_runs,
        "archived_runs": archived_runs,
        "moved_logs": moved_logs,
        "moved_recovery": moved_recovery,
        "removed_evaluation_dirs": removed_evaluation_dirs,
        "removed_root_summaries": removed_root_summaries,
        "removed_temp_paths": removed_temp_paths,
        "cleanup_failures": cleanup_failures,
        "rehome_blocked_paths": rehome_blocked_paths,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Reorganize legacy runs layout into topic scoped structure")
    parser.add_argument("--topic-id", default="topic_001")
    parser.add_argument("--repo-root", type=Path, default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> dict[str, Any]:
    args = parse_args(argv)
    result = reorganize_runs_layout(
        repo_root=args.repo_root,
        topic_id=str(args.topic_id),
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


if __name__ == "__main__":
    main()
