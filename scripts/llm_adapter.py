"""Thin wrapper around the package LLM adapter module."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from review_pipeline.llm.adapter import (  # noqa: E402
    AdapterInitError,
    LLMRuntimeConfig,
    create_model,
    extract_json_object,
    invoke_json,
    invoke_json_with_mock,
)

__all__ = [
    "AdapterInitError",
    "LLMRuntimeConfig",
    "create_model",
    "extract_json_object",
    "invoke_json",
    "invoke_json_with_mock",
]
