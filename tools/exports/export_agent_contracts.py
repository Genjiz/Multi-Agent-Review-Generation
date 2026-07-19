from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from methods.generation.proposed.highlight_aware_multi_agent__deepseek_official__deepseek_reasoner.contracts import (
    _OUTPUT_MODELS,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT = PROJECT_ROOT / "docs" / "architecture" / "agent-io-contracts.md"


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


def render_agent_contracts() -> str:
    """由正式 proposed 单元的五阶段输出模型生成合同快照。"""

    lines = [
        "# Agent 输出合同快照",
        "",
        "本文档由 `tools/exports/export_agent_contracts.py` 从正式 DeepSeek proposed 实验单元的 Pydantic 输出模型生成；请勿手工编辑。",
        "",
        "这些合同限定五阶段模型响应的结构。输入拼装、R1 注入边界和模型调用策略由对应实验单元代码与测试约束。",
        "",
    ]
    for stage, model_type in _OUTPUT_MODELS.items():
        schema = model_type.model_json_schema()
        required = set(schema.get("required", []))
        lines.extend((f"## `{stage}`", "", f"模型：`{model_type.__name__}`", "", "| 字段 | 类型 | 必需 | 说明 |", "|---|---|---|---|"))
        for name, field_schema in schema.get("properties", {}).items():
            description = str(field_schema.get("description", "")).replace("|", "\\|").replace("\n", " ")
            lines.append(
                f"| `{name}` | `{_field_type(field_schema)}` | {'是' if name in required else '否'} | {description or '-'} |"
            )
        lines.extend(("", "<details>", "<summary>完整 JSON Schema</summary>", "", "```json"))
        lines.extend(json.dumps(schema, ensure_ascii=False, indent=2).splitlines())
        lines.extend(("```", "", "</details>", ""))
    return "\n".join(lines).rstrip() + "\n"


def export_agent_contracts(output: Path = DEFAULT_OUTPUT) -> Path:
    """将当前合同快照写入指定路径。"""

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_agent_contracts(), encoding="utf-8", newline="\n")
    return output


def export_agent_schemas(output_dir: Path) -> list[Path]:
    """为检查或外部工具导出五阶段 JSON Schema。"""

    output_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []
    for stage, model_type in _OUTPUT_MODELS.items():
        path = output_dir / f"{stage}.schema.json"
        path.write_text(
            json.dumps(model_type.model_json_schema(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        outputs.append(path)
    return outputs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="导出正式 proposed 五阶段 agent 合同")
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
