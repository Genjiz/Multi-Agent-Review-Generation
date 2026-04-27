from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from review_pipeline.llm.profiles import PROFILE_ENV_MAP
from review_pipeline.workbench_api.highlight_strategy import INJECTION_MODE_TOKENS, derive_strategy_id


@dataclass(frozen=True)
class TaskParameterSpec:
    name: str
    label: str
    required: bool = False
    default: Any = None
    description: str = ""
    options: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "label": self.label,
            "required": self.required,
            "default": self.default,
            "description": self.description,
            "options": list(self.options),
        }


@dataclass(frozen=True)
class TaskGroupSpec:
    id: str
    title: str
    description: str
    order: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "order": self.order,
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
    groups: tuple[TaskGroupSpec, ...]
    tasks: dict[str, TaskSpec]

    def ids(self) -> list[str]:
        return list(self.tasks.keys())

    def get(self, task_id: str) -> TaskSpec:
        if task_id not in self.tasks:
            raise KeyError(f"Unknown task_id: {task_id}")
        return self.tasks[task_id]

    def to_dict(self) -> dict[str, Any]:
        return {
            "groups": [group.to_dict() for group in self.groups],
            "tasks": [task.to_dict() for task in self.tasks.values()],
        }


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _string_param(params: dict[str, Any], key: str, default: str) -> str:
    value = params.get(key)
    if value is None:
        return default
    text = str(value).strip()
    return text or default


def _optional_string_param(params: dict[str, Any], key: str) -> str | None:
    value = params.get(key)
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _bool_param(params: dict[str, Any], key: str, default: bool = False) -> bool:
    value = params.get(key)
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "1", "yes", "on"}:
            return True
        if normalized in {"false", "0", "no", "off", ""}:
            return False
    return bool(value)


def _int_param(params: dict[str, Any], key: str, default: int) -> int:
    value = params.get(key)
    if value is None or value == "":
        return default
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{key} must be an integer") from exc


def _base_python_command(*, no_capture_output: bool = False) -> list[str]:
    command = ["conda", "run"]
    if no_capture_output:
        command.append("--no-capture-output")
    command.extend(["-n", "mac_auto_review", "python"])
    return command


REPLAYABLE_AGENTS = (
    "planner",
    "comparator",
    "section_writer",
    "auditor",
    "intro_conclusion_writer",
    "review_editor",
)
SUPPORTED_HIGHLIGHT_REPRESENTATIONS = ("none", "r1", "r3", "r5")
SUPPORTED_INJECTION_MODES = tuple(INJECTION_MODE_TOKENS.keys())
SUPPORTED_LLM_PROFILES = tuple(sorted(PROFILE_ENV_MAP.keys()))
MULTI_AGENT_ARCHITECTURE = "multi_agent"
SINGLE_AGENT_ARCHITECTURE = "single_agent"
DEFAULT_WORKBENCH_REPRESENTATION = "r1"
DEFAULT_WORKBENCH_INJECTION_MODE = "planner_and_section_writer"
DEFAULT_WORKBENCH_LLM_PROFILE = "deepseek"

TASK_GROUPS = (
    TaskGroupSpec(
        id="preprocessing",
        title="预处理",
        description="准备 topic 输入、研究亮点工件与离线 R3/R5 响应。",
        order=1,
    ),
    TaskGroupSpec(
        id="generation",
        title="综述生成",
        description="运行多智能体主流程、单智能体基线或单 agent 回放。",
        order=2,
    ),
    TaskGroupSpec(
        id="evaluation",
        title="评测",
        description="运行综述评分与模拟专家评价。",
        order=3,
    ),
    TaskGroupSpec(
        id="maintenance",
        title="维护与校验",
        description="执行引用校验、schema 导出和 agent 合同文档导出。",
        order=4,
    ),
)


def _topic_id_param(params: dict[str, Any]) -> str:
    return _string_param(params, "topic_id", "topic_001")


def _llm_profile_param(params: dict[str, Any], default: str = "deepseek") -> str:
    profile = _string_param(params, "llm_profile", default).lower()
    if profile not in SUPPORTED_LLM_PROFILES:
        raise ValueError(f"Unsupported llm_profile: {profile}")
    return profile


def _topic_path(topic_id: str, *parts: str) -> str:
    return str(Path("data") / "topics" / topic_id / Path(*parts)).replace("\\", "/")


def _representation_param(params: dict[str, Any], default: str = "r1") -> str:
    representation = _string_param(params, "representation", default).lower()
    if representation not in SUPPORTED_HIGHLIGHT_REPRESENTATIONS:
        raise ValueError(f"Unsupported representation: {representation}")
    return representation


def _injection_mode_param(params: dict[str, Any], *, representation: str) -> str:
    default = "none" if representation == "none" else "planner_and_section_writer"
    injection_mode = _string_param(params, "injection_mode", default)
    if injection_mode not in SUPPORTED_INJECTION_MODES:
        raise ValueError(f"Unsupported injection_mode: {injection_mode}")
    return injection_mode


def _multi_agent_run_id(representation: str, injection_mode: str, llm_profile: str) -> str:
    mode_token = INJECTION_MODE_TOKENS.get(injection_mode, injection_mode)
    return f"workbench__ma__{representation}__{mode_token}__{llm_profile}"


def _single_agent_run_id(llm_profile: str) -> str:
    return f"workbench__sa__{llm_profile}"


def _default_multi_agent_run_dir(topic_id: str) -> str:
    run_id = _multi_agent_run_id(
        DEFAULT_WORKBENCH_REPRESENTATION,
        DEFAULT_WORKBENCH_INJECTION_MODE,
        DEFAULT_WORKBENCH_LLM_PROFILE,
    )
    return str(Path("runs") / "topics" / topic_id / "multi_agent" / run_id).replace("\\", "/")


def _default_final_artifact(topic_id: str, filename: str) -> str:
    return str(Path(_default_multi_agent_run_dir(topic_id)) / "final" / filename).replace("\\", "/")


def _default_validator_report(topic_id: str, filename: str) -> str:
    return str(Path(_default_multi_agent_run_dir(topic_id)) / "tools" / "validators" / filename).replace("\\", "/")


def _require_architecture(params: dict[str, Any], expected: str) -> None:
    architecture = _optional_string_param(params, "architecture")
    if architecture is not None and architecture != expected:
        raise ValueError(f"Task requires architecture={expected}, got {architecture}")


def _build_xlsx_to_papers_command(params: dict[str, Any]) -> list[str]:
    topic_id = _topic_id_param(params)
    command = _base_python_command()
    command.extend(
        [
            "scripts/convert_xlsx_to_papers_jsonl.py",
            "--input-xlsx",
            _topic_path(topic_id, "source_table.xlsx"),
            "--output-jsonl",
            _topic_path(topic_id, "papers.jsonl"),
        ]
    )
    sheet_name = _optional_string_param(params, "sheet_name")
    if sheet_name:
        command.extend(["--sheet-name", sheet_name])
    return command


def _build_highlight_command(params: dict[str, Any]) -> list[str]:
    topic_id = _topic_id_param(params)
    command = _base_python_command()
    command.extend(
        [
            "scripts/build_highlight_representation.py",
            "--topic-id",
            topic_id,
            "--papers-file",
            _topic_path(topic_id, "papers.jsonl"),
            "--output-dir",
            _topic_path(topic_id, "highlight_representations"),
        ]
    )
    return command


def _build_highlight_response_command(params: dict[str, Any]) -> list[str]:
    topic_id = _topic_id_param(params)
    representation = _string_param(params, "representation", "r3").lower()
    llm_profile = _llm_profile_param(params)
    command = _base_python_command()
    command.extend(
        [
            "scripts/generate_highlight_responses.py",
            "--run-config",
            _string_param(params, "run_config", "configs/run.yaml"),
            "--representation",
            representation,
            "--llm-profile",
            llm_profile,
            "--output-dir",
            _topic_path(topic_id, "highlight_representations", f"{representation}_responses"),
            "--papers-file",
            _topic_path(topic_id, "papers.jsonl"),
        ]
    )
    return command


def _build_pipeline_run_command(params: dict[str, Any]) -> list[str]:
    _require_architecture(params, MULTI_AGENT_ARCHITECTURE)
    topic_id = _topic_id_param(params)
    representation = _representation_param(params)
    injection_mode = _injection_mode_param(params, representation=representation)
    llm_profile = _llm_profile_param(params)
    run_id = _optional_string_param(params, "run_id") or _multi_agent_run_id(
        representation,
        injection_mode,
        llm_profile,
    )
    command = _base_python_command(no_capture_output=True)
    command.extend(
        [
            "-m",
            "review_pipeline",
            "--run-config",
            _string_param(params, "run_config", "configs/run.yaml"),
            "--topic-id",
            topic_id,
            "--llm-profile",
            llm_profile,
            "--run-id",
            run_id,
            "--highlight-representation",
            representation,
            "--highlight-injection-mode",
            injection_mode,
        ]
    )
    if _bool_param(params, "mock"):
        command.append("--mock")
    return command


def _build_single_agent_baseline_command(params: dict[str, Any]) -> list[str]:
    _require_architecture(params, SINGLE_AGENT_ARCHITECTURE)
    topic_id = _topic_id_param(params)
    representation = _representation_param(params)
    llm_profile = _llm_profile_param(params)
    run_id = _optional_string_param(params, "run_id") or _single_agent_run_id(llm_profile)
    command = _base_python_command(no_capture_output=True)
    command.extend(
        [
            "scripts/run_single_agent_baseline.py",
            "--run-config",
            _string_param(params, "run_config", "configs/run.yaml"),
            "--topic-id",
            topic_id,
            "--llm-profile",
            llm_profile,
            "--run-id",
            run_id,
            "--representation",
            representation,
        ]
    )
    if _bool_param(params, "mock"):
        command.append("--mock")
    return command


def _build_single_agent_replay_command(params: dict[str, Any]) -> list[str]:
    agent = _string_param(params, "agent", "planner")
    topic_id = _topic_id_param(params)
    llm_profile = _llm_profile_param(params)
    command = _base_python_command(no_capture_output=True)
    command.extend(
        [
            "-m",
            f"review_pipeline.agents.{agent}",
            "--run-config",
            _string_param(params, "run_config", "configs/run.yaml"),
            "--topic-id",
            topic_id,
            "--llm-profile",
            llm_profile,
        ]
    )
    run_dir = _optional_string_param(params, "run_dir")
    if run_dir:
        command.extend(["--run-dir", run_dir])
    if _bool_param(params, "mock"):
        command.append("--mock")
    return command


def _derive_absolute_judge_artifacts(review_file: str) -> tuple[str, str, str]:
    normalized_review_file = Path(review_file)
    if normalized_review_file.parent.name == "final":
        run_dir = normalized_review_file.parent.parent
        reference_registry = normalized_review_file.parent / "reference_registry_final.json"
    else:
        run_dir = normalized_review_file.parent
        reference_registry = run_dir / "reference_registry.json"
    run_id = run_dir.name or "candidate"
    return (
        str(normalized_review_file).replace("\\", "/"),
        str(reference_registry).replace("\\", "/"),
        run_id,
    )


def _build_absolute_judge_command(params: dict[str, Any]) -> list[str]:
    topic_id = _topic_id_param(params)
    review_file = _string_param(params, "review_file", _default_final_artifact(topic_id, "review_final.md"))
    llm_profile = _llm_profile_param(params)
    repeat_count = _int_param(params, "repeat_count", 3)
    if repeat_count <= 0:
        raise ValueError("repeat_count must be >= 1")

    normalized_review_file, derived_reference_registry, derived_run_id = _derive_absolute_judge_artifacts(
        review_file
    )
    command = _base_python_command(no_capture_output=True)
    command.extend(
        [
            "scripts/run_review_absolute_judge.py",
            "--run-config",
            _string_param(params, "run_config", "configs/run.yaml"),
            "--llm-profile",
            llm_profile,
            "--review-file",
            normalized_review_file,
            "--reference-registry",
            _optional_string_param(params, "reference_registry") or derived_reference_registry,
            "--topic-id",
            topic_id,
            "--candidate-id",
            _optional_string_param(params, "candidate_id") or derived_run_id,
            "--condition-id",
            _optional_string_param(params, "condition_id") or derived_run_id,
            "--repeat-count",
            str(repeat_count),
        ]
    )
    output_dir = _optional_string_param(params, "output_dir")
    if output_dir:
        command.extend(["--output-dir", output_dir])
    return command


def _build_expert_simulation_command(params: dict[str, Any]) -> list[str]:
    topic_id = _topic_id_param(params)
    llm_profile = _llm_profile_param(params)
    command = _base_python_command(no_capture_output=True)
    command.extend(
        [
            "scripts/run_llm_expert_simulation.py",
            "--run-config",
            _string_param(params, "run_config", "configs/run.yaml"),
            "--topic-id",
            topic_id,
            "--judge-profiles",
            llm_profile,
        ]
    )
    judge_scores = _optional_string_param(params, "judge_scores")
    if judge_scores:
        command.extend(["--judge-scores", judge_scores])
    if _bool_param(params, "mock"):
        command.append("--mock")
    return command


def _build_claim_validator_command(params: dict[str, Any]) -> list[str]:
    topic_id = _topic_id_param(params)
    representation = _string_param(params, "representation", "r1")
    injection_mode = _string_param(params, "injection_mode", "planner_and_section_writer")
    strategy_id = derive_strategy_id(representation, injection_mode) or "hs_r1_psw_v1"

    command = _base_python_command()
    command.extend(
        [
            "scripts/validate_claim_citation.py",
            "--claim-citation-file",
            _string_param(params, "claim_citation_file", _default_final_artifact(topic_id, "claim_citation_final.json")),
            "--reference-registry",
            _string_param(params, "reference_registry", _default_final_artifact(topic_id, "reference_registry_final.json")),
            "--output-report",
            _string_param(params, "output_report", _default_validator_report(topic_id, "claim_citation_validation.json")),
            "--min-coverage",
            _string_param(params, "min_coverage", "0.90"),
            "--max-unsupported-rate",
            _string_param(params, "max_unsupported_rate", "0.10"),
            "--strategy-id",
            strategy_id,
            "--highlight-representation",
            representation,
            "--highlight-source",
            _string_param(params, "source", "author_highlights"),
            "--highlight-injection-mode",
            injection_mode,
        ]
    )
    return command


def _build_reference_validator_command(params: dict[str, Any]) -> list[str]:
    topic_id = _topic_id_param(params)
    representation = _string_param(params, "representation", "r1")
    injection_mode = _string_param(params, "injection_mode", "planner_and_section_writer")
    strategy_id = derive_strategy_id(representation, injection_mode) or "hs_r1_psw_v1"

    command = _base_python_command()
    command.extend(
        [
            "scripts/validate_reference_consistency.py",
            "--review-file",
            _string_param(params, "review_file", _default_final_artifact(topic_id, "review_final.md")),
            "--reference-registry",
            _string_param(params, "reference_registry", _default_final_artifact(topic_id, "reference_registry_final.json")),
            "--claim-citation-file",
            _string_param(params, "claim_citation_file", _default_final_artifact(topic_id, "claim_citation_final.json")),
            "--output-report",
            _string_param(
                params,
                "output_report",
                _default_validator_report(topic_id, "reference_consistency_report.json"),
            ),
            "--strategy-id",
            strategy_id,
            "--highlight-representation",
            representation,
            "--highlight-source",
            _string_param(params, "source", "author_highlights"),
            "--highlight-injection-mode",
            injection_mode,
        ]
    )
    return command


def _build_schema_export_command(params: dict[str, Any]) -> list[str]:
    command = _base_python_command()
    command.extend(
        [
            "-m",
            "review_pipeline.agent_contracts.schema_export",
            "--output-dir",
            _string_param(params, "output_dir", "schemas"),
        ]
    )
    return command


def _build_doc_export_command(params: dict[str, Any]) -> list[str]:
    command = _base_python_command()
    command.extend(
        [
            "-m",
            "review_pipeline.agent_contracts.doc_export",
            "--output",
            _string_param(params, "output", "docs/architecture/agent-io-contracts.md"),
        ]
    )
    return command


def build_task_catalog() -> TaskCatalog:
    repo_root = _repo_root()
    tasks = {
        "xlsx_to_papers": TaskSpec(
            id="xlsx_to_papers",
            title="重建 papers.jsonl",
            group="preprocessing",
            description="基于当前 topic 托管的 source_table.xlsx 重建 papers.jsonl。",
            cwd=repo_root,
            parameters=(
                TaskParameterSpec("sheet_name", "sheet_name", required=False, default=""),
            ),
            command_builder=_build_xlsx_to_papers_command,
        ),
        "highlight_build": TaskSpec(
            id="highlight_build",
            title="构建研究亮点工件",
            group="preprocessing",
            description="基于当前 topic 的 papers.jsonl 构建 highlight representations 工件。",
            cwd=repo_root,
            parameters=(),
            command_builder=_build_highlight_command,
        ),
        "highlight_response_generate": TaskSpec(
            id="highlight_response_generate",
            title="生成 R3/R5 研究亮点响应",
            group="preprocessing",
            description="基于当前 topic 的 papers.jsonl 生成离线 R3/R5 响应缓存。",
            cwd=repo_root,
            parameters=(
                TaskParameterSpec("run_config", "run_config", required=True, default="configs/run.yaml"),
                TaskParameterSpec(
                    "llm_profile",
                    "llm_profile",
                    required=True,
                    default="deepseek",
                    options=SUPPORTED_LLM_PROFILES,
                ),
                TaskParameterSpec(
                    "representation",
                    "representation",
                    required=True,
                    default="r3",
                    options=("r3", "r5"),
                ),
            ),
            command_builder=_build_highlight_response_command,
        ),
        "pipeline_run": TaskSpec(
            id="pipeline_run",
            title="运行主流程",
            group="generation",
            description="执行当前 review_pipeline 主流程，可选 mock 或 live 模式；topic、策略与模型均由任务参数决定。",
            cwd=repo_root,
            parameters=(
                TaskParameterSpec("run_config", "run_config", required=True, default="configs/run.yaml"),
                TaskParameterSpec(
                    "llm_profile",
                    "llm_profile",
                    required=True,
                    default="deepseek",
                    options=SUPPORTED_LLM_PROFILES,
                ),
                TaskParameterSpec(
                    "representation",
                    "representation",
                    required=True,
                    default="r1",
                    options=SUPPORTED_HIGHLIGHT_REPRESENTATIONS,
                ),
                TaskParameterSpec(
                    "injection_mode",
                    "injection_mode",
                    required=True,
                    default="planner_and_section_writer",
                    options=SUPPORTED_INJECTION_MODES,
                ),
                TaskParameterSpec("run_id", "run_id", required=False, default=""),
                TaskParameterSpec("mock", "mock", required=False, default=False),
            ),
            command_builder=_build_pipeline_run_command,
        ),
        "single_agent_baseline_run": TaskSpec(
            id="single_agent_baseline_run",
            title="运行单智能体基线",
            group="generation",
            description="独立运行单智能体基线；topic、表征与模型均由任务参数决定。",
            cwd=repo_root,
            parameters=(
                TaskParameterSpec("run_config", "run_config", required=True, default="configs/run.yaml"),
                TaskParameterSpec(
                    "llm_profile",
                    "llm_profile",
                    required=True,
                    default="deepseek",
                    options=SUPPORTED_LLM_PROFILES,
                ),
                TaskParameterSpec(
                    "representation",
                    "representation",
                    required=True,
                    default="r1",
                    options=SUPPORTED_HIGHLIGHT_REPRESENTATIONS,
                ),
                TaskParameterSpec("run_id", "run_id", required=False, default=""),
                TaskParameterSpec("mock", "mock", required=False, default=False),
            ),
            command_builder=_build_single_agent_baseline_command,
        ),
        "single_agent_replay": TaskSpec(
            id="single_agent_replay",
            title="单 agent 回放",
            group="generation",
            description="单独回放某个 agent；planner 可直接运行，后续 agent 需要已有 run_dir。",
            cwd=repo_root,
            parameters=(
                TaskParameterSpec("agent", "agent", required=True, default="planner", options=REPLAYABLE_AGENTS),
                TaskParameterSpec("run_config", "run_config", required=True, default="configs/run.yaml"),
                TaskParameterSpec(
                    "llm_profile",
                    "llm_profile",
                    required=True,
                    default="deepseek",
                    options=SUPPORTED_LLM_PROFILES,
                ),
                TaskParameterSpec(
                    "run_dir",
                    "run_dir",
                    required=False,
                    default="",
                    description="留空时不附加 run_dir；回放下游 agent 时应手动选择当前 topic 下的既有运行目录。",
                ),
                TaskParameterSpec("mock", "mock", required=False, default=False),
            ),
            command_builder=_build_single_agent_replay_command,
        ),
        "review_absolute_judge": TaskSpec(
            id="review_absolute_judge",
            title="运行综述绝对评分",
            group="evaluation",
            description="调用选定模型 profile 对单篇综述做绝对评分，并输出重复评测聚合结果。",
            cwd=repo_root,
            parameters=(
                TaskParameterSpec("run_config", "run_config", required=True, default="configs/run.yaml"),
                TaskParameterSpec(
                    "llm_profile",
                    "llm_profile",
                    required=True,
                    default="deepseek",
                    options=SUPPORTED_LLM_PROFILES,
                ),
                TaskParameterSpec(
                    "review_file",
                    "review_file",
                    required=False,
                    default="",
                    description="留空时使用当前 topic 下默认 workbench 多智能体运行的 final/review_final.md。",
                ),
                TaskParameterSpec("repeat_count", "repeat_count", required=True, default="3"),
            ),
            command_builder=_build_absolute_judge_command,
        ),
        "llm_expert_simulation": TaskSpec(
            id="llm_expert_simulation",
            title="运行模拟专家评价",
            group="evaluation",
            description="基于综述绝对评分结果选择代表性候选，并调用选定模型 profile 模拟专家评价。",
            cwd=repo_root,
            parameters=(
                TaskParameterSpec("run_config", "run_config", required=True, default="configs/run.yaml"),
                TaskParameterSpec(
                    "llm_profile",
                    "llm_profile",
                    required=True,
                    default="deepseek",
                    options=SUPPORTED_LLM_PROFILES,
                ),
                TaskParameterSpec(
                    "judge_scores",
                    "judge_scores",
                    required=False,
                    default="",
                    description="留空时使用 runs/topics/<topic_id>/summaries/judge_absolute_scores.csv。",
                ),
                TaskParameterSpec("mock", "mock", required=False, default=False),
            ),
            command_builder=_build_expert_simulation_command,
        ),
        "validate_claim_citation": TaskSpec(
            id="validate_claim_citation",
            title="校验 claim_citation",
            group="maintenance",
            description="校验 claim_citation 覆盖率、unsupported 比例和研究亮点策略一致性。",
            cwd=repo_root,
            parameters=(
                TaskParameterSpec(
                    "claim_citation_file",
                    "claim_citation_file",
                    required=False,
                    default="",
                    description="留空时使用当前 topic 下默认 workbench 多智能体运行的 final/claim_citation_final.json。",
                ),
                TaskParameterSpec(
                    "reference_registry",
                    "reference_registry",
                    required=False,
                    default="",
                    description="留空时使用当前 topic 下默认 workbench 多智能体运行的 final/reference_registry_final.json。",
                ),
                TaskParameterSpec(
                    "output_report",
                    "output_report",
                    required=False,
                    default="",
                    description="留空时写入当前 topic 下默认 workbench 多智能体运行的 tools/validators/。",
                ),
                TaskParameterSpec("representation", "representation", required=True, default="r1"),
                TaskParameterSpec(
                    "injection_mode",
                    "injection_mode",
                    required=True,
                    default="planner_and_section_writer",
                ),
                TaskParameterSpec("min_coverage", "min_coverage", required=True, default="0.90"),
                TaskParameterSpec("max_unsupported_rate", "max_unsupported_rate", required=True, default="0.10"),
            ),
            command_builder=_build_claim_validator_command,
        ),
        "validate_reference_consistency": TaskSpec(
            id="validate_reference_consistency",
            title="校验引用一致性",
            group="maintenance",
            description="校验正文引用、reference_registry 与 claim_citation 的一致性。",
            cwd=repo_root,
            parameters=(
                TaskParameterSpec(
                    "review_file",
                    "review_file",
                    required=False,
                    default="",
                    description="留空时使用当前 topic 下默认 workbench 多智能体运行的 final/review_final.md。",
                ),
                TaskParameterSpec(
                    "reference_registry",
                    "reference_registry",
                    required=False,
                    default="",
                    description="留空时使用当前 topic 下默认 workbench 多智能体运行的 final/reference_registry_final.json。",
                ),
                TaskParameterSpec(
                    "claim_citation_file",
                    "claim_citation_file",
                    required=False,
                    default="",
                    description="留空时使用当前 topic 下默认 workbench 多智能体运行的 final/claim_citation_final.json。",
                ),
                TaskParameterSpec(
                    "output_report",
                    "output_report",
                    required=False,
                    default="",
                    description="留空时写入当前 topic 下默认 workbench 多智能体运行的 tools/validators/。",
                ),
                TaskParameterSpec("representation", "representation", required=True, default="r1"),
                TaskParameterSpec(
                    "injection_mode",
                    "injection_mode",
                    required=True,
                    default="planner_and_section_writer",
                ),
            ),
            command_builder=_build_reference_validator_command,
        ),
        "export_runtime_schemas": TaskSpec(
            id="export_runtime_schemas",
            title="导出运行时 schema",
            group="maintenance",
            description="从 agent 合同模型导出当前运行时 JSON Schema 快照。",
            cwd=repo_root,
            parameters=(TaskParameterSpec("output_dir", "output_dir", required=True, default="schemas"),),
            command_builder=_build_schema_export_command,
        ),
        "export_agent_contract_docs": TaskSpec(
            id="export_agent_contract_docs",
            title="导出 agent 合同文档",
            group="maintenance",
            description="导出 agent I/O Markdown 文档快照。",
            cwd=repo_root,
            parameters=(
                TaskParameterSpec(
                    "output",
                    "output",
                    required=True,
                    default="docs/architecture/agent-io-contracts.md",
                ),
            ),
            command_builder=_build_doc_export_command,
        ),
    }
    return TaskCatalog(groups=TASK_GROUPS, tasks=tasks)
