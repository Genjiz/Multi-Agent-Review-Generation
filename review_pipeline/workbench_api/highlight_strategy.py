from __future__ import annotations


INJECTION_MODE_TOKENS = {
    "none": "none",
    "planner_only": "po",
    "section_writer_only": "swo",
    "planner_and_section_writer": "psw",
    "all_highlight_consumers": "ahc",
}


def derive_strategy_id(
    representation: str | None,
    injection_mode: str | None,
    *,
    version: str = "v1",
) -> str | None:
    """根据当前研究亮点配置派生稳定的 strategy_id。"""
    if not representation or not injection_mode:
        return None

    if representation == "none" or injection_mode == "none":
        if representation == "none" and injection_mode == "none":
            return f"hs_none_none_{version}"
        return None

    mode_token = INJECTION_MODE_TOKENS.get(injection_mode)
    if mode_token is None:
        return None
    return f"hs_{representation}_{mode_token}_{version}"
