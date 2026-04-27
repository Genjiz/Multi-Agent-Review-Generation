"""CLI wrapper for single-agent baseline generation."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from review_pipeline.single_agent_baseline import parse_args, run_single_agent_baseline  # noqa: E402


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    result = run_single_agent_baseline(
        config_path=args.run_config,
        representation=args.representation,
        use_mock=args.mock,
        run_dir_override=args.run_dir,
        llm_profile=args.llm_profile,
        run_id=args.run_id,
        topic_id=args.topic_id,
        papers_file=args.papers_file,
        topic_title=args.topic_title,
    )
    artifacts = result.get("_artifacts", {})
    print(f"Parsed output: {artifacts.get('output_parsed')}")
    print(f"Final review: {artifacts.get('review_final')}")
    return result


if __name__ == "__main__":
    main()
