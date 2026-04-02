"""Thin CLI wrapper for claim_citation validation helpers."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from review_pipeline.validation.claim_citation import (  # noqa: E402
    REQUIRED_FIELDS,
    build_expected_strategy,
    compare_strategy,
    load_json,
    load_registry_ids,
    main,
    normalize_claim_payload,
    parse_args,
)

_build_expected_strategy = build_expected_strategy
_compare_strategy = compare_strategy
_load_json = load_json
_load_registry_ids = load_registry_ids
_normalize_claim_payload = normalize_claim_payload

__all__ = [
    "REQUIRED_FIELDS",
    "build_expected_strategy",
    "compare_strategy",
    "load_json",
    "load_registry_ids",
    "main",
    "normalize_claim_payload",
    "parse_args",
    "_build_expected_strategy",
    "_compare_strategy",
    "_load_json",
    "_load_registry_ids",
    "_normalize_claim_payload",
]


if __name__ == "__main__":
    main()
