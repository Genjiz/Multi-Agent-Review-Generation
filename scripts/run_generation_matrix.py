"""生成实验矩阵脚本。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from review_pipeline.experiments.generation_matrix import run_generation_matrix  # noqa: E402
from review_pipeline.run_paths import resolve_experiment_runs_root  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run generation matrix for jqxb experiment")
    parser.add_argument("--run-config", required=True, type=Path)
    parser.add_argument("--generator-profiles", nargs="+", required=True)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--topic-title", required=True)
    parser.add_argument("--topic-id", default="topic_001")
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
    result = run_generation_matrix(
        config_path=args.run_config,
        generator_profiles=[str(item) for item in args.generator_profiles],
        repeats=int(args.repeats),
        topic_title=str(args.topic_title),
        topic_id=str(args.topic_id),
        use_mock=bool(args.mock),
        experiment_root=experiment_root,
    )
    print(
        json.dumps(
            {
                "registry_path": str(result["registry_path"]).replace("\\", "/"),
                "job_count": len(result["rows"]),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return result


if __name__ == "__main__":
    main()
