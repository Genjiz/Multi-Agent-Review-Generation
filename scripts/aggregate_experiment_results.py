"""实验聚合与表格导出脚本。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from review_pipeline.experiments.aggregation import aggregate_experiment_results  # noqa: E402
from review_pipeline.run_paths import (  # noqa: E402
    resolve_topic_summaries_dir_from_runs_root,
    resolve_topic_summary_file_from_runs_root,
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Aggregate jqxb experiment results")
    parser.add_argument("--experiment-root", type=Path, default=Path("runs"))
    parser.add_argument("--topic-id", default="topic_001")
    parser.add_argument("--run-registry", type=Path, default=None)
    parser.add_argument("--judge-scores", type=Path, default=None)
    parser.add_argument("--expert-scores", type=Path, default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> dict[str, object]:
    args = parse_args(argv)
    experiment_root = Path(args.experiment_root).resolve()
    topic_id = str(args.topic_id)
    summaries_dir = resolve_topic_summaries_dir_from_runs_root(experiment_root, topic_id)
    output_dir = summaries_dir / "aggregated"
    result = aggregate_experiment_results(
        run_registry=args.run_registry
        or resolve_topic_summary_file_from_runs_root(experiment_root, topic_id, "experiment_run_registry.csv"),
        judge_scores=args.judge_scores
        or resolve_topic_summary_file_from_runs_root(experiment_root, topic_id, "judge_absolute_scores.csv"),
        expert_scores=args.expert_scores
        or resolve_topic_summary_file_from_runs_root(experiment_root, topic_id, "llm_expert_simulation_scores.csv"),
        output_dir=output_dir,
    )
    print(
        json.dumps(
            {
                "output_dir": str(output_dir).replace("\\", "/"),
                "keys": sorted(result.keys()),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return result


if __name__ == "__main__":
    main()
