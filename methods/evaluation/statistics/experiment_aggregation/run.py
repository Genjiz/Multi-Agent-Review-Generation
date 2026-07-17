"""只扫描 results/ 的纯标准库评分聚合入口。"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any, Sequence


EVALUATION_TYPE = "statistics"
EVALUATION_UNIT_ID = "experiment_aggregation"


def aggregate(*, project_root: Path) -> dict[str, Any]:
    scores: list[float] = []
    evaluation_root = Path(project_root).resolve() / "results" / "evaluation"
    if evaluation_root.is_dir():
        for scores_path in evaluation_root.rglob("scores.jsonl"):
            for line in scores_path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                row = json.loads(line)
                score = row.get("score")
                value = score.get("overall_score") if isinstance(score, dict) else None
                if isinstance(value, (int, float)):
                    scores.append(float(value))
    return {
        "score_count": len(scores),
        "mean_overall_score": sum(scores) / len(scores) if scores else None,
    }


def write_aggregates(*, project_root: Path, summary: dict[str, Any]) -> Path:
    output_root = (
        Path(project_root).resolve()
        / "results"
        / "evaluation"
        / EVALUATION_TYPE
        / EVALUATION_UNIT_ID
    )
    output_root.mkdir(parents=True, exist_ok=True)
    (output_root / "aggregates.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with (output_root / "aggregates.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=("score_count", "mean_overall_score"))
        writer.writeheader()
        writer.writerow(summary)
    return output_root


def main(argv: Sequence[str] | None = None) -> int:
    argparse.ArgumentParser(description="聚合正式评估结果").parse_args(argv)
    root = Path(__file__).resolve().parents[4]
    output = write_aggregates(project_root=root, summary=aggregate(project_root=root))
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
