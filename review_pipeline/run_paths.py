"""runs 目录重构后的统一路径规划入口。"""

from __future__ import annotations

from pathlib import Path


def _resolve_project_root(project_root: Path) -> Path:
    return Path(project_root).resolve()


def _normalize_token(value: str, *, field_name: str) -> str:
    token = str(value).strip()
    if not token:
        raise ValueError(f"{field_name} must not be empty")
    return token


def _append_mock_suffix(run_id: str) -> str:
    normalized_run_id = _normalize_token(run_id, field_name="run_id")
    if normalized_run_id.endswith("__mock"):
        return normalized_run_id
    return f"{normalized_run_id}__mock"


def resolve_runs_root(project_root: Path) -> Path:
    """返回仓库 runs 根目录。"""
    return (_resolve_project_root(project_root) / "runs").resolve()


def resolve_experiment_runs_root(project_root: Path, use_mock: bool) -> Path:
    """返回某次批处理应使用的 runs 根目录。"""
    if use_mock:
        return resolve_tmp_dir(project_root, "mock")
    return resolve_runs_root(project_root)


def resolve_topic_root_from_runs_root(runs_root: Path, topic_id: str) -> Path:
    """基于任意 runs 根目录返回某个 topic 的正式结果根目录。"""
    return (Path(runs_root).resolve() / "topics" / _normalize_token(topic_id, field_name="topic_id")).resolve()


def resolve_topic_root(project_root: Path, topic_id: str) -> Path:
    """返回某个 topic 的正式结果根目录。"""
    return resolve_topic_root_from_runs_root(resolve_runs_root(project_root), topic_id)


def resolve_archive_dir(project_root: Path) -> Path:
    """返回 runs/archive 目录。"""
    return (resolve_runs_root(project_root) / "archive").resolve()


def resolve_tmp_dir(project_root: Path, bucket_name: str) -> Path:
    """返回 runs/tmp 下的指定临时桶目录。"""
    return (resolve_runs_root(project_root) / "tmp" / _normalize_token(bucket_name, field_name="bucket_name")).resolve()


def resolve_multi_agent_run_dir(
    *,
    project_root: Path,
    topic_id: str,
    run_id: str,
    use_mock: bool,
) -> Path:
    """解析多智能体运行目录。

    中文说明：该模块是 runs 重构后唯一允许集中拼接目录结构的入口。
    正式结果进入 runs/topics/<topic_id>/multi_agent；
    mock 结果进入 runs/tmp/mock/topics/<topic_id>/multi_agent。
    """
    topic_token = _normalize_token(topic_id, field_name="topic_id")
    run_token = _append_mock_suffix(run_id) if use_mock else _normalize_token(run_id, field_name="run_id")
    if use_mock:
        return (resolve_tmp_dir(project_root, "mock") / "topics" / topic_token / "multi_agent" / run_token).resolve()
    return (resolve_topic_root(project_root, topic_token) / "multi_agent" / run_token).resolve()


def resolve_single_agent_run_dir(
    *,
    project_root: Path,
    topic_id: str,
    run_id: str,
    representation: str,
    use_mock: bool,
) -> Path:
    """解析单智能体运行目录。"""
    topic_token = _normalize_token(topic_id, field_name="topic_id")
    representation_token = _normalize_token(representation, field_name="representation").lower()
    run_token = f"{_normalize_token(run_id, field_name='run_id')}__{representation_token}"
    if use_mock:
        run_token = _append_mock_suffix(run_token)
        return (resolve_tmp_dir(project_root, "mock") / "topics" / topic_token / "single_agent" / run_token).resolve()
    return (resolve_topic_root(project_root, topic_token) / "single_agent" / run_token).resolve()


def resolve_topic_summaries_dir(project_root: Path, topic_id: str) -> Path:
    """返回 topic 级 summaries 目录。"""
    return resolve_topic_summaries_dir_from_runs_root(resolve_runs_root(project_root), topic_id)


def resolve_topic_summaries_dir_from_runs_root(runs_root: Path, topic_id: str) -> Path:
    """基于任意 runs 根目录返回 topic 级 summaries 目录。"""
    return (resolve_topic_root_from_runs_root(runs_root, topic_id) / "summaries").resolve()


def resolve_topic_logs_dir(project_root: Path, topic_id: str) -> Path:
    """返回 topic summaries 下的 logs 目录。"""
    return resolve_topic_logs_dir_from_runs_root(resolve_runs_root(project_root), topic_id)


def resolve_topic_logs_dir_from_runs_root(runs_root: Path, topic_id: str) -> Path:
    """基于任意 runs 根目录返回 topic summaries 下的 logs 目录。"""
    return (resolve_topic_summaries_dir_from_runs_root(runs_root, topic_id) / "logs").resolve()


def resolve_topic_summary_file(project_root: Path, topic_id: str, summary_name: str) -> Path:
    """返回 topic summaries 下的具体汇总文件路径。"""
    return resolve_topic_summary_file_from_runs_root(resolve_runs_root(project_root), topic_id, summary_name)


def resolve_topic_summary_file_from_runs_root(runs_root: Path, topic_id: str, summary_name: str) -> Path:
    """基于任意 runs 根目录返回 topic summaries 下的具体汇总文件路径。"""
    return (
        resolve_topic_summaries_dir_from_runs_root(runs_root, topic_id)
        / _normalize_token(summary_name, field_name="summary_name")
    ).resolve()


def infer_runs_root_from_summary_path(summary_path: Path, topic_id: str) -> Path:
    """从 summary 文件路径反推 runs 根目录。

    兼容两种输入：
    1. 新路径：runs/topics/<topic_id>/summaries/<file>
    2. 旧路径：runs/<file>
    """
    resolved_path = Path(summary_path).resolve()
    topic_token = _normalize_token(topic_id, field_name="topic_id")
    summaries_dir = resolved_path.parent
    if (
        summaries_dir.name == "summaries"
        and summaries_dir.parent.name == topic_token
        and summaries_dir.parent.parent.name == "topics"
    ):
        return summaries_dir.parent.parent.parent.resolve()
    return summaries_dir.resolve()
