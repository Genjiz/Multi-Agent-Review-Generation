"""DeepSeek 单智能体作者亮点基线入口。"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from methods.generation.shared.result_store import GenerationResultStore
from methods.generation.shared.topic_io import load_topic

from .config import load_config
from .llm_client import DeepSeekJsonClient
from .workflow import LlmClient, run_workflow


GENERATION_TYPE = "baselines"
GENERATION_UNIT_ID = "single_agent_with_highlight__deepseek_official__deepseek_reasoner"


@dataclass(frozen=True, slots=True)
class RunOutcome:
    status: str
    record_path: Path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="运行 DeepSeek 单智能体作者亮点基线")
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
    root = Path(project_root).resolve()
    topic = load_topic(topic_id, project_root=root)
    store = GenerationResultStore(
        project_root=root,
        generation_type=GENERATION_TYPE,
        generation_unit_id=GENERATION_UNIT_ID,
        topic_id=topic.topic_id,
        json_artifact_names=("citation_map",),
    )
    preparation = store.prepare(record_id, retry_failed=retry_failed)
    record_path = store.result_root / "records" / f"{record_id}.json"
    if preparation.decision == "skip":
        return RunOutcome("skipped", record_path)
    runtime_client = client or DeepSeekJsonClient(load_config(project_root=root))
    run_workflow(
        topic=topic,
        record_id=record_id,
        client=runtime_client,
        resume_dir=preparation.resume_dir,
    )
    committed = store.commit_resume(record_id)
    return RunOutcome(committed.status, committed.record_path)


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    outcome = execute(
        project_root=Path(__file__).resolve().parents[4],
        topic_id=arguments.topic_id,
        record_id=arguments.record_id,
        retry_failed=arguments.retry_failed,
    )
    print(f"{outcome.status}: {outcome.record_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
