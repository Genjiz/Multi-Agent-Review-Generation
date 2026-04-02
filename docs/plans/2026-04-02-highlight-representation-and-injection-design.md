# Highlight Representation And Injection Design

**背景**

当前项目虽然已经把 `highlight_strategy` 作为实验变量透传到主流程，但 `representation` 与 `injection_mode` 仍主要通过 prompt 分支和策略字段来“软执行”。这会带来两个直接问题：

1. `R1/R3/R5` 对比时，变化的不只是输入表征，还混入了 prompt 内部策略差异。
2. `planner_only` 等注入方式无法做到真正的 agent 级硬门控，因为原始 `highlights` 仍随 `papers` 一起泄漏给多个 agent。

为了支持后续 `3×4` 对比实验，本设计将 `highlights` 的表征方式与注入方式从“prompt 解释的策略字段”提升为“预计算工件 + runtime 硬门控”的显式工程对象。

**目标**

在不推翻当前五 agent 主流程的前提下，为 highlights 相关实验变量建立清晰、可复现、可升级的执行骨架：

1. 将 `R1/R3/R5` 固定为独立的预计算表征工件，而不是由下游 agent 临时解释。
2. 将注入方式固定为 `planner_only / section_writer_only / planner_and_section_writer / all_highlight_consumers` 四种，并由 runtime 严格执行。
3. 将 prompt 从“实验条件承载层”降回“行为承载层”，只负责任务职责与输出约束。
4. 为后续从方案二升级到方案三预留稳定接口，避免这轮实现写成一次性补丁。

**非目标**

本设计当前不处理以下问题：

1. 不将 `auto_highlights` 纳入本轮核心实验变量。
2. 不直接引入批量实验 runner、条件级结果索引和实验平台化执行层。
3. 不在本轮讨论中重构 LangGraph 图式编排。
4. 不在本轮讨论中改变五 agent 主流程的职责边界。

## 方案比较

### 方案一：继续沿用策略字段 + prompt 分支

优点：

1. 改动最小。
2. 短期内最快。

缺点：

1. 实验变量不干净。
2. 无法证明不同条件被系统真实执行。
3. 后续很难做稳定复现与误差分析。

### 方案二：预计算表征 + runtime 硬门控

优点：

1. 能在当前架构上真实执行 `R1/R3/R5 × 3×4`。
2. 改动面可控，不需要一次性平台化重构。
3. 后续可平滑升级到批量实验 runner。

缺点：

1. 仍需要修改合同、runtime 和 prompt。
2. 批量实验组织仍主要依赖手工调度。

### 方案三：围绕实验条件的全量平台化重构

优点：

1. `representation` 与 `injection_mode` 成为系统一级公民。
2. 更适合批量实验、索引与结果管理。

缺点：

1. 当前阶段改动面过大。
2. 在主流程刚跑通的阶段风险过高。

**推荐：先落地方案二，并按可升级到方案三的方式设计。**

---

## Section 1：实验变量冻结

### 1.1 Highlights 来源

当前阶段固定使用 `author_highlights` 作为 highlights 来源。

理由：

1. 可将“作者 highlights vs 自动生成 highlights”的问题与“表征方式/注入方式”的问题解耦。
2. 更适合先建立干净的主实验变量。
3. `auto_highlights` 作为未来研究方向单独展开更合理。

### 1.2 表征方式冻结为 `R1/R3/R5`

#### `R1 = abstract + raw author highlights`

定义：

1. 保留 `abstract`。
2. 保留作者原始 `highlights`，只做稳定化编号，不做额外结构化转换。

定位：

1. 基础基线。
2. 回答“原始 highlights 本身是否有价值”。

#### `R3 = abstract + facet-tagged author highlights`

定义：

1. 保留 `abstract`。
2. 对每条作者 highlight 赋予单一受控标签。

定位：

1. 中等结构化程度。
2. 强调 highlights 的“高密度贡献信号”属性，而不是摘要句法功能。

#### `R5 = abstract + evidence-linked claim cards`

定义：

1. 保留 `abstract`。
2. 将作者 highlights 转换为结构化 claim cards。
3. 每条 claim card 都保留可回指的证据引用 `evidence_refs`。

定位：

1. 高可追溯性候选。
2. 对论断级引用与证据回溯最友好。

### 1.3 所有表征条件均保留 `abstract`

`R1/R3/R5` 三种条件都继续向被注入的 agent 提供 `abstract`。

理由：

1. 否则不同条件比较时会混入“是否保留摘要信息”的额外变量。
2. 本轮要比较的是 highlights 的表征方式，而不是摘要是否存在。
3. `R5` 中的 claim cards 可用摘要做保守消歧和证据补位，但不应引入 `abstract` 与 `highlights` 都没有的新事实。

### 1.4 `R3` / `R5` 共用同一套受控标签

当前冻结的受控标签集为：

1. `research_object`
2. `proposed_idea`
3. `technical_key`
4. `empirical_gain`
5. `practical_value`
6. `limitation`
7. `other`

约束：

1. `R3` 中每条 highlight 只允许一个主标签。
2. `R5` 中 `claim_type` 默认复用同一套标签。
3. `other` 仅作为兜底类，避免把模糊 highlight 强行归错。

### 1.5 受控标签的获得方式

本轮采用“大模型标注 + 固定 rubric + 人工抽检”的设计。

其中：

1. `rubric` 指固定的标签判定规则，而不是由下游 agent 临时决定。
2. `R3` 的 `facet` 由独立表征构建步骤给出。
3. `R5` 的 `claim_text` 与 `claim_type` 同样由独立表征构建步骤给出。

`claim_text` 的约束如下：

1. 可以做规范化、压缩、去重与消歧。
2. 不允许引入 `author_highlights` 与 `abstract` 都没有的新事实。
3. 若无法稳定归类或规范化，应优先保守处理，而不是扩写。

### 1.6 证据引用设计

`R5` 不再将 `evidence_source` 作为核心必填字段，而以 `evidence_refs` 作为主结构。

每条 `evidence_ref` 至少包含：

1. `source`
2. `ref`
3. `text`

示例：

```json
{
  "source": "author_highlights",
  "ref": "author_highlights[1]",
  "text": "Uses cross-modal attention to fuse text and image features."
}
```

说明：

1. `source` 负责说明证据来自 `author_highlights` 还是 `abstract`。
2. `ref` 负责提供稳定锚点，便于校验与追踪。
3. `text` 负责提供可读文本，便于模型与人工理解。
4. 若需要 `evidence_source`，它应作为从 `evidence_refs` 派生的字段，而不是主真值。

### 1.7 注入方式冻结为 `3×4`

当前冻结的四种注入方式如下：

1. `planner_only`
2. `section_writer_only`
3. `planner_and_section_writer`
4. `all_highlight_consumers`

其中 `all_highlight_consumers` 默认解释为：

1. `planner`
2. `comparator`
3. `section_writer`
4. `intro_conclusion_writer`
5. `auditor`

---

## Section 2：预计算工件与运行时注入

### 2.1 预计算表征层独立于五个主 agent

`R1/R3/R5` 不应由 `planner`、`section_writer` 或其他主 agent 临时构建，而应由独立表征构建步骤在实验前单独生成，并冻结落盘。

这一步是方案二能否真正成立的关键。

### 2.2 预计算工件目录

建议放在：

`data/topics/<topic_id>/highlight_representations/`

首轮至少包含：

1. `manifest.json`
2. `r1_author_highlights.json`
3. `r3_author_highlights.json`
4. `r5_author_highlights.json`

### 2.3 `manifest.json`

`manifest.json` 至少记录：

1. `topic_id`
2. `source`
3. `papers_file`
4. `schema_version`
5. `tagset_version`
6. `builder_model`
7. `builder_prompt_version`
8. `built_at`
9. 各表征文件路径

### 2.4 三种表征工件的统一外壳

为了便于 runtime 统一加载，三种工件都采用同一层顶层结构：

```json
{
  "topic_id": "topic_001",
  "source": "author_highlights",
  "representation": "r3",
  "schema_version": "1",
  "papers": []
}
```

### 2.5 `R1` 工件

每篇论文至少包含：

```json
{
  "paper_id": "p1",
  "highlight_units": [
    {
      "highlight_id": "p1_h1",
      "text": "...原始作者 highlight..."
    }
  ]
}
```

### 2.6 `R3` 工件

在 `R1` 基础上增加 `facet`：

```json
{
  "paper_id": "p1",
  "highlight_units": [
    {
      "highlight_id": "p1_h1",
      "text": "...",
      "facet": "technical_key"
    }
  ]
}
```

### 2.7 `R5` 工件

每篇论文至少包含：

```json
{
  "paper_id": "p1",
  "claim_cards": [
    {
      "claim_id": "p1_c1",
      "claim_text": "...保守规范化后的 claim...",
      "claim_type": "technical_key",
      "evidence_refs": [
        {
          "source": "author_highlights",
          "ref": "author_highlights[1]",
          "text": "...原始 highlight 文本..."
        },
        {
          "source": "abstract",
          "ref": "abstract.sentences[3]",
          "text": "...对应摘要句子..."
        }
      ]
    }
  ]
}
```

### 2.8 `papers` 与 `highlight_payload` 分离

为了让注入方式成为真正的硬门控，所有 agent 默认收到的基础论文视图不再包含原始 highlights。

`papers` 中只保留：

1. `paper_id`
2. `title`
3. `abstract`
4. `metadata`
5. `reference_entry`

所有与 highlights 相关的信息一律通过单独的 `highlight_payload` 传递。

### 2.9 runtime 注入硬门控

runtime 根据 `injection_mode` 编译出 agent 可见性矩阵：

1. `planner_only`：仅 `planner` 可见 `highlight_payload`
2. `section_writer_only`：仅 `section_writer` 可见 `highlight_payload`
3. `planner_and_section_writer`：两者均可见
4. `all_highlight_consumers`：五个 agent 都可见

注入应由 shared runtime 集中控制，而不是由 prompt 约束或 agent 自行推断。

### 2.10 prompt 去策略化

改造后的 prompt 只负责：

1. 该 agent 的任务职责
2. 输出结构要求
3. 使用证据时的行为约束

明确删除：

1. `if representation = ...`
2. `if injection_mode = ...`
3. 其他解释实验条件的 prompt 内部分支

必要时，prompt 最多保留一句弱说明：

“若输入中提供 `highlight_payload`，可将其作为辅助规划/证据/审查信号使用。”

---

## Section 3：合同、文件与测试改造范围

### 3.1 合同层增量改造

建议在 `review_pipeline/agent_contracts/common.py` 中新增：

1. `HighlightFacet`
2. `HighlightEvidenceRef`
3. `R1HighlightUnit`
4. `R3HighlightUnit`
5. `R5ClaimCard`
6. `HighlightPayloadMeta`
7. `HighlightPayload`
8. `AgentPaperContext`

### 3.2 `HighlightStrategy` 改造

当前建议改为：

1. `representation: r1 | r3 | r5`
2. `source: author_highlights`
3. `injection_mode: planner_only | section_writer_only | planner_and_section_writer | all_highlight_consumers`
4. 可选保留 `strategy_id`

当前仅对 `planner` 生效的 `planner_view` 不再作为决定注入的核心字段，应删除或显著弱化。

### 3.3 agent 输入合同改造

五个 agent 的输入合同统一新增：

1. `highlight_payload: HighlightPayload | None`
2. `highlight_payload_meta: HighlightPayloadMeta | None`

同时，`papers` 改为传递不含 highlights 的 `AgentPaperContext` 列表。

### 3.4 新增表征模块

建议新增：

`review_pipeline/highlight_representation/`

至少包含：

1. `models.py`
2. `builder.py`
3. `loader.py`
4. `policy.py`

职责：

1. `builder.py` 负责生成与落盘 `R1/R3/R5`
2. `loader.py` 负责按配置加载对应工件
3. `policy.py` 负责把 `injection_mode` 编译成 agent 可见性矩阵

### 3.5 独立 CLI

建议新增：

`scripts/build_highlight_representation.py`

职责：

1. 单独预计算并冻结 `R1/R3/R5` 工件
2. 与五个主 agent 运行解耦

### 3.6 runtime 改造

重点修改：

`review_pipeline/agents/runtime.py`

需要新增三类逻辑：

1. 生成不含 highlights 的基础 `papers`
2. 加载选定 `representation` 对应的预计算工件
3. 按 `injection_mode` 对不同 agent 组装或隐藏 `highlight_payload`

### 3.7 prompt 改造范围

至少需要修改：

1. `prompts/planner.md`
2. `prompts/comparator.md`
3. `prompts/section_writer.md`
4. `prompts/intro_conclusion_writer.md`
5. `prompts/auditor.md`

原则：

1. 删除按 `representation / injection_mode` 分支指导行为的内容
2. 保留任务说明、输出约束和证据使用规则

### 3.8 测试策略

测试应分四层补齐：

1. 表征构建测试：`R1/R3/R5` 工件结构是否正确
2. 注入门控测试：四种 `injection_mode` 下各 agent 是否真正看见/看不见 `highlight_payload`
3. 合同测试：新增共享模型与输入合同能否通过校验
4. 端到端 mock 测试：至少覆盖一个 `R1` 条件和一个 `R5` 条件

其中：

1. 非大模型部分必须执行 TDD。
2. `R3/R5` 的 LLM 构建步骤至少要有 prompt 组装、输出解析与 golden fixture 回放测试。

### 3.9 文档同步策略

设计阶段先写本设计文档。

代码落地后再同步更新：

1. `README.md`
2. `docs/architecture/current-system-architecture.md`
3. `docs/plans/07-target-multi-agent-implementation-spec.md`
4. 如合同变化，重新导出 `docs/architecture/agent-io-contracts.md`

---

## Section 4：执行顺序与落地策略

### 4.1 文档先行

先落两类文档：

1. 本设计文档
2. 目标规范文档中已经确认的目标态变更

当前实现态文档与 README 等待代码落地后再更新。

### 4.2 先实现纯代码骨架，并严格 TDD

优先实现：

1. 新的 `HighlightStrategy` 枚举
2. `AgentPaperContext`
3. `HighlightPayload` 相关共享模型
4. 注入可见性策略编译
5. `R1/R3/R5` 工件 JSON 结构
6. `evidence_refs` 结构化逻辑

这些都属于非大模型逻辑，必须先写失败测试再写实现。

### 4.3 再做表征构建器

建议顺序：

1. 先做 `R1`
2. 再做 `R3`
3. 最后做 `R5`

理由：

1. `R1` 不依赖真实大模型，是最稳的基线。
2. `R3/R5` 涉及 LLM 标注与结构化，应在骨架稳定后再接入。

### 4.4 再改 runtime 硬门控

当表征工件已经稳定后，再修改 runtime：

1. 所有 agent 默认只拿到基础 `papers`
2. 按 `representation` 加载对应工件
3. 按 `injection_mode` 注入或隐藏 `highlight_payload`

### 4.5 再改 agent 合同与 prompt

按以下顺序改：

1. 先改合同模型
2. 再改 runtime 请求构造
3. 再改 prompt
4. 最后跑 mock 端到端验证

### 4.6 端到端验证顺序

至少覆盖以下条件：

1. `R1 + planner_only`
2. `R3 + section_writer_only`
3. `R5 + planner_and_section_writer`
4. `R1` 或 `R5 + all_highlight_consumers`

先跑 mock，再做小样本真实模型试跑。

### 4.7 文档与仓库清理

代码落地后再补：

1. `README.md`
2. `docs/architecture/current-system-architecture.md`
3. `docs/architecture/agent-io-contracts.md`
4. `.gitignore`

### 4.8 方案二到方案三的升级路径

本设计要求方案二从一开始就满足以下可升级条件：

1. 表征工件独立落盘
2. 注入门控集中在 runtime
3. 合同字段使用中性命名
4. prompt 去策略化
5. 每次 run 记录 `representation / injection_mode / source / artifact` 元信息

这样后续若升级到方案三，只需继续补：

1. 批量实验 runner
2. 条件级结果索引
3. 更清晰的 run 目录组织

而不需要推翻本轮落地的表征工件、注入门控、合同与 prompt 改造。
