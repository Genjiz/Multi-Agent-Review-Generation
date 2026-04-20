"""运行时 LLM profile 解析与 legacy 配置兼容层。"""

from __future__ import annotations

import os
from typing import Any, Mapping

from review_pipeline.llm.adapter import LLMRuntimeConfig


PROFILE_ENV_MAP: dict[str, tuple[str, str, str]] = {
    "deepseek": ("DEEPSEEK_MODEL", "DEEPSEEK_BASE_URL", "DEEPSEEK_API_KEY"),
    "minimax": ("MINIMAX_MODEL", "MINIMAX_BASE_URL", "MINIMAX_API_KEY"),
    "glm": ("GLM_MODEL", "GLM_BASE_URL", "GLM_API_KEY"),
    "qwen": ("QWEN_MODEL", "QWEN_BASE_URL", "QWEN_API_KEY"),
    "kimi": ("KIMI_MODEL", "KIMI_BASE_URL", "KIMI_API_KEY"),
}


def resolve_llm_profile(profile: str, env: Mapping[str, str] | None = None) -> dict[str, str]:
    """从环境变量解析命名 profile 的实际模型配置。"""
    normalized = str(profile or "").strip().lower()
    if normalized not in PROFILE_ENV_MAP:
        raise ValueError(f"Unsupported llm profile: {profile}")

    environment = os.environ if env is None else env
    model_env, base_url_env, api_key_env = PROFILE_ENV_MAP[normalized]
    model = str(environment.get(model_env, "")).strip()
    base_url = str(environment.get(base_url_env, "")).strip()
    if not model:
        raise ValueError(f"Missing model env var '{model_env}' for llm profile '{normalized}'")
    if not base_url:
        raise ValueError(f"Missing base_url env var '{base_url_env}' for llm profile '{normalized}'")
    return {
        "profile": normalized,
        "model": model,
        "base_url": base_url,
        "api_key_env": api_key_env,
    }


def resolve_runtime_llm_config(
    llm_cfg: dict[str, Any] | None,
    *,
    profile_override: str | None = None,
    env: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """将 runtime.llm 统一收口为可直接建模的配置。"""
    if llm_cfg is None:
        raise ValueError("runtime.llm must be configured in run.yaml")
    if not isinstance(llm_cfg, dict):
        raise ValueError("runtime.llm must be an object in run.yaml")

    resolved = dict(llm_cfg)
    profile = str(profile_override or resolved.get("profile") or "").strip().lower()
    if profile:
        resolved.update(resolve_llm_profile(profile, env=env))
        return resolved

    model = str(resolved.get("model") or "").strip()
    api_key_env = str(resolved.get("api_key_env") or "").strip()
    if not model or not api_key_env:
        raise ValueError("runtime.llm must configure profile or legacy model/api_key_env fields")
    return resolved


def apply_runtime_llm_profile_override(
    llm_cfg: dict[str, Any] | None,
    *,
    profile_override: str | None = None,
) -> dict[str, Any]:
    """仅覆盖并规范化 runtime.llm.profile，不解析环境变量。"""
    if llm_cfg is None:
        raise ValueError("runtime.llm must be configured in run.yaml")
    if not isinstance(llm_cfg, dict):
        raise ValueError("runtime.llm must be an object in run.yaml")

    resolved = dict(llm_cfg)
    profile = str(profile_override or resolved.get("profile") or "").strip().lower()
    if profile:
        if profile not in PROFILE_ENV_MAP:
            raise ValueError(f"Unsupported llm profile: {profile_override or resolved.get('profile')}")
        resolved["profile"] = profile
    return resolved


def build_llm_runtime_config(
    llm_cfg: dict[str, Any] | None,
    *,
    profile_override: str | None = None,
    env: Mapping[str, str] | None = None,
) -> tuple[LLMRuntimeConfig, dict[str, Any]]:
    """解析 profile/legacy 配置并生成可供 adapter 使用的 runtime config。"""
    resolved = resolve_runtime_llm_config(llm_cfg, profile_override=profile_override, env=env)
    environment = os.environ if env is None else env
    api_key_env = str(resolved.get("api_key_env") or "").strip()
    if not api_key_env:
        raise ValueError("runtime.llm.api_key_env must be configured in run.yaml")

    api_key = str(environment.get(api_key_env, "")).strip()
    if not api_key:
        raise ValueError(f"Missing API key for env var '{api_key_env}'. Set it in system env or project .env file.")

    extra_body_raw = resolved.get("extra_body")
    if extra_body_raw is not None and not isinstance(extra_body_raw, dict):
        raise ValueError("runtime.llm.extra_body must be an object in run.yaml")

    runtime_cfg = LLMRuntimeConfig(
        adapter=str(resolved.get("adapter")),
        model=str(resolved.get("model")),
        base_url=str(resolved.get("base_url")) if resolved.get("base_url") else None,
        api_key=api_key,
        temperature=float(resolved["temperature"]) if resolved.get("temperature") is not None else None,
        max_tokens=int(resolved["max_tokens"]) if resolved.get("max_tokens") is not None else None,
        max_retries=int(resolved["max_retries"]) if resolved.get("max_retries") is not None else None,
        timeout=float(resolved["timeout"]) if resolved.get("timeout") is not None else None,
        extra_body=dict(extra_body_raw) if isinstance(extra_body_raw, dict) else None,
    )
    return runtime_cfg, resolved
