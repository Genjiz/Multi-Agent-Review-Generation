"""从合同模型生成可注入 prompt 的格式说明文本。"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


def render_model_instructions(model_cls: type[BaseModel]) -> str:
    """根据合同模型递归生成字段与语义说明。"""

    schema = model_cls.model_json_schema()
    lines = [
        "输出必须是一个 JSON 对象，并包含以下字段：",
    ]
    defs = schema.get("$defs", {})
    _append_object_fields(
        schema=schema,
        defs=defs,
        path_prefix="",
        lines=lines,
        seen_paths=set(),
    )
    return "\n".join(lines)


def _append_object_fields(
    schema: dict[str, Any],
    defs: dict[str, Any],
    path_prefix: str,
    lines: list[str],
    seen_paths: set[str],
) -> None:
    required_fields = set(schema.get("required", []))
    for name, spec in schema.get("properties", {}).items():
        field_path = f"{path_prefix}.{name}" if path_prefix else name
        resolved_spec = _resolve_schema(spec, defs)
        description = _extract_description(spec, resolved_spec)
        required_text = "必填" if name in required_fields else "可选"
        lines.append(f"- {field_path}（{required_text}）：{description}" if description else f"- {field_path}（{required_text}）")
        _append_nested_fields(
            field_path=field_path,
            spec=resolved_spec,
            defs=defs,
            lines=lines,
            seen_paths=seen_paths,
        )


def _append_nested_fields(
    field_path: str,
    spec: dict[str, Any],
    defs: dict[str, Any],
    lines: list[str],
    seen_paths: set[str],
) -> None:
    if field_path in seen_paths:
        return

    if spec.get("type") == "array" and isinstance(spec.get("items"), dict):
        item_spec = _resolve_schema(spec["items"], defs)
        if _has_object_fields(item_spec):
            seen_paths.add(field_path)
            _append_object_fields(
                schema=item_spec,
                defs=defs,
                path_prefix=f"{field_path}[]",
                lines=lines,
                seen_paths=seen_paths,
            )
        return

    if _has_object_fields(spec):
        seen_paths.add(field_path)
        _append_object_fields(
            schema=spec,
            defs=defs,
            path_prefix=field_path,
            lines=lines,
            seen_paths=seen_paths,
        )


def _resolve_schema(spec: dict[str, Any], defs: dict[str, Any]) -> dict[str, Any]:
    if "$ref" in spec:
        ref = str(spec["$ref"])
        ref_name = ref.rsplit("/", 1)[-1]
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
