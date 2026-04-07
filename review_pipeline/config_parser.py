"""项目受限 YAML 子集解析器。"""

from __future__ import annotations

from typing import Any


def parse_simple_yaml(text: str) -> dict[str, Any]:
    """解析当前项目使用的受限 YAML 子集。"""

    lines = text.splitlines()
    root: dict[str, Any] = {}
    stack: list[tuple[int, Any]] = [(-1, root)]

    for index, raw in enumerate(lines):
        if not raw.strip():
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()

        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]

        if stripped.startswith("- "):
            if not isinstance(parent, list):
                raise ValueError(f"Line {index + 1}: list item under non-list container")
            parent.append(_parse_scalar(stripped[2:].strip()))
            continue

        if ":" not in stripped:
            raise ValueError(f"Line {index + 1}: invalid mapping line: {stripped}")
        key, value = stripped.split(":", 1)
        key = key.strip()
        value = value.strip()

        if value:
            if not isinstance(parent, dict):
                raise ValueError(f"Line {index + 1}: key-value under non-dict container")
            parent[key] = _parse_scalar(value)
            continue

        lookahead = _next_non_empty(lines, index + 1)
        child: Any = {}
        if lookahead is not None:
            _, next_raw = lookahead
            next_indent = len(next_raw) - len(next_raw.lstrip(" "))
            next_stripped = next_raw.strip()
            if next_indent > indent and next_stripped.startswith("- "):
                child = []
        if not isinstance(parent, dict):
            raise ValueError(f"Line {index + 1}: nested key under non-dict container")
        parent[key] = child
        stack.append((indent, child))

    return root


def _parse_scalar(token: str) -> Any:
    token = token.strip()
    if token in {"true", "True"}:
        return True
    if token in {"false", "False"}:
        return False
    if token in {"null", "None", "~"}:
        return None
    if token.startswith("[") and token.endswith("]"):
        inner = token[1:-1].strip()
        if not inner:
            return []
        parts = [part.strip() for part in inner.split(",")]
        return [_parse_scalar(part) for part in parts]
    if (
        (token.startswith('"') and token.endswith('"'))
        or (token.startswith("'") and token.endswith("'"))
    ):
        return token[1:-1]
    try:
        return int(token)
    except ValueError:
        pass
    try:
        return float(token)
    except ValueError:
        pass
    return token


def _next_non_empty(lines: list[str], start: int) -> tuple[int, str] | None:
    for index in range(start, len(lines)):
        raw = lines[index]
        if raw.strip():
            return index, raw
    return None
