# Agent 输出合同快照

本文档由 `tools/exports/export_agent_contracts.py` 从正式 DeepSeek proposed 实验单元的 Pydantic 输出模型生成；请勿手工编辑。

这些合同限定六阶段模型响应的结构。输入拼装、R1 注入边界和模型调用策略由对应实验单元代码与测试约束。

## `planner`

模型：`PlannerOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `sections` | `array[object]` | 是 | - |
| `coverage_plan` | `array[object]` | 是 | - |
| `constraints` | `object` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "additionalProperties": true,
  "properties": {
    "topic_id": {
      "title": "Topic Id",
      "type": "string"
    },
    "sections": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "minItems": 1,
      "title": "Sections",
      "type": "array"
    },
    "coverage_plan": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Coverage Plan",
      "type": "array"
    },
    "constraints": {
      "additionalProperties": true,
      "title": "Constraints",
      "type": "object"
    }
  },
  "required": [
    "topic_id",
    "sections",
    "coverage_plan",
    "constraints"
  ],
  "title": "PlannerOutput",
  "type": "object"
}
```

</details>

## `comparator`

模型：`ComparatorOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `section_matrices` | `array[object]` | 是 | - |
| `evidence_bank` | `array[object]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "additionalProperties": true,
  "properties": {
    "topic_id": {
      "title": "Topic Id",
      "type": "string"
    },
    "section_matrices": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "minItems": 1,
      "title": "Section Matrices",
      "type": "array"
    },
    "evidence_bank": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Evidence Bank",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "section_matrices",
    "evidence_bank"
  ],
  "title": "ComparatorOutput",
  "type": "object"
}
```

</details>

## `section_writer`

模型：`SectionWriterOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `section_drafts` | `array[object]` | 是 | - |
| `claim_citation` | `object` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "additionalProperties": true,
  "properties": {
    "topic_id": {
      "title": "Topic Id",
      "type": "string"
    },
    "section_drafts": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "minItems": 1,
      "title": "Section Drafts",
      "type": "array"
    },
    "claim_citation": {
      "additionalProperties": true,
      "title": "Claim Citation",
      "type": "object"
    }
  },
  "required": [
    "topic_id",
    "section_drafts",
    "claim_citation"
  ],
  "title": "SectionWriterOutput",
  "type": "object"
}
```

</details>

## `intro_conclusion_writer`

模型：`IntroConclusionWriterOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `review_title` | `string` | 是 | - |
| `intro_markdown` | `string` | 是 | - |
| `conclusion_markdown` | `string` | 是 | - |
| `global_storyline` | `object` | 是 | - |
| `intro_conclusion_claim_links` | `array[object]` | 是 | - |
| `used_paper_ids` | `array[string]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "additionalProperties": true,
  "properties": {
    "topic_id": {
      "title": "Topic Id",
      "type": "string"
    },
    "review_title": {
      "title": "Review Title",
      "type": "string"
    },
    "intro_markdown": {
      "title": "Intro Markdown",
      "type": "string"
    },
    "conclusion_markdown": {
      "title": "Conclusion Markdown",
      "type": "string"
    },
    "global_storyline": {
      "additionalProperties": true,
      "title": "Global Storyline",
      "type": "object"
    },
    "intro_conclusion_claim_links": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "title": "Intro Conclusion Claim Links",
      "type": "array"
    },
    "used_paper_ids": {
      "items": {
        "type": "string"
      },
      "title": "Used Paper Ids",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "review_title",
    "intro_markdown",
    "conclusion_markdown",
    "global_storyline",
    "intro_conclusion_claim_links",
    "used_paper_ids"
  ],
  "title": "IntroConclusionWriterOutput",
  "type": "object"
}
```

</details>

## `review_editor`

模型：`ReviewEditorOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `edited_review_markdown` | `string` | 是 | - |
| `edit_notes` | `array[string]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "additionalProperties": true,
  "properties": {
    "topic_id": {
      "title": "Topic Id",
      "type": "string"
    },
    "edited_review_markdown": {
      "title": "Edited Review Markdown",
      "type": "string"
    },
    "edit_notes": {
      "items": {
        "type": "string"
      },
      "title": "Edit Notes",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "edited_review_markdown",
    "edit_notes"
  ],
  "title": "ReviewEditorOutput",
  "type": "object"
}
```

</details>

## `auditor`

模型：`AuditorOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `passed` | `boolean` | 是 | - |
| `issues` | `array[object | string]` | 是 | - |
| `stats` | `object` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "additionalProperties": true,
  "properties": {
    "topic_id": {
      "title": "Topic Id",
      "type": "string"
    },
    "passed": {
      "title": "Passed",
      "type": "boolean"
    },
    "issues": {
      "items": {
        "anyOf": [
          {
            "additionalProperties": true,
            "type": "object"
          },
          {
            "type": "string"
          }
        ]
      },
      "title": "Issues",
      "type": "array"
    },
    "stats": {
      "additionalProperties": true,
      "title": "Stats",
      "type": "object"
    }
  },
  "required": [
    "topic_id",
    "passed",
    "issues",
    "stats"
  ],
  "title": "AuditorOutput",
  "type": "object"
}
```

</details>
