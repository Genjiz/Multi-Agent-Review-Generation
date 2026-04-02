"""Thin CLI wrapper for reference consistency validation helpers."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from review_pipeline.validation.reference_consistency import (  # noqa: E402
    build_expected_strategy,
    compare_strategy,
    extract_ids_from_text,
    load_claim_doc,
    load_registry,
    looks_like_paper_id,
    main,
    parse_args,
)

_build_expected_strategy = build_expected_strategy
_compare_strategy = compare_strategy
_extract_ids_from_text = extract_ids_from_text
_load_claim_doc = load_claim_doc
_load_registry = load_registry
_looks_like_paper_id = looks_like_paper_id

__all__ = [
    "build_expected_strategy",
    "compare_strategy",
    "extract_ids_from_text",
    "load_claim_doc",
    "load_registry",
    "looks_like_paper_id",
    "main",
    "parse_args",
    "_build_expected_strategy",
    "_compare_strategy",
    "_extract_ids_from_text",
    "_load_claim_doc",
    "_load_registry",
    "_looks_like_paper_id",
]


if __name__ == "__main__":
    main()
