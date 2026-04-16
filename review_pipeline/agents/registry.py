"""agent 运行模块注册表。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AgentRegistration:
    """描述一个 agent 运行模块的注册信息。"""

    agent_name: str
    module_path: str
    run_function_name: str
    artifact_keys: tuple[str, ...]


def get_agent_registry() -> dict[str, AgentRegistration]:
    """返回当前支持的 5 个 agent 运行模块绑定。"""
    return {
        "planner": AgentRegistration(
            agent_name="planner",
            module_path="review_pipeline.agents.planner",
            run_function_name="run_planner_agent",
            artifact_keys=("planner_outline",),
        ),
        "comparator": AgentRegistration(
            agent_name="comparator",
            module_path="review_pipeline.agents.comparator",
            run_function_name="run_comparator_agent",
            artifact_keys=("comparison_matrix",),
        ),
        "section_writer": AgentRegistration(
            agent_name="section_writer",
            module_path="review_pipeline.agents.section_writer",
            run_function_name="run_section_writer_agent",
            artifact_keys=("section_draft", "claim_citation"),
        ),
        "intro_conclusion_writer": AgentRegistration(
            agent_name="intro_conclusion_writer",
            module_path="review_pipeline.agents.intro_conclusion_writer",
            run_function_name="run_intro_conclusion_writer_agent",
            artifact_keys=("intro_conclusion_draft", "review_structured_draft", "final_review"),
        ),
        "review_editor": AgentRegistration(
            agent_name="review_editor",
            module_path="review_pipeline.agents.review_editor",
            run_function_name="run_review_editor_agent",
            artifact_keys=("review_editor_draft", "review_structured_draft", "final_review"),
        ),
        "auditor": AgentRegistration(
            agent_name="auditor",
            module_path="review_pipeline.agents.auditor",
            run_function_name="run_auditor_agent",
            artifact_keys=("auditor_report", "audit_summary"),
        ),
    }
