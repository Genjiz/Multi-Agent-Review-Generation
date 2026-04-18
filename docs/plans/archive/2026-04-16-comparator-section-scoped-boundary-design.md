# Comparator 输入边界与分章节比较矩阵设计

## 0. 文档目的

本文用于冻结 `comparator` 的输入边界、输出语义，以及它与 `planner / section_writer` 之间的职责边界。

本文是目标态设计，不代表当前代码已经完成实现。

---

## 1. 背景与问题

截至 2026-04-16，`comparator` 相关链路已经部分继承了 2026-04-14 的 planner 收口成果，但仍存在五类问题：

1. 输入语义不清：prompt 中“论文证据”没有显式说明究竟指 `papers.abstract`、`highlight_payload`，还是历史 `papers[*].author_highlights / auto_highlights`。
2. 合同残留过时字段：`claim_bank_seed` 仍存在于合同、prompt 与导出文档中，但 runtime 并未实际传入，也没有真实消费者。
3. 输入边界仍有重复与噪声：`highlight_strategy` 会在顶层与嵌套 `planner_outline` 中重复出现；虽然模型可见层已经裁掉大部分 runtime 元数据，但合同层仍容易误导阅读者。
4. 当前输出仍是扁平全局结构：`dimensions / items / claim_bank / evidence_bank` 位于同一层级，语义上默认“整篇综述共用一套比较维度”。
5. 当前扁平输出与综述写作认知不完全一致：`比较分析 / 研究空白 / 未来方向` 这类大章节通常对应不同的分析意图与维度族，而不是共享同一套扁平维度。

如果不收口这五点，就会持续出现以下歧义：

1. 读合同的人会误以为 comparator 仍直接消费原始 highlight 字段。
2. 读输出的人会误以为 `dimensions` 是整篇综述唯一且稳定的全局真值。
3. 下游很难解释 `item` 究竟是“一个维度”“一个章节句子”还是“矩阵的一行”。

---

## 2. 设计目标与非目标

### 2.1 本轮目标

1. 让 comparator 的模型可见输入与 planner 的收口原则保持一致。
2. 明确 `papers`、`highlight_payload` 与“论文证据”的边界。
3. 删除不再生效的遗留输入字段与表述。
4. 把 comparator 输出从“全局扁平比较矩阵”改为“全局一次运行、分章节组织的比较矩阵”。
5. 明确 `item / dimensions / claim_bank / evidence_bank` 的语义，并让下游消费路径与之匹配。

### 2.2 本轮非目标

1. 不在本轮改变 `highlight_payload` 的三种具体表示内容定义。
2. 不在本轮把 `claim_citation` 的生成职责从 `section_writer` 前移到 `comparator`。
3. 不在本轮引入“每个章节独立调用一次 comparator”的新编排方式。
4. 不在本轮重构整条多 agent 执行图或切换到图式编排。

---

## 3. 备选方案与选型

### 3.1 方案 A：保持当前全局一次运行 + 扁平全局维度

优点：

1. 改动最小。
2. 下游兼容成本最低。

缺点：

1. 默认假设“整篇综述只有一套最终比较维度”，与真实写作习惯不完全一致。
2. `研究空白`、`未来方向` 等章节容易被迫复用“方法比较”维度。
3. `item` 语义持续模糊，容易被误解成“单个维度条目”。

### 3.2 方案 B：每个章节独立运行一次 comparator

优点：

1. 每章可自然形成自己的维度。
2. 表面上最贴近“不同章节关注不同问题”的直觉。

缺点：

1. 会重复做跨论文对齐。
2. 容易导致不同章节对同一论文集合给出不一致的解释。
3. 会把“章节写作边界”和“比较计算边界”绑死，增加编排复杂度。

### 3.3 方案 C：全局一次运行 + 分章节输出比较矩阵

这是本设计推荐方案。

优点：

1. 保留全局一次运行的跨论文一致性。
2. 允许不同章节拥有不同维度族，而不是共享一套扁平全局维度。
3. 让 `section_writer` 消费的对象天然与章节作用域对齐。

缺点：

1. 需要调整 comparator 合同、schema、section_writer 消费逻辑与相关文档。
2. 需要设计从旧扁平结构到新分章节结构的兼容迁移路径。

---

## 4. 核心设计结论

### 4.1 comparator 继续全局一次运行

目标态中，`comparator` 仍然只运行一次。

原因：

1. 跨论文对齐应尽量在全局上下文内完成，而不是按章节反复重复。
2. 章节是写作组织边界，不应直接等同于比较计算边界。
3. 全局一次运行可以避免不同章节对同一论文集合产生彼此冲突的比较结论。

但“全局一次运行”不再意味着“整篇综述只允许一套扁平全局维度”。

### 4.2 章节不是比较维度，章节只定义分析意图

目标态中：

1. `章节` 表示写作任务与分析目的。
2. `维度` 表示该章节内部用于组织比较的分析坐标。

例如：

1. `比较分析` 可以关注 `method_core / task_setting / evidence_strength / limitation`。
2. `研究空白` 可以关注 `coverage_gap / evaluation_gap / reporting_gap / scenario_gap`。
3. `未来方向` 可以关注 `opportunity / prerequisite / expected_gain / obstacle`。

因此，目标态不是“每个章节就是一个维度”，而是“每个章节拥有自己的维度集合”。

### 4.3 comparator 的模型可见输入应收口为最小语义视图

目标态中，comparator 的模型可见输入只应包括：

1. `topic_id`
2. `planner_outline` 的结构语义视图
3. `papers`
4. 可选 `highlight_payload`

其中：

1. `papers` 只包含基础论文视图：`paper_id / title / abstract / metadata / reference_entry`
2. `highlight_payload` 是唯一合法的 highlight 注入入口
3. `highlight_strategy` 不再作为 prompt 分支或推理分支依据

persisted request / persisted output 仍可保留完整 `highlight_strategy`，但模型可见层不应依赖这些字段进行语义判断。

### 4.4 `planner_outline` 只作为结构语义视图输入

目标态中，comparator 消费的是 planner 的结构语义视图，而不是带完整 runtime 元数据的落盘对象。

这意味着：

1. comparator 不应依赖 `planner_outline.highlight_strategy` 做分支判断。
2. comparator 不应从嵌套 `planner_outline` 中重新看到 `strategy_id / notes / version / generated_at_utc`。
3. planner 传给 comparator 的重点是 `sections / coverage_plan / constraints.required_body_sections`，而不是实验追踪元数据。

### 4.5 `claim_bank_seed` 退出当前目标态

`claim_bank_seed` 不再属于当前 comparator 的目标态输入。

原因：

1. 当前 runtime 并未传入该字段。
2. 当前实现没有真实消费者。
3. 保留它只会制造“合同上存在、系统中无效”的伪能力。

如果未来确实引入独立的候选论断种子生成步骤，应以新的上游 artifact 重新定义，而不是继续保留当前悬空字段。

### 4.6 “论文证据”需要改写为显式表述

目标态中，prompt 与文档不再使用含混的“论文证据”总称，而改为显式区分：

1. `papers`：提供摘要级基础证据上下文与论文身份信息。
2. `highlight_payload`：在可见条件下提供由 runtime 注入的高亮辅助信号。

因此，comparator 不再被描述为“读取论文中的原始 highlights”。

### 4.7 comparator 输出改为分章节比较矩阵

目标态建议的 `ComparatorOutput` 结构收口为：

1. `version`
2. `topic_id`
3. `generated_at_utc`
4. `highlight_strategy`
5. `section_matrices`
6. `evidence_bank`

其中：

1. `section_matrices` 是分章节的比较包列表。
2. `evidence_bank` 继续作为全局共享证据池。

建议的分章节结构为：

1. `section_matrices[].section_id`
2. `section_matrices[].dimensions`
3. `section_matrices[].items`
4. `section_matrices[].claim_bank`

这意味着：

1. 顶层 `dimensions` 不再存在。
2. 顶层 `items` 不再存在。
3. 顶层 `claim_bank` 不再存在。

### 4.8 `item` 是章节局部矩阵中的“一行”，不是一个维度

目标态中，`item` 的语义定义为：

1. 它是某个章节局部比较矩阵中的一行。
2. 它表达一个可复用的比较观察或标准化比较陈述。
3. 它不是最终正文句子，也不是单个维度本身。

因此：

1. `normalized_statement` 表示该行对应的标准化比较观察。
2. `dimension_values` 表示该行在本章节维度集合中的取值映射。
3. `supporting_paper_ids` 表示支持这行比较观察的论文集合。

### 4.9 `dimension_values` 采用稀疏映射，而不是强制满矩阵

目标态中，不要求每个 `item` 都对本章节全部维度强制给值。

原因：

1. 不同比较观察涉及的维度子集可能不同。
2. 强制满矩阵容易制造虚假的精确性。
3. 对“研究空白”与“未来方向”类章节，很多条目天然更适合稀疏表达。

因此：

1. `dimension_values` 应理解为“当前条目涉及到的章节维度取值”。
2. 缺失某个维度键并不自动代表错误，更常见的语义是“不适用”或“当前条目未覆盖”。

### 4.10 `evidence_bank` 保持全局，但不再承担章节分组职责

目标态中：

1. `evidence_bank` 继续是全局共享证据池。
2. 章节归属主要由 `section_matrices` 承担，而不是由 `evidence_bank` 隐式承载。

`evidence_bank` 的职责是：

1. 保存可追溯证据片段。
2. 为后续写作与审计提供统一证据回查入口。

### 4.11 `auto_highlights` 不再作为 comparator 语义真值

目标态中，`author_highlights` 才是当前 highlight source 的语义真值；`auto_highlights` 仅作为源数据兼容字段保留。

因此：

1. comparator 输入语义说明中不再把 `auto_highlights` 当作真实输入来源。
2. 如果文档、测试样例或旧字段仍出现 `auto_highlights`，应明确标注其兼容性质，而不是继续把它写成核心输入。

---

## 5. 对各 agent 的目标态影响

### 5.1 Comparator

1. 输入边界进一步收口到 `topic_id / planner_outline / papers / optional highlight_payload`
2. 删除 `claim_bank_seed`
3. 输出改为 `section_matrices + evidence_bank`

### 5.2 Section Writer

1. 不再从扁平 `items / claim_bank` 中按 `section_id` 过滤
2. 改为直接消费目标章节对应的 `section_matrix`
3. `evidence_bank` 仍可按 `paper_id` 或后续显式证据引用做裁剪

### 5.3 Planner

1. 不需要重新承担比较维度规划职责
2. 继续只提供正文结构与粗覆盖关系
3. `coverage_plan` 仍然是章节到论文集合的粗映射，而不是最终 comparator 维度真值

### 5.4 Intro / Conclusion Writer

1. 本轮无需直接改变职责
2. 其可见输入仍由 section writer 产出的正文与 `claim_citation` 决定

### 5.5 Auditor

1. 本轮不改变 `claim_citation` 的当前归属
2. 但审计链路在解释 comparator 中间产物时，应以分章节比较包为真值，而不是旧扁平结构

---

## 6. 兼容迁移策略

为避免一次性切断现有链路，本轮推荐两阶段迁移：

### 阶段 A：语义先收口

1. 删除 `claim_bank_seed`
2. comparator prompt 去除“论文证据”歧义与旧 highlights 误导表述
3. 文档明确 `papers` 与 `highlight_payload` 的边界
4. 文档明确 comparator 继续全局一次运行，但输出按章节组织

### 阶段 B：合同与消费链迁移

1. `ComparatorOutput` 改为 `section_matrices + evidence_bank`
2. runtime 增加从旧扁平输出到新结构的兼容归一化
3. `section_writer` 切换到新的章节比较包消费方式
4. schema 快照与 `agent-io-contracts.md` 重新导出

---

## 7. 预期收益

1. comparator 输入边界更清晰，减少“到底从哪里读 highlights”的误解。
2. 输出更贴近真实综述写作：章节定义分析意图，维度定义章节内部坐标。
3. `item` 的语义更稳定，不再被误解成“单个维度条目”。
4. section_writer 的输入对象更自然，与当前章节作用域直接对齐。
5. 有助于后续再讨论 `claim_citation` 是否前移到 comparator，而不会继续受旧扁平结构牵制。

---

## 8. 风险与注意事项

1. 新输出结构会改变 `comparison_matrix.schema.json`，需要同步修改导出文档与兼容测试。
2. 如果兼容层只改顶层 contract、不改 runtime 归一化，下游仍可能继续假设旧扁平结构存在。
3. `dimension_values` 采用稀疏映射后，section_writer 需要明确处理“缺失键不等于错误”的语义。
4. 当前目标规范中 `claim_citation` 仍计划前移到 comparator；本设计刻意不在本轮同时处理该问题，避免范围失控。
