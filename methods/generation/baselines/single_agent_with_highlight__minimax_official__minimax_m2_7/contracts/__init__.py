"""SA-H 单元的 agent 输入输出合同。"""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from .single_writer import SingleWriterInput, SingleWriterOutput


class StageContractError(ValueError):
    """Single Writer 输入或输出不符合本实验单元合同。"""


_INPUT_MODELS = {"single_writer": SingleWriterInput}
_OUTPUT_MODELS = {"single_writer": SingleWriterOutput}


def stage_output_json_schema(agent_name: str) -> dict[str, Any]:
    """返回模型调用使用的输出 JSON Schema。"""

    model_type = _OUTPUT_MODELS.get(agent_name)
    if model_type is None:
        raise ValueError(f"未知 agent：{agent_name}")
    return model_type.model_json_schema()


def validate_stage_input(agent_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    """校验并规范化 Single Writer 输入。"""

    model_type = _INPUT_MODELS.get(agent_name)
    if model_type is None:
        raise ValueError(f"未知 agent：{agent_name}")
    try:
        model = model_type.model_validate(payload)
    except ValidationError as exc:
        raise StageContractError(f"{agent_name} 输入合同校验失败：{exc}") from exc
    return model.model_dump(mode="json")


def validate_stage_output(agent_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    """校验并规范化 Single Writer 输出。"""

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
    "stage_output_json_schema",
    "validate_stage_input",
    "validate_stage_output",
]
