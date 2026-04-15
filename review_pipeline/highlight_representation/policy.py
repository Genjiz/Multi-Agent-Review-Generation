"""高亮表征注入策略编译。"""

from __future__ import annotations


HIGHLIGHT_CONSUMER_AGENTS = (
    "planner",
    "comparator",
    "section_writer",
    "intro_conclusion_writer",
    "auditor",
)


def build_agent_visibility(injection_mode: str) -> dict[str, bool]:
    """将 injection_mode 编译成各 agent 的可见性矩阵。"""

    visible_agents_by_mode = {
        "none": set(),
        "planner_only": {"planner"},
        "section_writer_only": {"section_writer"},
        "planner_and_section_writer": {"planner", "section_writer"},
        "all_highlight_consumers": set(HIGHLIGHT_CONSUMER_AGENTS),
    }
    if injection_mode not in visible_agents_by_mode:
        raise ValueError(f"Unsupported highlight injection_mode: {injection_mode}")

    visible_agents = visible_agents_by_mode[injection_mode]
    return {agent: agent in visible_agents for agent in HIGHLIGHT_CONSUMER_AGENTS}
