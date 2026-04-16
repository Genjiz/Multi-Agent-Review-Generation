"""Validate claim_citation artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from review_pipeline.validation.schema_runtime import load_schema_file, validate_payload


REQUIRED_FIELDS = {
    "claim_id",
    "section_id",
    "claim_text",
    "cited_paper_ids",
    "evidence_source",
    "status",
}


def load_json(path: Path) -> Any:
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def load_registry_ids(path: Path, schema_path: Path) -> set[str]:
    data = load_json(path)
    schema = load_schema_file(schema_path)
    validate_payload(data, schema, schema_name=str(schema_path))
    if isinstance(data, dict) and "entries" in data and isinstance(data["entries"], dict):
        return set(data["entries"].keys())
    if isinstance(data, dict):
        return set(data.keys())
    raise ValueError("Invalid reference_registry format: expected a JSON object")


def normalize_claim_payload(payload: Any) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if not isinstance(payload, dict):
        raise ValueError("Invalid claim_citation format: expected object with {version, topic_id, highlight_strategy, claims}")
    claims = payload.get("claims")
    if not isinstance(claims, list):
        raise ValueError("Invalid claim_citation format: claims must be an array")

    out: list[dict[str, Any]] = []
    for index, item in enumerate(claims, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"claim item #{index} is not an object")
        out.append(item)
    return payload, out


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


def aggregate_section_claim_traces(
    section_outputs: list[dict[str, Any]],
    *,
    topic_id: str,
    highlight_strategy: dict[str, Any],
) -> dict[str, Any]:
    """把多个章节级 claim trace 聚合为最终全局 claim_citation。"""
    claims: list[dict[str, Any]] = []
    version = 1

    for section_output in section_outputs:
        if not isinstance(section_output, dict):
            continue
        section_claim_trace = section_output.get("section_claim_trace")
        if not isinstance(section_claim_trace, dict):
            continue
        version = int(section_claim_trace.get("version", version) or version)
        trace_claims = section_claim_trace.get("claims")
        if not isinstance(trace_claims, list):
            continue
        for claim in trace_claims:
            if isinstance(claim, dict):
                claims.append(claim)

    return {
        "version": version,
        "topic_id": topic_id,
        "highlight_strategy": highlight_strategy,
        "claims": claims,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate claim_citation quality and consistency")
    parser.add_argument("--claim-citation-file", default="final/claim_citation_final.json", help="Path to claim_citation JSON")
    parser.add_argument(
        "--reference-registry",
        default="data/topics/topic_001/reference_registry.json",
        help="Path to reference_registry JSON",
    )
    parser.add_argument("--output-report", default="runs/claim_citation_validation.json", help="Path to output report JSON")
    parser.add_argument("--min-coverage", type=float, default=0.90, help="Minimum acceptable citation coverage ratio")
    parser.add_argument(
        "--max-unsupported-rate",
        type=float,
        default=0.10,
        help="Maximum acceptable unsupported claim ratio",
    )
    parser.add_argument(
        "--schema-reference-registry",
        default="schemas/reference_registry.schema.json",
        help="Path to reference_registry schema JSON",
    )
    parser.add_argument(
        "--schema-claim-citation",
        default="schemas/claim_citation.schema.json",
        help="Path to claim_citation schema JSON",
    )
    parser.add_argument(
        "--schema-audit-report",
        default="schemas/audit_report.schema.json",
        help="Path to audit_report schema JSON",
    )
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
    claim_path = Path(args.claim_citation_file)
    registry_path = Path(args.reference_registry)
    report_path = Path(args.output_report)
    registry_schema_path = Path(args.schema_reference_registry)
    claim_schema_path = Path(args.schema_claim_citation)
    audit_schema_path = Path(args.schema_audit_report)

    expected_strategy = build_expected_strategy(args)
    claims_raw = load_json(claim_path)
    claim_schema = load_schema_file(claim_schema_path)
    validate_payload(claims_raw, claim_schema, schema_name=str(claim_schema_path))
    claim_doc, claims = normalize_claim_payload(claims_raw)
    actual_strategy = claim_doc.get("highlight_strategy", {})
    if not isinstance(actual_strategy, dict):
        actual_strategy = {}
    registry_ids = load_registry_ids(registry_path, registry_schema_path)

    total = len(claims)
    duplicate_claim_ids: set[str] = set()
    seen_ids: set[str] = set()
    structural_errors: list[str] = []
    unknown_cited_paper_ids: set[str] = set()
    empty_claim_text_ids: list[str] = []
    missing_evidence_spans_ids: list[str] = []
    covered = 0
    unsupported = 0

    for index, claim in enumerate(claims, start=1):
        missing = sorted(REQUIRED_FIELDS - set(claim.keys()))
        claim_id = str(claim.get("claim_id", f"_line_{index}")).strip()
        if missing:
            structural_errors.append(f"claim_id={claim_id} missing fields: {missing}")
            continue

        if claim_id in seen_ids:
            duplicate_claim_ids.add(claim_id)
        seen_ids.add(claim_id)

        claim_text = str(claim.get("claim_text", "")).strip()
        if not claim_text:
            empty_claim_text_ids.append(claim_id)

        cited_ids_raw = claim.get("cited_paper_ids", [])
        cited_ids: list[str] = []
        if isinstance(cited_ids_raw, list):
            for value in cited_ids_raw:
                if isinstance(value, str) and value.strip():
                    cited_ids.append(value.strip())
        else:
            structural_errors.append(f"claim_id={claim_id} has non-list cited_paper_ids")
            cited_ids = []

        status = str(claim.get("status", "")).strip().lower()
        is_covered = len(cited_ids) > 0
        is_unsupported = (not is_covered) or (status == "unsupported")
        if is_covered:
            covered += 1
        if is_unsupported:
            unsupported += 1

        for paper_id in cited_ids:
            if paper_id not in registry_ids:
                unknown_cited_paper_ids.add(paper_id)

        evidence_spans = claim.get("evidence_spans")
        if evidence_spans is None or (isinstance(evidence_spans, list) and len(evidence_spans) == 0):
            missing_evidence_spans_ids.append(claim_id)

    coverage = (covered / total) if total > 0 else 0.0
    unsupported_rate = (unsupported / total) if total > 0 else 1.0

    errors: list[str] = []
    warnings: list[str] = []
    strategy_mismatches = compare_strategy(actual_strategy, expected_strategy)

    if total == 0:
        errors.append("claim_citation is empty")
    if structural_errors:
        errors.append(f"structural errors: {len(structural_errors)}")
    if unknown_cited_paper_ids:
        errors.append(f"unknown cited paper IDs: {len(unknown_cited_paper_ids)}")
    if coverage < args.min_coverage:
        errors.append(f"coverage below threshold: {coverage:.4f} < {args.min_coverage:.4f}")
    if unsupported_rate > args.max_unsupported_rate:
        errors.append(f"unsupported rate above threshold: {unsupported_rate:.4f} > {args.max_unsupported_rate:.4f}")
    if strategy_mismatches:
        errors.append(f"highlight_strategy mismatch: {len(strategy_mismatches)} field(s)")
    if duplicate_claim_ids:
        warnings.append(f"duplicate claim_id values: {len(duplicate_claim_ids)}")
    if empty_claim_text_ids:
        warnings.append(f"empty claim_text: {len(empty_claim_text_ids)}")
    if missing_evidence_spans_ids:
        warnings.append(f"claims missing evidence_spans: {len(missing_evidence_spans_ids)}")

    report = {
        "ok": len(errors) == 0,
        "claim_citation_file": str(claim_path).replace("\\", "/"),
        "reference_registry": str(registry_path).replace("\\", "/"),
        "highlight_strategy": actual_strategy,
        "thresholds": {
            "min_coverage": args.min_coverage,
            "max_unsupported_rate": args.max_unsupported_rate,
        },
        "stats": {
            "total_claims": total,
            "covered_claims": covered,
            "unsupported_claims": unsupported,
            "coverage": round(coverage, 6),
            "unsupported_rate": round(unsupported_rate, 6),
            "unknown_cited_paper_ids": len(unknown_cited_paper_ids),
            "structural_errors": len(structural_errors),
            "strategy_mismatches": len(strategy_mismatches),
        },
        "errors": errors,
        "warnings": warnings,
        "details": {
            "strategy_mismatches": strategy_mismatches,
            "expected_highlight_strategy": expected_strategy,
            "duplicate_claim_ids": sorted(duplicate_claim_ids),
            "empty_claim_text_ids": sorted(empty_claim_text_ids),
            "missing_evidence_spans_ids": sorted(missing_evidence_spans_ids),
            "unknown_cited_paper_ids": sorted(unknown_cited_paper_ids),
            "structural_errors": structural_errors[:200],
        },
    }

    audit_schema = load_schema_file(audit_schema_path)
    validate_payload(report, audit_schema, schema_name=str(audit_schema_path))

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        "Done. "
        f"ok={report['ok']}, total={total}, coverage={coverage:.4f}, "
        f"unsupported_rate={unsupported_rate:.4f}, strategy={actual_strategy.get('strategy_id')}, "
        f"schema_validated={audit_schema_path}, output={report_path}"
    )

    if not report["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
