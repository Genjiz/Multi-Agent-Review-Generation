# Agent I/O Contracts

## 1. 文档定位

本文档由 `review_pipeline/agent_contracts/doc_export.py` 自动生成，结构真值来自 Python 合同模型。
它的职责是为人类阅读者提供统一入口，帮助快速理解共享对象、6 个 agent 的输入输出字段及其语义。

当前约束如下：

1. `review_pipeline/agent_contracts/*.py` 是 agent I/O 结构的唯一主真值。
2. `prompts/*.md` 只承担行为说明，不再承担字段主定义。
3. `schemas/*.schema.json` 是从合同模型导出的兼容快照，用于现有校验链读取。
4. 当前下游如何消费这些对象、哪些地方仍是过渡实现，请查看 `docs/architecture/current-system-architecture.md`。

## 2. 共享对象

### 2.1 `HighlightStrategy`

整次运行共享的高亮策略对象，负责固定 representation、source、injection_mode 等实验变量。

来源模型：`review_pipeline.agent_contracts.common.HighlightStrategy`

| 字段路径 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `source` | `string` | 是 | 高亮来源 |
| `injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `notes` | `string` | 否 | 对当前策略的补充说明 |

### 2.2 `AgentPaperContext`

传递给各 agent 的基础论文视图，不再直接暴露原始 highlights 字段。

来源模型：`review_pipeline.agent_contracts.common.AgentPaperContext`

| 字段路径 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `paper_id` | `string` | 是 | 论文唯一标识 |
| `title` | `string` | 是 | 论文标题 |
| `abstract` | `string` | 是 | 论文摘要 |
| `metadata` | `object` | 否 | 论文元数据 |
| `reference_entry` | `string` | 否 | 参考文献条目文本 |

### 2.3 `HighlightPayload`

runtime 根据当前 representation 选中的预计算高亮工件，按注入策略选择性透传给各 agent。

来源模型：`review_pipeline.agent_contracts.common.HighlightPayload`

| 字段路径 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `topic_id` | `string` | 是 | 当前主题标识 |
| `representation` | `enum[r1, r3, r5]` | 是 | 当前工件的表征类型 |
| `source` | `string` | 是 | 当前工件的高亮来源 |
| `schema_version` | `string` | 是 | 工件结构版本 |
| `papers` | `list[object]` | 是 | 按表征形式组织的论文高亮工件列表 |

### 2.4 `HighlightPayloadMeta`

与 HighlightPayload 配套的附加元数据，记录 representation、schema_version、strategy_id 与工件路径。

来源模型：`review_pipeline.agent_contracts.common.HighlightPayloadMeta`

| 字段路径 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `representation` | `enum[r1, r3, r5]` | 是 | 当前工件的表征类型 |
| `source` | `string` | 是 | 当前工件的高亮来源 |
| `schema_version` | `string` | 是 | 工件结构版本 |
| `strategy_id` | `string` | 否 | 对应的 highlight_strategy.strategy_id |
| `artifact_path` | `string` | 否 | 当前工件文件路径 |

### 2.5 `ReferenceRegistry`

整次运行共享的引用注册表真值，约束 paper_id 到引用条目的稳定映射关系。当前不由某个 agent 生成，而是主流程在调用各 agent 之前通过代码预先构建。

来源模型：`review_pipeline.agent_contracts.common.ReferenceRegistry`

| 字段路径 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `registry_version` | `integer` | 是 | 引用注册表结构版本 |
| `source_papers_jsonl` | `string` | 是 | 生成该注册表的原始 papers.jsonl 路径 |
| `count` | `integer` | 是 | 注册表中的论文条目数量 |
| `ordered_paper_ids` | `list[string]` | 是 | 按引用顺序排列的 paper_id 列表 |
| `entries` | `dict[str, ReferenceRegistryEntry]` | 是 | paper_id 到引用条目的映射表 |
| `entries.{key}.paper_id` | `string` | 是 | 论文唯一标识 |
| `entries.{key}.citation_index` | `integer` | 是 | 按注册表顺序分配的引用编号 |
| `entries.{key}.citation_tag_numeric` | `string` | 是 | 数字形式的引用标签，例如 [1] |
| `entries.{key}.citation_tag_id` | `string` | 是 | paper_id 形式的引用标签，例如 [@paper_001] |
| `entries.{key}.reference_entry` | `string` | 是 | 最终参考文献条目文本 |
| `entries.{key}.title` | `string` | 是 | 论文标题 |
| `entries.{key}.metadata` | `ReferenceEntryMetadata` | 是 | 引用条目中保留的论文元数据 |
| `entries.{key}.metadata.year` | `integer` | 否 | 论文年份 |
| `entries.{key}.metadata.venue` | `string` | 否 | 论文发表期刊或会议 |
| `entries.{key}.metadata.doi` | `string` | 否 | 论文 DOI |
| `entries.{key}.metadata.authors` | `string` | 否 | 作者文本 |
| `entries.{key}.metadata.keywords` | `string` | 否 | 关键词文本 |
| `warnings` | `list[string]` | 否 | 构建注册表过程中的告警列表 |

### 2.6 `ClaimCitation`

正文中论断与证据来源的映射对象。它不是正文，也不是引用表，而是正文论断和证据之间的结构化对照表；当前实现中由 section_writer 首次生成，后续继续传给 intro_conclusion_writer、review_editor 与 auditor。

来源模型：`review_pipeline.agent_contracts.common.ClaimCitation`

| 字段路径 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `version` | `integer` | 是 | claim_citation 结构版本 |
| `topic_id` | `string` | 是 | 当前主题标识 |
| `highlight_strategy` | `HighlightStrategy` | 是 | 本次运行使用的高亮策略 |
| `highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `claims` | `list[ClaimCitationClaim]` | 是 | 当前正文中全部论断与证据的映射列表 |
| `claims[].claim_id` | `string` | 是 | 论断唯一标识 |
| `claims[].section_id` | `string` | 是 | 该论断所属章节 |
| `claims[].claim_text` | `string` | 是 | 已写入或即将写入正文的论断文本 |
| `claims[].cited_paper_ids` | `list[string]` | 是 | 支持该论断的论文标识列表 |
| `claims[].evidence_spans` | `list[string]` | 否 | 证据片段定位列表 |
| `claims[].support_level` | `enum[strong, medium, weak, none]` | 否 | 该论断当前的支持强度 |
| `claims[].status` | `enum[supported, weak, unsupported]` | 是 | 该论断的支持状态 |
| `claims[].evidence_source` | `enum[abstract, auto_highlights, author_highlights, mixed]` | 是 | 该论断主要依赖的证据来源 |

## 3. Agent 合同总览

| Agent | 输入模型 | 输出模型 | Prompt | Schema 快照 |
| --- | --- | --- | --- | --- |
| Planner | `PlannerInput` | `PlannerOutput` | [planner.md](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/prompts/planner.md) | [outline.schema.json](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/schemas/outline.schema.json) |
| Comparator | `ComparatorInput` | `ComparatorOutput` | [comparator.md](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/prompts/comparator.md) | [comparison_matrix.schema.json](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/schemas/comparison_matrix.schema.json) |
| Section Writer | `SectionWriterInput` | `SectionWriterOutput` | [section_writer.md](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/prompts/section_writer.md) | [claim_citation.schema.json](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/schemas/claim_citation.schema.json) |
| Intro / Conclusion Writer | `IntroConclusionWriterInput` | `IntroConclusionWriterOutput` | [intro_conclusion_writer.md](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/prompts/intro_conclusion_writer.md) | 无 |
| Review Editor | `ReviewEditorInput` | `ReviewEditorOutput` | [review_editor.md](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/prompts/review_editor.md) | 无 |
| Auditor | `AuditorInput` | `AuditorOutput` | [auditor.md](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/prompts/auditor.md) | [audit_report.schema.json](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/schemas/audit_report.schema.json) |

## 4. Planner

对应 prompt：[planner.md](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/prompts/planner.md)
对应 schema 快照：[outline.schema.json](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/schemas/outline.schema.json)

### 4.1 输入模型 `PlannerInput`

| 字段路径 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `topic_id` | `string` | 是 | 当前主题标识 |
| `highlight_strategy` | `HighlightStrategy` | 是 | 本次运行的高亮策略 |
| `highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `papers` | `list[AgentPaperContext]` | 是 | 当前主题下的基础论文视图集合 |
| `papers[].paper_id` | `string` | 是 | 论文唯一标识 |
| `papers[].title` | `string` | 是 | 论文标题 |
| `papers[].abstract` | `string` | 是 | 论文摘要 |
| `papers[].metadata` | `object` | 否 | 论文元数据 |
| `papers[].reference_entry` | `string` | 否 | 参考文献条目文本 |
| `highlight_payload` | `HighlightPayload` | 否 | 当前 agent 可见的高亮表征工件 |
| `constraints` | `PlannerConstraints` | 否 | 规划阶段的字数与章节约束 |

### 4.2 输出模型 `PlannerOutput`

| 字段路径 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `version` | `integer` | 是 | 输出结构版本号 |
| `topic_id` | `string` | 是 | 当前主题标识 |
| `generated_at_utc` | `string` | 是 | 输出生成时间 |
| `highlight_strategy` | `HighlightStrategy` | 是 | 本次运行的高亮策略 |
| `highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `sections` | `list[SectionPlan]` | 是 | 综述正文章节规划结果，而不是正文内容 |
| `sections[].section_id` | `string` | 是 | 章节唯一标识 |
| `sections[].title` | `string` | 是 | 章节标题 |
| `sections[].objective` | `string` | 是 | 该章节的核心写作目标 |
| `sections[].subsections` | `list[SubsectionPlan]` | 否 | 该章节下的小节规划列表 |
| `sections[].subsections[].subsection_id` | `string` | 是 | 小节唯一标识 |
| `sections[].subsections[].title` | `string` | 是 | 小节标题 |
| `sections[].subsections[].objective` | `string` | 是 | 小节需要完成的写作目标 |
| `coverage_plan` | `list[CoveragePlanItem]` | 是 | 章节覆盖计划，说明每章重点覆盖哪些论文 |
| `coverage_plan[].section_id` | `string` | 是 | 该覆盖计划所属章节 |
| `coverage_plan[].paper_ids` | `list[string]` | 是 | 该章节重点覆盖的论文标识集合 |
| `constraints` | `PlannerConstraints` | 是 | 本次综述规划阶段使用的约束 |
| `constraints.target_words_min` | `integer` | 是 | 目标最少字数 |
| `constraints.target_words_max` | `integer` | 是 | 目标最多字数 |
| `constraints.required_body_sections` | `list[string]` | 否 | 必须覆盖的正文章节标题列表 |

## 5. Comparator

对应 prompt：[comparator.md](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/prompts/comparator.md)
对应 schema 快照：[comparison_matrix.schema.json](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/schemas/comparison_matrix.schema.json)

### 5.1 输入模型 `ComparatorInput`

| 字段路径 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `topic_id` | `string` | 是 | 当前主题标识 |
| `highlight_strategy` | `HighlightStrategy` | 是 | 本次运行使用的高亮策略 |
| `highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `planner_outline` | `PlannerOutput` | 是 | planner 的完整结构化输出 |
| `planner_outline.version` | `integer` | 是 | 输出结构版本号 |
| `planner_outline.topic_id` | `string` | 是 | 当前主题标识 |
| `planner_outline.generated_at_utc` | `string` | 是 | 输出生成时间 |
| `planner_outline.highlight_strategy` | `HighlightStrategy` | 是 | 本次运行的高亮策略 |
| `planner_outline.highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `planner_outline.highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `planner_outline.highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `planner_outline.highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `planner_outline.highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `planner_outline.sections` | `list[SectionPlan]` | 是 | 综述正文章节规划结果，而不是正文内容 |
| `planner_outline.sections[].section_id` | `string` | 是 | 章节唯一标识 |
| `planner_outline.sections[].title` | `string` | 是 | 章节标题 |
| `planner_outline.sections[].objective` | `string` | 是 | 该章节的核心写作目标 |
| `planner_outline.sections[].subsections` | `list[SubsectionPlan]` | 否 | 该章节下的小节规划列表 |
| `planner_outline.sections[].subsections[].subsection_id` | `string` | 是 | 小节唯一标识 |
| `planner_outline.sections[].subsections[].title` | `string` | 是 | 小节标题 |
| `planner_outline.sections[].subsections[].objective` | `string` | 是 | 小节需要完成的写作目标 |
| `planner_outline.coverage_plan` | `list[CoveragePlanItem]` | 是 | 章节覆盖计划，说明每章重点覆盖哪些论文 |
| `planner_outline.coverage_plan[].section_id` | `string` | 是 | 该覆盖计划所属章节 |
| `planner_outline.coverage_plan[].paper_ids` | `list[string]` | 是 | 该章节重点覆盖的论文标识集合 |
| `planner_outline.constraints` | `PlannerConstraints` | 是 | 本次综述规划阶段使用的约束 |
| `planner_outline.constraints.target_words_min` | `integer` | 是 | 目标最少字数 |
| `planner_outline.constraints.target_words_max` | `integer` | 是 | 目标最多字数 |
| `planner_outline.constraints.required_body_sections` | `list[string]` | 否 | 必须覆盖的正文章节标题列表 |
| `papers` | `list[AgentPaperContext]` | 是 | 当前主题的基础论文视图集合 |
| `papers[].paper_id` | `string` | 是 | 论文唯一标识 |
| `papers[].title` | `string` | 是 | 论文标题 |
| `papers[].abstract` | `string` | 是 | 论文摘要 |
| `papers[].metadata` | `object` | 否 | 论文元数据 |
| `papers[].reference_entry` | `string` | 否 | 参考文献条目文本 |
| `highlight_payload` | `HighlightPayload` | 否 | 当前 agent 可见的高亮表征工件 |
| `claim_bank_seed` | `list[string]` | 否 | 可选的比较性论断种子列表，用于补充初始化 claim_bank |

### 5.2 输出模型 `ComparatorOutput`

| 字段路径 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `version` | `integer` | 是 | 输出结构版本号 |
| `topic_id` | `string` | 是 | 当前主题标识 |
| `generated_at_utc` | `string` | 是 | 输出生成时间 |
| `highlight_strategy` | `HighlightStrategy` | 是 | 本次运行使用的高亮策略 |
| `highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `dimensions` | `list[string]` | 是 | 当前比较矩阵使用的比较维度列表 |
| `items` | `list[ComparisonMatrixItem]` | 是 | 比较矩阵核心条目列表 |
| `items[].item_id` | `string` | 是 | 比较条目的唯一标识 |
| `items[].section_id` | `string` | 是 | 该比较条目所属章节，用于回溯到 planner 章节规划 |
| `items[].normalized_statement` | `string` | 是 | 标准化后的可比较陈述，而不是最终正文句子 |
| `items[].dimension_values` | `dict[str, string]` | 是 | 该条目在各比较维度上的标准化取值 |
| `items[].supporting_paper_ids` | `list[string]` | 是 | 支持该比较条目的论文标识列表 |
| `items[].evidence_spans` | `list[string]` | 否 | 支持该条目的证据片段定位列表 |
| `items[].confidence` | `number` | 否 | 该比较条目的置信度分数 |
| `claim_bank` | `list[ClaimBankItem]` | 否 | 可复用的比较性论断候选池 |
| `claim_bank[].claim_id` | `string` | 是 | 候选论断的唯一标识 |
| `claim_bank[].section_id` | `string` | 是 | 该候选论断所属章节，用于后续写作阶段分章消费 |
| `claim_bank[].claim_text` | `string` | 是 | 标准化后的候选论断文本 |
| `claim_bank[].source_paper_ids` | `list[string]` | 是 | 支持该候选论断的论文标识列表 |
| `evidence_bank` | `list[EvidenceBankItem]` | 否 | 显式整理后的证据片段库 |
| `evidence_bank[].evidence_id` | `string` | 是 | 证据片段的唯一标识 |
| `evidence_bank[].paper_id` | `string` | 是 | 该证据片段所属论文 |
| `evidence_bank[].span` | `string` | 否 | 证据片段在原文中的定位 |
| `evidence_bank[].text` | `string` | 否 | 证据片段文本 |

## 6. Section Writer

对应 prompt：[section_writer.md](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/prompts/section_writer.md)
对应 schema 快照：[claim_citation.schema.json](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/schemas/claim_citation.schema.json)
当前 schema 快照用于兼容校验 `claim_citation` 子对象，而不是整份 SectionWriterOutput。

### 6.1 输入模型 `SectionWriterInput`

| 字段路径 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `topic_id` | `string` | 是 | 当前主题标识 |
| `highlight_strategy` | `HighlightStrategy` | 是 | 本次运行使用的高亮信息策略 |
| `highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `planner_outline` | `PlannerOutput` | 是 | 当前调用可见的 planner 输出视图；在按 section 运行时，通常只包含当前目标章节 |
| `planner_outline.version` | `integer` | 是 | 输出结构版本号 |
| `planner_outline.topic_id` | `string` | 是 | 当前主题标识 |
| `planner_outline.generated_at_utc` | `string` | 是 | 输出生成时间 |
| `planner_outline.highlight_strategy` | `HighlightStrategy` | 是 | 本次运行的高亮策略 |
| `planner_outline.highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `planner_outline.highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `planner_outline.highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `planner_outline.highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `planner_outline.highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `planner_outline.sections` | `list[SectionPlan]` | 是 | 综述正文章节规划结果，而不是正文内容 |
| `planner_outline.sections[].section_id` | `string` | 是 | 章节唯一标识 |
| `planner_outline.sections[].title` | `string` | 是 | 章节标题 |
| `planner_outline.sections[].objective` | `string` | 是 | 该章节的核心写作目标 |
| `planner_outline.sections[].subsections` | `list[SubsectionPlan]` | 否 | 该章节下的小节规划列表 |
| `planner_outline.sections[].subsections[].subsection_id` | `string` | 是 | 小节唯一标识 |
| `planner_outline.sections[].subsections[].title` | `string` | 是 | 小节标题 |
| `planner_outline.sections[].subsections[].objective` | `string` | 是 | 小节需要完成的写作目标 |
| `planner_outline.coverage_plan` | `list[CoveragePlanItem]` | 是 | 章节覆盖计划，说明每章重点覆盖哪些论文 |
| `planner_outline.coverage_plan[].section_id` | `string` | 是 | 该覆盖计划所属章节 |
| `planner_outline.coverage_plan[].paper_ids` | `list[string]` | 是 | 该章节重点覆盖的论文标识集合 |
| `planner_outline.constraints` | `PlannerConstraints` | 是 | 本次综述规划阶段使用的约束 |
| `planner_outline.constraints.target_words_min` | `integer` | 是 | 目标最少字数 |
| `planner_outline.constraints.target_words_max` | `integer` | 是 | 目标最多字数 |
| `planner_outline.constraints.required_body_sections` | `list[string]` | 否 | 必须覆盖的正文章节标题列表 |
| `comparison_matrix` | `ComparatorOutput` | 是 | 当前调用可见的 comparator 输出视图；在按 section 运行时，通常只保留当前章节相关条目 |
| `comparison_matrix.version` | `integer` | 是 | 输出结构版本号 |
| `comparison_matrix.topic_id` | `string` | 是 | 当前主题标识 |
| `comparison_matrix.generated_at_utc` | `string` | 是 | 输出生成时间 |
| `comparison_matrix.highlight_strategy` | `HighlightStrategy` | 是 | 本次运行使用的高亮策略 |
| `comparison_matrix.highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `comparison_matrix.highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `comparison_matrix.highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `comparison_matrix.highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `comparison_matrix.highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `comparison_matrix.dimensions` | `list[string]` | 是 | 当前比较矩阵使用的比较维度列表 |
| `comparison_matrix.items` | `list[ComparisonMatrixItem]` | 是 | 比较矩阵核心条目列表 |
| `comparison_matrix.items[].item_id` | `string` | 是 | 比较条目的唯一标识 |
| `comparison_matrix.items[].section_id` | `string` | 是 | 该比较条目所属章节，用于回溯到 planner 章节规划 |
| `comparison_matrix.items[].normalized_statement` | `string` | 是 | 标准化后的可比较陈述，而不是最终正文句子 |
| `comparison_matrix.items[].dimension_values` | `dict[str, string]` | 是 | 该条目在各比较维度上的标准化取值 |
| `comparison_matrix.items[].supporting_paper_ids` | `list[string]` | 是 | 支持该比较条目的论文标识列表 |
| `comparison_matrix.items[].evidence_spans` | `list[string]` | 否 | 支持该条目的证据片段定位列表 |
| `comparison_matrix.items[].confidence` | `number` | 否 | 该比较条目的置信度分数 |
| `comparison_matrix.claim_bank` | `list[ClaimBankItem]` | 否 | 可复用的比较性论断候选池 |
| `comparison_matrix.claim_bank[].claim_id` | `string` | 是 | 候选论断的唯一标识 |
| `comparison_matrix.claim_bank[].section_id` | `string` | 是 | 该候选论断所属章节，用于后续写作阶段分章消费 |
| `comparison_matrix.claim_bank[].claim_text` | `string` | 是 | 标准化后的候选论断文本 |
| `comparison_matrix.claim_bank[].source_paper_ids` | `list[string]` | 是 | 支持该候选论断的论文标识列表 |
| `comparison_matrix.evidence_bank` | `list[EvidenceBankItem]` | 否 | 显式整理后的证据片段库 |
| `comparison_matrix.evidence_bank[].evidence_id` | `string` | 是 | 证据片段的唯一标识 |
| `comparison_matrix.evidence_bank[].paper_id` | `string` | 是 | 该证据片段所属论文 |
| `comparison_matrix.evidence_bank[].span` | `string` | 否 | 证据片段在原文中的定位 |
| `comparison_matrix.evidence_bank[].text` | `string` | 否 | 证据片段文本 |
| `reference_registry` | `ReferenceRegistry` | 是 | 整次运行共享的引用注册表真值 |
| `reference_registry.registry_version` | `integer` | 是 | 引用注册表结构版本 |
| `reference_registry.source_papers_jsonl` | `string` | 是 | 生成该注册表的原始 papers.jsonl 路径 |
| `reference_registry.count` | `integer` | 是 | 注册表中的论文条目数量 |
| `reference_registry.ordered_paper_ids` | `list[string]` | 是 | 按引用顺序排列的 paper_id 列表 |
| `reference_registry.entries` | `dict[str, ReferenceRegistryEntry]` | 是 | paper_id 到引用条目的映射表 |
| `reference_registry.entries.{key}.paper_id` | `string` | 是 | 论文唯一标识 |
| `reference_registry.entries.{key}.citation_index` | `integer` | 是 | 按注册表顺序分配的引用编号 |
| `reference_registry.entries.{key}.citation_tag_numeric` | `string` | 是 | 数字形式的引用标签，例如 [1] |
| `reference_registry.entries.{key}.citation_tag_id` | `string` | 是 | paper_id 形式的引用标签，例如 [@paper_001] |
| `reference_registry.entries.{key}.reference_entry` | `string` | 是 | 最终参考文献条目文本 |
| `reference_registry.entries.{key}.title` | `string` | 是 | 论文标题 |
| `reference_registry.entries.{key}.metadata` | `ReferenceEntryMetadata` | 是 | 引用条目中保留的论文元数据 |
| `reference_registry.entries.{key}.metadata.year` | `integer` | 否 | 论文年份 |
| `reference_registry.entries.{key}.metadata.venue` | `string` | 否 | 论文发表期刊或会议 |
| `reference_registry.entries.{key}.metadata.doi` | `string` | 否 | 论文 DOI |
| `reference_registry.entries.{key}.metadata.authors` | `string` | 否 | 作者文本 |
| `reference_registry.entries.{key}.metadata.keywords` | `string` | 否 | 关键词文本 |
| `reference_registry.warnings` | `list[string]` | 否 | 构建注册表过程中的告警列表 |
| `papers` | `list[AgentPaperContext]` | 是 | 当前调用优先使用的基础论文视图集合；通常已按章节裁剪 |
| `papers[].paper_id` | `string` | 是 | 论文唯一标识 |
| `papers[].title` | `string` | 是 | 论文标题 |
| `papers[].abstract` | `string` | 是 | 论文摘要 |
| `papers[].metadata` | `object` | 否 | 论文元数据 |
| `papers[].reference_entry` | `string` | 否 | 参考文献条目文本 |
| `highlight_payload` | `HighlightPayload` | 否 | 当前 agent 可见的高亮表征工件 |
| `revision_request` | `SectionWriterRevisionRequest` | 否 | 可选的局部修复请求；存在时表示当前调用应在 previous_output 基础上仅修复 grounding 问题 |
| `previous_output` | `SectionWriterOutput` | 否 | 可选的上一轮 section_writer 输出；用于局部修复时保留已通过的正文与 claim 结构 |

### 6.2 输出模型 `SectionWriterOutput`

| 字段路径 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `version` | `integer` | 是 | 输出结构版本号 |
| `topic_id` | `string` | 是 | 当前主题标识 |
| `highlight_strategy` | `HighlightStrategy` | 是 | 本次运行使用的高亮信息策略 |
| `highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `section_drafts` | `list[SectionDraft]` | 是 | 当前调用产出的章节正文草稿列表 |
| `section_drafts[].section_id` | `string` | 是 | 章节唯一标识 |
| `section_drafts[].title` | `string` | 是 | 章节标题 |
| `section_drafts[].markdown` | `string` | 是 | 该章节的正文 markdown 草稿 |
| `section_drafts[].used_paper_ids` | `list[string]` | 是 | 该章节实际使用到的论文标识列表 |
| `claim_citation` | `ClaimCitation` | 是 | 当前调用正文对应的论断级引用映射结果 |
| `claim_citation.version` | `integer` | 是 | claim_citation 结构版本 |
| `claim_citation.topic_id` | `string` | 是 | 当前主题标识 |
| `claim_citation.highlight_strategy` | `HighlightStrategy` | 是 | 本次运行使用的高亮策略 |
| `claim_citation.highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `claim_citation.highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `claim_citation.highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `claim_citation.highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `claim_citation.highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `claim_citation.claims` | `list[ClaimCitationClaim]` | 是 | 当前正文中全部论断与证据的映射列表 |
| `claim_citation.claims[].claim_id` | `string` | 是 | 论断唯一标识 |
| `claim_citation.claims[].section_id` | `string` | 是 | 该论断所属章节 |
| `claim_citation.claims[].claim_text` | `string` | 是 | 已写入或即将写入正文的论断文本 |
| `claim_citation.claims[].cited_paper_ids` | `list[string]` | 是 | 支持该论断的论文标识列表 |
| `claim_citation.claims[].evidence_spans` | `list[string]` | 否 | 证据片段定位列表 |
| `claim_citation.claims[].support_level` | `enum[strong, medium, weak, none]` | 否 | 该论断当前的支持强度 |
| `claim_citation.claims[].status` | `enum[supported, weak, unsupported]` | 是 | 该论断的支持状态 |
| `claim_citation.claims[].evidence_source` | `enum[abstract, auto_highlights, author_highlights, mixed]` | 是 | 该论断主要依赖的证据来源 |

## 7. Intro / Conclusion Writer

对应 prompt：[intro_conclusion_writer.md](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/prompts/intro_conclusion_writer.md)
对应 schema 快照：无
当前阶段没有独立的仓库内 schema 快照，结构真值由 IntroConclusionWriterOutput 直接承载。

### 7.1 输入模型 `IntroConclusionWriterInput`

| 字段路径 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `topic_id` | `string` | 是 | 当前主题标识 |
| `highlight_strategy` | `HighlightStrategy` | 是 | 本次运行使用的高亮策略 |
| `highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `planner_outline` | `PlannerOutput` | 是 | planner 的完整结构化输出 |
| `planner_outline.version` | `integer` | 是 | 输出结构版本号 |
| `planner_outline.topic_id` | `string` | 是 | 当前主题标识 |
| `planner_outline.generated_at_utc` | `string` | 是 | 输出生成时间 |
| `planner_outline.highlight_strategy` | `HighlightStrategy` | 是 | 本次运行的高亮策略 |
| `planner_outline.highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `planner_outline.highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `planner_outline.highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `planner_outline.highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `planner_outline.highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `planner_outline.sections` | `list[SectionPlan]` | 是 | 综述正文章节规划结果，而不是正文内容 |
| `planner_outline.sections[].section_id` | `string` | 是 | 章节唯一标识 |
| `planner_outline.sections[].title` | `string` | 是 | 章节标题 |
| `planner_outline.sections[].objective` | `string` | 是 | 该章节的核心写作目标 |
| `planner_outline.sections[].subsections` | `list[SubsectionPlan]` | 否 | 该章节下的小节规划列表 |
| `planner_outline.sections[].subsections[].subsection_id` | `string` | 是 | 小节唯一标识 |
| `planner_outline.sections[].subsections[].title` | `string` | 是 | 小节标题 |
| `planner_outline.sections[].subsections[].objective` | `string` | 是 | 小节需要完成的写作目标 |
| `planner_outline.coverage_plan` | `list[CoveragePlanItem]` | 是 | 章节覆盖计划，说明每章重点覆盖哪些论文 |
| `planner_outline.coverage_plan[].section_id` | `string` | 是 | 该覆盖计划所属章节 |
| `planner_outline.coverage_plan[].paper_ids` | `list[string]` | 是 | 该章节重点覆盖的论文标识集合 |
| `planner_outline.constraints` | `PlannerConstraints` | 是 | 本次综述规划阶段使用的约束 |
| `planner_outline.constraints.target_words_min` | `integer` | 是 | 目标最少字数 |
| `planner_outline.constraints.target_words_max` | `integer` | 是 | 目标最多字数 |
| `planner_outline.constraints.required_body_sections` | `list[string]` | 否 | 必须覆盖的正文章节标题列表 |
| `section_drafts` | `list[SectionDraft]` | 是 | 各章节正文草稿列表 |
| `section_drafts[].section_id` | `string` | 是 | 章节唯一标识 |
| `section_drafts[].title` | `string` | 是 | 章节标题 |
| `section_drafts[].markdown` | `string` | 是 | 该章节的正文 markdown 草稿 |
| `section_drafts[].used_paper_ids` | `list[string]` | 是 | 该章节实际使用到的论文标识列表 |
| `claim_citation` | `ClaimCitation` | 是 | 当前正文的论断级引用映射 |
| `claim_citation.version` | `integer` | 是 | claim_citation 结构版本 |
| `claim_citation.topic_id` | `string` | 是 | 当前主题标识 |
| `claim_citation.highlight_strategy` | `HighlightStrategy` | 是 | 本次运行使用的高亮策略 |
| `claim_citation.highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `claim_citation.highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `claim_citation.highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `claim_citation.highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `claim_citation.highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `claim_citation.claims` | `list[ClaimCitationClaim]` | 是 | 当前正文中全部论断与证据的映射列表 |
| `claim_citation.claims[].claim_id` | `string` | 是 | 论断唯一标识 |
| `claim_citation.claims[].section_id` | `string` | 是 | 该论断所属章节 |
| `claim_citation.claims[].claim_text` | `string` | 是 | 已写入或即将写入正文的论断文本 |
| `claim_citation.claims[].cited_paper_ids` | `list[string]` | 是 | 支持该论断的论文标识列表 |
| `claim_citation.claims[].evidence_spans` | `list[string]` | 否 | 证据片段定位列表 |
| `claim_citation.claims[].support_level` | `enum[strong, medium, weak, none]` | 否 | 该论断当前的支持强度 |
| `claim_citation.claims[].status` | `enum[supported, weak, unsupported]` | 是 | 该论断的支持状态 |
| `claim_citation.claims[].evidence_source` | `enum[abstract, auto_highlights, author_highlights, mixed]` | 是 | 该论断主要依赖的证据来源 |
| `reference_registry` | `ReferenceRegistry` | 是 | 整次运行共享的引用注册表真值 |
| `reference_registry.registry_version` | `integer` | 是 | 引用注册表结构版本 |
| `reference_registry.source_papers_jsonl` | `string` | 是 | 生成该注册表的原始 papers.jsonl 路径 |
| `reference_registry.count` | `integer` | 是 | 注册表中的论文条目数量 |
| `reference_registry.ordered_paper_ids` | `list[string]` | 是 | 按引用顺序排列的 paper_id 列表 |
| `reference_registry.entries` | `dict[str, ReferenceRegistryEntry]` | 是 | paper_id 到引用条目的映射表 |
| `reference_registry.entries.{key}.paper_id` | `string` | 是 | 论文唯一标识 |
| `reference_registry.entries.{key}.citation_index` | `integer` | 是 | 按注册表顺序分配的引用编号 |
| `reference_registry.entries.{key}.citation_tag_numeric` | `string` | 是 | 数字形式的引用标签，例如 [1] |
| `reference_registry.entries.{key}.citation_tag_id` | `string` | 是 | paper_id 形式的引用标签，例如 [@paper_001] |
| `reference_registry.entries.{key}.reference_entry` | `string` | 是 | 最终参考文献条目文本 |
| `reference_registry.entries.{key}.title` | `string` | 是 | 论文标题 |
| `reference_registry.entries.{key}.metadata` | `ReferenceEntryMetadata` | 是 | 引用条目中保留的论文元数据 |
| `reference_registry.entries.{key}.metadata.year` | `integer` | 否 | 论文年份 |
| `reference_registry.entries.{key}.metadata.venue` | `string` | 否 | 论文发表期刊或会议 |
| `reference_registry.entries.{key}.metadata.doi` | `string` | 否 | 论文 DOI |
| `reference_registry.entries.{key}.metadata.authors` | `string` | 否 | 作者文本 |
| `reference_registry.entries.{key}.metadata.keywords` | `string` | 否 | 关键词文本 |
| `reference_registry.warnings` | `list[string]` | 否 | 构建注册表过程中的告警列表 |
| `highlight_payload` | `HighlightPayload` | 否 | 当前 agent 可见的高亮表征工件 |

### 7.2 输出模型 `IntroConclusionWriterOutput`

| 字段路径 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `version` | `integer` | 是 | 输出结构版本号 |
| `topic_id` | `string` | 是 | 当前主题标识 |
| `highlight_strategy` | `HighlightStrategy` | 是 | 本次运行使用的高亮策略 |
| `highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `review_title` | `string` | 是 | 全文综述标题 |
| `intro_markdown` | `string` | 是 | 引言正文 markdown |
| `conclusion_markdown` | `string` | 是 | 结论正文 markdown |
| `future_directions` | `list[string]` | 是 | 未来研究方向列表 |
| `review_markdown` | `string` | 是 | 组装后的完整综述 markdown |
| `used_paper_ids` | `list[string]` | 是 | 引言与结论实际使用到的论文标识列表 |

## 8. Review Editor

对应 prompt：[review_editor.md](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/prompts/review_editor.md)
对应 schema 快照：无
当前阶段没有独立的仓库内 schema 快照，结构真值由 ReviewEditorOutput 直接承载。

### 8.1 输入模型 `ReviewEditorInput`

| 字段路径 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `topic_id` | `string` | 是 | 当前主题标识 |
| `highlight_strategy` | `HighlightStrategy` | 是 | 本次运行使用的高亮策略 |
| `highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `review_markdown` | `string` | 是 | 待编辑的完整综述草稿 |
| `planner_outline` | `PlannerOutput` | 是 | planner 的完整结构化输出 |
| `planner_outline.version` | `integer` | 是 | 输出结构版本号 |
| `planner_outline.topic_id` | `string` | 是 | 当前主题标识 |
| `planner_outline.generated_at_utc` | `string` | 是 | 输出生成时间 |
| `planner_outline.highlight_strategy` | `HighlightStrategy` | 是 | 本次运行的高亮策略 |
| `planner_outline.highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `planner_outline.highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `planner_outline.highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `planner_outline.highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `planner_outline.highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `planner_outline.sections` | `list[SectionPlan]` | 是 | 综述正文章节规划结果，而不是正文内容 |
| `planner_outline.sections[].section_id` | `string` | 是 | 章节唯一标识 |
| `planner_outline.sections[].title` | `string` | 是 | 章节标题 |
| `planner_outline.sections[].objective` | `string` | 是 | 该章节的核心写作目标 |
| `planner_outline.sections[].subsections` | `list[SubsectionPlan]` | 否 | 该章节下的小节规划列表 |
| `planner_outline.sections[].subsections[].subsection_id` | `string` | 是 | 小节唯一标识 |
| `planner_outline.sections[].subsections[].title` | `string` | 是 | 小节标题 |
| `planner_outline.sections[].subsections[].objective` | `string` | 是 | 小节需要完成的写作目标 |
| `planner_outline.coverage_plan` | `list[CoveragePlanItem]` | 是 | 章节覆盖计划，说明每章重点覆盖哪些论文 |
| `planner_outline.coverage_plan[].section_id` | `string` | 是 | 该覆盖计划所属章节 |
| `planner_outline.coverage_plan[].paper_ids` | `list[string]` | 是 | 该章节重点覆盖的论文标识集合 |
| `planner_outline.constraints` | `PlannerConstraints` | 是 | 本次综述规划阶段使用的约束 |
| `planner_outline.constraints.target_words_min` | `integer` | 是 | 目标最少字数 |
| `planner_outline.constraints.target_words_max` | `integer` | 是 | 目标最多字数 |
| `planner_outline.constraints.required_body_sections` | `list[string]` | 否 | 必须覆盖的正文章节标题列表 |
| `section_drafts` | `list[SectionDraft]` | 是 | 各章节正文草稿列表 |
| `section_drafts[].section_id` | `string` | 是 | 章节唯一标识 |
| `section_drafts[].title` | `string` | 是 | 章节标题 |
| `section_drafts[].markdown` | `string` | 是 | 该章节的正文 markdown 草稿 |
| `section_drafts[].used_paper_ids` | `list[string]` | 是 | 该章节实际使用到的论文标识列表 |
| `claim_citation` | `ClaimCitation` | 是 | 当前正文的论断级引用映射 |
| `claim_citation.version` | `integer` | 是 | claim_citation 结构版本 |
| `claim_citation.topic_id` | `string` | 是 | 当前主题标识 |
| `claim_citation.highlight_strategy` | `HighlightStrategy` | 是 | 本次运行使用的高亮策略 |
| `claim_citation.highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `claim_citation.highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `claim_citation.highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `claim_citation.highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `claim_citation.highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `claim_citation.claims` | `list[ClaimCitationClaim]` | 是 | 当前正文中全部论断与证据的映射列表 |
| `claim_citation.claims[].claim_id` | `string` | 是 | 论断唯一标识 |
| `claim_citation.claims[].section_id` | `string` | 是 | 该论断所属章节 |
| `claim_citation.claims[].claim_text` | `string` | 是 | 已写入或即将写入正文的论断文本 |
| `claim_citation.claims[].cited_paper_ids` | `list[string]` | 是 | 支持该论断的论文标识列表 |
| `claim_citation.claims[].evidence_spans` | `list[string]` | 否 | 证据片段定位列表 |
| `claim_citation.claims[].support_level` | `enum[strong, medium, weak, none]` | 否 | 该论断当前的支持强度 |
| `claim_citation.claims[].status` | `enum[supported, weak, unsupported]` | 是 | 该论断的支持状态 |
| `claim_citation.claims[].evidence_source` | `enum[abstract, auto_highlights, author_highlights, mixed]` | 是 | 该论断主要依赖的证据来源 |
| `reference_registry` | `ReferenceRegistry` | 是 | 整次运行共享的引用注册表真值 |
| `reference_registry.registry_version` | `integer` | 是 | 引用注册表结构版本 |
| `reference_registry.source_papers_jsonl` | `string` | 是 | 生成该注册表的原始 papers.jsonl 路径 |
| `reference_registry.count` | `integer` | 是 | 注册表中的论文条目数量 |
| `reference_registry.ordered_paper_ids` | `list[string]` | 是 | 按引用顺序排列的 paper_id 列表 |
| `reference_registry.entries` | `dict[str, ReferenceRegistryEntry]` | 是 | paper_id 到引用条目的映射表 |
| `reference_registry.entries.{key}.paper_id` | `string` | 是 | 论文唯一标识 |
| `reference_registry.entries.{key}.citation_index` | `integer` | 是 | 按注册表顺序分配的引用编号 |
| `reference_registry.entries.{key}.citation_tag_numeric` | `string` | 是 | 数字形式的引用标签，例如 [1] |
| `reference_registry.entries.{key}.citation_tag_id` | `string` | 是 | paper_id 形式的引用标签，例如 [@paper_001] |
| `reference_registry.entries.{key}.reference_entry` | `string` | 是 | 最终参考文献条目文本 |
| `reference_registry.entries.{key}.title` | `string` | 是 | 论文标题 |
| `reference_registry.entries.{key}.metadata` | `ReferenceEntryMetadata` | 是 | 引用条目中保留的论文元数据 |
| `reference_registry.entries.{key}.metadata.year` | `integer` | 否 | 论文年份 |
| `reference_registry.entries.{key}.metadata.venue` | `string` | 否 | 论文发表期刊或会议 |
| `reference_registry.entries.{key}.metadata.doi` | `string` | 否 | 论文 DOI |
| `reference_registry.entries.{key}.metadata.authors` | `string` | 否 | 作者文本 |
| `reference_registry.entries.{key}.metadata.keywords` | `string` | 否 | 关键词文本 |
| `reference_registry.warnings` | `list[string]` | 否 | 构建注册表过程中的告警列表 |
| `highlight_payload` | `HighlightPayload` | 否 | 当前 agent 可见的高亮表征工件 |
| `highlight_payload_meta` | `HighlightPayloadMeta` | 否 | 当前高亮表征工件的附加元数据 |

### 8.2 输出模型 `ReviewEditorOutput`

| 字段路径 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `version` | `integer` | 是 | 输出结构版本号 |
| `topic_id` | `string` | 是 | 当前主题标识 |
| `highlight_strategy` | `HighlightStrategy` | 是 | 本次运行使用的高亮策略 |
| `highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `edited_review_markdown` | `string` | 是 | 编辑后的完整综述 markdown |
| `edit_notes` | `list[string]` | 是 | 本轮编辑所做的表达层修订说明 |

## 9. Auditor

对应 prompt：[auditor.md](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/prompts/auditor.md)
对应 schema 快照：[audit_report.schema.json](C:/Users/10564/Desktop/Multi-Agent-Review-Generation/.worktrees/planner-highlight-boundary/schemas/audit_report.schema.json)

### 9.1 输入模型 `AuditorInput`

| 字段路径 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `topic_id` | `string` | 是 | 当前主题标识 |
| `highlight_strategy` | `HighlightStrategy` | 是 | 本次运行使用的高亮策略 |
| `highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `review_file` | `string` | 是 | 待审计综述文件路径 |
| `review_markdown` | `string` | 是 | 待审计综述 markdown |
| `claim_citation_file` | `string` | 是 | 待审计 claim_citation 文件路径 |
| `claim_citation` | `ClaimCitation` | 是 | 待审计的论断级引用映射 |
| `claim_citation.version` | `integer` | 是 | claim_citation 结构版本 |
| `claim_citation.topic_id` | `string` | 是 | 当前主题标识 |
| `claim_citation.highlight_strategy` | `HighlightStrategy` | 是 | 本次运行使用的高亮策略 |
| `claim_citation.highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `claim_citation.highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `claim_citation.highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `claim_citation.highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `claim_citation.highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `claim_citation.claims` | `list[ClaimCitationClaim]` | 是 | 当前正文中全部论断与证据的映射列表 |
| `claim_citation.claims[].claim_id` | `string` | 是 | 论断唯一标识 |
| `claim_citation.claims[].section_id` | `string` | 是 | 该论断所属章节 |
| `claim_citation.claims[].claim_text` | `string` | 是 | 已写入或即将写入正文的论断文本 |
| `claim_citation.claims[].cited_paper_ids` | `list[string]` | 是 | 支持该论断的论文标识列表 |
| `claim_citation.claims[].evidence_spans` | `list[string]` | 否 | 证据片段定位列表 |
| `claim_citation.claims[].support_level` | `enum[strong, medium, weak, none]` | 否 | 该论断当前的支持强度 |
| `claim_citation.claims[].status` | `enum[supported, weak, unsupported]` | 是 | 该论断的支持状态 |
| `claim_citation.claims[].evidence_source` | `enum[abstract, auto_highlights, author_highlights, mixed]` | 是 | 该论断主要依赖的证据来源 |
| `reference_registry_file` | `string` | 是 | 待审计 reference_registry 文件路径 |
| `reference_registry` | `ReferenceRegistry` | 是 | 整次运行共享的引用注册表真值 |
| `reference_registry.registry_version` | `integer` | 是 | 引用注册表结构版本 |
| `reference_registry.source_papers_jsonl` | `string` | 是 | 生成该注册表的原始 papers.jsonl 路径 |
| `reference_registry.count` | `integer` | 是 | 注册表中的论文条目数量 |
| `reference_registry.ordered_paper_ids` | `list[string]` | 是 | 按引用顺序排列的 paper_id 列表 |
| `reference_registry.entries` | `dict[str, ReferenceRegistryEntry]` | 是 | paper_id 到引用条目的映射表 |
| `reference_registry.entries.{key}.paper_id` | `string` | 是 | 论文唯一标识 |
| `reference_registry.entries.{key}.citation_index` | `integer` | 是 | 按注册表顺序分配的引用编号 |
| `reference_registry.entries.{key}.citation_tag_numeric` | `string` | 是 | 数字形式的引用标签，例如 [1] |
| `reference_registry.entries.{key}.citation_tag_id` | `string` | 是 | paper_id 形式的引用标签，例如 [@paper_001] |
| `reference_registry.entries.{key}.reference_entry` | `string` | 是 | 最终参考文献条目文本 |
| `reference_registry.entries.{key}.title` | `string` | 是 | 论文标题 |
| `reference_registry.entries.{key}.metadata` | `ReferenceEntryMetadata` | 是 | 引用条目中保留的论文元数据 |
| `reference_registry.entries.{key}.metadata.year` | `integer` | 否 | 论文年份 |
| `reference_registry.entries.{key}.metadata.venue` | `string` | 否 | 论文发表期刊或会议 |
| `reference_registry.entries.{key}.metadata.doi` | `string` | 否 | 论文 DOI |
| `reference_registry.entries.{key}.metadata.authors` | `string` | 否 | 作者文本 |
| `reference_registry.entries.{key}.metadata.keywords` | `string` | 否 | 关键词文本 |
| `reference_registry.warnings` | `list[string]` | 否 | 构建注册表过程中的告警列表 |
| `thresholds` | `AuditThresholds` | 是 | 当前审计使用的阈值配置 |
| `thresholds.min_claim_level_citation_coverage` | `number` | 是 | 论断级引用覆盖率下限 |
| `thresholds.max_unsupported_claim_rate` | `number` | 是 | 无支持论断比例上限 |
| `highlight_payload` | `HighlightPayload` | 否 | 当前 agent 可见的高亮表征工件 |
| `highlight_payload_meta` | `HighlightPayloadMeta` | 否 | 当前高亮表征工件的附加元数据 |

### 9.2 输出模型 `AuditorOutput`

| 字段路径 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `ok` | `boolean` | 是 | 当前综述是否通过审计 |
| `review_file` | `string` | 否 | 被审计综述文件路径 |
| `claim_citation_file` | `string` | 否 | 被审计 claim_citation 文件路径 |
| `reference_registry` | `string` | 是 | 被审计 reference_registry 文件路径 |
| `highlight_strategy` | `HighlightStrategy` | 是 | 本次运行使用的高亮策略 |
| `highlight_strategy.strategy_id` | `string` | 是 | 本次高亮策略的唯一标识 |
| `highlight_strategy.representation` | `enum[none, r1, r3, r5]` | 是 | 高亮表征方式 |
| `highlight_strategy.source` | `string` | 是 | 高亮来源 |
| `highlight_strategy.injection_mode` | `enum[none, planner_only, section_writer_only, planner_and_section_writer, all_highlight_consumers]` | 是 | 高亮信息注入到哪些 agent |
| `highlight_strategy.notes` | `string` | 否 | 对当前策略的补充说明 |
| `thresholds` | `AuditThresholds` | 否 | 审计使用的阈值配置 |
| `stats` | `AuditStats` | 是 | 审计核心统计指标 |
| `stats.total_claims` | `integer` | 是 | 审计到的论断总数 |
| `stats.covered_claims` | `integer` | 是 | 被引用覆盖的论断数量 |
| `stats.unsupported_claims` | `integer` | 是 | 判定为无支持的论断数量 |
| `stats.coverage` | `number` | 是 | 论断级引用覆盖率 |
| `stats.unsupported_rate` | `number` | 是 | 无支持论断比例 |
| `stats.unknown_cited_paper_ids` | `integer` | 是 | 引用中未知 paper_id 的数量 |
| `stats.strategy_mismatches` | `integer` | 是 | highlight_strategy 不一致次数 |
| `errors` | `list[AuditIssue]` | 是 | 阻止放行的严重问题列表 |
| `errors[].type` | `string` | 是 | 问题类型标识 |
| `errors[].description` | `string` | 是 | 问题的人类可读描述 |
| `errors[].location` | `object | string` | 否 | 问题定位信息 |
| `errors[].context` | `unknown` | 否 | 补充上下文信息 |
| `warnings` | `list[AuditIssue]` | 是 | 需要关注但不一定阻止放行的问题列表 |
| `warnings[].type` | `string` | 是 | 问题类型标识 |
| `warnings[].description` | `string` | 是 | 问题的人类可读描述 |
| `warnings[].location` | `object | string` | 否 | 问题定位信息 |
| `warnings[].context` | `unknown` | 否 | 补充上下文信息 |
| `details` | `AuditDetails` | 否 | 更细粒度的问题明细 |
