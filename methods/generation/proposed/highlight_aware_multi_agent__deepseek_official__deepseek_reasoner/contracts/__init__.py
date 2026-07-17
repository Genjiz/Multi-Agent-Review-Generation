"""本实验单元的 agent 输出合同。"""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from .auditor import AuditorOutput
from .comparator import ComparatorOutput
from .intro_conclusion_writer import IntroConclusionWriterOutput
from .planner import PlannerOutput
from .review_editor import ReviewEditorOutput
from .section_writer import SectionWriterOutput


class StageContractError(ValueError):
    """模型阶段输出不符合本实验单元合同。"""


_OUTPUT_MODELS = {
    "planner": PlannerOutput,
    "comparator": ComparatorOutput,
    "section_writer": SectionWriterOutput,
    "intro_conclusion_writer": IntroConclusionWriterOutput,
    "review_editor": ReviewEditorOutput,
    "auditor": AuditorOutput,
}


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


__all__ = ["StageContractError", "stage_output_json_schema", "validate_stage_output"]
