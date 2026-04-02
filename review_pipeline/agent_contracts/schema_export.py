"""从合同模型导出 JSON Schema 的辅助函数。"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel

from review_pipeline.agent_contracts.auditor import AuditorOutput
from review_pipeline.agent_contracts.common import ClaimCitation, ReferenceRegistry
from review_pipeline.agent_contracts.comparator import ComparatorOutput
from review_pipeline.agent_contracts.planner import PlannerOutput


SCHEMA_DRAFT_URL = "https://json-schema.org/draft/2020-12/schema"


@dataclass(frozen=True)
class SchemaBinding:
    """描述一个仓库内 schema 文件与合同模型的绑定关系。"""

    alias: str
    filename: str
    title: str
    schema_id: str
    model_cls: type[BaseModel]


def export_model_schema(
    model_cls: type[BaseModel],
    *,
    title: str | None = None,
    schema_id: str | None = None,
) -> dict:
    """导出给定 Pydantic 合同模型的 JSON Schema。"""

    schema = model_cls.model_json_schema()
    schema["$schema"] = SCHEMA_DRAFT_URL
    if title is not None:
        schema["title"] = title
    if schema_id is not None:
        schema["$id"] = schema_id
    return schema


def get_runtime_schema_bindings() -> list[SchemaBinding]:
    """返回当前运行时实际依赖的 schema 绑定表。"""

    return [
        SchemaBinding(
            alias="outline",
            filename="outline.schema.json",
            title="Planner Outline",
            schema_id="https://local.schemas/outline.schema.json",
            model_cls=PlannerOutput,
        ),
        SchemaBinding(
            alias="comparison_matrix",
            filename="comparison_matrix.schema.json",
            title="Comparator Comparison Matrix",
            schema_id="https://local.schemas/comparison_matrix.schema.json",
            model_cls=ComparatorOutput,
        ),
        SchemaBinding(
            alias="claim_citation",
            filename="claim_citation.schema.json",
            title="Claim Citation Mapping",
            schema_id="https://local.schemas/claim_citation.schema.json",
            model_cls=ClaimCitation,
        ),
        SchemaBinding(
            alias="audit_report",
            filename="audit_report.schema.json",
            title="Audit Report",
            schema_id="https://local.schemas/audit_report.schema.json",
            model_cls=AuditorOutput,
        ),
        SchemaBinding(
            alias="reference_registry",
            filename="reference_registry.schema.json",
            title="Reference Registry",
            schema_id="https://local.schemas/reference_registry.schema.json",
            model_cls=ReferenceRegistry,
        ),
    ]


def build_runtime_schema_bundle() -> dict[str, dict]:
    """按运行时别名导出当前全部 schema。"""

    bundle: dict[str, dict] = {}
    for binding in get_runtime_schema_bindings():
        bundle[binding.alias] = export_model_schema(
            binding.model_cls,
            title=binding.title,
            schema_id=binding.schema_id,
        )
    return bundle


def write_runtime_schema_bundle(output_dir: Path) -> dict[str, Path]:
    """将当前 schema 绑定表写入指定目录。"""

    output_dir.mkdir(parents=True, exist_ok=True)
    bundle = build_runtime_schema_bundle()
    written: dict[str, Path] = {}
    bindings_by_alias = {binding.alias: binding for binding in get_runtime_schema_bindings()}

    for alias, schema in bundle.items():
        target = output_dir / bindings_by_alias[alias].filename
        target.write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        written[alias] = target
    return written


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export runtime JSON Schemas from agent contract models")
    parser.add_argument("--output-dir", default="schemas", help="Directory to write exported schema files")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output_dir = Path(args.output_dir)
    written = write_runtime_schema_bundle(output_dir)
    print(json.dumps({key: str(path).replace("\\", "/") for key, path in written.items()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
