"""正式生成结果提交前的无模型校验。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_json_object(path: Path, *, label: str) -> dict[str, Any]:
    """加载 JSON 对象，并用稳定标签报告错误。"""

    if not path.is_file():
        raise ValueError(f"缺少 {label}：{path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{label} 不是有效 JSON：{path}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"{label} 必须是 JSON 对象：{path}")
    return payload


def require_nonempty_text(path: Path, *, label: str) -> str:
    """读取不可为空的 UTF-8 文本。"""

    if not path.is_file():
        raise ValueError(f"缺少 {label}：{path}")
    content = path.read_text(encoding="utf-8")
    if not content.strip():
        raise ValueError(f"{label} 不能为空：{path}")
    return content
