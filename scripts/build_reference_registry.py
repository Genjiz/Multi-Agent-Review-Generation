"""Thin CLI wrapper for reference_registry builders."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from review_pipeline.data.reference_registry import (  # noqa: E402
    build_registry,
    entry_from_paper as _entry_from_paper,
    load_jsonl as _load_jsonl,
    main,
    parse_args,
)

__all__ = ["build_registry", "main", "parse_args", "_entry_from_paper", "_load_jsonl"]


if __name__ == "__main__":
    main()
