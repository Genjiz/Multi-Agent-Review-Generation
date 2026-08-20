"""固定 DeepSeek proposed 生成实验单元的命令行入口。"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from methods.generation.shared.result_store import GenerationResultStore
from methods.generation.shared.topic_io import load_topic

from .agents.runtime import LlmClient
from .config import load_config
from .llm_client import DeepSeekJsonClient
from .workflow import run_workflow


GENERATION_TYPE = "proposed"
GENERATION_UNIT_ID = "controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner"


@dataclass(frozen=True, slots=True)
class RunOutcome:
    """单条生成记录的执行结论。"""

    status: str
    record_path: Path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="运行 DeepSeek 高亮感知多智能体综述生成")
    parser.add_argument("--topic-id", required=True)
    parser.add_argument("--record-id", required=True)
    parser.add_argument("--retry-failed", action="store_true")
    return parser


def execute(
    *,
    project_root: Path,
    topic_id: str,
    record_id: str,
    retry_failed: bool = False,
    client: LlmClient | None = None,
) -> RunOutcome:
    """按稳定实验身份执行；有效正式结果在模型初始化前直接跳过。"""

    resolved_root = Path(project_root).resolve()
    topic = load_topic(topic_id, project_root=resolved_root)
    store = GenerationResultStore(
        project_root=resolved_root,
        generation_type=GENERATION_TYPE,
        generation_unit_id=GENERATION_UNIT_ID,
        topic_id=topic.topic_id,
        json_artifact_names=("citation_map",),
    )
    preparation = store.prepare(record_id, retry_failed=retry_failed)
    record_path = store.result_root / "records" / f"{record_id}.json"
    if preparation.decision == "skip":
        return RunOutcome(status="skipped", record_path=record_path)

    runtime_client = client
    if runtime_client is None:
        runtime_client = DeepSeekJsonClient(load_config(project_root=resolved_root))
    run_workflow(
        topic=topic,
        record_id=record_id,
        client=runtime_client,
        resume_dir=preparation.resume_dir,
    )
    committed = store.commit_resume(record_id)
    return RunOutcome(status=committed.status, record_path=committed.record_path)


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    project_root = Path(__file__).resolve().parents[4]
    outcome = execute(
        project_root=project_root,
        topic_id=arguments.topic_id,
        record_id=arguments.record_id,
        retry_failed=arguments.retry_failed,
    )
    print(f"{outcome.status}: {outcome.record_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
