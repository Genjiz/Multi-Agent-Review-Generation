# Planner / Highlight 输入边界与章节职责收口设计

## 0. 文档目的

本文用于冻结 planner 相关输入边界、highlight 实验变量表达方式，以及 `planner / section_writer / intro_conclusion_writer` 之间的章节职责边界。

本文是目标态设计，不代表当前代码已经完成实现。

---

## 1. 背景与问题

当前实现已经把 `papers` 与 `highlight_payload` 在 runtime 层分离，并通过 `injection_mode` 做 agent 可见性硬门控；但 planner 相关链路仍存在三类问题：

1. prompt 仍保留按 `representation / planner_view` 分支的强策略说明，污染实验变量。
2. agent 可见输入与 runtime/追踪元数据混在一起，`highlight_strategy.notes`、`highlight_payload_meta.schema_version` 一类字段被一并送入模型。
3. planner 默认 `required_sections` 包含 `引言` 与 `结论`，而最终装配又由 `intro_conclusion_writer` 额外生成引言和结论，职责边界重叠。

如果不收口这三点，就很难把“不同 highlight 表征/注入方式对结果的影响”解释为真正的实验变量效果。

---

## 2. 设计目标与非目标

### 2.1 本轮目标

1. 让 highlight 相关实验变量只通过 runtime 硬门控和显式输入工件生效，而不是通过 prompt 软分支生效。
2. 区分“模型可见输入”和“runtime 落盘元数据”，减少无意义字段对模型推理的干扰。
3. 让 planner 只负责正文结构，避免引言/结论双重生成。
4. 为后续实现提供兼容迁移路径，不要求一次性重做所有 artifact 格式。

### 2.2 本轮非目标

1. 不在本轮改变 `highlight_payload` 的三种具体表示内容定义。
2. 不在本轮重构整条多 agent 执行图。
3. 不在本轮取消 manifest、run index、validator 对实验元数据的记录能力。
4. 不在本轮把所有 persisted artifact 都改造成全新的 schema。

---

## 3. 核心设计结论

### 3.1 正式引入“无 highlight 基线”

目标态实验变量改为两层：

1. `representation = none | r1 | r3 | r5`
2. `injection_mode = none | planner_only | section_writer_only | planner_and_section_writer | all_highlight_consumers`

其中：

1. `none + none` 是正式的无 highlight 基线。
2. `r1/r3/r5` 仍对应预计算 highlight 工件。
3. 当 `representation = none` 时，runtime 不加载 `highlight_payload`。
4. 当 `injection_mode = none` 时，所有 agent 都不可见 `highlight_payload`。

这意味着“无 highlight”不再通过 prompt 残留概念或手工特殊跑法表达，而是成为正式实验条件。

### 3.2 `planner_view` 彻底退出目标态

`planner_view` 不再属于目标态实验变量。

原因：

1. 当前真实 runtime 并不支持“只看 highlights、不看 abstract”的 planner 输入形态。
2. `papers` 中始终保留 abstract，而 `highlight_payload` 只是附加工件，因此 `highlights_only` 只是旧 prompt 概念，不是系统级真实条件。
3. 保留该字段只会制造“合同与 prompt 不一致”的额外歧义。

目标态中，planner 只通过是否可见 `highlight_payload` 以及可见何种 `representation` 产生差异。

### 3.3 保留 `papers` 与 `highlight_payload` 分离

目标态继续保持：

1. `papers` 只承载 `paper_id / title / abstract / metadata / reference_entry` 这类基础上下文。
2. 所有 highlight 相关信息只通过独立的 `highlight_payload` 传递。

不把 highlight 合并进 `papers`，原因是：

1. 这样才能维持注入硬门控的可解释性。
2. 避免“理论上不可见 highlights 的 agent”通过富化后的 `papers` 间接看到同类信息。
3. 对比实验时，格式变化本身不会和注入可见性混在一起。

### 3.4 区分“模型可见输入”和“runtime 元数据”

目标态把每个阶段的数据分成两层：

1. `LLMInput / LLMOutput`：模型真正看到或生成的最小语义载荷。
2. `PersistedInput / PersistedOutput`：runtime 落盘、追踪、校验时附带的元数据版本。

以下字段原则上不应继续传给 agent：

1. `highlight_strategy.notes`
2. `highlight_payload_meta.*`
3. `highlight_payload.schema_version`
4. `strategy_id`
5. `artifact_path`
6. `version`
7. 其他仅用于追踪或兼容校验的字段

这些字段仍可保留在 manifest、artifact、validator、审计报告中，但不应作为模型推理上下文的一部分。

### 3.5 agent 间传递的也是“模型视图”，不是完整落盘对象

目标态不仅要求顶层 request 去元数据，还要求下游 agent 消费的是上游 artifact 的模型视图，而不是完整 persisted object。

例如：

1. comparator 消费的是 planner 的“结构语义视图”，而不是带完整实验追踪元数据的 `planner_outline`。
2. intro/conclusion writer 消费的是正文草稿、claim 映射和引用表的模型视图，而不是嵌套透传所有 `highlight_strategy` 元数据。

否则，即便去掉 top-level 字段，策略元数据仍会通过上游 artifact 嵌套重新暴露给模型。

### 3.6 planner 只负责正文结构

目标态中，planner 不再负责引言和结论章节。

新的职责边界为：

1. `planner`：正文 canonical section title、正文 coverage、正文章节结构骨架。
2. `section_writer`：只写 planner 指定的正文章节。
3. `intro_conclusion_writer`：独占 `review_title + 引言 + 结论`。

因此默认章节约束从“整篇综述 required sections”改为“正文 required sections”。

推荐默认正文集合为：

1. `比较分析`
2. `研究空白`
3. `未来方向`

如后续需要扩展更多正文 canonical title，应在 planner 的正文集合内扩展，而不是重新把引言/结论放回 planner。

### 3.7 `future` 保留为正文，`conclusion` 不再属于 section writer

`未来方向` 可以继续作为正文 canonical section，因为它不会和最终装配的固定引言/结论发生结构冲突。

但 `conclusion` 不再属于 section writer 的职责域，因此：

1. `section_writer` 不再生成 `conclusion` section。
2. `section_writer` 不再保留针对 `conclusion` 的 repair 逻辑。
3. 若需要保留 `future` 的 grounding repair，可仅对 `future` 生效。

---

## 4. 对各 agent 的目标态影响

### 4.1 Planner

模型可见输入应收口为：

1. `topic_id`
2. `papers`
3. 可选 `highlight_payload`
4. `body_constraints`

模型输出只需要：

1. `sections`
2. `coverage_plan`
3. `body_constraints`

runtime 落盘时再补：

1. `version`
2. `generated_at_utc`
3. 实验追踪元数据

### 4.2 Comparator

comparator 默认仍可消费：

1. planner 的正文结构视图
2. `papers`
3. 可选 `highlight_payload`

但不再依赖 top-level `highlight_strategy` 或 `highlight_payload_meta` 做推理分支。

### 4.3 Section Writer

section writer 只消费正文 section。

目标态要求：

1. 不再处理 `引言`
2. 不再处理 `结论`
3. 只在 planner 指定的正文 section 上逐章运行
4. 如保留修复回合，仅对正文 section 生效

### 4.4 Intro / Conclusion Writer

intro/conclusion writer 继续消费全局正文结果，但独占：

1. `review_title`
2. `intro_markdown`
3. `conclusion_markdown`

`future_directions` 可以保留为辅助结构化字段，但不再意味着 section writer 还要额外写一章 `结论`。

### 4.5 Review Editor 与 Auditor

两者仍然可以在 persisted artifact 层看到实验追踪信息，用于审计和复现；但模型输入仍应优先使用去元数据后的视图，避免无关追踪字段占用上下文。

---

## 5. 兼容迁移策略

为避免一次性切断现有链路，本轮推荐两阶段迁移：

### 阶段 A：语义先收口

1. prompt 去策略化
2. `planner_view` 退场
3. `required_sections` 语义切换为正文
4. validator / manifest 不再把 `planner_view` 当成有效运行变量

### 阶段 B：合同与 runtime 彻底分层

1. 为 agent request 引入显式的模型视图 builder
2. 把 `LLMOutput` 与 `PersistedOutput` 模式扩展到所有主要 agent
3. 逐步减少模型回显 `highlight_strategy` 的要求

---

## 6. 预期收益

1. 实验变量更干净，结果更容易解释。
2. prompt 与 runtime 的责任边界更清晰。
3. 减少无意义元数据占用上下文窗口。
4. 消除引言/结论双重生成风险。
5. 为后续做真正的 ablation 和 live run 对比打下更稳定的输入合同。

---

## 7. 风险与注意事项

1. 当前 validators 和 auditor 仍有部分逻辑依赖 `highlight_strategy` 回显，迁移时需要同步改造真值来源。
2. 若只改 top-level request、不改上游 artifact 视图，下游 agent 仍会从嵌套对象重新看到旧字段。
3. `required_sections -> required_body_sections` 若直接改名，兼容层必须同时处理旧字段读取与新字段落盘。
4. `representation = none` 与 `injection_mode = none` 需要在配置层、workbench 投影层、runtime 校验层一起落地，否则会出现“文档定义了、系统跑不起来”的新偏差。
