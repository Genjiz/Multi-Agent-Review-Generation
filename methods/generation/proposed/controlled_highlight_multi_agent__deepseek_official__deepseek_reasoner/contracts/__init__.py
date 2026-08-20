"""本实验单元的 agent 输出合同。"""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from .comparator import ComparatorSubthemeInput, ComparatorSubthemeOutput
from .fulltext_coordinator import (
    FulltextCoordinatorInitialInput,
    FulltextCoordinatorInitialOutput,
)
from .evidence_verifier import (
    EvidenceVerifierInitialInput,
    EvidenceVerifierInitialOutput,
    EvidenceVerifierRecheckInput,
    EvidenceVerifierRecheckOutput,
)
from .fulltext_revision import (
    FulltextCoordinatorRevisionInput,
    FulltextCoordinatorRevisionOutput,
)
from .highlight_control import (
    HighlightControlSubthemeInput,
    HighlightControlSubthemeOutput,
)
from .planner import PlannerInput, PlannerOutput
from .section_writer import SectionWriterSubthemeInput, SectionWriterSubthemeOutput


class StageContractError(ValueError):
    """模型阶段输出不符合本实验单元合同。"""


_INPUT_MODELS = {
    "planner": PlannerInput,
    "comparator_control": HighlightControlSubthemeInput,
    "comparator": ComparatorSubthemeInput,
    "section_writer": SectionWriterSubthemeInput,
    "fulltext_coordinator_initial": FulltextCoordinatorInitialInput,
    "evidence_verifier_initial": EvidenceVerifierInitialInput,
    "fulltext_coordinator_revision": FulltextCoordinatorRevisionInput,
    "evidence_verifier_recheck": EvidenceVerifierRecheckInput,
}

_OUTPUT_MODELS = {
    "planner": PlannerOutput,
    "comparator_control": HighlightControlSubthemeOutput,
    "comparator": ComparatorSubthemeOutput,
    "section_writer": SectionWriterSubthemeOutput,
    "fulltext_coordinator_initial": FulltextCoordinatorInitialOutput,
    "evidence_verifier_initial": EvidenceVerifierInitialOutput,
    "fulltext_coordinator_revision": FulltextCoordinatorRevisionOutput,
    "evidence_verifier_recheck": EvidenceVerifierRecheckOutput,
}


def stage_input_json_schema(agent_name: str) -> dict[str, Any]:
    """返回已建模阶段的输入 JSON Schema。"""

    model_type = _INPUT_MODELS.get(agent_name)
    if model_type is None:
        raise ValueError(f"{agent_name} 尚未定义正式输入合同")
    return model_type.model_json_schema()


def validate_stage_input(agent_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    """用 agent 专属 Pydantic 模型校验并规范化输入。"""

    model_type = _INPUT_MODELS.get(agent_name)
    if model_type is None:
        raise ValueError(f"{agent_name} 尚未定义正式输入合同")
    try:
        model = model_type.model_validate(payload)
    except ValidationError as exc:
        raise StageContractError(f"{agent_name} 输入合同校验失败：{exc}") from exc
    return model.model_dump(mode="json")


def stage_output_json_schema(agent_name: str) -> dict[str, Any]:
    """返回指定阶段的输出 JSON Schema，供真实请求直接约束模型。"""

    model_type = _OUTPUT_MODELS.get(agent_name)
    if model_type is None:
        raise ValueError(f"未知 agent：{agent_name}")
    return model_type.model_json_schema()


def validate_stage_output(agent_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    """用 agent 专属 Pydantic 模型校验并规范化输出。"""

    model_type = _OUTPUT_MODELS.get(agent_name)
    if model_type is None:
        raise ValueError(f"未知 agent：{agent_name}")
    try:
        model = model_type.model_validate(payload)
    except ValidationError as exc:
        raise StageContractError(f"{agent_name} 输出合同校验失败：{exc}") from exc
    return model.model_dump(mode="json")


__all__ = [
    "StageContractError",
    "stage_input_json_schema",
    "stage_output_json_schema",
    "validate_stage_input",
    "validate_stage_output",
]
