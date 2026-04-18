# Section Writer 输入边界与 Claim Trace 回填职责设计

## 0. 文档目的

本文用于冻结 `section_writer` 的输入边界、输出语义，以及它与 `comparator / intro_conclusion_writer` 之间的职责边界。

本文是目标态设计，不代表当前代码已经完成实现。

---

## 1. 背景与问题

截至 2026-04-16，`planner` 与 `comparator` 已分别完成“正文边界收口”和“分章节比较矩阵收口”，但 `section_writer` 仍存在四类问题：

1. 当前 runtime 已按章节逐次调用 `section_writer`，但合同仍以整阶段输入输出形态表达，导致“真实调用粒度”和“合同语义粒度”不一致。
2. `section_writer` 当前同时承担章节写作、`claim_citation` 首次生成、future grounding repair 三种职责，边界过重。
3. 目标规范已经把 `claim_citation` 的初始构建前移到 `comparator`，但当前实现仍由 `section_writer` 从零产出最终 `claim_citation`，与目标态不一致。
4. `section_writer` 当前仍直接接收 `planner_outline` 与 `comparison_matrix` 视图，虽然 runtime 已做章节裁剪，但模型侧看到的对象名称仍像“整阶段全局对象”，容易掩盖真实的单章节任务边界。

如果不收口这四点，就会持续出现以下问题：

1. 很难解释 `section_writer` 到底是“章节写作代理”还是“论断映射生成代理”。
2. 很难把 comparator 的比较结果与 section_writer 的最终正文 claim 做稳定映射。
3. 很难把 future grounding repair 限制为真正的章节局部修复，而不是继续绑定到一份阶段级大对象。
4. 下游文档、测试与合同导出会继续把过渡实现误读为目标态真值。

---

## 2. 设计目标与非目标

### 2.1 本轮目标

1. 让 `section_writer` 的模型可见输入与真实运行粒度对齐为“单章节调用”。
2. 把 `claim_citation` 的职责拆分为“上游初始种子”与“写作后章节回填”两层。
3. 让 `section_writer` 回到“章节写作 + 本章 claim trace 回填”的核心职责。
4. 为从当前过渡实现迁移到目标态提供兼容路径，避免一次性切断现有运行链路。

### 2.2 本轮非目标

1. 不在本轮改变 `planner` 的正文结构职责。
2. 不在本轮改变 `highlight_payload` 的三种具体表示内容定义。
3. 不在本轮引入新的 graph 编排方式或改变整条 agent 顺序。
4. 不在本轮重写 `claim_citation` validator 的整体校验哲学，只收口其上游生产边界。

---

## 3. 备选方案与选型

### 3.1 方案 A：保持现状，只把字段名改得更像单章节

优点：

1. 改动最小。
2. 现有 runtime 与测试兼容成本最低。

缺点：

1. `section_writer` 仍然同时负责写作、论断生成、证据映射生成，职责没有真正收口。
2. `claim_citation` 的初始真值仍不存在独立上游来源。
3. 只能把当前实现包装得更好看，不能解决边界问题。

### 3.2 方案 B：`comparator` 只给 `claim_bank`，`section_writer` 继续扩展为最终 `claim_citation`

优点：

1. 比现状更清晰，至少承认 `claim_bank` 属于上游比较阶段。
2. 迁移成本低于彻底前移 `claim_citation`。

缺点：

1. “论断候选”与“论断-证据映射”仍混在 `section_writer`。
2. comparator 依然没有产出独立的初始 claim-evidence 对齐真值。
3. 最终仍难解释某条 claim 到底是来自 comparator，还是 section_writer 临时生成。

### 3.3 方案 C：`comparator` 先产出初始 claim seed，`section_writer` 只做章节写作与 claim trace 回填

这是本设计推荐方案。

优点：

1. `claim_citation` 的“初始证据组织”回到更自然的上游比较阶段。
2. `section_writer` 的职责被收口为“写作后的本章 claim 对齐与修订”。
3. 更符合当前 target spec 中 `Comparator C4` 与 `Section Writer S3` 的分工。
4. 有利于 future grounding repair 收口为章节局部修复，而不是继续绑定到阶段级大对象。

缺点：

1. 需要调整 `section_writer` 合同、runtime 适配层、prompt、测试与文档导出。
2. 需要设计从“当前 comparator 尚未正式产出初始 claim_citation”到目标态的兼容路径。

---

## 4. 核心设计结论

### 4.1 `section_writer` 的真实任务单元应是“单章节”

目标态中，`section_writer` 的一次模型调用对应一个且仅一个正文 section。

因此：

1. 模型可见输入不再以“整阶段可见对象”命名。
2. 单次输出也不再表达“整阶段聚合结果”。
3. 阶段级聚合应由 runtime 在模型调用之外完成。

### 4.2 `claim_citation` 需要拆成“初始种子”与“章节回填结果”

目标态中，`claim_citation` 不再被理解为一个只能由单个 agent 一次性从零生成的对象。

而应拆分为两层：

1. `comparator` 负责初始 claim-evidence 对齐结果。
2. `section_writer` 负责把最终写进本章正文后的论断，与上游种子重新对齐并回填为章节 claim trace。

也就是说：

1. `comparator` 负责“哪些候选论断成立、由哪些论文和证据支撑”。
2. `section_writer` 负责“正文最终怎么写，以及写出来后每条正文 claim 具体对应哪些支撑论文和证据”。

### 4.3 `section_writer` 不再直接消费整份 `planner_outline / comparison_matrix / claim_citation`

目标态中，`section_writer` 的模型可见输入应收口为最小章节语义视图：

1. `topic_id`
2. `section_task`
3. `section_matrix`
4. `section_claim_seed`
5. `papers`
6. `reference_registry`
7. 可选 `highlight_payload`
8. 可选 `revision_request`
9. 可选 `previous_section_output`

其中：

1. `section_task` 表达当前章节的写作任务，不再要求模型自行从 `planner_outline.sections` 中找目标章节。
2. `section_matrix` 只包含当前章节的比较矩阵，不再要求模型从顶层 `section_matrices` 中筛选。
3. `section_claim_seed` 只包含当前章节的初始 claim seed，不再要求模型从全局 `claim_citation` 中筛选。

### 4.4 `section_task` 应成为 `section_writer` 的章节任务真值

`section_task` 建议至少包含：

1. `section_id`
2. `title`
3. `objective`
4. `subsections`
5. `planned_paper_ids`

这样可以把当前章节的规划信息从 `planner_outline` 中提取出来，显式表达为单章节任务对象。

### 4.5 `section_matrix` 应是单章节对象，而不是顶层比较产物容器

目标态中，`section_writer` 不再直接消费 `ComparatorOutput`。

它只消费当前章节对应的 `SectionComparisonMatrix` 视图，即：

1. `section_id`
2. `dimensions`
3. `items`
4. 可选 `claim_bank`

这样可以避免模型把“顶层全局结构”和“当前章节本地任务”混在一起。

### 4.6 `section_claim_seed` 应由上游比较阶段先给出

目标态中，`section_claim_seed` 是 `section_writer` 的直接上游输入。

建议它至少包含：

1. `claim_id`
2. `section_id`
3. `claim_text`
4. `cited_paper_ids`
5. `evidence_spans`
6. `support_level`
7. `status`
8. `evidence_source`

它表达的是：

1. comparator 当前判断可成立的章节候选论断。
2. 这些候选论断目前由哪些论文和证据支撑。

它不是最终正文 claim，也不要求与最终正文句子逐字一致。

### 4.7 `section_writer` 的单次输出应改为“章节草稿 + 章节 claim trace”

目标态中，单次 `section_writer` 调用不再返回阶段级 `section_drafts[] + claim_citation`。

而是返回：

1. `section_draft`
2. `section_claim_trace`

其中：

1. `section_draft` 表示当前章节最终写出的正文。
2. `section_claim_trace` 表示当前章节正文中的事实性论断与支撑证据之间的对齐结果。

### 4.8 `section_claim_trace` 应表达“最终正文 claim”，不是 comparator 候选句

`section_claim_trace.claims[]` 建议至少包含：

1. `claim_id`
2. `section_id`
3. `claim_text`
4. `source_claim_ids`
5. `cited_paper_ids`
6. `evidence_spans`
7. `support_level`
8. `status`
9. `evidence_source`

其中：

1. `claim_text` 应对应最终写进正文或可直接定位到正文的论断文本。
2. `source_claim_ids` 用于记录它来自哪些上游 seed，方便回溯“改写 / 合并 / 拆分”关系。

### 4.9 `claim_citation` 的全局聚合应由 runtime 负责

目标态中，单章节输出不再要求模型直接生成全局 `claim_citation`。

runtime 负责：

1. 收集所有 `section_claim_trace`
2. 合并为最终全局 `claim_citation`
3. 为持久化产物补齐 `version / topic_id / highlight_strategy`

这意味着：

1. 模型输出与运行时落盘对象显式分层。
2. `section_writer` 不再承担阶段聚合职责。

### 4.10 `revision_request` 与 `previous_output` 也应收口为章节局部对象

目标态中，局部修复回合不再以整份 `SectionWriterOutput` 为上下文。

而应改为：

1. `revision_request` 只描述当前章节的修复问题。
2. `previous_section_output` 只携带当前章节上一轮输出。

这样可以保证 repair 语义与“单章节调用”保持一致。

### 4.11 future grounding repair 可以保留，但必须转化为 trace-oriented repair

目标态中，可以继续保留 `future` 章节的 grounding repair。

但它的输入输出语义应改为：

1. 检查的是当前 `section_claim_trace` 中的 future claim 是否缺少支撑。
2. 修复的是当前 `section_draft + section_claim_trace`，而不是一份阶段级聚合产物。

### 4.12 需要明确区分模型可见合同与持久化合同

目标态建议为 `section_writer` 引入两层对象：

1. `SectionWriterSectionInput / SectionWriterSectionOutput`
2. `SectionWriterStageOutput / ClaimCitation`

其中：

1. 前者是模型可见的章节级 I/O。
2. 后者是 runtime 聚合后的落盘对象。

这样可以避免继续让模型直接背负阶段级包装字段。

---

## 5. 对各 agent 的目标态影响

### 5.1 Comparator

1. 继续负责全局一次运行与分章节比较矩阵组织。
2. 新增对初始 claim seed 的显式产出职责。
3. 对 `section_writer` 的下游交付物从“`section_matrix` + 隐式 claim_bank”升级为“`section_matrix` + 显式 `section_claim_seed`”。

### 5.2 Section Writer

1. 不再是 `claim_citation` 的首次全局生成者。
2. 只处理当前章节输入。
3. 只输出当前章节正文与当前章节 claim trace。
4. future grounding repair 继续保留，但改为章节局部修复。

### 5.3 Intro / Conclusion Writer

1. 不直接消费章节级 seed。
2. 继续消费 runtime 聚合后的全局 `claim_citation`。
3. 不需要重新承担正文 claim 回填职责。

### 5.4 Review Editor 与 Auditor

1. 继续以最终聚合后的全局 `claim_citation` 为审计与编辑约束真值。
2. 如需解释 claim 来源，可进一步利用 `source_claim_ids` 追溯到章节 seed。

### 5.5 Runtime

1. 需要新增从 `planner_outline / comparison_matrix / initial_claim_citation` 构建章节视图的适配层。
2. 需要负责章节级输出到全局 `claim_citation` 的聚合。
3. 需要在兼容阶段支持“尚未正式前移到 comparator 的 seed 临时由 runtime 组装”。

---

## 6. 兼容迁移策略

为避免一次性切断现有链路，本轮推荐两阶段迁移：

### 阶段 A：先收口 `section_writer` 的章节级输入输出语义

1. 引入 `section_task / section_matrix / section_claim_seed` 的章节级视图 builder。
2. `section_writer` 模型合同先切换到单章节 I/O。
3. 若 comparator 尚未正式产出 `initial_claim_citation`，runtime 临时从 `section_matrix.claim_bank + evidence_bank` 组装 seed。
4. 阶段级 `claim_citation` 继续由 runtime 聚合，保证下游接口不立即断裂。

### 阶段 B：把初始 claim seed 正式前移到 comparator

1. comparator 显式产出 `initial_claim_citation` 或等价的章节级 claim seed 集合。
2. runtime 不再临时拼装 seed。
3. 文档、schema 与导出合同统一更新为目标态表达。

---

## 7. 预期收益

1. `section_writer` 的职责从“混合生成器”收口为真正的章节写作代理。
2. `claim_citation` 的初始证据组织职责回到更自然的上游比较阶段。
3. 单次模型调用的输入输出与真实 runtime 粒度一致，合同更可解释。
4. future grounding repair 更容易限制为真正的局部修复，而不是阶段级返工。
5. 下游审计与调试时，可以更稳定地追踪 comparator claim seed 到最终正文 claim 的演化路径。

---

## 8. 风险与注意事项

1. 若只改合同名词、不改 runtime 适配层，模型仍会间接看到阶段级对象，边界问题不会真正解决。
2. `source_claim_ids` 的 lineage 设计如果过早复杂化，可能让初版迁移成本过高；建议先支持“单正文 claim 对应多个 seed”的简单列表形式。
3. 当前 `claim_citation` validator 以最终全局对象为真值，迁移时要避免把章节级 trace 直接误送给现有 validator。
4. 如果 comparator 的初始 claim seed 质量不稳定，阶段 A 应保留 runtime 临时组装兼容层，避免阻塞 section_writer 合同收口。

