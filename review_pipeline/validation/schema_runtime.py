"""Runtime JSON Schema validation helpers."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any


class SchemaValidationError(ValueError):
    """Raised when payload does not satisfy a schema."""


def load_json_file(path: Path) -> Any:
    if not path.exists():
        raise FileNotFoundError(f"JSON file not found: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON file: {path} ({exc})") from exc


def load_schema_file(path: Path) -> dict[str, Any]:
    data = load_json_file(path)
    if not isinstance(data, dict):
        raise ValueError(f"Invalid schema file: {path} (schema root must be object)")
    return data


def validate_payload(payload: Any, schema: dict[str, Any], schema_name: str = "schema") -> None:
    try:
        from jsonschema import Draft202012Validator  # type: ignore
    except Exception:
        _validate_fallback(payload, schema, schema_name=schema_name)
        return

    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(payload), key=lambda e: list(e.absolute_path))
    if errors:
        err = errors[0]
        location = _format_path(list(err.absolute_path))
        raise SchemaValidationError(f"{schema_name} validation failed at {location}: {err.message}")


def validate_json_file(json_path: Path, schema_path: Path, schema_name: str | None = None) -> Any:
    payload = load_json_file(json_path)
    schema = load_schema_file(schema_path)
    validate_payload(payload, schema, schema_name=schema_name or str(schema_path))
    return payload


def _validate_fallback(payload: Any, schema: dict[str, Any], schema_name: str) -> None:
    try:
        _validate_node(payload, schema, root_schema=schema, path=[])
    except SchemaValidationError as exc:
        raise SchemaValidationError(f"{schema_name} validation failed: {exc}") from exc


def _validate_node(value: Any, schema: dict[str, Any], root_schema: dict[str, Any], path: list[Any]) -> None:
    if not isinstance(schema, dict):
        raise SchemaValidationError(f"{_format_path(path)}: schema node must be object")

    if "$ref" in schema:
        ref_schema = _resolve_ref(schema["$ref"], root_schema)
        _validate_node(value, ref_schema, root_schema, path)

    if "oneOf" in schema:
        candidates = schema.get("oneOf")
        if not isinstance(candidates, list) or not candidates:
            raise SchemaValidationError(f"{_format_path(path)}: oneOf must be non-empty array")
        errors: list[str] = []
        for idx, candidate in enumerate(candidates):
            try:
                _validate_node(value, candidate, root_schema, path)
                break
            except SchemaValidationError as exc:
                errors.append(f"oneOf[{idx}] {exc}")
        else:
            joined = "; ".join(errors[:3])
            raise SchemaValidationError(f"{_format_path(path)}: no oneOf schema matched ({joined})")

    if "anyOf" in schema:
        candidates = schema.get("anyOf")
        if not isinstance(candidates, list) or not candidates:
            raise SchemaValidationError(f"{_format_path(path)}: anyOf must be non-empty array")
        for candidate in candidates:
            try:
                _validate_node(value, candidate, root_schema, path)
                break
            except SchemaValidationError:
                continue
        else:
            raise SchemaValidationError(f"{_format_path(path)}: no anyOf schema matched")

    if "allOf" in schema:
        candidates = schema.get("allOf")
        if not isinstance(candidates, list):
            raise SchemaValidationError(f"{_format_path(path)}: allOf must be array")
        for candidate in candidates:
            _validate_node(value, candidate, root_schema, path)

    if "const" in schema and value != schema["const"]:
        raise SchemaValidationError(f"{_format_path(path)}: expected const {schema['const']!r}")

    if "enum" in schema:
        enum_values = schema["enum"]
        if isinstance(enum_values, list):
            if value not in enum_values:
                raise SchemaValidationError(f"{_format_path(path)}: {value!r} not in enum {enum_values!r}")
        else:
            raise SchemaValidationError(f"{_format_path(path)}: enum must be array")

    if "type" in schema:
        if not _type_matches(value, schema["type"]):
            raise SchemaValidationError(
                f"{_format_path(path)}: expected type {schema['type']!r}, got {type(value).__name__}"
            )

    if isinstance(value, dict):
        _validate_object(value, schema, root_schema, path)
    elif isinstance(value, list):
        _validate_array(value, schema, root_schema, path)
    elif isinstance(value, str):
        _validate_string(value, schema, path)
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        _validate_number(value, schema, path)


def _validate_object(value: dict[str, Any], schema: dict[str, Any], root_schema: dict[str, Any], path: list[Any]) -> None:
    required = schema.get("required")
    if isinstance(required, list):
        for key in required:
            if isinstance(key, str) and key not in value:
                raise SchemaValidationError(f"{_format_path(path)}: missing required property {key!r}")

    min_properties = schema.get("minProperties")
    if isinstance(min_properties, int) and len(value) < min_properties:
        raise SchemaValidationError(
            f"{_format_path(path)}: object has {len(value)} properties, minProperties={min_properties}"
        )

    properties = schema.get("properties")
    if not isinstance(properties, dict):
        properties = {}

    for key, subschema in properties.items():
        if key in value:
            if not isinstance(subschema, dict):
                raise SchemaValidationError(f"{_format_path(path + [key])}: schema for property {key!r} must be object")
            _validate_node(value[key], subschema, root_schema, path + [key])

    known_keys = set(properties.keys())
    extra_keys = [key for key in value.keys() if key not in known_keys]
    additional = schema.get("additionalProperties", True)

    if additional is False and extra_keys:
        raise SchemaValidationError(f"{_format_path(path)}: additional properties not allowed: {extra_keys!r}")

    if isinstance(additional, dict):
        for key in extra_keys:
            _validate_node(value[key], additional, root_schema, path + [key])


def _validate_array(value: list[Any], schema: dict[str, Any], root_schema: dict[str, Any], path: list[Any]) -> None:
    min_items = schema.get("minItems")
    if isinstance(min_items, int) and len(value) < min_items:
        raise SchemaValidationError(f"{_format_path(path)}: array has {len(value)} items, minItems={min_items}")

    if schema.get("uniqueItems") is True:
        seen: set[str] = set()
        for idx, item in enumerate(value):
            token = json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
            if token in seen:
                raise SchemaValidationError(f"{_format_path(path + [idx])}: duplicate item for uniqueItems=true")
            seen.add(token)

    items_schema = schema.get("items")
    if isinstance(items_schema, dict):
        for idx, item in enumerate(value):
            _validate_node(item, items_schema, root_schema, path + [idx])


def _validate_string(value: str, schema: dict[str, Any], path: list[Any]) -> None:
    min_length = schema.get("minLength")
    if isinstance(min_length, int) and len(value) < min_length:
        raise SchemaValidationError(f"{_format_path(path)}: string length {len(value)} < minLength={min_length}")

    pattern = schema.get("pattern")
    if isinstance(pattern, str) and re.search(pattern, value) is None:
        raise SchemaValidationError(f"{_format_path(path)}: {value!r} does not match pattern {pattern!r}")

    text_format = schema.get("format")
    if text_format == "date-time" and not _is_valid_datetime(value):
        raise SchemaValidationError(f"{_format_path(path)}: {value!r} is not a valid date-time")


def _validate_number(value: int | float, schema: dict[str, Any], path: list[Any]) -> None:
    minimum = schema.get("minimum")
    if isinstance(minimum, (int, float)) and value < minimum:
        raise SchemaValidationError(f"{_format_path(path)}: {value} < minimum={minimum}")
    maximum = schema.get("maximum")
    if isinstance(maximum, (int, float)) and value > maximum:
        raise SchemaValidationError(f"{_format_path(path)}: {value} > maximum={maximum}")


def _type_matches(value: Any, expected: Any) -> bool:
    if isinstance(expected, list):
        return any(_type_matches(value, item) for item in expected)
    if not isinstance(expected, str):
        return True
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return (isinstance(value, int) and not isinstance(value, bool)) or isinstance(value, float)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    return True


def _resolve_ref(ref: Any, root_schema: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(ref, str):
        raise SchemaValidationError(f"Unsupported $ref value: {ref!r}")
    if not ref.startswith("#/"):
        raise SchemaValidationError(f"Only local refs are supported in fallback validator: {ref!r}")

    node: Any = root_schema
    for token in ref[2:].split("/"):
        key = token.replace("~1", "/").replace("~0", "~")
        if not isinstance(node, dict) or key not in node:
            raise SchemaValidationError(f"Unresolvable $ref: {ref!r}")
        node = node[key]
    if not isinstance(node, dict):
        raise SchemaValidationError(f"$ref does not point to object schema: {ref!r}")
    return node


def _format_path(path: list[Any]) -> str:
    if not path:
        return "$"
    parts: list[str] = ["$"]
    for item in path:
        if isinstance(item, int):
            parts.append(f"[{item}]")
        else:
            parts.append(f".{item}")
    return "".join(parts)


def _is_valid_datetime(text: str) -> bool:
    candidate = text.replace("Z", "+00:00")
    try:
        datetime.fromisoformat(candidate)
    except ValueError:
        return False
    return True
