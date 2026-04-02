"""Thin wrapper around the package schema runtime validation module."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from review_pipeline.validation.schema_runtime import (  # noqa: E402
    SchemaValidationError,
    load_json_file,
    load_schema_file,
    validate_json_file,
    validate_payload,
)

__all__ = [
    "SchemaValidationError",
    "load_json_file",
    "load_schema_file",
    "validate_json_file",
    "validate_payload",
]
