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


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Aggregate jqxb experiment results")
    parser.add_argument("--experiment-root", type=Path, default=Path("runs"))
    parser.add_argument("--run-registry", type=Path, default=None)
    parser.add_argument("--judge-scores", type=Path, default=None)
    parser.add_argument("--expert-scores", type=Path, default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> dict[str, object]:
    args = parse_args(argv)
    experiment_root = Path(args.experiment_root).resolve()
    result = aggregate_experiment_results(
        run_registry=args.run_registry or (experiment_root / "experiment_run_registry.csv"),
        judge_scores=args.judge_scores or (experiment_root / "judge_absolute_scores.csv"),
        expert_scores=args.expert_scores or (experiment_root / "llm_expert_simulation_scores.csv"),
        output_dir=experiment_root / "aggregated",
    )
    print(
        json.dumps(
            {
                "output_dir": str((experiment_root / "aggregated")).replace("\\", "/"),
                "keys": sorted(result.keys()),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return result


if __name__ == "__main__":
    main()
