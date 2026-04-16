"""从 Python 合同模型导出 agent I/O Markdown 文档。"""

from __future__ import annotations

import argparse
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from review_pipeline.agent_contracts.auditor import AuditorInput, AuditorOutput
from review_pipeline.agent_contracts.common import (
    AgentPaperContext,
    ClaimCitation,
    HighlightPayload,
    HighlightPayloadMeta,
    HighlightStrategy,
    ReferenceRegistry,
)
from review_pipeline.agent_contracts.comparator import ComparatorInput, ComparatorOutput
from review_pipeline.agent_contracts.intro_conclusion_writer import (
    IntroConclusionWriterInput,
    IntroConclusionWriterOutput,
)
from review_pipeline.agent_contracts.planner import PlannerInput, PlannerOutput
from review_pipeline.agent_contracts.review_editor import ReviewEditorInput, ReviewEditorOutput
from review_pipeline.agent_contracts.section_writer import (
    SectionWriterSectionInput,
    SectionWriterSectionOutput,
)


@dataclass(frozen=True)
class SharedModelBinding:
    """描述一个共享合同模型在导出文档中的展示方式。"""

    title: str
    model_cls: type[BaseModel]
    summary: str


@dataclass(frozen=True)
class AgentDocBinding:
    """描述一个 agent 的输入输出合同、prompt 与 schema 快照绑定。"""

    title: str
    prompt_path: str
    input_model_cls: type[BaseModel]
    output_model_cls: type[BaseModel]
    schema_path: str | None = None
    schema_note: str | None = None


@dataclass(frozen=True)
class FieldRow:
    """描述文档表格中的一行字段信息。"""

    path: str
    type_name: str
    required: str
    description: str


def get_shared_model_bindings() -> list[SharedModelBinding]:
    """返回需要写入共享对象章节的合同模型绑定。"""

    return [
        SharedModelBinding(
            title="HighlightStrategy",
            model_cls=HighlightStrategy,
            summary="整次运行共享的高亮策略对象，负责固定 representation、source、injection_mode 等实验变量。",
        ),
        SharedModelBinding(
            title="AgentPaperContext",
            model_cls=AgentPaperContext,
            summary="传递给各 agent 的基础论文视图，不再直接暴露原始 highlights 字段。",
        ),
        SharedModelBinding(
            title="HighlightPayload",
            model_cls=HighlightPayload,
            summary="runtime 根据当前 representation 选中的预计算高亮工件，按注入策略选择性透传给各 agent。",
        ),
        SharedModelBinding(
            title="HighlightPayloadMeta",
            model_cls=HighlightPayloadMeta,
            summary="与 HighlightPayload 配套的附加元数据，记录 representation、schema_version、strategy_id 与工件路径。",
        ),
        SharedModelBinding(
            title="ReferenceRegistry",
            model_cls=ReferenceRegistry,
            summary="整次运行共享的引用注册表真值，约束 paper_id 到引用条目的稳定映射关系。当前不由某个 agent 生成，而是主流程在调用各 agent 之前通过代码预先构建。",
        ),
        SharedModelBinding(
            title="ClaimCitation",
            model_cls=ClaimCitation,
            summary="正文中论断与证据来源的映射对象。它不是正文，也不是引用表，而是正文论断和证据之间的结构化对照表；当前实现中由 runtime 聚合各章 section_claim_trace 形成，再继续传给 intro_conclusion_writer、review_editor 与 auditor。",
        ),
    ]


def get_agent_doc_bindings() -> list[AgentDocBinding]:
    """返回需要导出到 Markdown 的 agent 绑定表。"""

    return [
        AgentDocBinding(
            title="Planner",
            prompt_path="prompts/planner.md",
            schema_path="schemas/outline.schema.json",
            input_model_cls=PlannerInput,
            output_model_cls=PlannerOutput,
        ),
        AgentDocBinding(
            title="Comparator",
            prompt_path="prompts/comparator.md",
            schema_path="schemas/comparison_matrix.schema.json",
            input_model_cls=ComparatorInput,
            output_model_cls=ComparatorOutput,
        ),
        AgentDocBinding(
            title="Section Writer",
            prompt_path="prompts/section_writer.md",
            schema_path="schemas/claim_citation.schema.json",
            schema_note="当前 schema 快照用于兼容校验 `claim_citation` 子对象，而不是整份 SectionWriterOutput。",
            input_model_cls=SectionWriterSectionInput,
            output_model_cls=SectionWriterSectionOutput,
        ),
        AgentDocBinding(
            title="Intro / Conclusion Writer",
            prompt_path="prompts/intro_conclusion_writer.md",
            schema_note="当前阶段没有独立的仓库内 schema 快照，结构真值由 IntroConclusionWriterOutput 直接承载。",
            input_model_cls=IntroConclusionWriterInput,
            output_model_cls=IntroConclusionWriterOutput,
        ),
        AgentDocBinding(
            title="Review Editor",
            prompt_path="prompts/review_editor.md",
            schema_note="当前阶段没有独立的仓库内 schema 快照，结构真值由 ReviewEditorOutput 直接承载。",
            input_model_cls=ReviewEditorInput,
            output_model_cls=ReviewEditorOutput,
        ),
        AgentDocBinding(
            title="Auditor",
            prompt_path="prompts/auditor.md",
            schema_path="schemas/audit_report.schema.json",
            input_model_cls=AuditorInput,
            output_model_cls=AuditorOutput,
        ),
    ]


def render_agent_contracts_doc(root: Path, output_path: Path | None = None) -> str:
    """根据合同模型绑定表生成完整的 Markdown 文档文本。"""

    doc_path = output_path or root / "docs" / "architecture" / "agent-io-contracts.md"
    lines = [
        "# Agent I/O Contracts",
        "",
        "## 1. 文档定位",
        "",
        "本文档由 `review_pipeline/agent_contracts/doc_export.py` 自动生成，结构真值来自 Python 合同模型。",
        "它的职责是为人类阅读者提供统一入口，帮助快速理解共享对象、6 个 agent 的输入输出字段及其语义。",
        "",
        "当前约束如下：",
        "",
        "1. `review_pipeline/agent_contracts/*.py` 是 agent I/O 结构的唯一主真值。",
        "2. `prompts/*.md` 只承担行为说明，不再承担字段主定义。",
        "3. `schemas/*.schema.json` 是从合同模型导出的兼容快照，用于现有校验链读取。",
        "4. 当前下游如何消费这些对象、哪些地方仍是过渡实现，请查看 `docs/architecture/current-system-architecture.md`。",
        "",
        "## 2. 共享对象",
        "",
    ]

    for index, binding in enumerate(get_shared_model_bindings(), start=1):
        lines.extend(_render_shared_model_section(index, binding))

    lines.extend(
        [
            "## 3. Agent 合同总览",
            "",
            "| Agent | 输入模型 | 输出模型 | Prompt | Schema 快照 |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for binding in get_agent_doc_bindings():
        prompt_link = _markdown_link(binding.prompt_path, doc_path, root)
        schema_link = _markdown_link(binding.schema_path, doc_path, root) if binding.schema_path else "无"
        lines.append(
            f"| {binding.title} | `{binding.input_model_cls.__name__}` | `{binding.output_model_cls.__name__}` | {prompt_link} | {schema_link} |"
        )
    lines.append("")

    for index, binding in enumerate(get_agent_doc_bindings(), start=4):
        lines.extend(_render_agent_section(index, binding, root, doc_path))

    return "\n".join(lines).rstrip() + "\n"


def write_agent_contracts_doc(root: Path, output_path: Path | None = None) -> Path:
    """将导出的 Markdown 文档写入仓库内指定位置。"""

    target = output_path or root / "docs" / "architecture" / "agent-io-contracts.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_agent_contracts_doc(root, target), encoding="utf-8")
    return target


def _render_shared_model_section(index: int, binding: SharedModelBinding) -> list[str]:
    rows = _collect_field_rows(binding.model_cls)
    lines = [
        f"### 2.{index} `{binding.title}`",
        "",
        binding.summary,
        "",
        f"来源模型：`{binding.model_cls.__module__}.{binding.model_cls.__name__}`",
        "",
    ]
    lines.extend(_render_field_table(rows))
    lines.append("")
    return lines


def _render_agent_section(index: int, binding: AgentDocBinding, root: Path, doc_path: Path) -> list[str]:
    prompt_link = _markdown_link(binding.prompt_path, doc_path, root)
    schema_link = _markdown_link(binding.schema_path, doc_path, root) if binding.schema_path else "无"
    lines = [
        f"## {index}. {binding.title}",
        "",
        f"对应 prompt：{prompt_link}",
        f"对应 schema 快照：{schema_link}",
    ]
    if binding.schema_note:
        lines.append(binding.schema_note)
    lines.extend(
        [
            "",
            f"### {index}.1 输入模型 `{binding.input_model_cls.__name__}`",
            "",
        ]
    )
    lines.extend(_render_field_table(_collect_field_rows(binding.input_model_cls)))
    lines.extend(
        [
            "",
            f"### {index}.2 输出模型 `{binding.output_model_cls.__name__}`",
            "",
        ]
    )
    lines.extend(_render_field_table(_collect_field_rows(binding.output_model_cls)))
    lines.append("")
    return lines


def _render_field_table(rows: list[FieldRow]) -> list[str]:
    lines = [
        "| 字段路径 | 类型 | 必填 | 含义 |",
        "| --- | --- | --- | --- |",
    ]
    for row in rows:
        description = row.description or "无额外说明"
        lines.append(f"| `{row.path}` | `{row.type_name}` | {row.required} | {description} |")
    return lines


def _collect_field_rows(model_cls: type[BaseModel]) -> list[FieldRow]:
    schema = model_cls.model_json_schema()
    defs = schema.get("$defs", {})
    rows: list[FieldRow] = []
    _append_object_rows(schema=schema, defs=defs, path_prefix="", rows=rows, seen_paths=set())
    return rows


def _append_object_rows(
    schema: dict[str, Any],
    defs: dict[str, Any],
    path_prefix: str,
    rows: list[FieldRow],
    seen_paths: set[str],
) -> None:
    required_fields = set(schema.get("required", []))
    for name, spec in schema.get("properties", {}).items():
        field_path = f"{path_prefix}.{name}" if path_prefix else name
        resolved_spec = _resolve_schema(spec, defs)
        rows.append(
            FieldRow(
                path=field_path,
                type_name=_describe_schema_type(spec, defs),
                required="是" if name in required_fields else "否",
                description=_extract_description(spec, resolved_spec),
            )
        )
        _append_nested_rows(
            field_path=field_path,
            spec=resolved_spec,
            defs=defs,
            rows=rows,
            seen_paths=seen_paths,
        )


def _append_nested_rows(
    field_path: str,
    spec: dict[str, Any],
    defs: dict[str, Any],
    rows: list[FieldRow],
    seen_paths: set[str],
) -> None:
    if field_path in seen_paths:
        return

    if spec.get("type") == "array" and isinstance(spec.get("items"), dict):
        item_spec = _resolve_schema(spec["items"], defs)
        if _has_object_fields(item_spec):
            seen_paths.add(field_path)
            _append_object_rows(
                schema=item_spec,
                defs=defs,
                path_prefix=f"{field_path}[]",
                rows=rows,
                seen_paths=seen_paths,
            )
        return

    if spec.get("type") == "object" and isinstance(spec.get("additionalProperties"), dict):
        value_spec = _resolve_schema(spec["additionalProperties"], defs)
        if _has_object_fields(value_spec):
            seen_paths.add(field_path)
            _append_object_rows(
                schema=value_spec,
                defs=defs,
                path_prefix=f"{field_path}.{{key}}",
                rows=rows,
                seen_paths=seen_paths,
            )
        return

    if _has_object_fields(spec):
        seen_paths.add(field_path)
        _append_object_rows(
            schema=spec,
            defs=defs,
            path_prefix=field_path,
            rows=rows,
            seen_paths=seen_paths,
        )


def _describe_schema_type(spec: dict[str, Any], defs: dict[str, Any]) -> str:
    if "$ref" in spec:
        return str(spec["$ref"]).rsplit("/", 1)[-1]

    if "allOf" in spec:
        candidates = [_describe_schema_type(item, defs) for item in spec["allOf"] if isinstance(item, dict)]
        return " & ".join(candidate for candidate in candidates if candidate) or "object"

    if "anyOf" in spec:
        candidates = [
            _describe_schema_type(item, defs)
            for item in spec["anyOf"]
            if isinstance(item, dict) and item.get("type") != "null"
        ]
        return " | ".join(candidate for candidate in candidates if candidate) or "unknown"

    if spec.get("enum"):
        values = ", ".join(str(item) for item in spec["enum"])
        return f"enum[{values}]"

    field_type = spec.get("type")
    if field_type == "array" and isinstance(spec.get("items"), dict):
        return f"list[{_describe_schema_type(spec['items'], defs)}]"

    if field_type == "object":
        if isinstance(spec.get("additionalProperties"), dict):
            value_type = _describe_schema_type(spec["additionalProperties"], defs)
            return f"dict[str, {value_type}]"
        return "object"

    if isinstance(field_type, str):
        return field_type

    resolved = _resolve_schema(spec, defs)
    resolved_type = resolved.get("type")
    if isinstance(resolved_type, str):
        return resolved_type
    return "unknown"


def _resolve_schema(spec: dict[str, Any], defs: dict[str, Any]) -> dict[str, Any]:
    if "$ref" in spec:
        ref_name = str(spec["$ref"]).rsplit("/", 1)[-1]
        resolved = defs.get(ref_name, {})
        if isinstance(resolved, dict):
            merged = dict(resolved)
            if spec.get("description") and not merged.get("description"):
                merged["description"] = spec["description"]
            return merged

    if "allOf" in spec:
        for item in spec["allOf"]:
            if isinstance(item, dict) and "$ref" in item:
                resolved = _resolve_schema(item, defs)
                if spec.get("description") and not resolved.get("description"):
                    resolved["description"] = spec["description"]
                return resolved

    return spec


def _extract_description(spec: dict[str, Any], resolved_spec: dict[str, Any]) -> str:
    if spec.get("description"):
        return str(spec["description"]).strip()
    if resolved_spec.get("description"):
        return str(resolved_spec["description"]).strip()
    return ""


def _has_object_fields(spec: dict[str, Any]) -> bool:
    return isinstance(spec.get("properties"), dict) and bool(spec["properties"])


def _markdown_link(relative_path: str | None, doc_path: Path, root: Path) -> str:
    if not relative_path:
        return "无"
    target = (root / relative_path).resolve()
    # 使用相对文档位置的稳定链接，避免 worktree 或机器绝对路径进入仓库快照。
    relative_target = os.path.relpath(target, start=doc_path.parent.resolve()).replace("\\", "/")
    return f"[{Path(relative_path).name}]({relative_target})"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export agent I/O Markdown documentation from contract models")
    parser.add_argument("--output", default="docs/architecture/agent-io-contracts.md", help="Markdown output path")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = Path(__file__).resolve().parents[2]
    output_path = (root / args.output).resolve()
    written = write_agent_contracts_doc(root, output_path)
    print(str(written).replace("\\", "/"))


if __name__ == "__main__":
    main()
