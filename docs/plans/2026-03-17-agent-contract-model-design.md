# Agent Contract Model 统一设计说明

## 0. 文档定位

本文档定义项目下一阶段的 agent 输入输出契约收口方案，目标是把当前分散在：

1. `prompts/*.md`
2. `schemas/*.schema.json`
3. Python 编排代码
4. `docs/architecture/agent-io-contracts.md`

中的结构定义与字段语义，收敛为一套统一的工程表达。

本文档回答的问题是：

1. agent 输入输出结构的唯一主真值应该放在哪里？
2. prompt、schema、Python、说明文档四者应如何重新分工？
3. 如何在不强依赖 `LangChain JsonOutputParser` 或 `with_structured_output` 的前提下，既提升模型理解，又降低工程漂移？
4. 应如何从当前实现迁移到新结构？

本文档是**设计说明**，不是当前实现快照。当前真实实现仍以：

- `review_pipeline/orchestrator.py`
- `review_pipeline/llm/adapter.py`
- `prompts/*.md`
- `schemas/*.schema.json`
- `docs/architecture/current-system-architecture.md`

为准。

---

## 1. 现状问题

当前项目中，agent 输入输出契约实际由四层共同定义：

1. prompt 中的“输入契约”与“输出 JSON 模板”
2. `schemas/*.schema.json` 中的结构约束
3. Python 代码中的 payload 组装与字段消费方式
4. 面向人的解释文档

这种做法的主要问题有：

1. 同一字段被多处重复定义，容易漂移。
2. prompt 模板更偏“长什么样”，对字段语义说明不够强。
3. schema 能校验结构，但不能自然承载“字段在系统中的作用”。
4. 人在阅读代码时，需要跨多个文件才能理解某个字段的真实职责。
5. 当前 `agent-io-contracts.md` 虽然能补理解，但本质上仍是额外维护的一份真值副本。

一句话概括：

`当前系统缺少一套既能服务模型、又能服务代码、还能服务维护者的单一契约真值。`

---

## 2. 设计目标

本设计的目标如下：

1. 将 agent 输入输出结构的唯一主真值收口到 Python 合同模型。
2. 让每个字段同时具备：
   - 类型定义
   - 必填/可选约束
   - 字段语义说明
3. prompt 降为“行为说明层”，不再承担主要结构真值职责。
4. schema 降为“派生物或兼容物”，不再作为主要人工维护入口。
5. 让模型在调用时能拿到结构化格式说明与字段语义说明。
6. 让人阅读 Python 合同模型时，就能直接理解 agent I/O 结构。
7. 为后续接入 `LangGraph`、更严格结构化输出、自动文档生成保留空间。

### 2026-03-22 修订决策

经过进一步讨论，当前推荐设计调整如下：

1. `PlannerOutput` 不再包含 `claim_slots`。
2. `CoveragePlanItem` 不再包含 `comparison_dimensions`。
3. `Planner` 只负责：
   - `sections`
   - `coverage_plan`
   - `constraints`
4. `Comparator` 负责最终比较维度与比较性论断组织，因此：
   - `ComparatorOutput.dimensions` 保留为最终比较维度真值
   - `ComparisonMatrixItem` 不再使用 `source_claim_ids`
   - `ComparisonMatrixItem` 与 `ClaimBankItem` 通过 `section_id` 绑定到对应章节
5. 本文后续如仍出现旧的 `claim_slots / source_claim_ids / coverage_plan.comparison_dimensions` 表述，应以本修订决策为准。

---

## 3. 非目标

本设计明确不追求以下事项：

1. 不要求本轮立即切换到 `LangChain JsonOutputParser`。
2. 不要求本轮立即切换到 `with_structured_output`。
3. 不要求本轮立即删除所有现有 schema 文件。
4. 不要求本轮同时完成 `LangGraph` 图编排改造。
5. 不要求把所有 agent 一次性迁移完成。

本设计的重点是：

`先收口契约表达，再逐步替换当前“prompt + schema + 文档并行定义”的做法。`

---

## 4. 核心决策

## 4.1 单一真值位置

后续 agent 输入输出结构的唯一主真值，统一定义在 Python 合同模型中。

推荐技术形态：

1. 使用 `Pydantic BaseModel` 定义输入输出结构。
2. 使用 `Field(description=...)` 为每个关键字段补充明确语义说明。
3. 在需要时从同一套模型导出：
   - 提供给模型的格式说明
   - JSON Schema
   - 面向人的字段文档

## 4.2 三层分工

统一收口后的三层分工如下：

### A. 行为说明层：`prompts/*.md`

prompt 只负责描述：

1. 你是谁
2. 你的任务目标是什么
3. 该遵守哪些行为规则
4. 哪些内容不能做
5. 面向 `representation / injection_mode / planner_view` 的策略逻辑

prompt 不再承担主要结构真值职责。

### B. 契约真值层：`review_pipeline/agent_contracts/*.py`

Python 合同模型负责描述：

1. 输入结构
2. 输出结构
3. 字段类型
4. 必填/可选约束
5. 字段语义
6. 结构版本化

这是今后 agent I/O 的唯一主真值。

### C. 兼容与派生层：`schemas/*.schema.json`

schema 文件后续不再作为主要人工维护入口，而改为：

1. 由 Python 合同模型导出
2. 或者至少以 Python 合同模型为主进行同步

它的主要用途保留为：

1. 兼容现有运行时校验链
2. 为调试与外部检查保留 JSON Schema 形式

---

## 5. 目标目录结构

建议在 `review_pipeline/` 下新增一层合同模型目录：

```text
review_pipeline/
  agent_contracts/
    __init__.py
    common.py
    planner.py
    comparator.py
    section_writer.py
    intro_conclusion_writer.py
    auditor.py
    schema_export.py
    format_instructions.py
```

各文件职责建议如下：

1. `common.py`
   放通用模型，如 `HighlightStrategy`、`PaperRecord`、共用基类。
2. `planner.py`
   放 `PlannerInput`、`PlannerOutput` 与子模型。
3. 其余 agent 文件
   分别定义各自的输入输出合同模型。
4. `schema_export.py`
   从合同模型导出 JSON Schema。
5. `format_instructions.py`
   从合同模型生成可注入 prompt 的格式说明文本。

---

## 6. 调用链重构方向

统一收口后，agent 调用链建议变成：

1. `orchestrator` 用 Python 合同模型组装输入对象。
2. 调用前，将输入对象序列化为稳定 JSON。
3. `adapter` 基于输出合同模型生成格式说明文本。
4. 最终请求由三部分组成：
   - 行为 prompt
   - 输出合同模型生成的格式说明
   - 运行时输入 JSON
5. 模型输出后，先解析为 Python 合同模型实例。
6. 如仍保留现有 schema 校验，则再走一层兼容校验。

一句话概括：

`模型看到的输出说明，应来自 Python 合同模型，而不是手写模板。`

---

## 7. 对 prompt 的影响

迁移后，每个 prompt 的结构部分应显著收缩。

### 当前 prompt 的问题

以 `planner.md` 为例，当前 prompt 同时承担：

1. 角色说明
2. 输入契约说明
3. 策略逻辑说明
4. 输出 JSON 模板

这样会导致：

1. 模板和 schema 重复
2. 字段语义仍不够精确
3. 每次改字段都要同时改 prompt、schema、文档

### 迁移后的 prompt

迁移后，prompt 只保留：

1. agent 角色
2. 任务目标
3. 行为规则
4. 机制策略逻辑
5. 若干特别容易误解的语义提醒

不再手写完整输出 JSON 模板，或仅保留极简概览。

---

## 8. 对 schema 的影响

JSON Schema 仍建议保留，但角色发生变化。

### 当前角色

当前 schema 是手工维护的结构约束文件。

### 目标角色

目标上，schema 应成为：

1. 从 Python 合同模型导出的派生物
2. 或至少是严格从属的兼容表示

这样可以避免：

1. Python 合同模型改了，但 schema 忘记改
2. prompt 模板改了，但 schema 与代码没有同步

---

## 9. 对 `agent-io-contracts.md` 的影响

在本设计落地后，`docs/architecture/agent-io-contracts.md` 不再作为长期手写维护的主文档，而改为从 Python 合同模型自动导出的文档快照。

最终决定如下：

1. 保留 `docs/architecture/agent-io-contracts.md` 作为面向人的集中阅读入口。
2. 新增 `review_pipeline/agent_contracts/doc_export.py`，由它根据共享对象与 agent 绑定表生成 Markdown。
3. 当 `review_pipeline/agent_contracts/*.py`、绑定表或文档渲染规则变化时，重新导出该文档。

因此，`agent-io-contracts.md` 仍然保留，但其角色已经从“手工维护的第四份真值”变成“由合同模型派生的文档快照”。

---

## 10. 各 agent 合同模型草案

本节先给出 5 个 agent 的合同模型草案，用于统一后续实现时的字段边界。

设计原则如下：

1. 先以当前主流程实际使用的输入输出结构为基础。
2. 对明显带有过渡实现色彩的字段归属，明确标注“迁移期保留”。
3. 对跨 agent 共享的结构，优先抽到通用合同模型中。

## 10.1 通用合同模型

建议先在 `common.py` 中定义以下通用模型：

1. `HighlightStrategy`
2. `PaperRecord`
3. `PlannerConstraints`
4. `ReferenceRegistryEntry`
5. `ReferenceRegistry`
6. `ClaimCitationClaim`
7. `ClaimCitation`

### `HighlightStrategy`

最小字段建议：

1. `strategy_id`
2. `representation`
3. `source`
4. `injection_mode`
5. `planner_view`
6. `notes`

关键语义要求：

1. `representation` 描述高亮信息采用何种表征方式。
2. `injection_mode` 描述高亮信息注入到哪些 agent。
3. `planner_view` 只描述 `planner` 如何组合使用 `abstract` 与 `highlights`。

### `PaperRecord`

最小字段建议：

1. `paper_id`
2. `title`
3. `abstract`
4. `auto_highlights`
5. `author_highlights`
6. `metadata`
7. `reference_entry`

关键语义要求：

1. 该模型表示“原始论文记录”。
2. 它承载的是主题语料，不是任一 agent 的输出。

### `ReferenceRegistryEntry` / `ReferenceRegistry`

最小字段建议：

1. `paper_id`
2. `citation_index`
3. `citation_tag_numeric`
4. `citation_tag_id`
5. `reference_entry`

关键语义要求：

1. `ReferenceRegistry` 是引用注册表真值，不是某个 agent 的主观推断结果。
2. 后续 `section_writer`、`intro_conclusion_writer`、`auditor` 都依赖它。

### `ClaimCitationClaim` / `ClaimCitation`

最小字段建议：

1. `claim_id`
2. `section_id`
3. `claim_text`
4. `cited_paper_ids`
5. `evidence_spans`
6. `support_level`
7. `status`
8. `evidence_source`

关键语义要求：

1. `ClaimCitationClaim` 表示“已经写入或即将写入正文的论断与其证据映射”。
2. 它与 `ClaimSlot` 不是同一层次：
   - `ClaimSlot` 是规划阶段的论断槽位
   - `ClaimCitationClaim` 是更接近最终文本的证据映射对象

## 10.2 `Planner`

第一轮建议在 `planner` 上试点，原因如下：

1. `planner` 是整个流程的起点，最适合验证契约收口是否可行。
2. `planner` 输出中包含：
   - `sections`
   - `coverage_plan`
   - `claim_slots`
   这些字段都很适合通过 `Field(description=...)` 明确语义。
3. `claim_slots` 正是当前最容易被模型误解的字段之一，适合拿来验证新方案的价值。

建议的 `planner` 合同模型最小集合：

1. `PlannerInput`
2. `SubsectionPlan`
3. `SectionPlan`
4. `CoveragePlanItem`
5. `ClaimSlot`
6. `PlannerOutput`

### `PlannerInput`

最小字段建议：

1. `topic_id`
2. `highlight_strategy`
3. `papers`
4. `constraints`

### `PlannerOutput`

最小字段建议：

1. `version`
2. `topic_id`
3. `generated_at_utc`
4. `highlight_strategy`
5. `sections`
6. `coverage_plan`
7. `claim_slots`
8. `constraints`

关键要求：

1. `ClaimSlot.description` 必须明确说明：
   - 它表示规划阶段的论断意图
   - 不是最终成文句子
2. `coverage_plan` 必须明确说明：
   - 它是章节覆盖计划
   - 不是最终硬性唯一证据来源
3. `sections` 必须明确说明：
   - 它是结构规划
   - 不是正文内容

## 10.3 `Comparator`

建议的 `comparator` 合同模型最小集合：

1. `ComparatorInput`
2. `ComparisonMatrixItem`
3. `ClaimBankItem`
4. `EvidenceBankItem`
5. `ComparatorOutput`

### `ComparatorInput`

最小字段建议：

1. `topic_id`
2. `highlight_strategy`
3. `planner_outline`
4. `papers`
5. `claim_bank_seed`

关键语义要求：

1. `planner_outline` 表示 `planner` 的完整结构化输出，而不是仅仅某个字段子集。
2. `claim_bank_seed` 是可选的比较性论断种子，不是必需输入。

### `ComparisonMatrixItem`

最小字段建议：

1. `item_id`
2. `normalized_statement`
3. `dimension_values`
4. `supporting_paper_ids`
5. `source_claim_ids`
6. `evidence_spans`
7. `confidence`

关键语义要求：

1. `normalized_statement` 是标准化后的可比较陈述，不是最终正文句子。
2. `source_claim_ids` 应明确表示：
   - 这些比较条目来源于哪些 `ClaimSlot`
   - 它是从规划槽位到比较矩阵的映射桥梁

### `ClaimBankItem`

最小字段建议：

1. `claim_id`
2. `claim_text`
3. `source_paper_ids`

关键语义要求：

1. `claim_bank` 是可复用论断候选池。
2. 它不是最终 `claim_citation`。

### `EvidenceBankItem`

最小字段建议：

1. `evidence_id`
2. `paper_id`
3. `span`
4. `text`

关键语义要求：

1. `evidence_bank` 是显式整理过的证据片段库。
2. 它既服务比较矩阵，也服务后续章节写作与引用映射。

### `ComparatorOutput`

最小字段建议：

1. `version`
2. `topic_id`
3. `generated_at_utc`
4. `highlight_strategy`
5. `dimensions`
6. `items`
7. `claim_bank`
8. `evidence_bank`

## 10.4 `Section Writer`

建议的 `section_writer` 合同模型最小集合：

1. `SectionWriterInput`
2. `SectionDraft`
3. `SectionWriterOutput`

### `SectionWriterInput`

最小字段建议：

1. `topic_id`
2. `highlight_strategy`
3. `planner_outline`
4. `comparison_matrix`
5. `reference_registry`
6. `papers`

关键语义要求：

1. 当前迁移第一阶段应以现有实现态为准，保留 `comparison_matrix` 作为整体输入对象。
2. 即使目标规范未来希望更早由 `Comparator` 形成 `claim_citation`，第一阶段也不在此处同步改变字段归属。

### `SectionDraft`

最小字段建议：

1. `section_id`
2. `title`
3. `markdown`
4. `used_paper_ids`

关键语义要求：

1. `markdown` 是章节正文草稿。
2. `used_paper_ids` 是该章节实际使用到的论文集合，而不是规划阶段建议集合。

### `SectionWriterOutput`

最小字段建议：

1. `version`
2. `topic_id`
3. `highlight_strategy`
4. `section_drafts`
5. `claim_citation`

关键语义要求：

1. 在当前迁移阶段，`claim_citation` 继续作为 `SectionWriterOutput` 的嵌套子对象。
2. 这属于“迁移期保留的当前实现语义”，不代表最终目标态不能调整字段归属。

## 10.5 `Intro / Conclusion Writer`

建议的 `intro_conclusion_writer` 合同模型最小集合：

1. `IntroConclusionWriterInput`
2. `IntroConclusionWriterOutput`

### `IntroConclusionWriterInput`

最小字段建议：

1. `topic_id`
2. `highlight_strategy`
3. `planner_outline`
4. `section_drafts`
5. `claim_citation`
6. `reference_registry`

### `IntroConclusionWriterOutput`

最小字段建议：

1. `version`
2. `topic_id`
3. `highlight_strategy`
4. `intro_markdown`
5. `conclusion_markdown`
6. `future_directions`
7. `review_markdown`
8. `used_paper_ids`

关键语义要求：

1. `intro_markdown` 与 `conclusion_markdown` 是局部输出。
2. `review_markdown` 是组装后的完整综述草稿。
3. `future_directions` 是结构化列表，不等于结论正文中的全文段落。

## 10.6 `Auditor`

建议的 `auditor` 合同模型最小集合：

1. `AuditThresholds`
2. `AuditStats`
3. `AuditDetails`
4. `AuditorInput`
5. `AuditorOutput`

### `AuditorInput`

最小字段建议：

1. `topic_id`
2. `highlight_strategy`
3. `review_file`
4. `review_markdown`
5. `claim_citation_file`
6. `claim_citation`
7. `reference_registry_file`
8. `reference_registry`
9. `thresholds`

关键语义要求：

1. `review_file` 与 `review_markdown` 允许同时存在。
2. `claim_citation_file` 与 `reference_registry_file` 是产物路径级输入，不是字段内容本身。

### `AuditStats`

最小字段建议：

1. `total_claims`
2. `covered_claims`
3. `unsupported_claims`
4. `coverage`
5. `unsupported_rate`
6. `unknown_cited_paper_ids`
7. `strategy_mismatches`

关键语义要求：

1. `coverage` 是论断级引用覆盖率。
2. `unsupported_rate` 是无支撑论断比例。

### `AuditDetails`

最小字段建议：

1. `unknown_in_text_ids`
2. `missing_registry_for_claim_ids`
3. `claim_ids_missing_in_text`
4. `strategy_mismatches`

关键语义要求：

1. `details` 是细粒度问题明细，不等于聚合统计。
2. 它应优先服务误差分析与后续局部修订。

### `AuditorOutput`

最小字段建议：

1. `ok`
2. `review_file`
3. `claim_citation_file`
4. `reference_registry`
5. `highlight_strategy`
6. `thresholds`
7. `stats`
8. `errors`
9. `warnings`
10. `details`

---

## 11. 跨 agent 字段边界

为了避免各 agent 合同模型彼此独立、后面再靠补丁对齐，建议提前固定以下跨阶段边界：

## 11.1 共享对象总览

本节优先统一 5 个跨 agent 共享对象的边界：

1. `highlight_strategy`
2. `reference_registry`
3. `claim_slots`
4. `comparison_matrix`
5. `claim_citation`

对每个共享对象，都需要先明确：

1. 谁生产它
2. 谁消费它
3. 它处在哪个语义层次
4. 当前实现里是否属于过渡归属
5. 第一阶段是整体透传还是拆字段透传

### 11.1.1 `highlight_strategy`

建议边界如下：

1. 生产者：
   - 运行配置 `run.yaml`
   - 更具体地说，是 `experiment.highlight_strategy`
2. 消费者：
   - `planner`
   - `comparator`
   - `section_writer`
   - `intro_conclusion_writer`
   - `auditor`
3. 语义层次：
   - 全局实验变量
   - 不是某个 agent 的局部中间产物
4. 当前/目标归属：
   - 当前实现与目标态都应把它视为跨阶段透传的顶层上下文对象
5. 第一阶段处理方式：
   - 作为共享通用模型放入 `common.py`
   - 所有输入输出模型都直接复用同一 `HighlightStrategy`

统一规则：

1. `highlight_strategy` 不应在任一 agent 内被改写。
2. 它应作为“上下文真值”透传，而不是每个 agent 各自产生一份变体。
3. `planner_view` 属于 `highlight_strategy` 的一部分，但只对 `planner` 的行为逻辑直接生效。

### 11.1.2 `reference_registry`

建议边界如下：

1. 生产者：
   - `review_pipeline.data.reference_registry.build_registry(...)`
   - 它不是由任何 LLM agent 生成
2. 消费者：
   - `section_writer`
   - `intro_conclusion_writer`
   - `auditor`
   - 独立校验模块
3. 语义层次：
   - 引用注册表真值
   - 不是推理结果，而是确定性派生数据
4. 当前/目标归属：
   - 当前实现与目标态都应保持“非 agent 真值表”的归属
5. 第一阶段处理方式：
   - 作为共享通用模型放入 `common.py`
   - 在输入模型中整体透传，而不是拆成零散字段

统一规则：

1. `reference_registry` 不应被任何 agent 修改。
2. 它应作为引用合法性和文末参考文献映射的唯一真值。
3. 路径级输入与内容级输入要区分：
   - `reference_registry_file` 是路径
   - `reference_registry` 是结构化内容

### 11.1.3 `claim_slots`

建议边界如下：

1. 生产者：
   - `planner`
2. 消费者：
   - `comparator`
   - 视实现阶段而定，必要时 `section_writer` 可间接依赖其映射结果
3. 语义层次：
   - 规划阶段的论断槽位
   - 不是最终 claim 文本，也不是最终证据映射
4. 当前/目标归属：
   - 当前与目标都适合保留在 `planner` 侧
5. 第一阶段处理方式：
   - 仍保留在 `planner_outline` 中
   - 但在合同模型层明确为独立子结构 `ClaimSlot`

统一规则：

1. `claim_slots` 的核心职责是定义“后续需要被证据支持的论断位”。
2. `claim_slots` 不应被误解为最终 `claim_citation`。
3. `ClaimSlot.description` 必须显式说明：
   - 它描述论断意图
   - 不是最终正文句子

### 11.1.4 `comparison_matrix`

建议边界如下：

1. 生产者：
   - `comparator`
2. 消费者：
   - `section_writer`
   - 必要时后续也可服务 `intro_conclusion_writer`
3. 语义层次：
   - 跨论文比较结果层
   - 介于规划层和写作层之间
4. 当前/目标归属：
   - 当前与目标都适合保留在 `comparator` 侧
5. 第一阶段处理方式：
   - 整体透传为 `comparison_matrix`
   - 暂不在编排层拆成 `items / claim_bank / evidence_bank` 多个独立输入

统一规则：

1. `comparison_matrix` 不是最终正文。
2. `normalized_statement` 是标准化比较陈述，不是最终成文句子。
3. `items / claim_bank / evidence_bank` 在合同模型中应是 `ComparatorOutput` 的稳定子结构。

### 11.1.5 `claim_citation`

建议边界如下：

1. 生产者：
   - 第一阶段实现：`section_writer`
   - 目标规范方向：后续可前移到 `comparator`
2. 消费者：
   - `intro_conclusion_writer`
   - `auditor`
   - 独立校验模块
3. 语义层次：
   - 论断到证据的结构化映射
   - 比 `claim_slots` 更接近最终正文
4. 当前/目标归属：
   - 当前实现归属在 `section_writer`
   - 目标态允许后续重构归属，但第一阶段合同模型要先兼容当前实现
5. 第一阶段处理方式：
   - 作为共享通用模型放入 `common.py`
   - 在 `SectionWriterOutput` 中先保留嵌套归属

统一规则：

1. `claim_citation` 与 `claim_slots` 必须严格区分层次。
2. `claim_citation` 是审计与校验的直接输入。
3. 即使后续生产者变化，其字段语义也不应变化。

### 11.1.6 关于 `planner_outline`

虽然这次优先统一的是上面 5 个共享对象，但当前实现还存在一个重要的“包装对象”：

1. `planner_outline`

它本质上是：

1. `sections`
2. `coverage_plan`
3. `claim_slots`
4. `constraints`

的组合包装。

第一阶段实现建议：

1. 编排层仍可整体传递 `planner_outline`
2. 但合同模型层必须把其内部子结构拆清楚
3. 避免后续一直把它当作“不透明大对象”使用

## 11.2 固定映射边

在共享对象边界统一后，再固定以下关键映射关系：

### 11.2.1 `ClaimSlot` -> `ComparisonMatrixItem.source_claim_ids`

这条边界表示：

1. `planner` 先定义“论断槽位预算”
2. `comparator` 再把比较条目映射回这些槽位

这能显式表达“规划意图”与“比较结果”的关系。

### 11.2.2 `ComparisonMatrixItem / ClaimBankItem / EvidenceBankItem` -> `SectionWriterInput`

这条边界表示：

1. `section_writer` 不应只拿自由文本证据写作
2. 它应基于结构化比较结果进行章节生成

第一阶段可以继续传入 `comparison_matrix` 整体对象；后续如果需要更强边界，再细化为显式子对象输入。

### 11.2.3 `ClaimCitation` -> `IntroConclusionWriterInput`

这条边界表示：

1. 引言和结论的全局叙事不能脱离正文已存在的论断-证据映射
2. `intro_conclusion_writer` 不应随意新增无法映射的全局论断

### 11.2.4 `ClaimCitation / ReferenceRegistry` -> `AuditorInput`

这条边界表示：

1. 审计不是只看最终正文是否可读
2. 审计必须显式依赖结构化论断映射和引用注册表真值

---

## 12. `planner` 作为第一阶段实现试点

虽然本节已经补齐了 5 个 agent 的草案，但第一轮实现仍建议只在 `planner` 上试点，原因如下：

1. 它是整个流程的起点，最适合验证契约收口是否可行。
2. 它包含最容易被误解的字段，如 `claim_slots`。
3. 它的输入输出规模适中，最适合先打通“合同模型 -> 格式说明 -> 输出解析 -> 兼容 schema”的完整链路。

后续实现顺序建议仍保持：

1. `planner`
2. `comparator`
3. `section_writer`
4. `intro_conclusion_writer`
5. `auditor`

---

## 13. `representation` 与输入表征的关系

当前实现中，`representation` 主要还是策略字段，而不是已经落实为不同输入结构的独立预处理层。

目标上更合理的方向是：

1. `representation` 不只是一个标签
2. 不同 `representation` 应逐步对应不同的高亮输入表征
3. Python 合同模型应能承载这种差异

因此，本设计建议：

1. 短期先把 `representation` 收口进 `HighlightStrategy`
2. 中期根据实验需要，引入更明确的高亮载荷结构
3. 后续再决定是否为 R1 / R3 / R5 定义显式的输入子模型

也就是说：

`本设计允许先统一契约表达，再逐步把不同表征落实为不同输入对象。`

---

## 14. 迁移策略

建议按以下顺序迁移：

### 阶段 A：`planner` 试点

1. 新增 `review_pipeline/agent_contracts/common.py`
2. 新增 `review_pipeline/agent_contracts/planner.py`
3. 在调用 `planner` 时引入输入输出合同模型
4. 从 `PlannerOutput` 生成格式说明文本
5. 保留现有 `outline.schema.json`，但改为兼容层

### 阶段 B：扩展到其余 agent

1. `comparator`
2. `section_writer`
3. `intro_conclusion_writer`
4. `auditor`

阶段 B 的具体要求：

1. 优先复用 `common.py` 中的共享模型。
2. 不重复定义 `HighlightStrategy`、`ClaimCitation`、`ReferenceRegistry` 等共用结构。
3. 在每扩展一个 agent 时，同时核对跨 agent 字段边界是否保持一致。

### 阶段 C：收口兼容层

1. 让 `schemas/*.json` 由合同模型导出或同步生成
2. 缩减 prompt 中的手写 JSON 模板
3. 实现 `agent-io-contracts.md` 的自动导出

---

## 15. 风险与权衡

### 风险 1：迁移期双轨并存

在过渡阶段，旧的 schema 和新的合同模型可能同时存在。

应对：

1. 明确 Python 合同模型是主真值。
2. schema 只作为兼容层。

### 风险 2：prompt 变短后，模型行为约束不够

如果 prompt 收缩过度，模型可能只理解结构，不理解任务目标。

应对：

1. 保留行为规则层。
2. 不把 prompt 简化成只剩字段说明。

### 风险 3：过早绑定特定框架

如果直接深度绑定 `JsonOutputParser` 或 `with_structured_output`，后续调整空间会变小。

应对：

1. 先定义合同模型。
2. 具体解析器作为可替换实现，而不是核心设计前提。

### 风险 4：先设计了 5 个 agent，但实现阶段仍可能暴露边界收口问题

这是正常现象，因为当前实现中部分字段归属本身带有过渡色彩。

应对：

1. 先把“当前实现态合同模型”收口好。
2. 把“目标态字段归属变化”单独作为后续重构议题处理。

---

## 16. 文档维护影响

如果本设计被接受并进入实现，后续应更新：

1. `docs/plans/07-target-multi-agent-implementation-spec.md`
2. `docs/architecture/current-system-architecture.md`
3. `README.md`
4. `AGENTS.md`

同时，应重新评估：

1. `docs/architecture/agent-io-contracts.md` 是否需要继续保留人工补充段落
2. `schemas/*.schema.json` 的维护方式

在实现真正落地前，不应把这些文档直接改成“已落地”口径；落地后则应同步切换到“自动导出快照”表述。

---

## 17. 设计结论

本设计的核心结论是：

`后续 agent 输入输出结构应统一收口到 Python 合同模型；prompt 降为行为说明层，schema 降为派生物或兼容物。`

这条路径既能：

1. 减少字段定义漂移
2. 提升模型对字段语义的理解
3. 提高代码可读性与可维护性
4. 为后续图编排与更严格结构化输出打基础

并且不要求当前就绑定特定的 LangChain 结构化输出实现。
