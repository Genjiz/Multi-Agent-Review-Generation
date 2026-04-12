from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable


@dataclass(frozen=True)
class TaskParameterSpec:
    name: str
    label: str
    required: bool = False
    default: Any = None
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "label": self.label,
            "required": self.required,
            "default": self.default,
            "description": self.description,
        }


@dataclass(frozen=True)
class TaskSpec:
    id: str
    title: str
    group: str
    description: str
    command: list[str] | None = None
    cwd: Path | None = None
    parameters: tuple[TaskParameterSpec, ...] = field(default_factory=tuple)
    command_builder: Callable[[dict[str, Any]], list[str]] | None = None

    def build_command(self, params: dict[str, Any] | None = None) -> list[str]:
        normalized_params = params or {}
        if self.command_builder is not None:
            return self.command_builder(normalized_params)
        return list(self.command or [])

    def preview_command(self, params: dict[str, Any] | None = None) -> str:
        return subprocess.list2cmdline(self.build_command(params))

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "group": self.group,
            "description": self.description,
            "cwd": str(self.cwd).replace("\\", "/") if self.cwd else None,
            "parameters": [item.to_dict() for item in self.parameters],
        }


@dataclass(frozen=True)
class TaskCatalog:
    tasks: dict[str, TaskSpec]

    def ids(self) -> list[str]:
        return list(self.tasks.keys())

    def get(self, task_id: str) -> TaskSpec:
        if task_id not in self.tasks:
            raise KeyError(f"Unknown task_id: {task_id}")
        return self.tasks[task_id]

    def to_dict(self) -> dict[str, Any]:
        return {"tasks": [task.to_dict() for task in self.tasks.values()]}


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _build_pipeline_run_command(params: dict[str, Any]) -> list[str]:
    run_config = str(params.get("run_config") or "configs/run.yaml")
    command = [
        "conda",
        "run",
        "--no-capture-output",
        "-n",
        "mac_auto_review",
        "python",
        "-m",
        "review_pipeline",
        "--run-config",
        run_config,
    ]
    if bool(params.get("mock")):
        command.append("--mock")
    return command


def _build_highlight_command(params: dict[str, Any]) -> list[str]:
    return [
        "conda",
        "run",
        "-n",
        "mac_auto_review",
        "python",
        "scripts/build_highlight_representation.py",
        "--topic-id",
        str(params.get("topic_id") or "topic_001"),
        "--papers-file",
        str(params.get("papers_file") or "data/topics/topic_001/papers.jsonl"),
        "--output-dir",
        str(params.get("output_dir") or "data/topics/topic_001/highlight_representations"),
    ]


def _build_freeze_config_command(params: dict[str, Any]) -> list[str]:
    return [
        "conda",
        "run",
        "-n",
        "mac_auto_review",
        "python",
        "scripts/freeze_config.py",
        "--run-config",
        str(params.get("run_config") or "configs/run.yaml"),
    ]


def build_task_catalog() -> TaskCatalog:
    repo_root = _repo_root()
    tasks = {
        "pipeline_run": TaskSpec(
            id="pipeline_run",
            title="主流程运行",
            group="strong_entry",
            description="执行当前 review_pipeline 主流程。",
            cwd=repo_root,
            parameters=(
                TaskParameterSpec("run_config", "run_config", required=True, default="configs/run.yaml"),
                TaskParameterSpec("mock", "mock", required=False, default=False),
            ),
            command_builder=_build_pipeline_run_command,
        ),
        "highlight_build": TaskSpec(
            id="highlight_build",
            title="构建高亮工件",
            group="strong_entry",
            description="构建 topic 的 highlight representation 工件。",
            cwd=repo_root,
            parameters=(
                TaskParameterSpec("topic_id", "topic_id", required=True, default="topic_001"),
                TaskParameterSpec("papers_file", "papers_file", required=True, default="data/topics/topic_001/papers.jsonl"),
                TaskParameterSpec(
                    "output_dir",
                    "output_dir",
                    required=True,
                    default="data/topics/topic_001/highlight_representations",
                ),
            ),
            command_builder=_build_highlight_command,
        ),
        "freeze_config": TaskSpec(
            id="freeze_config",
            title="冻结配置",
            group="advanced_tool",
            description="导出当前 run.yaml 的 manifest 快照。",
            cwd=repo_root,
            parameters=(TaskParameterSpec("run_config", "run_config", required=True, default="configs/run.yaml"),),
            command_builder=_build_freeze_config_command,
        ),
    }
    return TaskCatalog(tasks=tasks)
