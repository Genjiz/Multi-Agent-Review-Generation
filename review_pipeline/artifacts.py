"""运行产物路径解析与文件写入辅助函数。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def resolve_run_output(run_dir: Path, relative_or_absolute: str) -> Path:
    """将产物路径统一解析为绝对路径。

    如果配置里已经给出绝对路径，则直接使用；否则默认挂到当前 `run_dir`
    下面，保持所有中间产物与最终产物集中落盘。
    """
    path = Path(relative_or_absolute)
    if path.is_absolute():
        return path
    return (run_dir / path).resolve()


def save_json(path: Path, payload: dict[str, Any]) -> None:
    """以 UTF-8 和稳定缩进格式写入 JSON 文件。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def save_markdown(path: Path, text: str) -> None:
    """写入 Markdown 文件，并确保父目录存在。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
