"""Validate in-text citations against reference_registry."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from review_pipeline.validation.schema_runtime import load_schema_file, validate_payload


_HIGHLIGHT_ANCHOR_SUFFIX_PATTERN = re.compile(r"^(?P<base>[A-Za-z0-9_.:\-]+)_h\d+$")


def load_registry(path: Path, schema_path: Path) -> tuple[set[str], dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"reference_registry not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    schema = load_schema_file(schema_path)
    validate_payload(data, schema, schema_name=str(schema_path))

    if isinstance(data, dict) and "entries" in data and isinstance(data["entries"], dict):
        ids = set(data["entries"].keys())
    elif isinstance(data, dict):
        ids = set(data.keys())
    else:
        raise ValueError("Invalid reference_registry format: expected JSON object")
    return ids, data


def looks_like_paper_id(token: str) -> bool:
    if len(token) < 8:
        return False
    return any(ch.isdigit() for ch in token)


def _strip_reference_section(text: str) -> str:
    lines = str(text).splitlines()
    for index, line in enumerate(lines):
        if line.strip() == "## 参考文献":
            return "\n".join(lines[:index])
    return str(text)


def _build_numeric_index_map(reference_registry: dict[str, Any] | None) -> dict[str, str]:
    if not isinstance(reference_registry, dict):
        return {}

    entries = reference_registry.get("entries")
    if not isinstance(entries, dict):
        return {}

    numeric_map: dict[str, str] = {}
    for paper_id, entry in entries.items():
        if not isinstance(entry, dict):
            continue
        citation_index = entry.get("citation_index")
        if isinstance(citation_index, int):
            numeric_map[str(citation_index)] = str(paper_id).strip()
    return numeric_map


def _hamming_distance(left: str, right: str) -> int | None:
    if len(left) != len(right):
        return None
    return sum(1 for lhs, rhs in zip(left, right) if lhs != rhs)


def _find_unique_close_paper_id(token: str, valid_ids: set[str]) -> str | None:
    best_distance: int | None = None
    best_match: str | None = None
    has_tie = False

    for candidate in valid_ids:
        distance = _hamming_distance(token, candidate)
        if distance is None or distance > 3:
            continue
        if best_distance is None or distance < best_distance:
            best_distance = distance
            best_match = candidate
            has_tie = False
            continue
        if distance == best_distance:
            has_tie = True

    if best_distance is None or has_tie:
        return None
    return best_match


def canonicalize_citation_paper_id(token: str, valid_ids: set[str]) -> str | None:
    normalized = str(token).strip()
    if not normalized:
        return None
    if normalized in valid_ids:
        return normalized

    highlight_match = _HIGHLIGHT_ANCHOR_SUFFIX_PATTERN.fullmatch(normalized)
    if highlight_match is not None:
        base_token = highlight_match.group("base").strip()
        if base_token in valid_ids:
            return base_token
        normalized = base_token

    if not looks_like_paper_id(normalized):
        return None
    return _find_unique_close_paper_id(normalized, valid_ids)


def extract_ids_from_text(
    text: str,
    valid_ids: set[str],
    reference_registry: dict[str, Any] | None = None,
) -> tuple[set[str], set[str]]:
    used: set[str] = set()
    unknown: set[str] = set()
    numeric_index_map = _build_numeric_index_map(reference_registry)
    body_text = _strip_reference_section(text)

    for match in re.finditer(r"@([A-Za-z_][A-Za-z0-9_.:\-]*)", body_text):
        token = match.group(1).strip()
        normalized_token = canonicalize_citation_paper_id(token, valid_ids)
        if normalized_token is not None:
            used.add(normalized_token)
        else:
            unknown.add(token)

    for match in re.finditer(r"(?P<opening>[\[\(])(?P<inside>[^\]\)]+)(?P<closing>[\]\)])", body_text):
        inside = match.group("inside")
        is_square_bracket_citation = match.group("opening") == "[" and match.group("closing") == "]"
        parts = re.split(r"[,\s;]+", inside)
        for raw in parts:
            raw = raw.strip()
            if not raw:
                continue
            if raw.isdigit():
                if is_square_bracket_citation and numeric_index_map:
                    mapped_paper_id = numeric_index_map.get(raw)
                    if mapped_paper_id is not None:
                        used.add(mapped_paper_id)
                    else:
                        unknown.add(raw)
                continue
            has_at_prefix = raw.startswith("@")
            token = raw.lstrip("@")
            if not token or token.isdigit():
                continue
            if not re.fullmatch(r"[A-Za-z0-9_.:\-]+", token):
                continue
            normalized_token = canonicalize_citation_paper_id(token, valid_ids)
            if normalized_token is not None:
                used.add(normalized_token)
            elif has_at_prefix or looks_like_paper_id(token):
                unknown.add(token)

    return used, unknown


def build_expected_strategy(args: argparse.Namespace) -> dict[str, Any]:
    strategy: dict[str, Any] = {
        "strategy_id": args.strategy_id,
        "representation": args.highlight_representation,
        "source": args.highlight_source,
        "injection_mode": args.highlight_injection_mode,
    }
    if args.highlight_notes:
        strategy["notes"] = args.highlight_notes
    return strategy


def compare_strategy(actual: dict[str, Any], expected: dict[str, Any]) -> list[str]:
    mismatches: list[str] = []
    for key, expected_value in expected.items():
        actual_value = actual.get(key)
        if expected_value is not None and actual_value != expected_value:
            mismatches.append(f"{key}: expected={expected_value!r}, actual={actual_value!r}")
    return mismatches


def load_claim_doc(path: Path | None, schema_path: Path) -> tuple[set[str], dict[str, Any]]:
    if path is None:
        return set(), {}
    if not path.exists():
        raise FileNotFoundError(f"claim_citation file not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    claim_schema = load_schema_file(schema_path)
    validate_payload(data, claim_schema, schema_name=str(schema_path))

    if not isinstance(data, dict):
        raise ValueError("claim_citation must be an object after schema validation")

    claims = data.get("claims")
    if not isinstance(claims, list):
        raise ValueError("claim_citation.claims must be array")

    claim_ids: set[str] = set()
    for item in claims:
        if isinstance(item, dict):
            for pid in item.get("cited_paper_ids", []) or []:
                if isinstance(pid, str) and pid.strip():
                    claim_ids.add(pid.strip())
    return claim_ids, data


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate citation-reference consistency")
    parser.add_argument("--review-file", required=True, help="Path to generated review text/markdown file")
    parser.add_argument("--reference-registry", default="data/topics/topic_001/reference_registry.json", help="Path to reference_registry.json")
    parser.add_argument("--claim-citation-file", default=None, help="Optional path to claim_citation JSON")
    parser.add_argument("--output-report", default="runs/reference_consistency_report.json", help="Path to output validation report JSON")
    parser.add_argument("--schema-reference-registry", default="schemas/reference_registry.schema.json", help="Path to reference_registry schema JSON")
    parser.add_argument("--schema-claim-citation", default="schemas/claim_citation.schema.json", help="Path to claim_citation schema JSON")
    parser.add_argument("--schema-audit-report", default="schemas/audit_report.schema.json", help="Path to audit_report schema JSON")
    parser.add_argument("--strategy-id", default="hs_r1_psw_v1", help="Expected highlight strategy id")
    parser.add_argument("--highlight-representation", default="r1", help="Expected highlight representation")
    parser.add_argument("--highlight-source", default="author_highlights", help="Expected highlight source")
    parser.add_argument(
        "--highlight-injection-mode",
        default="planner_and_section_writer",
        help="Expected highlight injection mode",
    )
    parser.add_argument("--highlight-notes", default="", help="Expected notes (optional)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    review_path = Path(args.review_file)
    registry_path = Path(args.reference_registry)
    claim_path = Path(args.claim_citation_file) if args.claim_citation_file else None
    report_path = Path(args.output_report)
    registry_schema_path = Path(args.schema_reference_registry)
    claim_schema_path = Path(args.schema_claim_citation)
    audit_schema_path = Path(args.schema_audit_report)
    expected_strategy = build_expected_strategy(args)

    if not review_path.exists():
        raise FileNotFoundError(f"review file not found: {review_path}")

    review_text = review_path.read_text(encoding="utf-8")
    valid_ids, _registry = load_registry(registry_path, registry_schema_path)
    used_ids, unknown_ids = extract_ids_from_text(review_text, valid_ids, reference_registry=_registry)
    claim_ids, claim_doc = load_claim_doc(claim_path, claim_schema_path)

    actual_strategy: dict[str, Any] = {}
    if claim_doc:
        strategy = claim_doc.get("highlight_strategy", {})
        if isinstance(strategy, dict):
            actual_strategy = strategy
    if not actual_strategy:
        actual_strategy = expected_strategy

    strategy_mismatches = compare_strategy(actual_strategy, expected_strategy)
    missing_registry_for_claims = sorted(claim_ids - valid_ids)
    claim_ids_missing_in_text = sorted(claim_ids - used_ids)
    registry_unused_ids = sorted(valid_ids - used_ids)

    errors: list[str] = []
    warnings: list[str] = []
    if unknown_ids:
        errors.append(f"Found unknown in-text paper IDs: {len(unknown_ids)}")
    if missing_registry_for_claims:
        errors.append(f"Found claim_citation paper IDs not in reference_registry: {len(missing_registry_for_claims)}")
    if strategy_mismatches:
        errors.append(f"highlight_strategy mismatch: {len(strategy_mismatches)} field(s)")
    if claim_ids and claim_ids_missing_in_text:
        warnings.append(f"Found claim_citation paper IDs not cited in review text: {len(claim_ids_missing_in_text)}")
    if registry_unused_ids:
        warnings.append(f"Registry entries unused in review text: {len(registry_unused_ids)}")

    report = {
        "ok": len(errors) == 0,
        "review_file": str(review_path).replace("\\", "/"),
        "reference_registry": str(registry_path).replace("\\", "/"),
        "claim_citation_file": str(claim_path).replace("\\", "/") if claim_path else None,
        "highlight_strategy": actual_strategy,
        "stats": {
            "registry_ids": len(valid_ids),
            "used_in_text_ids": len(used_ids),
            "unknown_in_text_ids": len(unknown_ids),
            "claim_citation_ids": len(claim_ids),
            "claim_ids_missing_in_text": len(claim_ids_missing_in_text),
            "registry_unused_ids": len(registry_unused_ids),
            "strategy_mismatches": len(strategy_mismatches),
        },
        "errors": errors,
        "warnings": warnings,
        "details": {
            "expected_highlight_strategy": expected_strategy,
            "strategy_mismatches": strategy_mismatches,
            "unknown_in_text_ids": sorted(unknown_ids),
            "missing_registry_for_claim_ids": missing_registry_for_claims,
            "claim_ids_missing_in_text": claim_ids_missing_in_text,
            "registry_unused_ids": registry_unused_ids[:200],
        },
    }

    audit_schema = load_schema_file(audit_schema_path)
    validate_payload(report, audit_schema, schema_name=str(audit_schema_path))

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        "Done. "
        f"ok={report['ok']}, errors={len(errors)}, warnings={len(warnings)}, "
        f"strategy={actual_strategy.get('strategy_id')}, "
        f"schema_validated={audit_schema_path}, output={report_path}"
    )

    if not report["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
