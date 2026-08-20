"""DeepSeek V4-Flash 思考模式七分制模拟专家评价命令行入口。"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from methods.evaluation.shared.candidate_identity import CandidateIdentity
from methods.evaluation.shared.result_store import EvaluationResultStore

from .config import load_config
from .evaluator import LlmClient, evaluate
from .llm_client import DeepSeekJsonClient


EVALUATION_TYPE = "expert_simulations"
EVALUATION_UNIT_ID = "expert_simulation_7_point__deepseek_official__deepseek_reasoner"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="运行 DeepSeek 七分制模拟专家评价")
    parser.add_argument("--generation-type", required=True)
    parser.add_argument("--generation-unit-id", required=True)
    parser.add_argument("--topic-id", required=True)
    parser.add_argument("--record-id", required=True)
    parser.add_argument(
        "--replication-id",
        default="replication_001",
        help="同一生成候选的独立评价编号，默认 replication_001",
    )
    return parser


def execute(
    *,
    project_root: Path,
    identity: CandidateIdentity,
    replication_id: str = "replication_001",
    client: LlmClient | None = None,
) -> str:
    root = Path(project_root).resolve()
    store = EvaluationResultStore(
        project_root=root,
        evaluation_type=EVALUATION_TYPE,
        evaluation_unit_id=EVALUATION_UNIT_ID,
        topic_id=identity.topic_id,
        replication_id=replication_id,
    )
    if store.inspect(identity) == "skip":
        return "skipped"
    runtime_client = client or DeepSeekJsonClient(load_config(project_root=root))
    score, request_payload = evaluate(
        project_root=root,
        identity=identity,
        client=runtime_client,
    )
    return store.append_completed(
        identity=identity,
        score=score,
        request_payload=request_payload,
        response_payload=score,
    )


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    identity = CandidateIdentity(
        generation_type=args.generation_type,
        generation_unit_id=args.generation_unit_id,
        topic_id=args.topic_id,
        record_id=args.record_id,
    )
    status = execute(
        project_root=Path(__file__).resolve().parents[4],
        identity=identity,
        replication_id=args.replication_id,
    )
    print(status)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
