"""DeepSeek 官方后端的单元专属配置入口。"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping


BASE_URL_VARIABLE = "LLM_DEEPSEEK_OFFICIAL_BASE_URL"
API_KEY_VARIABLE = "LLM_DEEPSEEK_OFFICIAL_API_KEY"
API_STYLE_VARIABLE = "LLM_DEEPSEEK_OFFICIAL_API_STYLE"
MODEL_VARIABLE = "LLM_DEEPSEEK_OFFICIAL_DEEPSEEK_REASONER_MODEL"
REQUIRED_VARIABLES = (
    BASE_URL_VARIABLE,
    API_KEY_VARIABLE,
    API_STYLE_VARIABLE,
    MODEL_VARIABLE,
)


class ConfigurationError(RuntimeError):
    """实验单元所需配置缺失或不合法。"""


@dataclass(frozen=True, slots=True)
class DeepSeekConfig:
    """DeepSeek reasoner 的请求配置。"""

    base_url: str
    api_key: str
    api_style: str
    model: str
    timeout_seconds: float = 180.0
    max_retries: int = 2
    retry_base_seconds: float = 2.0


def load_config(
    *,
    project_root: Path,
    env: Mapping[str, str | None] | None = None,
) -> DeepSeekConfig:
    """从根目录 `.env` 和进程环境读取本单元需要的四个变量。"""

    values = _load_environment(Path(project_root), env)
    missing = [name for name in REQUIRED_VARIABLES if not str(values.get(name) or "").strip()]
    if missing:
        raise ConfigurationError("缺少必要环境变量：" + ", ".join(missing))

    api_style = str(values[API_STYLE_VARIABLE]).strip().lower()
    if api_style != "openai":
        raise ConfigurationError(
            f"{API_STYLE_VARIABLE} 必须为 openai；当前配置不受本实验单元支持"
        )
    return DeepSeekConfig(
        base_url=str(values[BASE_URL_VARIABLE]).strip(),
        api_key=str(values[API_KEY_VARIABLE]).strip(),
        api_style=api_style,
        model=str(values[MODEL_VARIABLE]).strip(),
    )


def _load_environment(
    project_root: Path,
    env: Mapping[str, str | None] | None,
) -> dict[str, str | None]:
    if env is not None:
        return {name: env.get(name) for name in REQUIRED_VARIABLES}

    env_path = project_root.resolve() / ".env"
    file_values: dict[str, str | None] = {}
    if env_path.is_file():
        try:
            from dotenv import dotenv_values
        except ImportError as exc:
            raise ConfigurationError("读取 .env 需要已安装的 python-dotenv") from exc
        file_values.update(dotenv_values(env_path, encoding="utf-8"))
    for name in REQUIRED_VARIABLES:
        if name in os.environ:
            file_values[name] = os.environ[name]
    return {name: file_values.get(name) for name in REQUIRED_VARIABLES}
