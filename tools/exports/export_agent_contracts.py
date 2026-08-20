from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from methods.generation.proposed.highlight_aware_multi_agent__deepseek_official__deepseek_reasoner.contracts import (
    _INPUT_MODELS as RAW_INPUT_MODELS,
    _OUTPUT_MODELS as RAW_OUTPUT_MODELS,
)
from methods.generation.proposed.controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner.contracts import (
    _INPUT_MODELS as CONTROLLED_INPUT_MODELS,
    _OUTPUT_MODELS as CONTROLLED_OUTPUT_MODELS,
)
from methods.generation.baselines.multi_agent_no_highlight__deepseek_official__deepseek_reasoner.contracts import (
    _INPUT_MODELS as MA_A_INPUT_MODELS,
    _OUTPUT_MODELS as MA_A_OUTPUT_MODELS,
)
from methods.generation.baselines.single_agent_no_highlight__deepseek_official__deepseek_reasoner.contracts import (
    _INPUT_MODELS as SA_A_INPUT_MODELS,
    _OUTPUT_MODELS as SA_A_OUTPUT_MODELS,
)
from methods.generation.baselines.single_agent_with_highlight__deepseek_official__deepseek_reasoner.contracts import (
    _INPUT_MODELS as SA_H_INPUT_MODELS,
    _OUTPUT_MODELS as SA_H_OUTPUT_MODELS,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT = PROJECT_ROOT / "docs" / "architecture" / "agent-io-contracts.md"
CONTRACT_UNITS = (
    (
        "highlight_aware_multi_agent__deepseek_official__deepseek_reasoner",
        RAW_INPUT_MODELS,
        RAW_OUTPUT_MODELS,
    ),
    (
        "controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner",
        CONTROLLED_INPUT_MODELS,
        CONTROLLED_OUTPUT_MODELS,
    ),
    (
        "multi_agent_no_highlight__deepseek_official__deepseek_reasoner",
        MA_A_INPUT_MODELS,
        MA_A_OUTPUT_MODELS,
    ),
    (
        "single_agent_no_highlight__deepseek_official__deepseek_reasoner",
        SA_A_INPUT_MODELS,
        SA_A_OUTPUT_MODELS,
    ),
    (
        "single_agent_with_highlight__deepseek_official__deepseek_reasoner",
        SA_H_INPUT_MODELS,
        SA_H_OUTPUT_MODELS,
    ),
)


def _field_type(schema: dict[str, Any]) -> str:
    """把 JSON Schema 字段类型压缩成便于阅读的稳定文本。"""

    if "$ref" in schema:
        return str(schema["$ref"]).rsplit("/", 1)[-1]
    if "type" in schema:
        value = schema["type"]
        if isinstance(value, list):
            return " | ".join(str(item) for item in value)
        if value == "array":
            return f"array[{_field_type(schema.get('items', {}))}]"
        return str(value)
    if "anyOf" in schema:
        return " | ".join(_field_type(item) for item in schema["anyOf"])
    return "object"


def _append_contract(
    lines: list[str],
    *,
    stage: str,
    model_type: type[Any],
    heading_level: int = 4,
) -> None:
    """追加一个模型的字段摘要和完整 JSON Schema。"""

    schema = model_type.model_json_schema()
    required = set(schema.get("required", []))
    lines.extend(
        (
            f"{'#' * heading_level} `{stage}`",
            "",
            f"模型：`{model_type.__name__}`",
            "",
            "| 字段 | 类型 | 必需 | 说明 |",
            "|---|---|---|---|",
        )
    )
    for name, field_schema in schema.get("properties", {}).items():
        description = (
            str(field_schema.get("description", ""))
            .replace("|", "\\|")
            .replace("\n", " ")
        )
        lines.append(
            f"| `{name}` | `{_field_type(field_schema)}` | "
            f"{'是' if name in required else '否'} | {description or '-'} |"
        )
    lines.extend(
        ("", "<details>", "<summary>完整 JSON Schema</summary>", "", "```json")
    )
    lines.extend(json.dumps(schema, ensure_ascii=False, indent=2).splitlines())
    lines.extend(("```", "", "</details>", ""))


def render_agent_contracts() -> str:
    """由正式 DeepSeek 代表单元的 Pydantic 模型生成合同快照。"""

    lines = [
        "# Agent 输入输出合同快照",
        "",
        "本文档由 `tools/exports/export_agent_contracts.py` 从正式 DeepSeek 代表实验单元的 Pydantic 模型生成；请勿手工编辑。",
        "",
        "输入合同限定调用前的数据结构，输出合同限定模型响应结构；跨字段和输入输出集合一致性继续由实验单元代码校验。",
        "",
    ]
    for unit_id, input_models, output_models in CONTRACT_UNITS:
        lines.extend((f"## `{unit_id}`", "", "### 输入合同", ""))
        for stage, model_type in input_models.items():
            _append_contract(lines, stage=stage, model_type=model_type)
        lines.extend(("### 输出合同", ""))
        for stage, model_type in output_models.items():
            _append_contract(lines, stage=stage, model_type=model_type)
    return "\n".join(lines).rstrip() + "\n"


def export_agent_contracts(output: Path = DEFAULT_OUTPUT) -> Path:
    """将当前合同快照写入指定路径。"""

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_agent_contracts(), encoding="utf-8", newline="\n")
    return output


def export_agent_schemas(output_dir: Path) -> list[Path]:
    """按实验单元为检查或外部工具导出 JSON Schema。"""

    output_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []
    for unit_id, input_models, output_models in CONTRACT_UNITS:
        unit_dir = output_dir / unit_id
        unit_dir.mkdir(parents=True, exist_ok=True)
        for stage, model_type in input_models.items():
            path = unit_dir / f"{stage}.input.schema.json"
            path.write_text(
                json.dumps(model_type.model_json_schema(), ensure_ascii=False, indent=2)
                + "\n",
                encoding="utf-8",
                newline="\n",
            )
            outputs.append(path)
        for stage, model_type in output_models.items():
            path = unit_dir / f"{stage}.schema.json"
            path.write_text(
                json.dumps(model_type.model_json_schema(), ensure_ascii=False, indent=2)
                + "\n",
                encoding="utf-8",
                newline="\n",
            )
            outputs.append(path)
    return outputs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="导出正式生成 agent 合同")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--schema-dir", type=Path)
    args = parser.parse_args(argv)
    exported = export_agent_contracts(args.output)
    print(exported)
    if args.schema_dir is not None:
        for path in export_agent_schemas(args.schema_dir):
            print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
