# Agent 输入输出合同快照

本文档由 `tools/exports/export_agent_contracts.py` 从正式 DeepSeek 代表实验单元的 Pydantic 模型生成；请勿手工编辑。

输入合同限定调用前的数据结构，输出合同限定模型响应结构；跨字段和输入输出集合一致性继续由实验单元代码校验。

## `highlight_aware_multi_agent__deepseek_official__deepseek_reasoner`

### 输入合同

#### `planner`

模型：`PlannerInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `papers` | `array[PlannerPaper]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "PlannerPaper": {
      "additionalProperties": false,
      "description": "Planner 可见的自包含论文记录。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "metadata": {
          "$ref": "#/$defs/PlannerPaperMetadata"
        },
        "author_highlights": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Author Highlights",
          "type": "array"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "metadata",
        "author_highlights"
      ],
      "title": "PlannerPaper",
      "type": "object"
    },
    "PlannerPaperMetadata": {
      "additionalProperties": false,
      "description": "仅保留主题规划需要的基础元数据。",
      "properties": {
        "year": {
          "title": "Year",
          "type": "integer"
        },
        "journal": {
          "minLength": 1,
          "title": "Journal",
          "type": "string"
        },
        "keywords": {
          "default": "",
          "title": "Keywords",
          "type": "string"
        }
      },
      "required": [
        "year",
        "journal"
      ],
      "title": "PlannerPaperMetadata",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "Planner 调用前必须通过校验的输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "papers": {
      "items": {
        "$ref": "#/$defs/PlannerPaper"
      },
      "minItems": 1,
      "title": "Papers",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "papers"
  ],
  "title": "PlannerInput",
  "type": "object"
}
```

</details>

#### `comparator`

模型：`ComparatorSubthemeInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `planning_context` | `ComparatorPlanningContext` | 是 | - |
| `papers` | `array[ComparatorPaper]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "ComparatorPaper": {
      "additionalProperties": false,
      "description": "Comparator 当前子主题可见的 included 论文。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "metadata": {
          "$ref": "#/$defs/ComparatorPaperMetadata"
        },
        "author_highlights": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Author Highlights",
          "type": "array"
        },
        "assignment_role": {
          "enum": [
            "primary",
            "secondary"
          ],
          "title": "Assignment Role",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "metadata",
        "author_highlights",
        "assignment_role"
      ],
      "title": "ComparatorPaper",
      "type": "object"
    },
    "ComparatorPaperMetadata": {
      "additionalProperties": false,
      "description": "仅保留当前子主题比较需要的基础元数据。",
      "properties": {
        "year": {
          "title": "Year",
          "type": "integer"
        },
        "journal": {
          "minLength": 1,
          "title": "Journal",
          "type": "string"
        },
        "keywords": {
          "default": "",
          "title": "Keywords",
          "type": "string"
        }
      },
      "required": [
        "year",
        "journal"
      ],
      "title": "ComparatorPaperMetadata",
      "type": "object"
    },
    "ComparatorPlanningContext": {
      "additionalProperties": false,
      "description": "从 Planner 输出裁剪出的单个子主题上下文。",
      "properties": {
        "topic_scope": {
          "minLength": 1,
          "title": "Topic Scope",
          "type": "string"
        },
        "organizing_logic": {
          "minLength": 1,
          "title": "Organizing Logic",
          "type": "string"
        },
        "narrative_spine": {
          "minLength": 1,
          "title": "Narrative Spine",
          "type": "string"
        },
        "subtheme": {
          "$ref": "#/$defs/SubthemePlan"
        }
      },
      "required": [
        "topic_scope",
        "organizing_logic",
        "narrative_spine",
        "subtheme"
      ],
      "title": "ComparatorPlanningContext",
      "type": "object"
    },
    "SubthemePlan": {
      "additionalProperties": false,
      "description": "一个可供后续比较和写作使用的子主题。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "definition": {
          "minLength": 1,
          "title": "Definition",
          "type": "string"
        },
        "in_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "In Scope",
          "type": "array"
        },
        "out_of_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Out Of Scope",
          "type": "array"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        },
        "narrative_role": {
          "minLength": 1,
          "title": "Narrative Role",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "title",
        "definition",
        "in_scope",
        "out_of_scope",
        "core_questions",
        "narrative_role"
      ],
      "title": "SubthemePlan",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "一次 Comparator 子主题调用的最小充分输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "planning_context": {
      "$ref": "#/$defs/ComparatorPlanningContext"
    },
    "papers": {
      "items": {
        "$ref": "#/$defs/ComparatorPaper"
      },
      "minItems": 1,
      "title": "Papers",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "planning_context",
    "papers"
  ],
  "title": "ComparatorSubthemeInput",
  "type": "object"
}
```

</details>

#### `section_writer`

模型：`SectionWriterSubthemeInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `planning_context` | `SectionWriterPlanningContext` | 是 | - |
| `papers` | `array[SectionWriterPaper]` | 是 | - |
| `comparison_findings` | `array[ComparisonFinding]` | 是 | - |
| `research_gaps` | `array[ResearchGap]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "ComparisonFinding": {
      "additionalProperties": false,
      "description": "当前子主题内的一条跨文献比较发现。",
      "properties": {
        "relation_type": {
          "enum": [
            "commonality",
            "difference",
            "theoretical_continuity",
            "theoretical_extension",
            "methodological_improvement",
            "methodological_alternative",
            "contextual_transfer",
            "result_support",
            "result_complement",
            "result_conflict",
            "research_evolution"
          ],
          "title": "Relation Type",
          "type": "string"
        },
        "statement": {
          "minLength": 1,
          "title": "Statement",
          "type": "string"
        },
        "evidence": {
          "items": {
            "$ref": "#/$defs/FindingEvidence"
          },
          "minItems": 2,
          "title": "Evidence",
          "type": "array"
        }
      },
      "required": [
        "relation_type",
        "statement",
        "evidence"
      ],
      "title": "ComparisonFinding",
      "type": "object"
    },
    "FindingEvidence": {
      "additionalProperties": false,
      "description": "一篇论文对当前比较性结论的具体支持。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "basis": {
          "minLength": 1,
          "title": "Basis",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "basis"
      ],
      "title": "FindingEvidence",
      "type": "object"
    },
    "ResearchGap": {
      "additionalProperties": false,
      "description": "由当前子主题论文集合支持的潜在研究空白。",
      "properties": {
        "statement": {
          "minLength": 1,
          "title": "Statement",
          "type": "string"
        },
        "basis": {
          "minLength": 1,
          "title": "Basis",
          "type": "string"
        },
        "related_paper_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Related Paper Ids",
          "type": "array"
        }
      },
      "required": [
        "statement",
        "basis",
        "related_paper_ids"
      ],
      "title": "ResearchGap",
      "type": "object"
    },
    "SectionWriterPaper": {
      "additionalProperties": false,
      "description": "当前子主题写作可见的一篇 included 论文。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "year": {
          "title": "Year",
          "type": "integer"
        },
        "author_highlights": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Author Highlights",
          "type": "array"
        },
        "assignment_role": {
          "enum": [
            "primary",
            "secondary"
          ],
          "title": "Assignment Role",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "year",
        "author_highlights",
        "assignment_role"
      ],
      "title": "SectionWriterPaper",
      "type": "object"
    },
    "SectionWriterPlanningContext": {
      "additionalProperties": false,
      "description": "从 Planner 输出裁剪出的当前子主题写作上下文。",
      "properties": {
        "topic_scope": {
          "minLength": 1,
          "title": "Topic Scope",
          "type": "string"
        },
        "narrative_spine": {
          "minLength": 1,
          "title": "Narrative Spine",
          "type": "string"
        },
        "subtheme": {
          "$ref": "#/$defs/SubthemePlan"
        }
      },
      "required": [
        "topic_scope",
        "narrative_spine",
        "subtheme"
      ],
      "title": "SectionWriterPlanningContext",
      "type": "object"
    },
    "SubthemePlan": {
      "additionalProperties": false,
      "description": "一个可供后续比较和写作使用的子主题。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "definition": {
          "minLength": 1,
          "title": "Definition",
          "type": "string"
        },
        "in_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "In Scope",
          "type": "array"
        },
        "out_of_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Out Of Scope",
          "type": "array"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        },
        "narrative_role": {
          "minLength": 1,
          "title": "Narrative Role",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "title",
        "definition",
        "in_scope",
        "out_of_scope",
        "core_questions",
        "narrative_role"
      ],
      "title": "SubthemePlan",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "一次 Section Writer 子主题调用的最小充分输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "planning_context": {
      "$ref": "#/$defs/SectionWriterPlanningContext"
    },
    "papers": {
      "items": {
        "$ref": "#/$defs/SectionWriterPaper"
      },
      "minItems": 1,
      "title": "Papers",
      "type": "array"
    },
    "comparison_findings": {
      "items": {
        "$ref": "#/$defs/ComparisonFinding"
      },
      "title": "Comparison Findings",
      "type": "array"
    },
    "research_gaps": {
      "items": {
        "$ref": "#/$defs/ResearchGap"
      },
      "title": "Research Gaps",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "planning_context",
    "papers",
    "comparison_findings",
    "research_gaps"
  ],
  "title": "SectionWriterSubthemeInput",
  "type": "object"
}
```

</details>

#### `fulltext_coordinator_initial`

模型：`FulltextCoordinatorInitialInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `planning_context` | `FulltextPlanningContext` | 是 | - |
| `subtheme_drafts` | `array[FulltextSubthemeDraft]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "FulltextPlanningContext": {
      "additionalProperties": false,
      "description": "从 Planner 输出裁剪出的全文级规划信息。",
      "properties": {
        "topic_scope": {
          "minLength": 1,
          "title": "Topic Scope",
          "type": "string"
        },
        "organizing_logic": {
          "minLength": 1,
          "title": "Organizing Logic",
          "type": "string"
        },
        "narrative_spine": {
          "minLength": 1,
          "title": "Narrative Spine",
          "type": "string"
        },
        "landscape": {
          "$ref": "#/$defs/GlobalSectionPlan"
        },
        "cross_theme_synthesis": {
          "$ref": "#/$defs/GlobalSectionPlan"
        },
        "gaps_and_future": {
          "$ref": "#/$defs/GlobalSectionPlan"
        }
      },
      "required": [
        "topic_scope",
        "organizing_logic",
        "narrative_spine",
        "landscape",
        "cross_theme_synthesis",
        "gaps_and_future"
      ],
      "title": "FulltextPlanningContext",
      "type": "object"
    },
    "FulltextSubthemeDraft": {
      "additionalProperties": false,
      "description": "一个带有原始 Planner 定义的子主题正文。",
      "properties": {
        "subtheme": {
          "$ref": "#/$defs/SubthemePlan"
        },
        "section_markdown": {
          "minLength": 10,
          "title": "Section Markdown",
          "type": "string"
        }
      },
      "required": [
        "subtheme",
        "section_markdown"
      ],
      "title": "FulltextSubthemeDraft",
      "type": "object"
    },
    "GlobalSectionPlan": {
      "additionalProperties": false,
      "description": "总体格局、跨主题综合或研究空白章节计划。",
      "properties": {
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "purpose": {
          "minLength": 1,
          "title": "Purpose",
          "type": "string"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        }
      },
      "required": [
        "title",
        "purpose",
        "core_questions"
      ],
      "title": "GlobalSectionPlan",
      "type": "object"
    },
    "SubthemePlan": {
      "additionalProperties": false,
      "description": "一个可供后续比较和写作使用的子主题。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "definition": {
          "minLength": 1,
          "title": "Definition",
          "type": "string"
        },
        "in_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "In Scope",
          "type": "array"
        },
        "out_of_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Out Of Scope",
          "type": "array"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        },
        "narrative_role": {
          "minLength": 1,
          "title": "Narrative Role",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "title",
        "definition",
        "in_scope",
        "out_of_scope",
        "core_questions",
        "narrative_role"
      ],
      "title": "SubthemePlan",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "全文统筹智能体首次调用的最小充分输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "planning_context": {
      "$ref": "#/$defs/FulltextPlanningContext"
    },
    "subtheme_drafts": {
      "items": {
        "$ref": "#/$defs/FulltextSubthemeDraft"
      },
      "maxItems": 5,
      "minItems": 3,
      "title": "Subtheme Drafts",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "planning_context",
    "subtheme_drafts"
  ],
  "title": "FulltextCoordinatorInitialInput",
  "type": "object"
}
```

</details>

#### `evidence_verifier_initial`

模型：`EvidenceVerifierInitialInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `review_scope` | `EvidenceReviewScope` | 是 | - |
| `review_document` | `ReviewDocument` | 是 | - |
| `evidence_papers` | `array[EvidencePaper]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "CoordinatedSubthemeSection": {
      "additionalProperties": false,
      "description": "全文统筹后的一节子主题正文。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "markdown": {
          "minLength": 10,
          "title": "Markdown",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "markdown"
      ],
      "title": "CoordinatedSubthemeSection",
      "type": "object"
    },
    "EvidencePaper": {
      "additionalProperties": false,
      "description": "一篇 Planner included 论文的精简原始证据。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "year": {
          "title": "Year",
          "type": "integer"
        },
        "author_highlights": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Author Highlights",
          "type": "array"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "year",
        "author_highlights"
      ],
      "title": "EvidencePaper",
      "type": "object"
    },
    "EvidenceReviewScope": {
      "additionalProperties": false,
      "description": "核验全文主题边界所需的最小规划上下文。",
      "properties": {
        "topic_scope": {
          "minLength": 1,
          "title": "Topic Scope",
          "type": "string"
        },
        "narrative_spine": {
          "minLength": 1,
          "title": "Narrative Spine",
          "type": "string"
        }
      },
      "required": [
        "topic_scope",
        "narrative_spine"
      ],
      "title": "EvidenceReviewScope",
      "type": "object"
    },
    "ReviewDocument": {
      "additionalProperties": false,
      "description": "可确定性渲染为完整综述的结构化文档。",
      "properties": {
        "review_title": {
          "minLength": 1,
          "title": "Review Title",
          "type": "string"
        },
        "intro_markdown": {
          "minLength": 1,
          "title": "Intro Markdown",
          "type": "string"
        },
        "landscape_markdown": {
          "minLength": 10,
          "title": "Landscape Markdown",
          "type": "string"
        },
        "subtheme_sections": {
          "items": {
            "$ref": "#/$defs/CoordinatedSubthemeSection"
          },
          "maxItems": 5,
          "minItems": 3,
          "title": "Subtheme Sections",
          "type": "array"
        },
        "cross_theme_synthesis_markdown": {
          "minLength": 10,
          "title": "Cross Theme Synthesis Markdown",
          "type": "string"
        },
        "gaps_and_future_markdown": {
          "minLength": 10,
          "title": "Gaps And Future Markdown",
          "type": "string"
        },
        "conclusion_markdown": {
          "minLength": 1,
          "title": "Conclusion Markdown",
          "type": "string"
        }
      },
      "required": [
        "review_title",
        "intro_markdown",
        "landscape_markdown",
        "subtheme_sections",
        "cross_theme_synthesis_markdown",
        "gaps_and_future_markdown",
        "conclusion_markdown"
      ],
      "title": "ReviewDocument",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "首次全文证据核验的最小充分输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "review_scope": {
      "$ref": "#/$defs/EvidenceReviewScope"
    },
    "review_document": {
      "$ref": "#/$defs/ReviewDocument"
    },
    "evidence_papers": {
      "items": {
        "$ref": "#/$defs/EvidencePaper"
      },
      "minItems": 1,
      "title": "Evidence Papers",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "review_scope",
    "review_document",
    "evidence_papers"
  ],
  "title": "EvidenceVerifierInitialInput",
  "type": "object"
}
```

</details>

#### `fulltext_coordinator_revision`

模型：`FulltextCoordinatorRevisionInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `planning_context` | `FulltextPlanningContext` | 是 | - |
| `current_review_document` | `ReviewDocument` | 是 | - |
| `verification_report` | `EvidenceVerificationReport` | 是 | - |
| `evidence_papers` | `array[EvidencePaper]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "CoordinatedSubthemeSection": {
      "additionalProperties": false,
      "description": "全文统筹后的一节子主题正文。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "markdown": {
          "minLength": 10,
          "title": "Markdown",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "markdown"
      ],
      "title": "CoordinatedSubthemeSection",
      "type": "object"
    },
    "EvidenceIssue": {
      "additionalProperties": false,
      "description": "由工作流补齐稳定问题编号后的核验问题。",
      "properties": {
        "issue_type": {
          "enum": [
            "unsupported_claim",
            "overgeneralization",
            "misattribution",
            "source_contradiction",
            "scope_deviation",
            "internal_contradiction"
          ],
          "title": "Issue Type",
          "type": "string"
        },
        "section_id": {
          "minLength": 1,
          "title": "Section Id",
          "type": "string"
        },
        "target_text": {
          "minLength": 1,
          "title": "Target Text",
          "type": "string"
        },
        "evidence_paper_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "maxItems": 50,
          "title": "Evidence Paper Ids",
          "type": "array"
        },
        "rationale": {
          "minLength": 1,
          "title": "Rationale",
          "type": "string"
        },
        "issue_id": {
          "minLength": 1,
          "title": "Issue Id",
          "type": "string"
        }
      },
      "required": [
        "issue_type",
        "section_id",
        "target_text",
        "evidence_paper_ids",
        "rationale",
        "issue_id"
      ],
      "title": "EvidenceIssue",
      "type": "object"
    },
    "EvidencePaper": {
      "additionalProperties": false,
      "description": "一篇 Planner included 论文的精简原始证据。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "year": {
          "title": "Year",
          "type": "integer"
        },
        "author_highlights": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Author Highlights",
          "type": "array"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "year",
        "author_highlights"
      ],
      "title": "EvidencePaper",
      "type": "object"
    },
    "EvidenceVerificationReport": {
      "additionalProperties": false,
      "description": "供受约束修订消费的稳定核验报告。",
      "properties": {
        "topic_id": {
          "minLength": 1,
          "title": "Topic Id",
          "type": "string"
        },
        "issues": {
          "items": {
            "$ref": "#/$defs/EvidenceIssue"
          },
          "maxItems": 10,
          "title": "Issues",
          "type": "array"
        }
      },
      "required": [
        "topic_id",
        "issues"
      ],
      "title": "EvidenceVerificationReport",
      "type": "object"
    },
    "FulltextPlanningContext": {
      "additionalProperties": false,
      "description": "从 Planner 输出裁剪出的全文级规划信息。",
      "properties": {
        "topic_scope": {
          "minLength": 1,
          "title": "Topic Scope",
          "type": "string"
        },
        "organizing_logic": {
          "minLength": 1,
          "title": "Organizing Logic",
          "type": "string"
        },
        "narrative_spine": {
          "minLength": 1,
          "title": "Narrative Spine",
          "type": "string"
        },
        "landscape": {
          "$ref": "#/$defs/GlobalSectionPlan"
        },
        "cross_theme_synthesis": {
          "$ref": "#/$defs/GlobalSectionPlan"
        },
        "gaps_and_future": {
          "$ref": "#/$defs/GlobalSectionPlan"
        }
      },
      "required": [
        "topic_scope",
        "organizing_logic",
        "narrative_spine",
        "landscape",
        "cross_theme_synthesis",
        "gaps_and_future"
      ],
      "title": "FulltextPlanningContext",
      "type": "object"
    },
    "GlobalSectionPlan": {
      "additionalProperties": false,
      "description": "总体格局、跨主题综合或研究空白章节计划。",
      "properties": {
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "purpose": {
          "minLength": 1,
          "title": "Purpose",
          "type": "string"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        }
      },
      "required": [
        "title",
        "purpose",
        "core_questions"
      ],
      "title": "GlobalSectionPlan",
      "type": "object"
    },
    "ReviewDocument": {
      "additionalProperties": false,
      "description": "可确定性渲染为完整综述的结构化文档。",
      "properties": {
        "review_title": {
          "minLength": 1,
          "title": "Review Title",
          "type": "string"
        },
        "intro_markdown": {
          "minLength": 1,
          "title": "Intro Markdown",
          "type": "string"
        },
        "landscape_markdown": {
          "minLength": 10,
          "title": "Landscape Markdown",
          "type": "string"
        },
        "subtheme_sections": {
          "items": {
            "$ref": "#/$defs/CoordinatedSubthemeSection"
          },
          "maxItems": 5,
          "minItems": 3,
          "title": "Subtheme Sections",
          "type": "array"
        },
        "cross_theme_synthesis_markdown": {
          "minLength": 10,
          "title": "Cross Theme Synthesis Markdown",
          "type": "string"
        },
        "gaps_and_future_markdown": {
          "minLength": 10,
          "title": "Gaps And Future Markdown",
          "type": "string"
        },
        "conclusion_markdown": {
          "minLength": 1,
          "title": "Conclusion Markdown",
          "type": "string"
        }
      },
      "required": [
        "review_title",
        "intro_markdown",
        "landscape_markdown",
        "subtheme_sections",
        "cross_theme_synthesis_markdown",
        "gaps_and_future_markdown",
        "conclusion_markdown"
      ],
      "title": "ReviewDocument",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "全文统筹单轮修订的最小充分输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "planning_context": {
      "$ref": "#/$defs/FulltextPlanningContext"
    },
    "current_review_document": {
      "$ref": "#/$defs/ReviewDocument"
    },
    "verification_report": {
      "$ref": "#/$defs/EvidenceVerificationReport"
    },
    "evidence_papers": {
      "items": {
        "$ref": "#/$defs/EvidencePaper"
      },
      "title": "Evidence Papers",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "planning_context",
    "current_review_document",
    "verification_report",
    "evidence_papers"
  ],
  "title": "FulltextCoordinatorRevisionInput",
  "type": "object"
}
```

</details>

#### `evidence_verifier_recheck`

模型：`EvidenceVerifierRecheckInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `review_scope` | `EvidenceReviewScope` | 是 | - |
| `review_document` | `ReviewDocument` | 是 | - |
| `verification_report` | `EvidenceVerificationReport` | 是 | - |
| `issue_responses` | `array[RevisionIssueResponse]` | 是 | - |
| `evidence_papers` | `array[EvidencePaper]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "CoordinatedSubthemeSection": {
      "additionalProperties": false,
      "description": "全文统筹后的一节子主题正文。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "markdown": {
          "minLength": 10,
          "title": "Markdown",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "markdown"
      ],
      "title": "CoordinatedSubthemeSection",
      "type": "object"
    },
    "EvidenceIssue": {
      "additionalProperties": false,
      "description": "由工作流补齐稳定问题编号后的核验问题。",
      "properties": {
        "issue_type": {
          "enum": [
            "unsupported_claim",
            "overgeneralization",
            "misattribution",
            "source_contradiction",
            "scope_deviation",
            "internal_contradiction"
          ],
          "title": "Issue Type",
          "type": "string"
        },
        "section_id": {
          "minLength": 1,
          "title": "Section Id",
          "type": "string"
        },
        "target_text": {
          "minLength": 1,
          "title": "Target Text",
          "type": "string"
        },
        "evidence_paper_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "maxItems": 50,
          "title": "Evidence Paper Ids",
          "type": "array"
        },
        "rationale": {
          "minLength": 1,
          "title": "Rationale",
          "type": "string"
        },
        "issue_id": {
          "minLength": 1,
          "title": "Issue Id",
          "type": "string"
        }
      },
      "required": [
        "issue_type",
        "section_id",
        "target_text",
        "evidence_paper_ids",
        "rationale",
        "issue_id"
      ],
      "title": "EvidenceIssue",
      "type": "object"
    },
    "EvidencePaper": {
      "additionalProperties": false,
      "description": "一篇 Planner included 论文的精简原始证据。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "year": {
          "title": "Year",
          "type": "integer"
        },
        "author_highlights": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Author Highlights",
          "type": "array"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "year",
        "author_highlights"
      ],
      "title": "EvidencePaper",
      "type": "object"
    },
    "EvidenceReviewScope": {
      "additionalProperties": false,
      "description": "核验全文主题边界所需的最小规划上下文。",
      "properties": {
        "topic_scope": {
          "minLength": 1,
          "title": "Topic Scope",
          "type": "string"
        },
        "narrative_spine": {
          "minLength": 1,
          "title": "Narrative Spine",
          "type": "string"
        }
      },
      "required": [
        "topic_scope",
        "narrative_spine"
      ],
      "title": "EvidenceReviewScope",
      "type": "object"
    },
    "EvidenceVerificationReport": {
      "additionalProperties": false,
      "description": "供受约束修订消费的稳定核验报告。",
      "properties": {
        "topic_id": {
          "minLength": 1,
          "title": "Topic Id",
          "type": "string"
        },
        "issues": {
          "items": {
            "$ref": "#/$defs/EvidenceIssue"
          },
          "maxItems": 10,
          "title": "Issues",
          "type": "array"
        }
      },
      "required": [
        "topic_id",
        "issues"
      ],
      "title": "EvidenceVerificationReport",
      "type": "object"
    },
    "ReviewDocument": {
      "additionalProperties": false,
      "description": "可确定性渲染为完整综述的结构化文档。",
      "properties": {
        "review_title": {
          "minLength": 1,
          "title": "Review Title",
          "type": "string"
        },
        "intro_markdown": {
          "minLength": 1,
          "title": "Intro Markdown",
          "type": "string"
        },
        "landscape_markdown": {
          "minLength": 10,
          "title": "Landscape Markdown",
          "type": "string"
        },
        "subtheme_sections": {
          "items": {
            "$ref": "#/$defs/CoordinatedSubthemeSection"
          },
          "maxItems": 5,
          "minItems": 3,
          "title": "Subtheme Sections",
          "type": "array"
        },
        "cross_theme_synthesis_markdown": {
          "minLength": 10,
          "title": "Cross Theme Synthesis Markdown",
          "type": "string"
        },
        "gaps_and_future_markdown": {
          "minLength": 10,
          "title": "Gaps And Future Markdown",
          "type": "string"
        },
        "conclusion_markdown": {
          "minLength": 1,
          "title": "Conclusion Markdown",
          "type": "string"
        }
      },
      "required": [
        "review_title",
        "intro_markdown",
        "landscape_markdown",
        "subtheme_sections",
        "cross_theme_synthesis_markdown",
        "gaps_and_future_markdown",
        "conclusion_markdown"
      ],
      "title": "ReviewDocument",
      "type": "object"
    },
    "RevisionIssueResponse": {
      "additionalProperties": false,
      "description": "全文统筹对一条核验问题的处理声明。",
      "properties": {
        "issue_id": {
          "minLength": 1,
          "title": "Issue Id",
          "type": "string"
        },
        "status": {
          "enum": [
            "addressed",
            "not_addressed"
          ],
          "title": "Status",
          "type": "string"
        },
        "explanation": {
          "minLength": 1,
          "title": "Explanation",
          "type": "string"
        }
      },
      "required": [
        "issue_id",
        "status",
        "explanation"
      ],
      "title": "RevisionIssueResponse",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "单轮修订后的简化复核输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "review_scope": {
      "$ref": "#/$defs/EvidenceReviewScope"
    },
    "review_document": {
      "$ref": "#/$defs/ReviewDocument"
    },
    "verification_report": {
      "$ref": "#/$defs/EvidenceVerificationReport"
    },
    "issue_responses": {
      "items": {
        "$ref": "#/$defs/RevisionIssueResponse"
      },
      "maxItems": 10,
      "minItems": 1,
      "title": "Issue Responses",
      "type": "array"
    },
    "evidence_papers": {
      "items": {
        "$ref": "#/$defs/EvidencePaper"
      },
      "minItems": 1,
      "title": "Evidence Papers",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "review_scope",
    "review_document",
    "verification_report",
    "issue_responses",
    "evidence_papers"
  ],
  "title": "EvidenceVerifierRecheckInput",
  "type": "object"
}
```

</details>

### 输出合同

#### `planner`

模型：`PlannerOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_scope` | `string` | 是 | - |
| `organizing_logic` | `string` | 是 | - |
| `narrative_spine` | `string` | 是 | - |
| `outline` | `PlannerOutline` | 是 | - |
| `paper_assignments` | `array[object]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "ExcludedPaperAssignment": {
      "additionalProperties": false,
      "description": "不进入综述综合但仍保留可追踪记录的论文。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "status": {
          "const": "excluded",
          "title": "Status",
          "type": "string"
        },
        "primary_subtheme_id": {
          "default": null,
          "title": "Primary Subtheme Id",
          "type": "null"
        },
        "secondary_subtheme_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "maxItems": 0,
          "title": "Secondary Subtheme Ids",
          "type": "array"
        },
        "assignment_reason": {
          "minLength": 1,
          "title": "Assignment Reason",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "status",
        "assignment_reason"
      ],
      "title": "ExcludedPaperAssignment",
      "type": "object"
    },
    "GlobalSectionPlan": {
      "additionalProperties": false,
      "description": "总体格局、跨主题综合或研究空白章节计划。",
      "properties": {
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "purpose": {
          "minLength": 1,
          "title": "Purpose",
          "type": "string"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        }
      },
      "required": [
        "title",
        "purpose",
        "core_questions"
      ],
      "title": "GlobalSectionPlan",
      "type": "object"
    },
    "IncludedPaperAssignment": {
      "additionalProperties": false,
      "description": "纳入综述综合的论文分配。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "status": {
          "const": "included",
          "title": "Status",
          "type": "string"
        },
        "primary_subtheme_id": {
          "minLength": 1,
          "title": "Primary Subtheme Id",
          "type": "string"
        },
        "secondary_subtheme_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "title": "Secondary Subtheme Ids",
          "type": "array"
        },
        "assignment_reason": {
          "minLength": 1,
          "title": "Assignment Reason",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "status",
        "primary_subtheme_id",
        "assignment_reason"
      ],
      "title": "IncludedPaperAssignment",
      "type": "object"
    },
    "PlannerOutline": {
      "additionalProperties": false,
      "description": "固定宏观功能与有序子主题组成的提纲。",
      "properties": {
        "landscape": {
          "$ref": "#/$defs/GlobalSectionPlan"
        },
        "subthemes": {
          "items": {
            "$ref": "#/$defs/SubthemePlan"
          },
          "maxItems": 5,
          "minItems": 3,
          "title": "Subthemes",
          "type": "array"
        },
        "cross_theme_synthesis": {
          "$ref": "#/$defs/GlobalSectionPlan"
        },
        "gaps_and_future": {
          "$ref": "#/$defs/GlobalSectionPlan"
        }
      },
      "required": [
        "landscape",
        "subthemes",
        "cross_theme_synthesis",
        "gaps_and_future"
      ],
      "title": "PlannerOutline",
      "type": "object"
    },
    "SubthemePlan": {
      "additionalProperties": false,
      "description": "一个可供后续比较和写作使用的子主题。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "definition": {
          "minLength": 1,
          "title": "Definition",
          "type": "string"
        },
        "in_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "In Scope",
          "type": "array"
        },
        "out_of_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Out Of Scope",
          "type": "array"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        },
        "narrative_role": {
          "minLength": 1,
          "title": "Narrative Role",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "title",
        "definition",
        "in_scope",
        "out_of_scope",
        "core_questions",
        "narrative_role"
      ],
      "title": "SubthemePlan",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "Planner 的严格结构化输出。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_scope": {
      "minLength": 1,
      "title": "Topic Scope",
      "type": "string"
    },
    "organizing_logic": {
      "minLength": 1,
      "title": "Organizing Logic",
      "type": "string"
    },
    "narrative_spine": {
      "minLength": 1,
      "title": "Narrative Spine",
      "type": "string"
    },
    "outline": {
      "$ref": "#/$defs/PlannerOutline"
    },
    "paper_assignments": {
      "items": {
        "discriminator": {
          "mapping": {
            "excluded": "#/$defs/ExcludedPaperAssignment",
            "included": "#/$defs/IncludedPaperAssignment"
          },
          "propertyName": "status"
        },
        "oneOf": [
          {
            "$ref": "#/$defs/IncludedPaperAssignment"
          },
          {
            "$ref": "#/$defs/ExcludedPaperAssignment"
          }
        ]
      },
      "minItems": 1,
      "title": "Paper Assignments",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_scope",
    "organizing_logic",
    "narrative_spine",
    "outline",
    "paper_assignments"
  ],
  "title": "PlannerOutput",
  "type": "object"
}
```

</details>

#### `comparator`

模型：`ComparatorSubthemeOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `comparison_findings` | `array[ComparisonFinding]` | 是 | - |
| `research_gaps` | `array[ResearchGap]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "ComparisonFinding": {
      "additionalProperties": false,
      "description": "当前子主题内的一条跨文献比较发现。",
      "properties": {
        "relation_type": {
          "enum": [
            "commonality",
            "difference",
            "theoretical_continuity",
            "theoretical_extension",
            "methodological_improvement",
            "methodological_alternative",
            "contextual_transfer",
            "result_support",
            "result_complement",
            "result_conflict",
            "research_evolution"
          ],
          "title": "Relation Type",
          "type": "string"
        },
        "statement": {
          "minLength": 1,
          "title": "Statement",
          "type": "string"
        },
        "evidence": {
          "items": {
            "$ref": "#/$defs/FindingEvidence"
          },
          "minItems": 2,
          "title": "Evidence",
          "type": "array"
        }
      },
      "required": [
        "relation_type",
        "statement",
        "evidence"
      ],
      "title": "ComparisonFinding",
      "type": "object"
    },
    "FindingEvidence": {
      "additionalProperties": false,
      "description": "一篇论文对当前比较性结论的具体支持。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "basis": {
          "minLength": 1,
          "title": "Basis",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "basis"
      ],
      "title": "FindingEvidence",
      "type": "object"
    },
    "ResearchGap": {
      "additionalProperties": false,
      "description": "由当前子主题论文集合支持的潜在研究空白。",
      "properties": {
        "statement": {
          "minLength": 1,
          "title": "Statement",
          "type": "string"
        },
        "basis": {
          "minLength": 1,
          "title": "Basis",
          "type": "string"
        },
        "related_paper_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Related Paper Ids",
          "type": "array"
        }
      },
      "required": [
        "statement",
        "basis",
        "related_paper_ids"
      ],
      "title": "ResearchGap",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "一次 Comparator 子主题调用的严格结构化输出。",
  "properties": {
    "comparison_findings": {
      "items": {
        "$ref": "#/$defs/ComparisonFinding"
      },
      "title": "Comparison Findings",
      "type": "array"
    },
    "research_gaps": {
      "items": {
        "$ref": "#/$defs/ResearchGap"
      },
      "title": "Research Gaps",
      "type": "array"
    }
  },
  "required": [
    "comparison_findings",
    "research_gaps"
  ],
  "title": "ComparatorSubthemeOutput",
  "type": "object"
}
```

</details>

#### `section_writer`

模型：`SectionWriterSubthemeOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `markdown` | `string` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "additionalProperties": false,
  "description": "一次 Section Writer 子主题调用的严格模型输出。",
  "properties": {
    "markdown": {
      "minLength": 10,
      "title": "Markdown",
      "type": "string"
    }
  },
  "required": [
    "markdown"
  ],
  "title": "SectionWriterSubthemeOutput",
  "type": "object"
}
```

</details>

#### `fulltext_coordinator_initial`

模型：`FulltextCoordinatorInitialOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `review_document` | `ReviewDocument` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "CoordinatedSubthemeSection": {
      "additionalProperties": false,
      "description": "全文统筹后的一节子主题正文。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "markdown": {
          "minLength": 10,
          "title": "Markdown",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "markdown"
      ],
      "title": "CoordinatedSubthemeSection",
      "type": "object"
    },
    "ReviewDocument": {
      "additionalProperties": false,
      "description": "可确定性渲染为完整综述的结构化文档。",
      "properties": {
        "review_title": {
          "minLength": 1,
          "title": "Review Title",
          "type": "string"
        },
        "intro_markdown": {
          "minLength": 1,
          "title": "Intro Markdown",
          "type": "string"
        },
        "landscape_markdown": {
          "minLength": 10,
          "title": "Landscape Markdown",
          "type": "string"
        },
        "subtheme_sections": {
          "items": {
            "$ref": "#/$defs/CoordinatedSubthemeSection"
          },
          "maxItems": 5,
          "minItems": 3,
          "title": "Subtheme Sections",
          "type": "array"
        },
        "cross_theme_synthesis_markdown": {
          "minLength": 10,
          "title": "Cross Theme Synthesis Markdown",
          "type": "string"
        },
        "gaps_and_future_markdown": {
          "minLength": 10,
          "title": "Gaps And Future Markdown",
          "type": "string"
        },
        "conclusion_markdown": {
          "minLength": 1,
          "title": "Conclusion Markdown",
          "type": "string"
        }
      },
      "required": [
        "review_title",
        "intro_markdown",
        "landscape_markdown",
        "subtheme_sections",
        "cross_theme_synthesis_markdown",
        "gaps_and_future_markdown",
        "conclusion_markdown"
      ],
      "title": "ReviewDocument",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "全文统筹智能体首次调用的严格结构化输出。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "review_document": {
      "$ref": "#/$defs/ReviewDocument"
    }
  },
  "required": [
    "topic_id",
    "review_document"
  ],
  "title": "FulltextCoordinatorInitialOutput",
  "type": "object"
}
```

</details>

#### `evidence_verifier_initial`

模型：`EvidenceVerifierInitialOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `issues` | `array[EvidenceIssueDraft]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "EvidenceIssueDraft": {
      "additionalProperties": false,
      "description": "模型定位的一条实质性证据问题。",
      "properties": {
        "issue_type": {
          "enum": [
            "unsupported_claim",
            "overgeneralization",
            "misattribution",
            "source_contradiction",
            "scope_deviation",
            "internal_contradiction"
          ],
          "title": "Issue Type",
          "type": "string"
        },
        "section_id": {
          "minLength": 1,
          "title": "Section Id",
          "type": "string"
        },
        "target_text": {
          "minLength": 1,
          "title": "Target Text",
          "type": "string"
        },
        "evidence_paper_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "maxItems": 50,
          "title": "Evidence Paper Ids",
          "type": "array"
        },
        "rationale": {
          "minLength": 1,
          "title": "Rationale",
          "type": "string"
        }
      },
      "required": [
        "issue_type",
        "section_id",
        "target_text",
        "evidence_paper_ids",
        "rationale"
      ],
      "title": "EvidenceIssueDraft",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "首次核验的严格最小输出；空问题列表即通过。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "issues": {
      "items": {
        "$ref": "#/$defs/EvidenceIssueDraft"
      },
      "maxItems": 10,
      "title": "Issues",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "issues"
  ],
  "title": "EvidenceVerifierInitialOutput",
  "type": "object"
}
```

</details>

#### `fulltext_coordinator_revision`

模型：`FulltextCoordinatorRevisionOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `revised_review_document` | `ReviewDocument` | 是 | - |
| `issue_responses` | `array[RevisionIssueResponse]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "CoordinatedSubthemeSection": {
      "additionalProperties": false,
      "description": "全文统筹后的一节子主题正文。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "markdown": {
          "minLength": 10,
          "title": "Markdown",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "markdown"
      ],
      "title": "CoordinatedSubthemeSection",
      "type": "object"
    },
    "ReviewDocument": {
      "additionalProperties": false,
      "description": "可确定性渲染为完整综述的结构化文档。",
      "properties": {
        "review_title": {
          "minLength": 1,
          "title": "Review Title",
          "type": "string"
        },
        "intro_markdown": {
          "minLength": 1,
          "title": "Intro Markdown",
          "type": "string"
        },
        "landscape_markdown": {
          "minLength": 10,
          "title": "Landscape Markdown",
          "type": "string"
        },
        "subtheme_sections": {
          "items": {
            "$ref": "#/$defs/CoordinatedSubthemeSection"
          },
          "maxItems": 5,
          "minItems": 3,
          "title": "Subtheme Sections",
          "type": "array"
        },
        "cross_theme_synthesis_markdown": {
          "minLength": 10,
          "title": "Cross Theme Synthesis Markdown",
          "type": "string"
        },
        "gaps_and_future_markdown": {
          "minLength": 10,
          "title": "Gaps And Future Markdown",
          "type": "string"
        },
        "conclusion_markdown": {
          "minLength": 1,
          "title": "Conclusion Markdown",
          "type": "string"
        }
      },
      "required": [
        "review_title",
        "intro_markdown",
        "landscape_markdown",
        "subtheme_sections",
        "cross_theme_synthesis_markdown",
        "gaps_and_future_markdown",
        "conclusion_markdown"
      ],
      "title": "ReviewDocument",
      "type": "object"
    },
    "RevisionIssueResponse": {
      "additionalProperties": false,
      "description": "全文统筹对一条核验问题的处理声明。",
      "properties": {
        "issue_id": {
          "minLength": 1,
          "title": "Issue Id",
          "type": "string"
        },
        "status": {
          "enum": [
            "addressed",
            "not_addressed"
          ],
          "title": "Status",
          "type": "string"
        },
        "explanation": {
          "minLength": 1,
          "title": "Explanation",
          "type": "string"
        }
      },
      "required": [
        "issue_id",
        "status",
        "explanation"
      ],
      "title": "RevisionIssueResponse",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "全文统筹单轮修订的严格输出。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "revised_review_document": {
      "$ref": "#/$defs/ReviewDocument"
    },
    "issue_responses": {
      "items": {
        "$ref": "#/$defs/RevisionIssueResponse"
      },
      "maxItems": 10,
      "minItems": 1,
      "title": "Issue Responses",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "revised_review_document",
    "issue_responses"
  ],
  "title": "FulltextCoordinatorRevisionOutput",
  "type": "object"
}
```

</details>

#### `evidence_verifier_recheck`

模型：`EvidenceVerifierRecheckOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `issue_reviews` | `array[EvidenceIssueReview]` | 是 | - |
| `new_issues` | `array[EvidenceIssueDraft]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "EvidenceIssueDraft": {
      "additionalProperties": false,
      "description": "模型定位的一条实质性证据问题。",
      "properties": {
        "issue_type": {
          "enum": [
            "unsupported_claim",
            "overgeneralization",
            "misattribution",
            "source_contradiction",
            "scope_deviation",
            "internal_contradiction"
          ],
          "title": "Issue Type",
          "type": "string"
        },
        "section_id": {
          "minLength": 1,
          "title": "Section Id",
          "type": "string"
        },
        "target_text": {
          "minLength": 1,
          "title": "Target Text",
          "type": "string"
        },
        "evidence_paper_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "maxItems": 50,
          "title": "Evidence Paper Ids",
          "type": "array"
        },
        "rationale": {
          "minLength": 1,
          "title": "Rationale",
          "type": "string"
        }
      },
      "required": [
        "issue_type",
        "section_id",
        "target_text",
        "evidence_paper_ids",
        "rationale"
      ],
      "title": "EvidenceIssueDraft",
      "type": "object"
    },
    "EvidenceIssueReview": {
      "additionalProperties": false,
      "description": "简化复核对原问题的最终判断。",
      "properties": {
        "issue_id": {
          "minLength": 1,
          "title": "Issue Id",
          "type": "string"
        },
        "status": {
          "enum": [
            "resolved",
            "unresolved"
          ],
          "title": "Status",
          "type": "string"
        },
        "rationale": {
          "minLength": 1,
          "title": "Rationale",
          "type": "string"
        }
      },
      "required": [
        "issue_id",
        "status",
        "rationale"
      ],
      "title": "EvidenceIssueReview",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "简化复核的最终问题状态。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "issue_reviews": {
      "items": {
        "$ref": "#/$defs/EvidenceIssueReview"
      },
      "maxItems": 10,
      "title": "Issue Reviews",
      "type": "array"
    },
    "new_issues": {
      "items": {
        "$ref": "#/$defs/EvidenceIssueDraft"
      },
      "maxItems": 3,
      "title": "New Issues",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "issue_reviews",
    "new_issues"
  ],
  "title": "EvidenceVerifierRecheckOutput",
  "type": "object"
}
```

</details>

## `controlled_highlight_multi_agent__deepseek_official__deepseek_reasoner`

### 输入合同

#### `planner`

模型：`PlannerInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `papers` | `array[PlannerPaper]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "PlannerPaper": {
      "additionalProperties": false,
      "description": "Planner 可见的摘要锚定论文记录。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "metadata": {
          "$ref": "#/$defs/PlannerPaperMetadata"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "metadata"
      ],
      "title": "PlannerPaper",
      "type": "object"
    },
    "PlannerPaperMetadata": {
      "additionalProperties": false,
      "description": "仅保留主题规划需要的基础元数据。",
      "properties": {
        "year": {
          "title": "Year",
          "type": "integer"
        },
        "journal": {
          "minLength": 1,
          "title": "Journal",
          "type": "string"
        },
        "keywords": {
          "default": "",
          "title": "Keywords",
          "type": "string"
        }
      },
      "required": [
        "year",
        "journal"
      ],
      "title": "PlannerPaperMetadata",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "Planner 调用前必须通过校验的输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "papers": {
      "items": {
        "$ref": "#/$defs/PlannerPaper"
      },
      "minItems": 1,
      "title": "Papers",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "papers"
  ],
  "title": "PlannerInput",
  "type": "object"
}
```

</details>

#### `comparator_control`

模型：`HighlightControlSubthemeInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `planning_context` | `HighlightControlPlanningContext` | 是 | - |
| `papers` | `array[HighlightControlPaper]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "HighlightControlPaper": {
      "additionalProperties": false,
      "description": "当前子主题亮点分级可见的一篇 included 论文。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "year": {
          "title": "Year",
          "type": "integer"
        },
        "assignment_role": {
          "enum": [
            "primary",
            "secondary"
          ],
          "title": "Assignment Role",
          "type": "string"
        },
        "source_highlights": {
          "items": {
            "$ref": "#/$defs/SourceHighlight"
          },
          "minItems": 1,
          "title": "Source Highlights",
          "type": "array"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "year",
        "assignment_role",
        "source_highlights"
      ],
      "title": "HighlightControlPaper",
      "type": "object"
    },
    "HighlightControlPlanningContext": {
      "additionalProperties": false,
      "description": "亮点分级所需的当前子主题边界。",
      "properties": {
        "topic_scope": {
          "minLength": 1,
          "title": "Topic Scope",
          "type": "string"
        },
        "narrative_spine": {
          "minLength": 1,
          "title": "Narrative Spine",
          "type": "string"
        },
        "subtheme": {
          "$ref": "#/$defs/SubthemePlan"
        }
      },
      "required": [
        "topic_scope",
        "narrative_spine",
        "subtheme"
      ],
      "title": "HighlightControlPlanningContext",
      "type": "object"
    },
    "SourceHighlight": {
      "additionalProperties": false,
      "description": "由代码为作者原始亮点补齐稳定标识后的不可变视图。",
      "properties": {
        "highlight_id": {
          "minLength": 1,
          "title": "Highlight Id",
          "type": "string"
        },
        "text": {
          "minLength": 1,
          "title": "Text",
          "type": "string"
        }
      },
      "required": [
        "highlight_id",
        "text"
      ],
      "title": "SourceHighlight",
      "type": "object"
    },
    "SubthemePlan": {
      "additionalProperties": false,
      "description": "一个可供后续比较和写作使用的子主题。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "definition": {
          "minLength": 1,
          "title": "Definition",
          "type": "string"
        },
        "in_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "In Scope",
          "type": "array"
        },
        "out_of_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Out Of Scope",
          "type": "array"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        },
        "narrative_role": {
          "minLength": 1,
          "title": "Narrative Role",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "title",
        "definition",
        "in_scope",
        "out_of_scope",
        "core_questions",
        "narrative_role"
      ],
      "title": "SubthemePlan",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "Comparator 一次亮点控制调用的最小充分输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "planning_context": {
      "$ref": "#/$defs/HighlightControlPlanningContext"
    },
    "papers": {
      "items": {
        "$ref": "#/$defs/HighlightControlPaper"
      },
      "minItems": 1,
      "title": "Papers",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "planning_context",
    "papers"
  ],
  "title": "HighlightControlSubthemeInput",
  "type": "object"
}
```

</details>

#### `comparator`

模型：`ComparatorSubthemeInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `planning_context` | `ComparatorPlanningContext` | 是 | - |
| `papers` | `array[ComparatorPaper]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "ComparatorPaper": {
      "additionalProperties": false,
      "description": "Comparator 当前子主题可见的 included 论文。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "metadata": {
          "$ref": "#/$defs/ComparatorPaperMetadata"
        },
        "controlled_highlights": {
          "items": {
            "$ref": "#/$defs/ControlledHighlight"
          },
          "title": "Controlled Highlights",
          "type": "array"
        },
        "assignment_role": {
          "enum": [
            "primary",
            "secondary"
          ],
          "title": "Assignment Role",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "metadata",
        "controlled_highlights",
        "assignment_role"
      ],
      "title": "ComparatorPaper",
      "type": "object"
    },
    "ComparatorPaperMetadata": {
      "additionalProperties": false,
      "description": "仅保留当前子主题比较需要的基础元数据。",
      "properties": {
        "year": {
          "title": "Year",
          "type": "integer"
        },
        "journal": {
          "minLength": 1,
          "title": "Journal",
          "type": "string"
        },
        "keywords": {
          "default": "",
          "title": "Keywords",
          "type": "string"
        }
      },
      "required": [
        "year",
        "journal"
      ],
      "title": "ComparatorPaperMetadata",
      "type": "object"
    },
    "ComparatorPlanningContext": {
      "additionalProperties": false,
      "description": "从 Planner 输出裁剪出的单个子主题上下文。",
      "properties": {
        "topic_scope": {
          "minLength": 1,
          "title": "Topic Scope",
          "type": "string"
        },
        "organizing_logic": {
          "minLength": 1,
          "title": "Organizing Logic",
          "type": "string"
        },
        "narrative_spine": {
          "minLength": 1,
          "title": "Narrative Spine",
          "type": "string"
        },
        "subtheme": {
          "$ref": "#/$defs/SubthemePlan"
        }
      },
      "required": [
        "topic_scope",
        "organizing_logic",
        "narrative_spine",
        "subtheme"
      ],
      "title": "ComparatorPlanningContext",
      "type": "object"
    },
    "ControlledHighlight": {
      "additionalProperties": false,
      "description": "通过 A/B 分级后允许进入后续语义阶段的原始亮点。",
      "properties": {
        "highlight_id": {
          "minLength": 1,
          "title": "Highlight Id",
          "type": "string"
        },
        "text": {
          "minLength": 1,
          "title": "Text",
          "type": "string"
        },
        "classification": {
          "enum": [
            "A",
            "B"
          ],
          "title": "Classification",
          "type": "string"
        }
      },
      "required": [
        "highlight_id",
        "text",
        "classification"
      ],
      "title": "ControlledHighlight",
      "type": "object"
    },
    "SubthemePlan": {
      "additionalProperties": false,
      "description": "一个可供后续比较和写作使用的子主题。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "definition": {
          "minLength": 1,
          "title": "Definition",
          "type": "string"
        },
        "in_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "In Scope",
          "type": "array"
        },
        "out_of_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Out Of Scope",
          "type": "array"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        },
        "narrative_role": {
          "minLength": 1,
          "title": "Narrative Role",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "title",
        "definition",
        "in_scope",
        "out_of_scope",
        "core_questions",
        "narrative_role"
      ],
      "title": "SubthemePlan",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "一次 Comparator 子主题调用的最小充分输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "planning_context": {
      "$ref": "#/$defs/ComparatorPlanningContext"
    },
    "papers": {
      "items": {
        "$ref": "#/$defs/ComparatorPaper"
      },
      "minItems": 1,
      "title": "Papers",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "planning_context",
    "papers"
  ],
  "title": "ComparatorSubthemeInput",
  "type": "object"
}
```

</details>

#### `section_writer`

模型：`SectionWriterSubthemeInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `planning_context` | `SectionWriterPlanningContext` | 是 | - |
| `papers` | `array[SectionWriterPaper]` | 是 | - |
| `comparison_findings` | `array[ComparisonFinding]` | 是 | - |
| `research_gaps` | `array[ResearchGap]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "ComparisonFinding": {
      "additionalProperties": false,
      "description": "当前子主题内的一条跨文献比较发现。",
      "properties": {
        "relation_type": {
          "enum": [
            "commonality",
            "difference",
            "theoretical_continuity",
            "theoretical_extension",
            "methodological_improvement",
            "methodological_alternative",
            "contextual_transfer",
            "result_support",
            "result_complement",
            "result_conflict",
            "research_evolution"
          ],
          "title": "Relation Type",
          "type": "string"
        },
        "statement": {
          "minLength": 1,
          "title": "Statement",
          "type": "string"
        },
        "evidence": {
          "items": {
            "$ref": "#/$defs/FindingEvidence"
          },
          "minItems": 2,
          "title": "Evidence",
          "type": "array"
        }
      },
      "required": [
        "relation_type",
        "statement",
        "evidence"
      ],
      "title": "ComparisonFinding",
      "type": "object"
    },
    "ControlledHighlight": {
      "additionalProperties": false,
      "description": "通过 A/B 分级后允许进入后续语义阶段的原始亮点。",
      "properties": {
        "highlight_id": {
          "minLength": 1,
          "title": "Highlight Id",
          "type": "string"
        },
        "text": {
          "minLength": 1,
          "title": "Text",
          "type": "string"
        },
        "classification": {
          "enum": [
            "A",
            "B"
          ],
          "title": "Classification",
          "type": "string"
        }
      },
      "required": [
        "highlight_id",
        "text",
        "classification"
      ],
      "title": "ControlledHighlight",
      "type": "object"
    },
    "FindingEvidence": {
      "additionalProperties": false,
      "description": "一篇论文对当前比较性结论的具体支持。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "basis": {
          "minLength": 1,
          "title": "Basis",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "basis"
      ],
      "title": "FindingEvidence",
      "type": "object"
    },
    "ResearchGap": {
      "additionalProperties": false,
      "description": "由当前子主题论文集合支持的潜在研究空白。",
      "properties": {
        "statement": {
          "minLength": 1,
          "title": "Statement",
          "type": "string"
        },
        "basis": {
          "minLength": 1,
          "title": "Basis",
          "type": "string"
        },
        "related_paper_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Related Paper Ids",
          "type": "array"
        }
      },
      "required": [
        "statement",
        "basis",
        "related_paper_ids"
      ],
      "title": "ResearchGap",
      "type": "object"
    },
    "SectionWriterPaper": {
      "additionalProperties": false,
      "description": "当前子主题写作可见的一篇 included 论文。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "year": {
          "title": "Year",
          "type": "integer"
        },
        "controlled_highlights": {
          "items": {
            "$ref": "#/$defs/ControlledHighlight"
          },
          "title": "Controlled Highlights",
          "type": "array"
        },
        "assignment_role": {
          "enum": [
            "primary",
            "secondary"
          ],
          "title": "Assignment Role",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "year",
        "controlled_highlights",
        "assignment_role"
      ],
      "title": "SectionWriterPaper",
      "type": "object"
    },
    "SectionWriterPlanningContext": {
      "additionalProperties": false,
      "description": "从 Planner 输出裁剪出的当前子主题写作上下文。",
      "properties": {
        "topic_scope": {
          "minLength": 1,
          "title": "Topic Scope",
          "type": "string"
        },
        "narrative_spine": {
          "minLength": 1,
          "title": "Narrative Spine",
          "type": "string"
        },
        "subtheme": {
          "$ref": "#/$defs/SubthemePlan"
        }
      },
      "required": [
        "topic_scope",
        "narrative_spine",
        "subtheme"
      ],
      "title": "SectionWriterPlanningContext",
      "type": "object"
    },
    "SubthemePlan": {
      "additionalProperties": false,
      "description": "一个可供后续比较和写作使用的子主题。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "definition": {
          "minLength": 1,
          "title": "Definition",
          "type": "string"
        },
        "in_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "In Scope",
          "type": "array"
        },
        "out_of_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Out Of Scope",
          "type": "array"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        },
        "narrative_role": {
          "minLength": 1,
          "title": "Narrative Role",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "title",
        "definition",
        "in_scope",
        "out_of_scope",
        "core_questions",
        "narrative_role"
      ],
      "title": "SubthemePlan",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "一次 Section Writer 子主题调用的最小充分输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "planning_context": {
      "$ref": "#/$defs/SectionWriterPlanningContext"
    },
    "papers": {
      "items": {
        "$ref": "#/$defs/SectionWriterPaper"
      },
      "minItems": 1,
      "title": "Papers",
      "type": "array"
    },
    "comparison_findings": {
      "items": {
        "$ref": "#/$defs/ComparisonFinding"
      },
      "title": "Comparison Findings",
      "type": "array"
    },
    "research_gaps": {
      "items": {
        "$ref": "#/$defs/ResearchGap"
      },
      "title": "Research Gaps",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "planning_context",
    "papers",
    "comparison_findings",
    "research_gaps"
  ],
  "title": "SectionWriterSubthemeInput",
  "type": "object"
}
```

</details>

#### `fulltext_coordinator_initial`

模型：`FulltextCoordinatorInitialInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `planning_context` | `FulltextPlanningContext` | 是 | - |
| `subtheme_drafts` | `array[FulltextSubthemeDraft]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "FulltextPlanningContext": {
      "additionalProperties": false,
      "description": "从 Planner 输出裁剪出的全文级规划信息。",
      "properties": {
        "topic_scope": {
          "minLength": 1,
          "title": "Topic Scope",
          "type": "string"
        },
        "organizing_logic": {
          "minLength": 1,
          "title": "Organizing Logic",
          "type": "string"
        },
        "narrative_spine": {
          "minLength": 1,
          "title": "Narrative Spine",
          "type": "string"
        },
        "landscape": {
          "$ref": "#/$defs/GlobalSectionPlan"
        },
        "cross_theme_synthesis": {
          "$ref": "#/$defs/GlobalSectionPlan"
        },
        "gaps_and_future": {
          "$ref": "#/$defs/GlobalSectionPlan"
        }
      },
      "required": [
        "topic_scope",
        "organizing_logic",
        "narrative_spine",
        "landscape",
        "cross_theme_synthesis",
        "gaps_and_future"
      ],
      "title": "FulltextPlanningContext",
      "type": "object"
    },
    "FulltextSubthemeDraft": {
      "additionalProperties": false,
      "description": "一个带有原始 Planner 定义的子主题正文。",
      "properties": {
        "subtheme": {
          "$ref": "#/$defs/SubthemePlan"
        },
        "section_markdown": {
          "minLength": 10,
          "title": "Section Markdown",
          "type": "string"
        }
      },
      "required": [
        "subtheme",
        "section_markdown"
      ],
      "title": "FulltextSubthemeDraft",
      "type": "object"
    },
    "GlobalSectionPlan": {
      "additionalProperties": false,
      "description": "总体格局、跨主题综合或研究空白章节计划。",
      "properties": {
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "purpose": {
          "minLength": 1,
          "title": "Purpose",
          "type": "string"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        }
      },
      "required": [
        "title",
        "purpose",
        "core_questions"
      ],
      "title": "GlobalSectionPlan",
      "type": "object"
    },
    "SubthemePlan": {
      "additionalProperties": false,
      "description": "一个可供后续比较和写作使用的子主题。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "definition": {
          "minLength": 1,
          "title": "Definition",
          "type": "string"
        },
        "in_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "In Scope",
          "type": "array"
        },
        "out_of_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Out Of Scope",
          "type": "array"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        },
        "narrative_role": {
          "minLength": 1,
          "title": "Narrative Role",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "title",
        "definition",
        "in_scope",
        "out_of_scope",
        "core_questions",
        "narrative_role"
      ],
      "title": "SubthemePlan",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "全文统筹智能体首次调用的最小充分输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "planning_context": {
      "$ref": "#/$defs/FulltextPlanningContext"
    },
    "subtheme_drafts": {
      "items": {
        "$ref": "#/$defs/FulltextSubthemeDraft"
      },
      "maxItems": 5,
      "minItems": 3,
      "title": "Subtheme Drafts",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "planning_context",
    "subtheme_drafts"
  ],
  "title": "FulltextCoordinatorInitialInput",
  "type": "object"
}
```

</details>

#### `evidence_verifier_initial`

模型：`EvidenceVerifierInitialInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `review_scope` | `EvidenceReviewScope` | 是 | - |
| `review_document` | `ReviewDocument` | 是 | - |
| `evidence_papers` | `array[EvidencePaper]` | 是 | - |
| `highlight_controls` | `array[HighlightControlSubthemeResult]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "CoordinatedSubthemeSection": {
      "additionalProperties": false,
      "description": "全文统筹后的一节子主题正文。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "markdown": {
          "minLength": 10,
          "title": "Markdown",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "markdown"
      ],
      "title": "CoordinatedSubthemeSection",
      "type": "object"
    },
    "EvidencePaper": {
      "additionalProperties": false,
      "description": "一篇 Planner included 论文的精简原始证据。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "year": {
          "title": "Year",
          "type": "integer"
        },
        "source_highlights": {
          "items": {
            "$ref": "#/$defs/SourceHighlight"
          },
          "minItems": 1,
          "title": "Source Highlights",
          "type": "array"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "year",
        "source_highlights"
      ],
      "title": "EvidencePaper",
      "type": "object"
    },
    "EvidenceReviewScope": {
      "additionalProperties": false,
      "description": "核验全文主题边界所需的最小规划上下文。",
      "properties": {
        "topic_scope": {
          "minLength": 1,
          "title": "Topic Scope",
          "type": "string"
        },
        "narrative_spine": {
          "minLength": 1,
          "title": "Narrative Spine",
          "type": "string"
        }
      },
      "required": [
        "topic_scope",
        "narrative_spine"
      ],
      "title": "EvidenceReviewScope",
      "type": "object"
    },
    "HighlightClassification": {
      "additionalProperties": false,
      "description": "一条原始亮点在当前子主题中的受控使用等级。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "highlight_id": {
          "minLength": 1,
          "title": "Highlight Id",
          "type": "string"
        },
        "classification": {
          "enum": [
            "A",
            "B",
            "C"
          ],
          "title": "Classification",
          "type": "string"
        },
        "review_level_fit": {
          "enum": [
            "core",
            "adjacent",
            "off_scope"
          ],
          "title": "Review Level Fit",
          "type": "string"
        },
        "abstract_support": {
          "enum": [
            "full",
            "partial",
            "insufficient"
          ],
          "title": "Abstract Support",
          "type": "string"
        },
        "cross_paper_comparability": {
          "enum": [
            "high",
            "limited",
            "none"
          ],
          "title": "Cross Paper Comparability",
          "type": "string"
        },
        "rationale": {
          "minLength": 1,
          "title": "Rationale",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "highlight_id",
        "classification",
        "review_level_fit",
        "abstract_support",
        "cross_paper_comparability",
        "rationale"
      ],
      "title": "HighlightClassification",
      "type": "object"
    },
    "HighlightControlSubthemeResult": {
      "additionalProperties": false,
      "description": "由代码绑定当前主题与子主题身份后的阶段结果。",
      "properties": {
        "topic_id": {
          "minLength": 1,
          "title": "Topic Id",
          "type": "string"
        },
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "classifications": {
          "items": {
            "$ref": "#/$defs/HighlightClassification"
          },
          "minItems": 1,
          "title": "Classifications",
          "type": "array"
        }
      },
      "required": [
        "topic_id",
        "subtheme_id",
        "classifications"
      ],
      "title": "HighlightControlSubthemeResult",
      "type": "object"
    },
    "ReviewDocument": {
      "additionalProperties": false,
      "description": "可确定性渲染为完整综述的结构化文档。",
      "properties": {
        "review_title": {
          "minLength": 1,
          "title": "Review Title",
          "type": "string"
        },
        "intro_markdown": {
          "minLength": 1,
          "title": "Intro Markdown",
          "type": "string"
        },
        "landscape_markdown": {
          "minLength": 10,
          "title": "Landscape Markdown",
          "type": "string"
        },
        "subtheme_sections": {
          "items": {
            "$ref": "#/$defs/CoordinatedSubthemeSection"
          },
          "maxItems": 5,
          "minItems": 3,
          "title": "Subtheme Sections",
          "type": "array"
        },
        "cross_theme_synthesis_markdown": {
          "minLength": 10,
          "title": "Cross Theme Synthesis Markdown",
          "type": "string"
        },
        "gaps_and_future_markdown": {
          "minLength": 10,
          "title": "Gaps And Future Markdown",
          "type": "string"
        },
        "conclusion_markdown": {
          "minLength": 1,
          "title": "Conclusion Markdown",
          "type": "string"
        }
      },
      "required": [
        "review_title",
        "intro_markdown",
        "landscape_markdown",
        "subtheme_sections",
        "cross_theme_synthesis_markdown",
        "gaps_and_future_markdown",
        "conclusion_markdown"
      ],
      "title": "ReviewDocument",
      "type": "object"
    },
    "SourceHighlight": {
      "additionalProperties": false,
      "description": "由代码为作者原始亮点补齐稳定标识后的不可变视图。",
      "properties": {
        "highlight_id": {
          "minLength": 1,
          "title": "Highlight Id",
          "type": "string"
        },
        "text": {
          "minLength": 1,
          "title": "Text",
          "type": "string"
        }
      },
      "required": [
        "highlight_id",
        "text"
      ],
      "title": "SourceHighlight",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "首次全文证据核验的最小充分输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "review_scope": {
      "$ref": "#/$defs/EvidenceReviewScope"
    },
    "review_document": {
      "$ref": "#/$defs/ReviewDocument"
    },
    "evidence_papers": {
      "items": {
        "$ref": "#/$defs/EvidencePaper"
      },
      "minItems": 1,
      "title": "Evidence Papers",
      "type": "array"
    },
    "highlight_controls": {
      "items": {
        "$ref": "#/$defs/HighlightControlSubthemeResult"
      },
      "maxItems": 5,
      "minItems": 3,
      "title": "Highlight Controls",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "review_scope",
    "review_document",
    "evidence_papers",
    "highlight_controls"
  ],
  "title": "EvidenceVerifierInitialInput",
  "type": "object"
}
```

</details>

#### `fulltext_coordinator_revision`

模型：`FulltextCoordinatorRevisionInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `planning_context` | `FulltextPlanningContext` | 是 | - |
| `current_review_document` | `ReviewDocument` | 是 | - |
| `verification_report` | `EvidenceVerificationReport` | 是 | - |
| `evidence_papers` | `array[EvidencePaper]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "CoordinatedSubthemeSection": {
      "additionalProperties": false,
      "description": "全文统筹后的一节子主题正文。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "markdown": {
          "minLength": 10,
          "title": "Markdown",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "markdown"
      ],
      "title": "CoordinatedSubthemeSection",
      "type": "object"
    },
    "EvidenceHighlightRef": {
      "additionalProperties": false,
      "description": "证据问题引用的一条子主题级亮点分类。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "highlight_id": {
          "minLength": 1,
          "title": "Highlight Id",
          "type": "string"
        },
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "highlight_id",
        "subtheme_id"
      ],
      "title": "EvidenceHighlightRef",
      "type": "object"
    },
    "EvidenceIssue": {
      "additionalProperties": false,
      "description": "由工作流补齐稳定问题编号后的核验问题。",
      "properties": {
        "issue_type": {
          "enum": [
            "unsupported_claim",
            "overgeneralization",
            "misattribution",
            "source_contradiction",
            "scope_deviation",
            "internal_contradiction",
            "b_highlight_overreach",
            "c_highlight_reintroduction"
          ],
          "title": "Issue Type",
          "type": "string"
        },
        "section_id": {
          "minLength": 1,
          "title": "Section Id",
          "type": "string"
        },
        "target_text": {
          "minLength": 1,
          "title": "Target Text",
          "type": "string"
        },
        "evidence_paper_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "maxItems": 50,
          "title": "Evidence Paper Ids",
          "type": "array"
        },
        "evidence_highlight_refs": {
          "items": {
            "$ref": "#/$defs/EvidenceHighlightRef"
          },
          "maxItems": 50,
          "title": "Evidence Highlight Refs",
          "type": "array"
        },
        "rationale": {
          "minLength": 1,
          "title": "Rationale",
          "type": "string"
        },
        "issue_id": {
          "minLength": 1,
          "title": "Issue Id",
          "type": "string"
        }
      },
      "required": [
        "issue_type",
        "section_id",
        "target_text",
        "evidence_paper_ids",
        "evidence_highlight_refs",
        "rationale",
        "issue_id"
      ],
      "title": "EvidenceIssue",
      "type": "object"
    },
    "EvidencePaper": {
      "additionalProperties": false,
      "description": "一篇 Planner included 论文的精简原始证据。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "year": {
          "title": "Year",
          "type": "integer"
        },
        "source_highlights": {
          "items": {
            "$ref": "#/$defs/SourceHighlight"
          },
          "minItems": 1,
          "title": "Source Highlights",
          "type": "array"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "year",
        "source_highlights"
      ],
      "title": "EvidencePaper",
      "type": "object"
    },
    "EvidenceVerificationReport": {
      "additionalProperties": false,
      "description": "供受约束修订消费的稳定核验报告。",
      "properties": {
        "topic_id": {
          "minLength": 1,
          "title": "Topic Id",
          "type": "string"
        },
        "issues": {
          "items": {
            "$ref": "#/$defs/EvidenceIssue"
          },
          "maxItems": 10,
          "title": "Issues",
          "type": "array"
        }
      },
      "required": [
        "topic_id",
        "issues"
      ],
      "title": "EvidenceVerificationReport",
      "type": "object"
    },
    "FulltextPlanningContext": {
      "additionalProperties": false,
      "description": "从 Planner 输出裁剪出的全文级规划信息。",
      "properties": {
        "topic_scope": {
          "minLength": 1,
          "title": "Topic Scope",
          "type": "string"
        },
        "organizing_logic": {
          "minLength": 1,
          "title": "Organizing Logic",
          "type": "string"
        },
        "narrative_spine": {
          "minLength": 1,
          "title": "Narrative Spine",
          "type": "string"
        },
        "landscape": {
          "$ref": "#/$defs/GlobalSectionPlan"
        },
        "cross_theme_synthesis": {
          "$ref": "#/$defs/GlobalSectionPlan"
        },
        "gaps_and_future": {
          "$ref": "#/$defs/GlobalSectionPlan"
        }
      },
      "required": [
        "topic_scope",
        "organizing_logic",
        "narrative_spine",
        "landscape",
        "cross_theme_synthesis",
        "gaps_and_future"
      ],
      "title": "FulltextPlanningContext",
      "type": "object"
    },
    "GlobalSectionPlan": {
      "additionalProperties": false,
      "description": "总体格局、跨主题综合或研究空白章节计划。",
      "properties": {
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "purpose": {
          "minLength": 1,
          "title": "Purpose",
          "type": "string"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        }
      },
      "required": [
        "title",
        "purpose",
        "core_questions"
      ],
      "title": "GlobalSectionPlan",
      "type": "object"
    },
    "ReviewDocument": {
      "additionalProperties": false,
      "description": "可确定性渲染为完整综述的结构化文档。",
      "properties": {
        "review_title": {
          "minLength": 1,
          "title": "Review Title",
          "type": "string"
        },
        "intro_markdown": {
          "minLength": 1,
          "title": "Intro Markdown",
          "type": "string"
        },
        "landscape_markdown": {
          "minLength": 10,
          "title": "Landscape Markdown",
          "type": "string"
        },
        "subtheme_sections": {
          "items": {
            "$ref": "#/$defs/CoordinatedSubthemeSection"
          },
          "maxItems": 5,
          "minItems": 3,
          "title": "Subtheme Sections",
          "type": "array"
        },
        "cross_theme_synthesis_markdown": {
          "minLength": 10,
          "title": "Cross Theme Synthesis Markdown",
          "type": "string"
        },
        "gaps_and_future_markdown": {
          "minLength": 10,
          "title": "Gaps And Future Markdown",
          "type": "string"
        },
        "conclusion_markdown": {
          "minLength": 1,
          "title": "Conclusion Markdown",
          "type": "string"
        }
      },
      "required": [
        "review_title",
        "intro_markdown",
        "landscape_markdown",
        "subtheme_sections",
        "cross_theme_synthesis_markdown",
        "gaps_and_future_markdown",
        "conclusion_markdown"
      ],
      "title": "ReviewDocument",
      "type": "object"
    },
    "SourceHighlight": {
      "additionalProperties": false,
      "description": "由代码为作者原始亮点补齐稳定标识后的不可变视图。",
      "properties": {
        "highlight_id": {
          "minLength": 1,
          "title": "Highlight Id",
          "type": "string"
        },
        "text": {
          "minLength": 1,
          "title": "Text",
          "type": "string"
        }
      },
      "required": [
        "highlight_id",
        "text"
      ],
      "title": "SourceHighlight",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "全文统筹单轮修订的最小充分输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "planning_context": {
      "$ref": "#/$defs/FulltextPlanningContext"
    },
    "current_review_document": {
      "$ref": "#/$defs/ReviewDocument"
    },
    "verification_report": {
      "$ref": "#/$defs/EvidenceVerificationReport"
    },
    "evidence_papers": {
      "items": {
        "$ref": "#/$defs/EvidencePaper"
      },
      "title": "Evidence Papers",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "planning_context",
    "current_review_document",
    "verification_report",
    "evidence_papers"
  ],
  "title": "FulltextCoordinatorRevisionInput",
  "type": "object"
}
```

</details>

#### `evidence_verifier_recheck`

模型：`EvidenceVerifierRecheckInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `review_scope` | `EvidenceReviewScope` | 是 | - |
| `review_document` | `ReviewDocument` | 是 | - |
| `verification_report` | `EvidenceVerificationReport` | 是 | - |
| `issue_responses` | `array[RevisionIssueResponse]` | 是 | - |
| `evidence_papers` | `array[EvidencePaper]` | 是 | - |
| `highlight_controls` | `array[HighlightControlSubthemeResult]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "CoordinatedSubthemeSection": {
      "additionalProperties": false,
      "description": "全文统筹后的一节子主题正文。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "markdown": {
          "minLength": 10,
          "title": "Markdown",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "markdown"
      ],
      "title": "CoordinatedSubthemeSection",
      "type": "object"
    },
    "EvidenceHighlightRef": {
      "additionalProperties": false,
      "description": "证据问题引用的一条子主题级亮点分类。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "highlight_id": {
          "minLength": 1,
          "title": "Highlight Id",
          "type": "string"
        },
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "highlight_id",
        "subtheme_id"
      ],
      "title": "EvidenceHighlightRef",
      "type": "object"
    },
    "EvidenceIssue": {
      "additionalProperties": false,
      "description": "由工作流补齐稳定问题编号后的核验问题。",
      "properties": {
        "issue_type": {
          "enum": [
            "unsupported_claim",
            "overgeneralization",
            "misattribution",
            "source_contradiction",
            "scope_deviation",
            "internal_contradiction",
            "b_highlight_overreach",
            "c_highlight_reintroduction"
          ],
          "title": "Issue Type",
          "type": "string"
        },
        "section_id": {
          "minLength": 1,
          "title": "Section Id",
          "type": "string"
        },
        "target_text": {
          "minLength": 1,
          "title": "Target Text",
          "type": "string"
        },
        "evidence_paper_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "maxItems": 50,
          "title": "Evidence Paper Ids",
          "type": "array"
        },
        "evidence_highlight_refs": {
          "items": {
            "$ref": "#/$defs/EvidenceHighlightRef"
          },
          "maxItems": 50,
          "title": "Evidence Highlight Refs",
          "type": "array"
        },
        "rationale": {
          "minLength": 1,
          "title": "Rationale",
          "type": "string"
        },
        "issue_id": {
          "minLength": 1,
          "title": "Issue Id",
          "type": "string"
        }
      },
      "required": [
        "issue_type",
        "section_id",
        "target_text",
        "evidence_paper_ids",
        "evidence_highlight_refs",
        "rationale",
        "issue_id"
      ],
      "title": "EvidenceIssue",
      "type": "object"
    },
    "EvidencePaper": {
      "additionalProperties": false,
      "description": "一篇 Planner included 论文的精简原始证据。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "year": {
          "title": "Year",
          "type": "integer"
        },
        "source_highlights": {
          "items": {
            "$ref": "#/$defs/SourceHighlight"
          },
          "minItems": 1,
          "title": "Source Highlights",
          "type": "array"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "year",
        "source_highlights"
      ],
      "title": "EvidencePaper",
      "type": "object"
    },
    "EvidenceReviewScope": {
      "additionalProperties": false,
      "description": "核验全文主题边界所需的最小规划上下文。",
      "properties": {
        "topic_scope": {
          "minLength": 1,
          "title": "Topic Scope",
          "type": "string"
        },
        "narrative_spine": {
          "minLength": 1,
          "title": "Narrative Spine",
          "type": "string"
        }
      },
      "required": [
        "topic_scope",
        "narrative_spine"
      ],
      "title": "EvidenceReviewScope",
      "type": "object"
    },
    "EvidenceVerificationReport": {
      "additionalProperties": false,
      "description": "供受约束修订消费的稳定核验报告。",
      "properties": {
        "topic_id": {
          "minLength": 1,
          "title": "Topic Id",
          "type": "string"
        },
        "issues": {
          "items": {
            "$ref": "#/$defs/EvidenceIssue"
          },
          "maxItems": 10,
          "title": "Issues",
          "type": "array"
        }
      },
      "required": [
        "topic_id",
        "issues"
      ],
      "title": "EvidenceVerificationReport",
      "type": "object"
    },
    "HighlightClassification": {
      "additionalProperties": false,
      "description": "一条原始亮点在当前子主题中的受控使用等级。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "highlight_id": {
          "minLength": 1,
          "title": "Highlight Id",
          "type": "string"
        },
        "classification": {
          "enum": [
            "A",
            "B",
            "C"
          ],
          "title": "Classification",
          "type": "string"
        },
        "review_level_fit": {
          "enum": [
            "core",
            "adjacent",
            "off_scope"
          ],
          "title": "Review Level Fit",
          "type": "string"
        },
        "abstract_support": {
          "enum": [
            "full",
            "partial",
            "insufficient"
          ],
          "title": "Abstract Support",
          "type": "string"
        },
        "cross_paper_comparability": {
          "enum": [
            "high",
            "limited",
            "none"
          ],
          "title": "Cross Paper Comparability",
          "type": "string"
        },
        "rationale": {
          "minLength": 1,
          "title": "Rationale",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "highlight_id",
        "classification",
        "review_level_fit",
        "abstract_support",
        "cross_paper_comparability",
        "rationale"
      ],
      "title": "HighlightClassification",
      "type": "object"
    },
    "HighlightControlSubthemeResult": {
      "additionalProperties": false,
      "description": "由代码绑定当前主题与子主题身份后的阶段结果。",
      "properties": {
        "topic_id": {
          "minLength": 1,
          "title": "Topic Id",
          "type": "string"
        },
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "classifications": {
          "items": {
            "$ref": "#/$defs/HighlightClassification"
          },
          "minItems": 1,
          "title": "Classifications",
          "type": "array"
        }
      },
      "required": [
        "topic_id",
        "subtheme_id",
        "classifications"
      ],
      "title": "HighlightControlSubthemeResult",
      "type": "object"
    },
    "ReviewDocument": {
      "additionalProperties": false,
      "description": "可确定性渲染为完整综述的结构化文档。",
      "properties": {
        "review_title": {
          "minLength": 1,
          "title": "Review Title",
          "type": "string"
        },
        "intro_markdown": {
          "minLength": 1,
          "title": "Intro Markdown",
          "type": "string"
        },
        "landscape_markdown": {
          "minLength": 10,
          "title": "Landscape Markdown",
          "type": "string"
        },
        "subtheme_sections": {
          "items": {
            "$ref": "#/$defs/CoordinatedSubthemeSection"
          },
          "maxItems": 5,
          "minItems": 3,
          "title": "Subtheme Sections",
          "type": "array"
        },
        "cross_theme_synthesis_markdown": {
          "minLength": 10,
          "title": "Cross Theme Synthesis Markdown",
          "type": "string"
        },
        "gaps_and_future_markdown": {
          "minLength": 10,
          "title": "Gaps And Future Markdown",
          "type": "string"
        },
        "conclusion_markdown": {
          "minLength": 1,
          "title": "Conclusion Markdown",
          "type": "string"
        }
      },
      "required": [
        "review_title",
        "intro_markdown",
        "landscape_markdown",
        "subtheme_sections",
        "cross_theme_synthesis_markdown",
        "gaps_and_future_markdown",
        "conclusion_markdown"
      ],
      "title": "ReviewDocument",
      "type": "object"
    },
    "RevisionIssueResponse": {
      "additionalProperties": false,
      "description": "全文统筹对一条核验问题的处理声明。",
      "properties": {
        "issue_id": {
          "minLength": 1,
          "title": "Issue Id",
          "type": "string"
        },
        "status": {
          "enum": [
            "addressed",
            "not_addressed"
          ],
          "title": "Status",
          "type": "string"
        },
        "explanation": {
          "minLength": 1,
          "title": "Explanation",
          "type": "string"
        }
      },
      "required": [
        "issue_id",
        "status",
        "explanation"
      ],
      "title": "RevisionIssueResponse",
      "type": "object"
    },
    "SourceHighlight": {
      "additionalProperties": false,
      "description": "由代码为作者原始亮点补齐稳定标识后的不可变视图。",
      "properties": {
        "highlight_id": {
          "minLength": 1,
          "title": "Highlight Id",
          "type": "string"
        },
        "text": {
          "minLength": 1,
          "title": "Text",
          "type": "string"
        }
      },
      "required": [
        "highlight_id",
        "text"
      ],
      "title": "SourceHighlight",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "单轮修订后的简化复核输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "review_scope": {
      "$ref": "#/$defs/EvidenceReviewScope"
    },
    "review_document": {
      "$ref": "#/$defs/ReviewDocument"
    },
    "verification_report": {
      "$ref": "#/$defs/EvidenceVerificationReport"
    },
    "issue_responses": {
      "items": {
        "$ref": "#/$defs/RevisionIssueResponse"
      },
      "maxItems": 10,
      "minItems": 1,
      "title": "Issue Responses",
      "type": "array"
    },
    "evidence_papers": {
      "items": {
        "$ref": "#/$defs/EvidencePaper"
      },
      "minItems": 1,
      "title": "Evidence Papers",
      "type": "array"
    },
    "highlight_controls": {
      "items": {
        "$ref": "#/$defs/HighlightControlSubthemeResult"
      },
      "maxItems": 5,
      "minItems": 3,
      "title": "Highlight Controls",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "review_scope",
    "review_document",
    "verification_report",
    "issue_responses",
    "evidence_papers",
    "highlight_controls"
  ],
  "title": "EvidenceVerifierRecheckInput",
  "type": "object"
}
```

</details>

### 输出合同

#### `planner`

模型：`PlannerOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_scope` | `string` | 是 | - |
| `organizing_logic` | `string` | 是 | - |
| `narrative_spine` | `string` | 是 | - |
| `outline` | `PlannerOutline` | 是 | - |
| `paper_assignments` | `array[object]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "ExcludedPaperAssignment": {
      "additionalProperties": false,
      "description": "不进入综述综合但仍保留可追踪记录的论文。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "status": {
          "const": "excluded",
          "title": "Status",
          "type": "string"
        },
        "primary_subtheme_id": {
          "default": null,
          "title": "Primary Subtheme Id",
          "type": "null"
        },
        "secondary_subtheme_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "maxItems": 0,
          "title": "Secondary Subtheme Ids",
          "type": "array"
        },
        "assignment_reason": {
          "minLength": 1,
          "title": "Assignment Reason",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "status",
        "assignment_reason"
      ],
      "title": "ExcludedPaperAssignment",
      "type": "object"
    },
    "GlobalSectionPlan": {
      "additionalProperties": false,
      "description": "总体格局、跨主题综合或研究空白章节计划。",
      "properties": {
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "purpose": {
          "minLength": 1,
          "title": "Purpose",
          "type": "string"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        }
      },
      "required": [
        "title",
        "purpose",
        "core_questions"
      ],
      "title": "GlobalSectionPlan",
      "type": "object"
    },
    "IncludedPaperAssignment": {
      "additionalProperties": false,
      "description": "纳入综述综合的论文分配。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "status": {
          "const": "included",
          "title": "Status",
          "type": "string"
        },
        "primary_subtheme_id": {
          "minLength": 1,
          "title": "Primary Subtheme Id",
          "type": "string"
        },
        "secondary_subtheme_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "title": "Secondary Subtheme Ids",
          "type": "array"
        },
        "assignment_reason": {
          "minLength": 1,
          "title": "Assignment Reason",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "status",
        "primary_subtheme_id",
        "assignment_reason"
      ],
      "title": "IncludedPaperAssignment",
      "type": "object"
    },
    "PlannerOutline": {
      "additionalProperties": false,
      "description": "固定宏观功能与有序子主题组成的提纲。",
      "properties": {
        "landscape": {
          "$ref": "#/$defs/GlobalSectionPlan"
        },
        "subthemes": {
          "items": {
            "$ref": "#/$defs/SubthemePlan"
          },
          "maxItems": 5,
          "minItems": 3,
          "title": "Subthemes",
          "type": "array"
        },
        "cross_theme_synthesis": {
          "$ref": "#/$defs/GlobalSectionPlan"
        },
        "gaps_and_future": {
          "$ref": "#/$defs/GlobalSectionPlan"
        }
      },
      "required": [
        "landscape",
        "subthemes",
        "cross_theme_synthesis",
        "gaps_and_future"
      ],
      "title": "PlannerOutline",
      "type": "object"
    },
    "SubthemePlan": {
      "additionalProperties": false,
      "description": "一个可供后续比较和写作使用的子主题。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "definition": {
          "minLength": 1,
          "title": "Definition",
          "type": "string"
        },
        "in_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "In Scope",
          "type": "array"
        },
        "out_of_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Out Of Scope",
          "type": "array"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        },
        "narrative_role": {
          "minLength": 1,
          "title": "Narrative Role",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "title",
        "definition",
        "in_scope",
        "out_of_scope",
        "core_questions",
        "narrative_role"
      ],
      "title": "SubthemePlan",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "Planner 的严格结构化输出。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_scope": {
      "minLength": 1,
      "title": "Topic Scope",
      "type": "string"
    },
    "organizing_logic": {
      "minLength": 1,
      "title": "Organizing Logic",
      "type": "string"
    },
    "narrative_spine": {
      "minLength": 1,
      "title": "Narrative Spine",
      "type": "string"
    },
    "outline": {
      "$ref": "#/$defs/PlannerOutline"
    },
    "paper_assignments": {
      "items": {
        "discriminator": {
          "mapping": {
            "excluded": "#/$defs/ExcludedPaperAssignment",
            "included": "#/$defs/IncludedPaperAssignment"
          },
          "propertyName": "status"
        },
        "oneOf": [
          {
            "$ref": "#/$defs/IncludedPaperAssignment"
          },
          {
            "$ref": "#/$defs/ExcludedPaperAssignment"
          }
        ]
      },
      "minItems": 1,
      "title": "Paper Assignments",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_scope",
    "organizing_logic",
    "narrative_spine",
    "outline",
    "paper_assignments"
  ],
  "title": "PlannerOutput",
  "type": "object"
}
```

</details>

#### `comparator_control`

模型：`HighlightControlSubthemeOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `classifications` | `array[HighlightClassification]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "HighlightClassification": {
      "additionalProperties": false,
      "description": "一条原始亮点在当前子主题中的受控使用等级。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "highlight_id": {
          "minLength": 1,
          "title": "Highlight Id",
          "type": "string"
        },
        "classification": {
          "enum": [
            "A",
            "B",
            "C"
          ],
          "title": "Classification",
          "type": "string"
        },
        "review_level_fit": {
          "enum": [
            "core",
            "adjacent",
            "off_scope"
          ],
          "title": "Review Level Fit",
          "type": "string"
        },
        "abstract_support": {
          "enum": [
            "full",
            "partial",
            "insufficient"
          ],
          "title": "Abstract Support",
          "type": "string"
        },
        "cross_paper_comparability": {
          "enum": [
            "high",
            "limited",
            "none"
          ],
          "title": "Cross Paper Comparability",
          "type": "string"
        },
        "rationale": {
          "minLength": 1,
          "title": "Rationale",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "highlight_id",
        "classification",
        "review_level_fit",
        "abstract_support",
        "cross_paper_comparability",
        "rationale"
      ],
      "title": "HighlightClassification",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "Comparator 一次亮点控制调用的严格结构化输出。",
  "properties": {
    "classifications": {
      "items": {
        "$ref": "#/$defs/HighlightClassification"
      },
      "minItems": 1,
      "title": "Classifications",
      "type": "array"
    }
  },
  "required": [
    "classifications"
  ],
  "title": "HighlightControlSubthemeOutput",
  "type": "object"
}
```

</details>

#### `comparator`

模型：`ComparatorSubthemeOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `comparison_findings` | `array[ComparisonFinding]` | 是 | - |
| `research_gaps` | `array[ResearchGap]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "ComparisonFinding": {
      "additionalProperties": false,
      "description": "当前子主题内的一条跨文献比较发现。",
      "properties": {
        "relation_type": {
          "enum": [
            "commonality",
            "difference",
            "theoretical_continuity",
            "theoretical_extension",
            "methodological_improvement",
            "methodological_alternative",
            "contextual_transfer",
            "result_support",
            "result_complement",
            "result_conflict",
            "research_evolution"
          ],
          "title": "Relation Type",
          "type": "string"
        },
        "statement": {
          "minLength": 1,
          "title": "Statement",
          "type": "string"
        },
        "evidence": {
          "items": {
            "$ref": "#/$defs/FindingEvidence"
          },
          "minItems": 2,
          "title": "Evidence",
          "type": "array"
        }
      },
      "required": [
        "relation_type",
        "statement",
        "evidence"
      ],
      "title": "ComparisonFinding",
      "type": "object"
    },
    "FindingEvidence": {
      "additionalProperties": false,
      "description": "一篇论文对当前比较性结论的具体支持。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "basis": {
          "minLength": 1,
          "title": "Basis",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "basis"
      ],
      "title": "FindingEvidence",
      "type": "object"
    },
    "ResearchGap": {
      "additionalProperties": false,
      "description": "由当前子主题论文集合支持的潜在研究空白。",
      "properties": {
        "statement": {
          "minLength": 1,
          "title": "Statement",
          "type": "string"
        },
        "basis": {
          "minLength": 1,
          "title": "Basis",
          "type": "string"
        },
        "related_paper_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Related Paper Ids",
          "type": "array"
        }
      },
      "required": [
        "statement",
        "basis",
        "related_paper_ids"
      ],
      "title": "ResearchGap",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "一次 Comparator 子主题调用的严格结构化输出。",
  "properties": {
    "comparison_findings": {
      "items": {
        "$ref": "#/$defs/ComparisonFinding"
      },
      "title": "Comparison Findings",
      "type": "array"
    },
    "research_gaps": {
      "items": {
        "$ref": "#/$defs/ResearchGap"
      },
      "title": "Research Gaps",
      "type": "array"
    }
  },
  "required": [
    "comparison_findings",
    "research_gaps"
  ],
  "title": "ComparatorSubthemeOutput",
  "type": "object"
}
```

</details>

#### `section_writer`

模型：`SectionWriterSubthemeOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `markdown` | `string` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "additionalProperties": false,
  "description": "一次 Section Writer 子主题调用的严格模型输出。",
  "properties": {
    "markdown": {
      "minLength": 10,
      "title": "Markdown",
      "type": "string"
    }
  },
  "required": [
    "markdown"
  ],
  "title": "SectionWriterSubthemeOutput",
  "type": "object"
}
```

</details>

#### `fulltext_coordinator_initial`

模型：`FulltextCoordinatorInitialOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `review_document` | `ReviewDocument` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "CoordinatedSubthemeSection": {
      "additionalProperties": false,
      "description": "全文统筹后的一节子主题正文。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "markdown": {
          "minLength": 10,
          "title": "Markdown",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "markdown"
      ],
      "title": "CoordinatedSubthemeSection",
      "type": "object"
    },
    "ReviewDocument": {
      "additionalProperties": false,
      "description": "可确定性渲染为完整综述的结构化文档。",
      "properties": {
        "review_title": {
          "minLength": 1,
          "title": "Review Title",
          "type": "string"
        },
        "intro_markdown": {
          "minLength": 1,
          "title": "Intro Markdown",
          "type": "string"
        },
        "landscape_markdown": {
          "minLength": 10,
          "title": "Landscape Markdown",
          "type": "string"
        },
        "subtheme_sections": {
          "items": {
            "$ref": "#/$defs/CoordinatedSubthemeSection"
          },
          "maxItems": 5,
          "minItems": 3,
          "title": "Subtheme Sections",
          "type": "array"
        },
        "cross_theme_synthesis_markdown": {
          "minLength": 10,
          "title": "Cross Theme Synthesis Markdown",
          "type": "string"
        },
        "gaps_and_future_markdown": {
          "minLength": 10,
          "title": "Gaps And Future Markdown",
          "type": "string"
        },
        "conclusion_markdown": {
          "minLength": 1,
          "title": "Conclusion Markdown",
          "type": "string"
        }
      },
      "required": [
        "review_title",
        "intro_markdown",
        "landscape_markdown",
        "subtheme_sections",
        "cross_theme_synthesis_markdown",
        "gaps_and_future_markdown",
        "conclusion_markdown"
      ],
      "title": "ReviewDocument",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "全文统筹智能体首次调用的严格结构化输出。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "review_document": {
      "$ref": "#/$defs/ReviewDocument"
    }
  },
  "required": [
    "topic_id",
    "review_document"
  ],
  "title": "FulltextCoordinatorInitialOutput",
  "type": "object"
}
```

</details>

#### `evidence_verifier_initial`

模型：`EvidenceVerifierInitialOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `issues` | `array[EvidenceIssueDraft]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "EvidenceHighlightRef": {
      "additionalProperties": false,
      "description": "证据问题引用的一条子主题级亮点分类。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "highlight_id": {
          "minLength": 1,
          "title": "Highlight Id",
          "type": "string"
        },
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "highlight_id",
        "subtheme_id"
      ],
      "title": "EvidenceHighlightRef",
      "type": "object"
    },
    "EvidenceIssueDraft": {
      "additionalProperties": false,
      "description": "模型定位的一条实质性证据问题。",
      "properties": {
        "issue_type": {
          "enum": [
            "unsupported_claim",
            "overgeneralization",
            "misattribution",
            "source_contradiction",
            "scope_deviation",
            "internal_contradiction",
            "b_highlight_overreach",
            "c_highlight_reintroduction"
          ],
          "title": "Issue Type",
          "type": "string"
        },
        "section_id": {
          "minLength": 1,
          "title": "Section Id",
          "type": "string"
        },
        "target_text": {
          "minLength": 1,
          "title": "Target Text",
          "type": "string"
        },
        "evidence_paper_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "maxItems": 50,
          "title": "Evidence Paper Ids",
          "type": "array"
        },
        "evidence_highlight_refs": {
          "items": {
            "$ref": "#/$defs/EvidenceHighlightRef"
          },
          "maxItems": 50,
          "title": "Evidence Highlight Refs",
          "type": "array"
        },
        "rationale": {
          "minLength": 1,
          "title": "Rationale",
          "type": "string"
        }
      },
      "required": [
        "issue_type",
        "section_id",
        "target_text",
        "evidence_paper_ids",
        "evidence_highlight_refs",
        "rationale"
      ],
      "title": "EvidenceIssueDraft",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "首次核验的严格最小输出；空问题列表即通过。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "issues": {
      "items": {
        "$ref": "#/$defs/EvidenceIssueDraft"
      },
      "maxItems": 10,
      "title": "Issues",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "issues"
  ],
  "title": "EvidenceVerifierInitialOutput",
  "type": "object"
}
```

</details>

#### `fulltext_coordinator_revision`

模型：`FulltextCoordinatorRevisionOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `revised_review_document` | `ReviewDocument` | 是 | - |
| `issue_responses` | `array[RevisionIssueResponse]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "CoordinatedSubthemeSection": {
      "additionalProperties": false,
      "description": "全文统筹后的一节子主题正文。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "markdown": {
          "minLength": 10,
          "title": "Markdown",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "markdown"
      ],
      "title": "CoordinatedSubthemeSection",
      "type": "object"
    },
    "ReviewDocument": {
      "additionalProperties": false,
      "description": "可确定性渲染为完整综述的结构化文档。",
      "properties": {
        "review_title": {
          "minLength": 1,
          "title": "Review Title",
          "type": "string"
        },
        "intro_markdown": {
          "minLength": 1,
          "title": "Intro Markdown",
          "type": "string"
        },
        "landscape_markdown": {
          "minLength": 10,
          "title": "Landscape Markdown",
          "type": "string"
        },
        "subtheme_sections": {
          "items": {
            "$ref": "#/$defs/CoordinatedSubthemeSection"
          },
          "maxItems": 5,
          "minItems": 3,
          "title": "Subtheme Sections",
          "type": "array"
        },
        "cross_theme_synthesis_markdown": {
          "minLength": 10,
          "title": "Cross Theme Synthesis Markdown",
          "type": "string"
        },
        "gaps_and_future_markdown": {
          "minLength": 10,
          "title": "Gaps And Future Markdown",
          "type": "string"
        },
        "conclusion_markdown": {
          "minLength": 1,
          "title": "Conclusion Markdown",
          "type": "string"
        }
      },
      "required": [
        "review_title",
        "intro_markdown",
        "landscape_markdown",
        "subtheme_sections",
        "cross_theme_synthesis_markdown",
        "gaps_and_future_markdown",
        "conclusion_markdown"
      ],
      "title": "ReviewDocument",
      "type": "object"
    },
    "RevisionIssueResponse": {
      "additionalProperties": false,
      "description": "全文统筹对一条核验问题的处理声明。",
      "properties": {
        "issue_id": {
          "minLength": 1,
          "title": "Issue Id",
          "type": "string"
        },
        "status": {
          "enum": [
            "addressed",
            "not_addressed"
          ],
          "title": "Status",
          "type": "string"
        },
        "explanation": {
          "minLength": 1,
          "title": "Explanation",
          "type": "string"
        }
      },
      "required": [
        "issue_id",
        "status",
        "explanation"
      ],
      "title": "RevisionIssueResponse",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "全文统筹单轮修订的严格输出。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "revised_review_document": {
      "$ref": "#/$defs/ReviewDocument"
    },
    "issue_responses": {
      "items": {
        "$ref": "#/$defs/RevisionIssueResponse"
      },
      "maxItems": 10,
      "minItems": 1,
      "title": "Issue Responses",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "revised_review_document",
    "issue_responses"
  ],
  "title": "FulltextCoordinatorRevisionOutput",
  "type": "object"
}
```

</details>

#### `evidence_verifier_recheck`

模型：`EvidenceVerifierRecheckOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `issue_reviews` | `array[EvidenceIssueReview]` | 是 | - |
| `new_issues` | `array[EvidenceIssueDraft]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "EvidenceHighlightRef": {
      "additionalProperties": false,
      "description": "证据问题引用的一条子主题级亮点分类。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "highlight_id": {
          "minLength": 1,
          "title": "Highlight Id",
          "type": "string"
        },
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "highlight_id",
        "subtheme_id"
      ],
      "title": "EvidenceHighlightRef",
      "type": "object"
    },
    "EvidenceIssueDraft": {
      "additionalProperties": false,
      "description": "模型定位的一条实质性证据问题。",
      "properties": {
        "issue_type": {
          "enum": [
            "unsupported_claim",
            "overgeneralization",
            "misattribution",
            "source_contradiction",
            "scope_deviation",
            "internal_contradiction",
            "b_highlight_overreach",
            "c_highlight_reintroduction"
          ],
          "title": "Issue Type",
          "type": "string"
        },
        "section_id": {
          "minLength": 1,
          "title": "Section Id",
          "type": "string"
        },
        "target_text": {
          "minLength": 1,
          "title": "Target Text",
          "type": "string"
        },
        "evidence_paper_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "maxItems": 50,
          "title": "Evidence Paper Ids",
          "type": "array"
        },
        "evidence_highlight_refs": {
          "items": {
            "$ref": "#/$defs/EvidenceHighlightRef"
          },
          "maxItems": 50,
          "title": "Evidence Highlight Refs",
          "type": "array"
        },
        "rationale": {
          "minLength": 1,
          "title": "Rationale",
          "type": "string"
        }
      },
      "required": [
        "issue_type",
        "section_id",
        "target_text",
        "evidence_paper_ids",
        "evidence_highlight_refs",
        "rationale"
      ],
      "title": "EvidenceIssueDraft",
      "type": "object"
    },
    "EvidenceIssueReview": {
      "additionalProperties": false,
      "description": "简化复核对原问题的最终判断。",
      "properties": {
        "issue_id": {
          "minLength": 1,
          "title": "Issue Id",
          "type": "string"
        },
        "status": {
          "enum": [
            "resolved",
            "unresolved"
          ],
          "title": "Status",
          "type": "string"
        },
        "rationale": {
          "minLength": 1,
          "title": "Rationale",
          "type": "string"
        }
      },
      "required": [
        "issue_id",
        "status",
        "rationale"
      ],
      "title": "EvidenceIssueReview",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "简化复核的最终问题状态。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "issue_reviews": {
      "items": {
        "$ref": "#/$defs/EvidenceIssueReview"
      },
      "maxItems": 10,
      "title": "Issue Reviews",
      "type": "array"
    },
    "new_issues": {
      "items": {
        "$ref": "#/$defs/EvidenceIssueDraft"
      },
      "maxItems": 3,
      "title": "New Issues",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "issue_reviews",
    "new_issues"
  ],
  "title": "EvidenceVerifierRecheckOutput",
  "type": "object"
}
```

</details>

## `multi_agent_no_highlight__deepseek_official__deepseek_reasoner`

### 输入合同

#### `planner`

模型：`PlannerInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `papers` | `array[PlannerPaper]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "PlannerPaper": {
      "additionalProperties": false,
      "description": "Planner 可见的自包含论文记录。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "metadata": {
          "$ref": "#/$defs/PlannerPaperMetadata"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "metadata"
      ],
      "title": "PlannerPaper",
      "type": "object"
    },
    "PlannerPaperMetadata": {
      "additionalProperties": false,
      "description": "仅保留主题规划需要的基础元数据。",
      "properties": {
        "year": {
          "title": "Year",
          "type": "integer"
        },
        "journal": {
          "minLength": 1,
          "title": "Journal",
          "type": "string"
        },
        "keywords": {
          "default": "",
          "title": "Keywords",
          "type": "string"
        }
      },
      "required": [
        "year",
        "journal"
      ],
      "title": "PlannerPaperMetadata",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "Planner 调用前必须通过校验的输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "papers": {
      "items": {
        "$ref": "#/$defs/PlannerPaper"
      },
      "minItems": 1,
      "title": "Papers",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "papers"
  ],
  "title": "PlannerInput",
  "type": "object"
}
```

</details>

#### `comparator`

模型：`ComparatorSubthemeInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `planning_context` | `ComparatorPlanningContext` | 是 | - |
| `papers` | `array[ComparatorPaper]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "ComparatorPaper": {
      "additionalProperties": false,
      "description": "Comparator 当前子主题可见的 included 论文。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "metadata": {
          "$ref": "#/$defs/ComparatorPaperMetadata"
        },
        "assignment_role": {
          "enum": [
            "primary",
            "secondary"
          ],
          "title": "Assignment Role",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "metadata",
        "assignment_role"
      ],
      "title": "ComparatorPaper",
      "type": "object"
    },
    "ComparatorPaperMetadata": {
      "additionalProperties": false,
      "description": "仅保留当前子主题比较需要的基础元数据。",
      "properties": {
        "year": {
          "title": "Year",
          "type": "integer"
        },
        "journal": {
          "minLength": 1,
          "title": "Journal",
          "type": "string"
        },
        "keywords": {
          "default": "",
          "title": "Keywords",
          "type": "string"
        }
      },
      "required": [
        "year",
        "journal"
      ],
      "title": "ComparatorPaperMetadata",
      "type": "object"
    },
    "ComparatorPlanningContext": {
      "additionalProperties": false,
      "description": "从 Planner 输出裁剪出的单个子主题上下文。",
      "properties": {
        "topic_scope": {
          "minLength": 1,
          "title": "Topic Scope",
          "type": "string"
        },
        "organizing_logic": {
          "minLength": 1,
          "title": "Organizing Logic",
          "type": "string"
        },
        "narrative_spine": {
          "minLength": 1,
          "title": "Narrative Spine",
          "type": "string"
        },
        "subtheme": {
          "$ref": "#/$defs/SubthemePlan"
        }
      },
      "required": [
        "topic_scope",
        "organizing_logic",
        "narrative_spine",
        "subtheme"
      ],
      "title": "ComparatorPlanningContext",
      "type": "object"
    },
    "SubthemePlan": {
      "additionalProperties": false,
      "description": "一个可供后续比较和写作使用的子主题。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "definition": {
          "minLength": 1,
          "title": "Definition",
          "type": "string"
        },
        "in_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "In Scope",
          "type": "array"
        },
        "out_of_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Out Of Scope",
          "type": "array"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        },
        "narrative_role": {
          "minLength": 1,
          "title": "Narrative Role",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "title",
        "definition",
        "in_scope",
        "out_of_scope",
        "core_questions",
        "narrative_role"
      ],
      "title": "SubthemePlan",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "一次 Comparator 子主题调用的最小充分输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "planning_context": {
      "$ref": "#/$defs/ComparatorPlanningContext"
    },
    "papers": {
      "items": {
        "$ref": "#/$defs/ComparatorPaper"
      },
      "minItems": 1,
      "title": "Papers",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "planning_context",
    "papers"
  ],
  "title": "ComparatorSubthemeInput",
  "type": "object"
}
```

</details>

#### `section_writer`

模型：`SectionWriterSubthemeInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `planning_context` | `SectionWriterPlanningContext` | 是 | - |
| `papers` | `array[SectionWriterPaper]` | 是 | - |
| `comparison_findings` | `array[ComparisonFinding]` | 是 | - |
| `research_gaps` | `array[ResearchGap]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "ComparisonFinding": {
      "additionalProperties": false,
      "description": "当前子主题内的一条跨文献比较发现。",
      "properties": {
        "relation_type": {
          "enum": [
            "commonality",
            "difference",
            "theoretical_continuity",
            "theoretical_extension",
            "methodological_improvement",
            "methodological_alternative",
            "contextual_transfer",
            "result_support",
            "result_complement",
            "result_conflict",
            "research_evolution"
          ],
          "title": "Relation Type",
          "type": "string"
        },
        "statement": {
          "minLength": 1,
          "title": "Statement",
          "type": "string"
        },
        "evidence": {
          "items": {
            "$ref": "#/$defs/FindingEvidence"
          },
          "minItems": 2,
          "title": "Evidence",
          "type": "array"
        }
      },
      "required": [
        "relation_type",
        "statement",
        "evidence"
      ],
      "title": "ComparisonFinding",
      "type": "object"
    },
    "FindingEvidence": {
      "additionalProperties": false,
      "description": "一篇论文对当前比较性结论的具体支持。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "basis": {
          "minLength": 1,
          "title": "Basis",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "basis"
      ],
      "title": "FindingEvidence",
      "type": "object"
    },
    "ResearchGap": {
      "additionalProperties": false,
      "description": "由当前子主题论文集合支持的潜在研究空白。",
      "properties": {
        "statement": {
          "minLength": 1,
          "title": "Statement",
          "type": "string"
        },
        "basis": {
          "minLength": 1,
          "title": "Basis",
          "type": "string"
        },
        "related_paper_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Related Paper Ids",
          "type": "array"
        }
      },
      "required": [
        "statement",
        "basis",
        "related_paper_ids"
      ],
      "title": "ResearchGap",
      "type": "object"
    },
    "SectionWriterPaper": {
      "additionalProperties": false,
      "description": "当前子主题写作可见的一篇 included 论文。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "year": {
          "title": "Year",
          "type": "integer"
        },
        "assignment_role": {
          "enum": [
            "primary",
            "secondary"
          ],
          "title": "Assignment Role",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "year",
        "assignment_role"
      ],
      "title": "SectionWriterPaper",
      "type": "object"
    },
    "SectionWriterPlanningContext": {
      "additionalProperties": false,
      "description": "从 Planner 输出裁剪出的当前子主题写作上下文。",
      "properties": {
        "topic_scope": {
          "minLength": 1,
          "title": "Topic Scope",
          "type": "string"
        },
        "narrative_spine": {
          "minLength": 1,
          "title": "Narrative Spine",
          "type": "string"
        },
        "subtheme": {
          "$ref": "#/$defs/SubthemePlan"
        }
      },
      "required": [
        "topic_scope",
        "narrative_spine",
        "subtheme"
      ],
      "title": "SectionWriterPlanningContext",
      "type": "object"
    },
    "SubthemePlan": {
      "additionalProperties": false,
      "description": "一个可供后续比较和写作使用的子主题。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "definition": {
          "minLength": 1,
          "title": "Definition",
          "type": "string"
        },
        "in_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "In Scope",
          "type": "array"
        },
        "out_of_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Out Of Scope",
          "type": "array"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        },
        "narrative_role": {
          "minLength": 1,
          "title": "Narrative Role",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "title",
        "definition",
        "in_scope",
        "out_of_scope",
        "core_questions",
        "narrative_role"
      ],
      "title": "SubthemePlan",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "一次 Section Writer 子主题调用的最小充分输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "planning_context": {
      "$ref": "#/$defs/SectionWriterPlanningContext"
    },
    "papers": {
      "items": {
        "$ref": "#/$defs/SectionWriterPaper"
      },
      "minItems": 1,
      "title": "Papers",
      "type": "array"
    },
    "comparison_findings": {
      "items": {
        "$ref": "#/$defs/ComparisonFinding"
      },
      "title": "Comparison Findings",
      "type": "array"
    },
    "research_gaps": {
      "items": {
        "$ref": "#/$defs/ResearchGap"
      },
      "title": "Research Gaps",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "planning_context",
    "papers",
    "comparison_findings",
    "research_gaps"
  ],
  "title": "SectionWriterSubthemeInput",
  "type": "object"
}
```

</details>

#### `fulltext_coordinator_initial`

模型：`FulltextCoordinatorInitialInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `planning_context` | `FulltextPlanningContext` | 是 | - |
| `subtheme_drafts` | `array[FulltextSubthemeDraft]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "FulltextPlanningContext": {
      "additionalProperties": false,
      "description": "从 Planner 输出裁剪出的全文级规划信息。",
      "properties": {
        "topic_scope": {
          "minLength": 1,
          "title": "Topic Scope",
          "type": "string"
        },
        "organizing_logic": {
          "minLength": 1,
          "title": "Organizing Logic",
          "type": "string"
        },
        "narrative_spine": {
          "minLength": 1,
          "title": "Narrative Spine",
          "type": "string"
        },
        "landscape": {
          "$ref": "#/$defs/GlobalSectionPlan"
        },
        "cross_theme_synthesis": {
          "$ref": "#/$defs/GlobalSectionPlan"
        },
        "gaps_and_future": {
          "$ref": "#/$defs/GlobalSectionPlan"
        }
      },
      "required": [
        "topic_scope",
        "organizing_logic",
        "narrative_spine",
        "landscape",
        "cross_theme_synthesis",
        "gaps_and_future"
      ],
      "title": "FulltextPlanningContext",
      "type": "object"
    },
    "FulltextSubthemeDraft": {
      "additionalProperties": false,
      "description": "一个带有原始 Planner 定义的子主题正文。",
      "properties": {
        "subtheme": {
          "$ref": "#/$defs/SubthemePlan"
        },
        "section_markdown": {
          "minLength": 10,
          "title": "Section Markdown",
          "type": "string"
        }
      },
      "required": [
        "subtheme",
        "section_markdown"
      ],
      "title": "FulltextSubthemeDraft",
      "type": "object"
    },
    "GlobalSectionPlan": {
      "additionalProperties": false,
      "description": "总体格局、跨主题综合或研究空白章节计划。",
      "properties": {
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "purpose": {
          "minLength": 1,
          "title": "Purpose",
          "type": "string"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        }
      },
      "required": [
        "title",
        "purpose",
        "core_questions"
      ],
      "title": "GlobalSectionPlan",
      "type": "object"
    },
    "SubthemePlan": {
      "additionalProperties": false,
      "description": "一个可供后续比较和写作使用的子主题。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "definition": {
          "minLength": 1,
          "title": "Definition",
          "type": "string"
        },
        "in_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "In Scope",
          "type": "array"
        },
        "out_of_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Out Of Scope",
          "type": "array"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        },
        "narrative_role": {
          "minLength": 1,
          "title": "Narrative Role",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "title",
        "definition",
        "in_scope",
        "out_of_scope",
        "core_questions",
        "narrative_role"
      ],
      "title": "SubthemePlan",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "全文统筹智能体首次调用的最小充分输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "planning_context": {
      "$ref": "#/$defs/FulltextPlanningContext"
    },
    "subtheme_drafts": {
      "items": {
        "$ref": "#/$defs/FulltextSubthemeDraft"
      },
      "maxItems": 5,
      "minItems": 3,
      "title": "Subtheme Drafts",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "planning_context",
    "subtheme_drafts"
  ],
  "title": "FulltextCoordinatorInitialInput",
  "type": "object"
}
```

</details>

#### `evidence_verifier_initial`

模型：`EvidenceVerifierInitialInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `review_scope` | `EvidenceReviewScope` | 是 | - |
| `review_document` | `ReviewDocument` | 是 | - |
| `evidence_papers` | `array[EvidencePaper]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "CoordinatedSubthemeSection": {
      "additionalProperties": false,
      "description": "全文统筹后的一节子主题正文。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "markdown": {
          "minLength": 10,
          "title": "Markdown",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "markdown"
      ],
      "title": "CoordinatedSubthemeSection",
      "type": "object"
    },
    "EvidencePaper": {
      "additionalProperties": false,
      "description": "一篇 Planner included 论文的精简原始证据。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "year": {
          "title": "Year",
          "type": "integer"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "year"
      ],
      "title": "EvidencePaper",
      "type": "object"
    },
    "EvidenceReviewScope": {
      "additionalProperties": false,
      "description": "核验全文主题边界所需的最小规划上下文。",
      "properties": {
        "topic_scope": {
          "minLength": 1,
          "title": "Topic Scope",
          "type": "string"
        },
        "narrative_spine": {
          "minLength": 1,
          "title": "Narrative Spine",
          "type": "string"
        }
      },
      "required": [
        "topic_scope",
        "narrative_spine"
      ],
      "title": "EvidenceReviewScope",
      "type": "object"
    },
    "ReviewDocument": {
      "additionalProperties": false,
      "description": "可确定性渲染为完整综述的结构化文档。",
      "properties": {
        "review_title": {
          "minLength": 1,
          "title": "Review Title",
          "type": "string"
        },
        "intro_markdown": {
          "minLength": 1,
          "title": "Intro Markdown",
          "type": "string"
        },
        "landscape_markdown": {
          "minLength": 10,
          "title": "Landscape Markdown",
          "type": "string"
        },
        "subtheme_sections": {
          "items": {
            "$ref": "#/$defs/CoordinatedSubthemeSection"
          },
          "maxItems": 5,
          "minItems": 3,
          "title": "Subtheme Sections",
          "type": "array"
        },
        "cross_theme_synthesis_markdown": {
          "minLength": 10,
          "title": "Cross Theme Synthesis Markdown",
          "type": "string"
        },
        "gaps_and_future_markdown": {
          "minLength": 10,
          "title": "Gaps And Future Markdown",
          "type": "string"
        },
        "conclusion_markdown": {
          "minLength": 1,
          "title": "Conclusion Markdown",
          "type": "string"
        }
      },
      "required": [
        "review_title",
        "intro_markdown",
        "landscape_markdown",
        "subtheme_sections",
        "cross_theme_synthesis_markdown",
        "gaps_and_future_markdown",
        "conclusion_markdown"
      ],
      "title": "ReviewDocument",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "首次全文证据核验的最小充分输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "review_scope": {
      "$ref": "#/$defs/EvidenceReviewScope"
    },
    "review_document": {
      "$ref": "#/$defs/ReviewDocument"
    },
    "evidence_papers": {
      "items": {
        "$ref": "#/$defs/EvidencePaper"
      },
      "minItems": 1,
      "title": "Evidence Papers",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "review_scope",
    "review_document",
    "evidence_papers"
  ],
  "title": "EvidenceVerifierInitialInput",
  "type": "object"
}
```

</details>

#### `fulltext_coordinator_revision`

模型：`FulltextCoordinatorRevisionInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `planning_context` | `FulltextPlanningContext` | 是 | - |
| `current_review_document` | `ReviewDocument` | 是 | - |
| `verification_report` | `EvidenceVerificationReport` | 是 | - |
| `evidence_papers` | `array[EvidencePaper]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "CoordinatedSubthemeSection": {
      "additionalProperties": false,
      "description": "全文统筹后的一节子主题正文。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "markdown": {
          "minLength": 10,
          "title": "Markdown",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "markdown"
      ],
      "title": "CoordinatedSubthemeSection",
      "type": "object"
    },
    "EvidenceIssue": {
      "additionalProperties": false,
      "description": "由工作流补齐稳定问题编号后的核验问题。",
      "properties": {
        "issue_type": {
          "enum": [
            "unsupported_claim",
            "overgeneralization",
            "misattribution",
            "source_contradiction",
            "scope_deviation",
            "internal_contradiction"
          ],
          "title": "Issue Type",
          "type": "string"
        },
        "section_id": {
          "minLength": 1,
          "title": "Section Id",
          "type": "string"
        },
        "target_text": {
          "minLength": 1,
          "title": "Target Text",
          "type": "string"
        },
        "evidence_paper_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "maxItems": 50,
          "title": "Evidence Paper Ids",
          "type": "array"
        },
        "rationale": {
          "minLength": 1,
          "title": "Rationale",
          "type": "string"
        },
        "issue_id": {
          "minLength": 1,
          "title": "Issue Id",
          "type": "string"
        }
      },
      "required": [
        "issue_type",
        "section_id",
        "target_text",
        "evidence_paper_ids",
        "rationale",
        "issue_id"
      ],
      "title": "EvidenceIssue",
      "type": "object"
    },
    "EvidencePaper": {
      "additionalProperties": false,
      "description": "一篇 Planner included 论文的精简原始证据。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "year": {
          "title": "Year",
          "type": "integer"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "year"
      ],
      "title": "EvidencePaper",
      "type": "object"
    },
    "EvidenceVerificationReport": {
      "additionalProperties": false,
      "description": "供受约束修订消费的稳定核验报告。",
      "properties": {
        "topic_id": {
          "minLength": 1,
          "title": "Topic Id",
          "type": "string"
        },
        "issues": {
          "items": {
            "$ref": "#/$defs/EvidenceIssue"
          },
          "maxItems": 10,
          "title": "Issues",
          "type": "array"
        }
      },
      "required": [
        "topic_id",
        "issues"
      ],
      "title": "EvidenceVerificationReport",
      "type": "object"
    },
    "FulltextPlanningContext": {
      "additionalProperties": false,
      "description": "从 Planner 输出裁剪出的全文级规划信息。",
      "properties": {
        "topic_scope": {
          "minLength": 1,
          "title": "Topic Scope",
          "type": "string"
        },
        "organizing_logic": {
          "minLength": 1,
          "title": "Organizing Logic",
          "type": "string"
        },
        "narrative_spine": {
          "minLength": 1,
          "title": "Narrative Spine",
          "type": "string"
        },
        "landscape": {
          "$ref": "#/$defs/GlobalSectionPlan"
        },
        "cross_theme_synthesis": {
          "$ref": "#/$defs/GlobalSectionPlan"
        },
        "gaps_and_future": {
          "$ref": "#/$defs/GlobalSectionPlan"
        }
      },
      "required": [
        "topic_scope",
        "organizing_logic",
        "narrative_spine",
        "landscape",
        "cross_theme_synthesis",
        "gaps_and_future"
      ],
      "title": "FulltextPlanningContext",
      "type": "object"
    },
    "GlobalSectionPlan": {
      "additionalProperties": false,
      "description": "总体格局、跨主题综合或研究空白章节计划。",
      "properties": {
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "purpose": {
          "minLength": 1,
          "title": "Purpose",
          "type": "string"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        }
      },
      "required": [
        "title",
        "purpose",
        "core_questions"
      ],
      "title": "GlobalSectionPlan",
      "type": "object"
    },
    "ReviewDocument": {
      "additionalProperties": false,
      "description": "可确定性渲染为完整综述的结构化文档。",
      "properties": {
        "review_title": {
          "minLength": 1,
          "title": "Review Title",
          "type": "string"
        },
        "intro_markdown": {
          "minLength": 1,
          "title": "Intro Markdown",
          "type": "string"
        },
        "landscape_markdown": {
          "minLength": 10,
          "title": "Landscape Markdown",
          "type": "string"
        },
        "subtheme_sections": {
          "items": {
            "$ref": "#/$defs/CoordinatedSubthemeSection"
          },
          "maxItems": 5,
          "minItems": 3,
          "title": "Subtheme Sections",
          "type": "array"
        },
        "cross_theme_synthesis_markdown": {
          "minLength": 10,
          "title": "Cross Theme Synthesis Markdown",
          "type": "string"
        },
        "gaps_and_future_markdown": {
          "minLength": 10,
          "title": "Gaps And Future Markdown",
          "type": "string"
        },
        "conclusion_markdown": {
          "minLength": 1,
          "title": "Conclusion Markdown",
          "type": "string"
        }
      },
      "required": [
        "review_title",
        "intro_markdown",
        "landscape_markdown",
        "subtheme_sections",
        "cross_theme_synthesis_markdown",
        "gaps_and_future_markdown",
        "conclusion_markdown"
      ],
      "title": "ReviewDocument",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "全文统筹单轮修订的最小充分输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "planning_context": {
      "$ref": "#/$defs/FulltextPlanningContext"
    },
    "current_review_document": {
      "$ref": "#/$defs/ReviewDocument"
    },
    "verification_report": {
      "$ref": "#/$defs/EvidenceVerificationReport"
    },
    "evidence_papers": {
      "items": {
        "$ref": "#/$defs/EvidencePaper"
      },
      "title": "Evidence Papers",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "planning_context",
    "current_review_document",
    "verification_report",
    "evidence_papers"
  ],
  "title": "FulltextCoordinatorRevisionInput",
  "type": "object"
}
```

</details>

#### `evidence_verifier_recheck`

模型：`EvidenceVerifierRecheckInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `review_scope` | `EvidenceReviewScope` | 是 | - |
| `review_document` | `ReviewDocument` | 是 | - |
| `verification_report` | `EvidenceVerificationReport` | 是 | - |
| `issue_responses` | `array[RevisionIssueResponse]` | 是 | - |
| `evidence_papers` | `array[EvidencePaper]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "CoordinatedSubthemeSection": {
      "additionalProperties": false,
      "description": "全文统筹后的一节子主题正文。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "markdown": {
          "minLength": 10,
          "title": "Markdown",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "markdown"
      ],
      "title": "CoordinatedSubthemeSection",
      "type": "object"
    },
    "EvidenceIssue": {
      "additionalProperties": false,
      "description": "由工作流补齐稳定问题编号后的核验问题。",
      "properties": {
        "issue_type": {
          "enum": [
            "unsupported_claim",
            "overgeneralization",
            "misattribution",
            "source_contradiction",
            "scope_deviation",
            "internal_contradiction"
          ],
          "title": "Issue Type",
          "type": "string"
        },
        "section_id": {
          "minLength": 1,
          "title": "Section Id",
          "type": "string"
        },
        "target_text": {
          "minLength": 1,
          "title": "Target Text",
          "type": "string"
        },
        "evidence_paper_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "maxItems": 50,
          "title": "Evidence Paper Ids",
          "type": "array"
        },
        "rationale": {
          "minLength": 1,
          "title": "Rationale",
          "type": "string"
        },
        "issue_id": {
          "minLength": 1,
          "title": "Issue Id",
          "type": "string"
        }
      },
      "required": [
        "issue_type",
        "section_id",
        "target_text",
        "evidence_paper_ids",
        "rationale",
        "issue_id"
      ],
      "title": "EvidenceIssue",
      "type": "object"
    },
    "EvidencePaper": {
      "additionalProperties": false,
      "description": "一篇 Planner included 论文的精简原始证据。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "year": {
          "title": "Year",
          "type": "integer"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "year"
      ],
      "title": "EvidencePaper",
      "type": "object"
    },
    "EvidenceReviewScope": {
      "additionalProperties": false,
      "description": "核验全文主题边界所需的最小规划上下文。",
      "properties": {
        "topic_scope": {
          "minLength": 1,
          "title": "Topic Scope",
          "type": "string"
        },
        "narrative_spine": {
          "minLength": 1,
          "title": "Narrative Spine",
          "type": "string"
        }
      },
      "required": [
        "topic_scope",
        "narrative_spine"
      ],
      "title": "EvidenceReviewScope",
      "type": "object"
    },
    "EvidenceVerificationReport": {
      "additionalProperties": false,
      "description": "供受约束修订消费的稳定核验报告。",
      "properties": {
        "topic_id": {
          "minLength": 1,
          "title": "Topic Id",
          "type": "string"
        },
        "issues": {
          "items": {
            "$ref": "#/$defs/EvidenceIssue"
          },
          "maxItems": 10,
          "title": "Issues",
          "type": "array"
        }
      },
      "required": [
        "topic_id",
        "issues"
      ],
      "title": "EvidenceVerificationReport",
      "type": "object"
    },
    "ReviewDocument": {
      "additionalProperties": false,
      "description": "可确定性渲染为完整综述的结构化文档。",
      "properties": {
        "review_title": {
          "minLength": 1,
          "title": "Review Title",
          "type": "string"
        },
        "intro_markdown": {
          "minLength": 1,
          "title": "Intro Markdown",
          "type": "string"
        },
        "landscape_markdown": {
          "minLength": 10,
          "title": "Landscape Markdown",
          "type": "string"
        },
        "subtheme_sections": {
          "items": {
            "$ref": "#/$defs/CoordinatedSubthemeSection"
          },
          "maxItems": 5,
          "minItems": 3,
          "title": "Subtheme Sections",
          "type": "array"
        },
        "cross_theme_synthesis_markdown": {
          "minLength": 10,
          "title": "Cross Theme Synthesis Markdown",
          "type": "string"
        },
        "gaps_and_future_markdown": {
          "minLength": 10,
          "title": "Gaps And Future Markdown",
          "type": "string"
        },
        "conclusion_markdown": {
          "minLength": 1,
          "title": "Conclusion Markdown",
          "type": "string"
        }
      },
      "required": [
        "review_title",
        "intro_markdown",
        "landscape_markdown",
        "subtheme_sections",
        "cross_theme_synthesis_markdown",
        "gaps_and_future_markdown",
        "conclusion_markdown"
      ],
      "title": "ReviewDocument",
      "type": "object"
    },
    "RevisionIssueResponse": {
      "additionalProperties": false,
      "description": "全文统筹对一条核验问题的处理声明。",
      "properties": {
        "issue_id": {
          "minLength": 1,
          "title": "Issue Id",
          "type": "string"
        },
        "status": {
          "enum": [
            "addressed",
            "not_addressed"
          ],
          "title": "Status",
          "type": "string"
        },
        "explanation": {
          "minLength": 1,
          "title": "Explanation",
          "type": "string"
        }
      },
      "required": [
        "issue_id",
        "status",
        "explanation"
      ],
      "title": "RevisionIssueResponse",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "单轮修订后的简化复核输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "review_scope": {
      "$ref": "#/$defs/EvidenceReviewScope"
    },
    "review_document": {
      "$ref": "#/$defs/ReviewDocument"
    },
    "verification_report": {
      "$ref": "#/$defs/EvidenceVerificationReport"
    },
    "issue_responses": {
      "items": {
        "$ref": "#/$defs/RevisionIssueResponse"
      },
      "maxItems": 10,
      "minItems": 1,
      "title": "Issue Responses",
      "type": "array"
    },
    "evidence_papers": {
      "items": {
        "$ref": "#/$defs/EvidencePaper"
      },
      "minItems": 1,
      "title": "Evidence Papers",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "review_scope",
    "review_document",
    "verification_report",
    "issue_responses",
    "evidence_papers"
  ],
  "title": "EvidenceVerifierRecheckInput",
  "type": "object"
}
```

</details>

### 输出合同

#### `planner`

模型：`PlannerOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_scope` | `string` | 是 | - |
| `organizing_logic` | `string` | 是 | - |
| `narrative_spine` | `string` | 是 | - |
| `outline` | `PlannerOutline` | 是 | - |
| `paper_assignments` | `array[object]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "ExcludedPaperAssignment": {
      "additionalProperties": false,
      "description": "不进入综述综合但仍保留可追踪记录的论文。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "status": {
          "const": "excluded",
          "title": "Status",
          "type": "string"
        },
        "primary_subtheme_id": {
          "default": null,
          "title": "Primary Subtheme Id",
          "type": "null"
        },
        "secondary_subtheme_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "maxItems": 0,
          "title": "Secondary Subtheme Ids",
          "type": "array"
        },
        "assignment_reason": {
          "minLength": 1,
          "title": "Assignment Reason",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "status",
        "assignment_reason"
      ],
      "title": "ExcludedPaperAssignment",
      "type": "object"
    },
    "GlobalSectionPlan": {
      "additionalProperties": false,
      "description": "总体格局、跨主题综合或研究空白章节计划。",
      "properties": {
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "purpose": {
          "minLength": 1,
          "title": "Purpose",
          "type": "string"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        }
      },
      "required": [
        "title",
        "purpose",
        "core_questions"
      ],
      "title": "GlobalSectionPlan",
      "type": "object"
    },
    "IncludedPaperAssignment": {
      "additionalProperties": false,
      "description": "纳入综述综合的论文分配。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "status": {
          "const": "included",
          "title": "Status",
          "type": "string"
        },
        "primary_subtheme_id": {
          "minLength": 1,
          "title": "Primary Subtheme Id",
          "type": "string"
        },
        "secondary_subtheme_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "title": "Secondary Subtheme Ids",
          "type": "array"
        },
        "assignment_reason": {
          "minLength": 1,
          "title": "Assignment Reason",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "status",
        "primary_subtheme_id",
        "assignment_reason"
      ],
      "title": "IncludedPaperAssignment",
      "type": "object"
    },
    "PlannerOutline": {
      "additionalProperties": false,
      "description": "固定宏观功能与有序子主题组成的提纲。",
      "properties": {
        "landscape": {
          "$ref": "#/$defs/GlobalSectionPlan"
        },
        "subthemes": {
          "items": {
            "$ref": "#/$defs/SubthemePlan"
          },
          "maxItems": 5,
          "minItems": 3,
          "title": "Subthemes",
          "type": "array"
        },
        "cross_theme_synthesis": {
          "$ref": "#/$defs/GlobalSectionPlan"
        },
        "gaps_and_future": {
          "$ref": "#/$defs/GlobalSectionPlan"
        }
      },
      "required": [
        "landscape",
        "subthemes",
        "cross_theme_synthesis",
        "gaps_and_future"
      ],
      "title": "PlannerOutline",
      "type": "object"
    },
    "SubthemePlan": {
      "additionalProperties": false,
      "description": "一个可供后续比较和写作使用的子主题。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "definition": {
          "minLength": 1,
          "title": "Definition",
          "type": "string"
        },
        "in_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "In Scope",
          "type": "array"
        },
        "out_of_scope": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Out Of Scope",
          "type": "array"
        },
        "core_questions": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Core Questions",
          "type": "array"
        },
        "narrative_role": {
          "minLength": 1,
          "title": "Narrative Role",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "title",
        "definition",
        "in_scope",
        "out_of_scope",
        "core_questions",
        "narrative_role"
      ],
      "title": "SubthemePlan",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "Planner 的严格结构化输出。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_scope": {
      "minLength": 1,
      "title": "Topic Scope",
      "type": "string"
    },
    "organizing_logic": {
      "minLength": 1,
      "title": "Organizing Logic",
      "type": "string"
    },
    "narrative_spine": {
      "minLength": 1,
      "title": "Narrative Spine",
      "type": "string"
    },
    "outline": {
      "$ref": "#/$defs/PlannerOutline"
    },
    "paper_assignments": {
      "items": {
        "discriminator": {
          "mapping": {
            "excluded": "#/$defs/ExcludedPaperAssignment",
            "included": "#/$defs/IncludedPaperAssignment"
          },
          "propertyName": "status"
        },
        "oneOf": [
          {
            "$ref": "#/$defs/IncludedPaperAssignment"
          },
          {
            "$ref": "#/$defs/ExcludedPaperAssignment"
          }
        ]
      },
      "minItems": 1,
      "title": "Paper Assignments",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_scope",
    "organizing_logic",
    "narrative_spine",
    "outline",
    "paper_assignments"
  ],
  "title": "PlannerOutput",
  "type": "object"
}
```

</details>

#### `comparator`

模型：`ComparatorSubthemeOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `comparison_findings` | `array[ComparisonFinding]` | 是 | - |
| `research_gaps` | `array[ResearchGap]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "ComparisonFinding": {
      "additionalProperties": false,
      "description": "当前子主题内的一条跨文献比较发现。",
      "properties": {
        "relation_type": {
          "enum": [
            "commonality",
            "difference",
            "theoretical_continuity",
            "theoretical_extension",
            "methodological_improvement",
            "methodological_alternative",
            "contextual_transfer",
            "result_support",
            "result_complement",
            "result_conflict",
            "research_evolution"
          ],
          "title": "Relation Type",
          "type": "string"
        },
        "statement": {
          "minLength": 1,
          "title": "Statement",
          "type": "string"
        },
        "evidence": {
          "items": {
            "$ref": "#/$defs/FindingEvidence"
          },
          "minItems": 2,
          "title": "Evidence",
          "type": "array"
        }
      },
      "required": [
        "relation_type",
        "statement",
        "evidence"
      ],
      "title": "ComparisonFinding",
      "type": "object"
    },
    "FindingEvidence": {
      "additionalProperties": false,
      "description": "一篇论文对当前比较性结论的具体支持。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "basis": {
          "minLength": 1,
          "title": "Basis",
          "type": "string"
        }
      },
      "required": [
        "paper_id",
        "basis"
      ],
      "title": "FindingEvidence",
      "type": "object"
    },
    "ResearchGap": {
      "additionalProperties": false,
      "description": "由当前子主题论文集合支持的潜在研究空白。",
      "properties": {
        "statement": {
          "minLength": 1,
          "title": "Statement",
          "type": "string"
        },
        "basis": {
          "minLength": 1,
          "title": "Basis",
          "type": "string"
        },
        "related_paper_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Related Paper Ids",
          "type": "array"
        }
      },
      "required": [
        "statement",
        "basis",
        "related_paper_ids"
      ],
      "title": "ResearchGap",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "一次 Comparator 子主题调用的严格结构化输出。",
  "properties": {
    "comparison_findings": {
      "items": {
        "$ref": "#/$defs/ComparisonFinding"
      },
      "title": "Comparison Findings",
      "type": "array"
    },
    "research_gaps": {
      "items": {
        "$ref": "#/$defs/ResearchGap"
      },
      "title": "Research Gaps",
      "type": "array"
    }
  },
  "required": [
    "comparison_findings",
    "research_gaps"
  ],
  "title": "ComparatorSubthemeOutput",
  "type": "object"
}
```

</details>

#### `section_writer`

模型：`SectionWriterSubthemeOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `markdown` | `string` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "additionalProperties": false,
  "description": "一次 Section Writer 子主题调用的严格模型输出。",
  "properties": {
    "markdown": {
      "minLength": 10,
      "title": "Markdown",
      "type": "string"
    }
  },
  "required": [
    "markdown"
  ],
  "title": "SectionWriterSubthemeOutput",
  "type": "object"
}
```

</details>

#### `fulltext_coordinator_initial`

模型：`FulltextCoordinatorInitialOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `review_document` | `ReviewDocument` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "CoordinatedSubthemeSection": {
      "additionalProperties": false,
      "description": "全文统筹后的一节子主题正文。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "markdown": {
          "minLength": 10,
          "title": "Markdown",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "markdown"
      ],
      "title": "CoordinatedSubthemeSection",
      "type": "object"
    },
    "ReviewDocument": {
      "additionalProperties": false,
      "description": "可确定性渲染为完整综述的结构化文档。",
      "properties": {
        "review_title": {
          "minLength": 1,
          "title": "Review Title",
          "type": "string"
        },
        "intro_markdown": {
          "minLength": 1,
          "title": "Intro Markdown",
          "type": "string"
        },
        "landscape_markdown": {
          "minLength": 10,
          "title": "Landscape Markdown",
          "type": "string"
        },
        "subtheme_sections": {
          "items": {
            "$ref": "#/$defs/CoordinatedSubthemeSection"
          },
          "maxItems": 5,
          "minItems": 3,
          "title": "Subtheme Sections",
          "type": "array"
        },
        "cross_theme_synthesis_markdown": {
          "minLength": 10,
          "title": "Cross Theme Synthesis Markdown",
          "type": "string"
        },
        "gaps_and_future_markdown": {
          "minLength": 10,
          "title": "Gaps And Future Markdown",
          "type": "string"
        },
        "conclusion_markdown": {
          "minLength": 1,
          "title": "Conclusion Markdown",
          "type": "string"
        }
      },
      "required": [
        "review_title",
        "intro_markdown",
        "landscape_markdown",
        "subtheme_sections",
        "cross_theme_synthesis_markdown",
        "gaps_and_future_markdown",
        "conclusion_markdown"
      ],
      "title": "ReviewDocument",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "全文统筹智能体首次调用的严格结构化输出。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "review_document": {
      "$ref": "#/$defs/ReviewDocument"
    }
  },
  "required": [
    "topic_id",
    "review_document"
  ],
  "title": "FulltextCoordinatorInitialOutput",
  "type": "object"
}
```

</details>

#### `evidence_verifier_initial`

模型：`EvidenceVerifierInitialOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `issues` | `array[EvidenceIssueDraft]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "EvidenceIssueDraft": {
      "additionalProperties": false,
      "description": "模型定位的一条实质性证据问题。",
      "properties": {
        "issue_type": {
          "enum": [
            "unsupported_claim",
            "overgeneralization",
            "misattribution",
            "source_contradiction",
            "scope_deviation",
            "internal_contradiction"
          ],
          "title": "Issue Type",
          "type": "string"
        },
        "section_id": {
          "minLength": 1,
          "title": "Section Id",
          "type": "string"
        },
        "target_text": {
          "minLength": 1,
          "title": "Target Text",
          "type": "string"
        },
        "evidence_paper_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "maxItems": 50,
          "title": "Evidence Paper Ids",
          "type": "array"
        },
        "rationale": {
          "minLength": 1,
          "title": "Rationale",
          "type": "string"
        }
      },
      "required": [
        "issue_type",
        "section_id",
        "target_text",
        "evidence_paper_ids",
        "rationale"
      ],
      "title": "EvidenceIssueDraft",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "首次核验的严格最小输出；空问题列表即通过。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "issues": {
      "items": {
        "$ref": "#/$defs/EvidenceIssueDraft"
      },
      "maxItems": 10,
      "title": "Issues",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "issues"
  ],
  "title": "EvidenceVerifierInitialOutput",
  "type": "object"
}
```

</details>

#### `fulltext_coordinator_revision`

模型：`FulltextCoordinatorRevisionOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `revised_review_document` | `ReviewDocument` | 是 | - |
| `issue_responses` | `array[RevisionIssueResponse]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "CoordinatedSubthemeSection": {
      "additionalProperties": false,
      "description": "全文统筹后的一节子主题正文。",
      "properties": {
        "subtheme_id": {
          "minLength": 1,
          "title": "Subtheme Id",
          "type": "string"
        },
        "markdown": {
          "minLength": 10,
          "title": "Markdown",
          "type": "string"
        }
      },
      "required": [
        "subtheme_id",
        "markdown"
      ],
      "title": "CoordinatedSubthemeSection",
      "type": "object"
    },
    "ReviewDocument": {
      "additionalProperties": false,
      "description": "可确定性渲染为完整综述的结构化文档。",
      "properties": {
        "review_title": {
          "minLength": 1,
          "title": "Review Title",
          "type": "string"
        },
        "intro_markdown": {
          "minLength": 1,
          "title": "Intro Markdown",
          "type": "string"
        },
        "landscape_markdown": {
          "minLength": 10,
          "title": "Landscape Markdown",
          "type": "string"
        },
        "subtheme_sections": {
          "items": {
            "$ref": "#/$defs/CoordinatedSubthemeSection"
          },
          "maxItems": 5,
          "minItems": 3,
          "title": "Subtheme Sections",
          "type": "array"
        },
        "cross_theme_synthesis_markdown": {
          "minLength": 10,
          "title": "Cross Theme Synthesis Markdown",
          "type": "string"
        },
        "gaps_and_future_markdown": {
          "minLength": 10,
          "title": "Gaps And Future Markdown",
          "type": "string"
        },
        "conclusion_markdown": {
          "minLength": 1,
          "title": "Conclusion Markdown",
          "type": "string"
        }
      },
      "required": [
        "review_title",
        "intro_markdown",
        "landscape_markdown",
        "subtheme_sections",
        "cross_theme_synthesis_markdown",
        "gaps_and_future_markdown",
        "conclusion_markdown"
      ],
      "title": "ReviewDocument",
      "type": "object"
    },
    "RevisionIssueResponse": {
      "additionalProperties": false,
      "description": "全文统筹对一条核验问题的处理声明。",
      "properties": {
        "issue_id": {
          "minLength": 1,
          "title": "Issue Id",
          "type": "string"
        },
        "status": {
          "enum": [
            "addressed",
            "not_addressed"
          ],
          "title": "Status",
          "type": "string"
        },
        "explanation": {
          "minLength": 1,
          "title": "Explanation",
          "type": "string"
        }
      },
      "required": [
        "issue_id",
        "status",
        "explanation"
      ],
      "title": "RevisionIssueResponse",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "全文统筹单轮修订的严格输出。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "revised_review_document": {
      "$ref": "#/$defs/ReviewDocument"
    },
    "issue_responses": {
      "items": {
        "$ref": "#/$defs/RevisionIssueResponse"
      },
      "maxItems": 10,
      "minItems": 1,
      "title": "Issue Responses",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "revised_review_document",
    "issue_responses"
  ],
  "title": "FulltextCoordinatorRevisionOutput",
  "type": "object"
}
```

</details>

#### `evidence_verifier_recheck`

模型：`EvidenceVerifierRecheckOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `issue_reviews` | `array[EvidenceIssueReview]` | 是 | - |
| `new_issues` | `array[EvidenceIssueDraft]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "EvidenceIssueDraft": {
      "additionalProperties": false,
      "description": "模型定位的一条实质性证据问题。",
      "properties": {
        "issue_type": {
          "enum": [
            "unsupported_claim",
            "overgeneralization",
            "misattribution",
            "source_contradiction",
            "scope_deviation",
            "internal_contradiction"
          ],
          "title": "Issue Type",
          "type": "string"
        },
        "section_id": {
          "minLength": 1,
          "title": "Section Id",
          "type": "string"
        },
        "target_text": {
          "minLength": 1,
          "title": "Target Text",
          "type": "string"
        },
        "evidence_paper_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "maxItems": 50,
          "title": "Evidence Paper Ids",
          "type": "array"
        },
        "rationale": {
          "minLength": 1,
          "title": "Rationale",
          "type": "string"
        }
      },
      "required": [
        "issue_type",
        "section_id",
        "target_text",
        "evidence_paper_ids",
        "rationale"
      ],
      "title": "EvidenceIssueDraft",
      "type": "object"
    },
    "EvidenceIssueReview": {
      "additionalProperties": false,
      "description": "简化复核对原问题的最终判断。",
      "properties": {
        "issue_id": {
          "minLength": 1,
          "title": "Issue Id",
          "type": "string"
        },
        "status": {
          "enum": [
            "resolved",
            "unresolved"
          ],
          "title": "Status",
          "type": "string"
        },
        "rationale": {
          "minLength": 1,
          "title": "Rationale",
          "type": "string"
        }
      },
      "required": [
        "issue_id",
        "status",
        "rationale"
      ],
      "title": "EvidenceIssueReview",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "简化复核的最终问题状态。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "issue_reviews": {
      "items": {
        "$ref": "#/$defs/EvidenceIssueReview"
      },
      "maxItems": 10,
      "title": "Issue Reviews",
      "type": "array"
    },
    "new_issues": {
      "items": {
        "$ref": "#/$defs/EvidenceIssueDraft"
      },
      "maxItems": 3,
      "title": "New Issues",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "issue_reviews",
    "new_issues"
  ],
  "title": "EvidenceVerifierRecheckOutput",
  "type": "object"
}
```

</details>

## `single_agent_no_highlight__deepseek_official__deepseek_reasoner`

### 输入合同

#### `single_writer`

模型：`SingleWriterInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `papers` | `array[SingleWriterPaper]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "SingleWriterPaper": {
      "additionalProperties": false,
      "description": "SA-A 可见的一篇自包含论文记录。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "metadata": {
          "$ref": "#/$defs/SingleWriterPaperMetadata"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "metadata"
      ],
      "title": "SingleWriterPaper",
      "type": "object"
    },
    "SingleWriterPaperMetadata": {
      "additionalProperties": false,
      "description": "单智能体基线可见的基础元数据。",
      "properties": {
        "year": {
          "title": "Year",
          "type": "integer"
        },
        "journal": {
          "minLength": 1,
          "title": "Journal",
          "type": "string"
        },
        "keywords": {
          "default": "",
          "title": "Keywords",
          "type": "string"
        }
      },
      "required": [
        "year",
        "journal"
      ],
      "title": "SingleWriterPaperMetadata",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "Single Writer 调用前必须通过校验的输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "papers": {
      "items": {
        "$ref": "#/$defs/SingleWriterPaper"
      },
      "minItems": 1,
      "title": "Papers",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "papers"
  ],
  "title": "SingleWriterInput",
  "type": "object"
}
```

</details>

### 输出合同

#### `single_writer`

模型：`SingleWriterOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `review_markdown` | `string` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "additionalProperties": false,
  "description": "Single Writer 只返回最终综述正文。",
  "properties": {
    "review_markdown": {
      "minLength": 10,
      "title": "Review Markdown",
      "type": "string"
    }
  },
  "required": [
    "review_markdown"
  ],
  "title": "SingleWriterOutput",
  "type": "object"
}
```

</details>

## `single_agent_with_highlight__deepseek_official__deepseek_reasoner`

### 输入合同

#### `single_writer`

模型：`SingleWriterInput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `topic_id` | `string` | 是 | - |
| `topic_title` | `string` | 是 | - |
| `papers` | `array[SingleWriterPaper]` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "$defs": {
    "SingleWriterPaper": {
      "additionalProperties": false,
      "description": "SA-H 可见的一篇自包含论文记录。",
      "properties": {
        "paper_id": {
          "minLength": 1,
          "title": "Paper Id",
          "type": "string"
        },
        "title": {
          "minLength": 1,
          "title": "Title",
          "type": "string"
        },
        "abstract": {
          "minLength": 1,
          "title": "Abstract",
          "type": "string"
        },
        "metadata": {
          "$ref": "#/$defs/SingleWriterPaperMetadata"
        },
        "author_highlights": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "minItems": 1,
          "title": "Author Highlights",
          "type": "array"
        }
      },
      "required": [
        "paper_id",
        "title",
        "abstract",
        "metadata",
        "author_highlights"
      ],
      "title": "SingleWriterPaper",
      "type": "object"
    },
    "SingleWriterPaperMetadata": {
      "additionalProperties": false,
      "description": "单智能体基线可见的基础元数据。",
      "properties": {
        "year": {
          "title": "Year",
          "type": "integer"
        },
        "journal": {
          "minLength": 1,
          "title": "Journal",
          "type": "string"
        },
        "keywords": {
          "default": "",
          "title": "Keywords",
          "type": "string"
        }
      },
      "required": [
        "year",
        "journal"
      ],
      "title": "SingleWriterPaperMetadata",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "description": "Single Writer 调用前必须通过校验的输入。",
  "properties": {
    "topic_id": {
      "minLength": 1,
      "title": "Topic Id",
      "type": "string"
    },
    "topic_title": {
      "minLength": 1,
      "title": "Topic Title",
      "type": "string"
    },
    "papers": {
      "items": {
        "$ref": "#/$defs/SingleWriterPaper"
      },
      "minItems": 1,
      "title": "Papers",
      "type": "array"
    }
  },
  "required": [
    "topic_id",
    "topic_title",
    "papers"
  ],
  "title": "SingleWriterInput",
  "type": "object"
}
```

</details>

### 输出合同

#### `single_writer`

模型：`SingleWriterOutput`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `review_markdown` | `string` | 是 | - |

<details>
<summary>完整 JSON Schema</summary>

```json
{
  "additionalProperties": false,
  "description": "Single Writer 只返回最终综述正文。",
  "properties": {
    "review_markdown": {
      "minLength": 10,
      "title": "Review Markdown",
      "type": "string"
    }
  },
  "required": [
    "review_markdown"
  ],
  "title": "SingleWriterOutput",
  "type": "object"
}
```

</details>
