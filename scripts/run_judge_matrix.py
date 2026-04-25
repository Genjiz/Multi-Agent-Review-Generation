"""主 judge 矩阵脚本。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from review_pipeline.experiments.judge_matrix import run_judge_matrix  # noqa: E402
from review_pipeline.run_paths import (  # noqa: E402
    resolve_experiment_runs_root,
    resolve_topic_summaries_dir_from_runs_root,
    resolve_topic_summary_file_from_runs_root,
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run judge matrix for jqxb experiment")
    parser.add_argument("--run-config", required=True, type=Path)
    parser.add_argument("--judge-profiles", nargs="+", required=True)
    parser.add_argument("--topic-id", default="topic_001")
    parser.add_argument("--run-registry", type=Path, default=None)
    parser.add_argument("--repeat-count", type=int, default=1)
    parser.add_argument("--experiment-root", type=Path, default=None)
    parser.add_argument("--mock", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> dict[str, object]:
    args = parse_args(argv)
    experiment_root = (
        Path(args.experiment_root).resolve()
        if args.experiment_root is not None
        else resolve_experiment_runs_root(PROJECT_ROOT, use_mock=bool(args.mock))
    )
    run_registry = args.run_registry or resolve_topic_summary_file_from_runs_root(
        experiment_root,
        str(args.topic_id),
        "experiment_run_registry.csv",
    )
    result = run_judge_matrix(
        config_path=args.run_config,
        run_registry=run_registry,
        judge_profiles=[str(item) for item in args.judge_profiles],
        repeat_count=int(args.repeat_count),
        use_mock=bool(args.mock),
        output_dir=resolve_topic_summaries_dir_from_runs_root(experiment_root, str(args.topic_id)),
    )
    print(
        json.dumps(
            {
                "csv_path": str(result["csv_path"]).replace("\\", "/"),
                "row_count": len(result["rows"]),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return result


if __name__ == "__main__":
    main()
