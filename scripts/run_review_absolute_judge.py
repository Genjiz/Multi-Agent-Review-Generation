"""Absolute judge CLI wrapper."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from review_pipeline.evaluation.absolute_judge import main, parse_args, run_absolute_judge  # noqa: E402

__all__ = ["main", "parse_args", "run_absolute_judge"]


if __name__ == "__main__":
    result = main()
    print(
        json.dumps(
            {
                "output_dir": str(result["output_dir"]).replace("\\", "/"),
                "aggregate_json": str(result["artifacts"]["aggregate_json"]).replace("\\", "/"),
                "aggregate_csv": str(result["artifacts"]["aggregate_csv"]).replace("\\", "/"),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
