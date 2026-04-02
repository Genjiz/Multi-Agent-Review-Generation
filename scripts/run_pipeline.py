"""Thin CLI wrapper for the package-based pipeline orchestrator."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from review_pipeline.contracts import (  # noqa: E402
    assert_strategy_equal as _assert_strategy_equal,
    dedupe_string_list as _dedupe_string_list,
    extract_strategy as _extract_strategy,
    normalize_claim_citation_payload as _normalize_claim_citation_payload,
    normalize_comparison_matrix_payload as _normalize_comparison_matrix_payload,
    normalize_intro_payload as _normalize_intro_payload,
    normalize_outline_payload as _normalize_outline_payload,
    normalize_section_writer_payload as _normalize_section_writer_payload,
)
from review_pipeline.orchestrator import (  # noqa: E402
    _load_jsonl,
    _load_text,
    _mock_responder,
    _resolve_path,
    main,
    parse_args,
    run_pipeline,
)
from review_pipeline.runtime_env import (  # noqa: E402
    load_dotenv_if_exists as _load_dotenv_if_exists,
    parse_dotenv_lines as _parse_dotenv_lines,
)


if __name__ == "__main__":
    main()
