"""流水线运行时的环境变量加载辅助函数。"""

from __future__ import annotations

import os
from pathlib import Path


def parse_dotenv_lines(text: str) -> dict[str, str]:
    """解析 `.env` 文本为键值对。

    当前实现支持：

    1. 空行与注释行
    2. 可选 `export ` 前缀
    3. 单引号或双引号包裹的值
    """
    env_map: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            continue
        if (
            (value.startswith('"') and value.endswith('"'))
            or (value.startswith("'") and value.endswith("'"))
        ):
            value = value[1:-1]
        env_map[key] = value
    return env_map


def load_dotenv_if_exists(dotenv_path: Path) -> dict[str, str]:
    """在 `.env` 存在时加载其中的键值，但不覆盖已有系统环境变量。"""
    if not dotenv_path.exists():
        return {}
    text = dotenv_path.read_text(encoding="utf-8")
    env_map = parse_dotenv_lines(text)
    for key, value in env_map.items():
        # 真实运行时以外部显式设置的环境变量为准，`.env` 只做补缺。
        os.environ.setdefault(key, value)
    return env_map
