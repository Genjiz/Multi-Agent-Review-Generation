# Review Editor 输入边界与表达护栏设计

## 0. 文档目的

本文用于冻结 `review_editor` 的输入边界、输出语义，以及它与 `intro_conclusion_writer / auditor` 之间的职责边界。

本文是目标态设计，不代表当前代码已经完成实现。

---

## 1. 背景与问题

截至 2026-04-16，`review_editor` 在 prompt 层已经被定义为“表达层修订代理”，但其合同与 runtime 仍存在五类问题：

1. 当前输入仍直接暴露 `planner_outline + section_drafts + claim_citation + reference_registry` 等阶段级大对象，远超表达层编辑所需的最小语义范围。
2. 当前合同仍保留 `highlight_payload` 与 `highlight_payload_meta`，但在正式高亮注入策略中，`review_editor` 并不是 highlight consumer；这些字段停留在合同层，只会制造语义噪声。
3. 当前 runtime 对它的硬约束主要集中在“不能引入新的 paper_id/citation id”，但缺少更显式的结构护栏对象，导致 prompt 中“不得改变 claim 含义”的要求难以和输入合同对应。
4. 当前模型侧既看到完整综述 markdown，又看到多份上游结构化对象，这会放大它跨越职责边界、从“表达修订”滑向“内容重写”的风险。
5. 当前没有把“编辑所需最小结构真值”和“运行时完整追踪元数据”显式分层，导致合同阅读者容易误以为 `review_editor` 也负责重新理解实验变量与上游计划结构。

如果不收口这五点，就会持续出现以下问题：

1. 很难保证 `review_editor` 真的只是表达层编辑，而不是带着过量上下文做内容级重写。
2. 很难把“禁止改变 claim 事实含义”转译为可执行、可验证的输入护栏。
3. 很难解释它为什么需要看高亮工件，尤其在正式注入策略并未把它列为高亮消费者时。
4. 下游审计与维护文档会继续把过渡实现误读为目标态真值。

---

## 2. 设计目标与非目标

### 2.1 本轮目标

1. 让 `review_editor` 的模型可见输入收口为“完整综述草稿 + 最小结构护栏 + 最小 claim 护栏”。
2. 从合同中删除不属于其职责域的 `highlight_payload / highlight_payload_meta`。
3. 明确区分“模型可见编辑护栏对象”和“runtime 持久化追踪对象”。
4. 让 `review_editor` 输出继续保持极小，只负责编辑后的全文与编辑说明。

### 2.2 本轮非目标

1. 不在本轮取消 `review_editor` 独立 agent 形态。
2. 不在本轮把 `review_editor` 改造成 patch-only agent 或 diff-only agent。
3. 不在本轮重写 `auditor` 的整体审计哲学，只收口其上游编辑阶段边界。
4. 不在本轮引入新的 graph 编排方式或改变整条 agent 顺序。

---

## 3. 备选方案与选型

### 3.1 方案 A：保留当前全量上下文输入

优点：

1. 改动最小。
2. 现有 runtime 与测试兼容成本最低。

缺点：

1. 继续让表达层代理看到过量结构化上下文。
2. `highlight_payload / highlight_payload_meta` 等无关字段仍停留在合同中。
3. “不得改变 claim 含义”仍只是 prompt 口头约束，而不是输入合同上的显式护栏。

### 3.2 方案 B：只保留 `review_markdown + reference_registry`

优点：

1. 输入最小。
2. 实现成本较低。

缺点：

1. 缺乏足够的结构与 claim 护栏，难以验证编辑是否越界。
2. 仅靠全文 markdown 很难稳定约束章节结构与关键 claim 不漂移。

### 3.3 方案 C：引入 `review_structure + claim_guardrails + allowed_citation_ids`

这是本设计推荐方案。

优点：

1. `review_editor` 的输入与“表达层编辑”职责对齐。
2. 既不给它过量上游对象，也不给它过弱的护栏。
3. 能把“不得重写结构、不得改动核心 claim、不得新增 citation”转译为显式输入对象。
4. 有利于 runtime 增加更稳定的越界校验逻辑。

缺点：

1. 需要调整合同、runtime 视图 builder、prompt、测试与文档导出。
2. 需要设计从现有 `planner_outline / section_drafts / claim_citation` 直传形态迁移到最小护栏视图的兼容路径。

---

## 4. 核心设计结论

### 4.1 `review_editor` 继续作为独立的最终表达修订阶段

目标态中，`review_editor` 仍保留为独立 agent。

原因：

1. `intro_conclusion_writer` 负责内容级的首尾叙事压缩。
2. `review_editor` 负责整篇结构化草稿上的表达统一、衔接优化与措辞修订。
3. 将两者分开有利于把“内容边界”与“表达边界”分层管理。

### 4.2 `review_editor` 不是正式高亮消费者

目标态中，`review_editor` 不再接收 `highlight_payload` 或 `highlight_payload_meta`。

原因：

1. 在正式高亮注入策略中，`review_editor` 并未被列入 highlight consumer。
2. 它的职责是表达层修订，而不是重新理解高亮实验条件。
3. 保留高亮工件相关字段只会误导阅读者，以为它也应基于高亮重新组织内容。

因此：

1. `ReviewEditorInput` 删除 `highlight_payload`
2. `ReviewEditorInput` 删除 `highlight_payload_meta`
3. 模型可见 payload 中也不再需要 `highlight_strategy`

### 4.3 模型可见输入应收口为最小编辑护栏视图

目标态中，`review_editor` 的模型可见输入应收口为：

1. `topic_id`
2. `review_markdown`
3. `review_structure`
4. `claim_guardrails`
5. `allowed_citation_ids`
6. 可选 `revision_request`
7. 可选 `previous_editor_output`

其中：

1. `review_markdown` 是 runtime 装配好的 `review_structured_draft`。
2. `review_structure` 用于固定标题与章节顺序。
3. `claim_guardrails` 用于固定关键 claim 的事实边界。
4. `allowed_citation_ids` 用于固定合法引用集合。

### 4.4 `review_structure` 应成为结构层护栏真值

`review_structure` 建议至少包含：

1. `review_title`
2. `section_order`
3. `required_headings`

它表达的是：

1. 当前整篇综述的标题与章节顺序真值。
2. 哪些 heading 在编辑后必须继续存在。
3. `review_editor` 可以优化衔接与措辞，但不能改写整体结构。

### 4.5 `claim_guardrails` 应成为事实边界护栏真值

`claim_guardrails[]` 建议至少包含：

1. `claim_id`
2. `location`
3. `claim_text`
4. `cited_paper_ids`
5. 可选 `source_claim_ids`
6. `status`

其中：

1. 正文 claim 的护栏可来自全局 `claim_citation`
2. 首尾总结句的护栏可来自 `intro_conclusion_claim_links`

它表达的是：

1. 哪些 claim 在编辑过程中只能做表述层改写，不能改变事实含义。
2. 某条 claim 当前绑定了哪些 citation paper_ids。
3. 如果是首尾句，它回链到哪些正文 claim。

### 4.6 `allowed_citation_ids` 应替代整份 `reference_registry`

目标态中，不再把整份 `reference_registry` 直接暴露给 `review_editor`。

改为向模型只暴露：

1. `allowed_citation_ids`

原因：

1. `review_editor` 只需要知道哪些 citation id 合法，不需要重新理解每条参考文献条目的全部元数据。
2. 这样可以进一步压缩模型上下文。
3. 也能避免模型把编辑任务误解成“重新整理参考文献”。

persisted artifact、validator 与 auditor 仍可继续使用完整 `reference_registry`。

### 4.7 `planner_outline / section_drafts / claim_citation` 不再直接进入模型输入

目标态中，`review_editor` 不再直接消费：

1. `planner_outline`
2. `section_drafts`
3. `claim_citation`
4. `reference_registry`

原因：

1. 这些对象属于上游阶段真值与 runtime 追踪层，不属于表达层编辑所需的最小语义上下文。
2. 它们应先由 runtime 提炼为 `review_structure + claim_guardrails + allowed_citation_ids`。

### 4.8 输出继续保持极小

目标态中，`ReviewEditorOutput` 继续只保留：

1. `edited_review_markdown`
2. `edit_notes`

原因：

1. `review_editor` 的职责就是输出修订后的完整文本与本轮编辑说明。
2. 它不应重新生成结构化 claim 对象、citation 对象或高亮相关对象。

### 4.9 runtime 负责执行编辑越界校验

目标态中，runtime 仍负责：

1. 检查是否引入新的 citation id
2. 检查是否出现未知 citation id
3. 检查 heading 结构是否越界漂移
4. 检查关键 claim 是否突破 `claim_guardrails`

这意味着：

1. 模型只负责生成修订后的文本。
2. 越界判断由 runtime 与 validator 承担，而不是要求模型自己保证全部约束。

### 4.10 `edit_notes` 也应与表达层职责一致

目标态中，`edit_notes` 只应记录：

1. 衔接调整
2. 术语统一
3. 时态或语气统一
4. 不改变事实含义的句式与段落优化

它不应声称：

1. 新增事实
2. 新增引用
3. 替换研究结论
4. 重组章节结构

### 4.11 修订循环也应基于编辑局部对象展开

目标态中，`review_editor` 的修订循环建议改为：

1. `revision_request` 只描述表达层或结构层编辑问题
2. `previous_editor_output` 只携带上一轮编辑稿与编辑说明

这样可以避免把上游所有结构化对象再次透传给模型。

### 4.12 需要明确区分模型可见护栏与运行时追踪元数据

目标态建议为该阶段显式区分两层对象：

1. `ReviewEditorInput / ReviewEditorOutput`
2. runtime 使用的完整 `reference_registry / claim_citation / audit metadata`

这样可以明确：

1. 模型只消费最小编辑护栏。
2. runtime 继续掌握完整追踪与校验真值。

---

## 5. 对各 agent 与产物的目标态影响

### 5.1 Intro / Conclusion Writer

1. `intro_conclusion_writer` 继续负责内容级首尾写作与全局叙事主线。
2. 它产出的 `intro_conclusion_claim_links` 将成为 `review_editor` 护栏构造的一部分。

### 5.2 Review Editor

1. 输入收口为 `review_markdown + review_structure + claim_guardrails + allowed_citation_ids`
2. 删除 `highlight_payload`
3. 删除 `highlight_payload_meta`
4. 删除直接暴露的 `planner_outline / section_drafts / claim_citation / reference_registry`

### 5.3 Auditor

1. `auditor` 仍可基于完整最终稿与完整真值对象做结构、claim 和引用一致性审计。
2. 它不需要依赖 `review_editor` 再生成新的结构化事实对象。

---

## 6. 兼容迁移策略

为避免一次性切断现有链路，本轮推荐两阶段迁移：

### 阶段 A：语义先收口

1. 从 `ReviewEditorInput` 中删除 `highlight_payload / highlight_payload_meta`
2. prompt 改为显式描述 `review_structure / claim_guardrails / allowed_citation_ids`
3. `ReviewEditorOutput` 继续保持最小输出

### 阶段 B：runtime 视图与校验同步迁移

1. 在 runtime 中新增 `review_structure` builder
2. 在 runtime 中新增 `claim_guardrails` builder
3. 在 runtime 中新增 `allowed_citation_ids` builder
4. `review_editor` 不再直接看到上游完整阶段级对象
5. 扩展 runtime 校验逻辑，使其覆盖结构与 claim 护栏越界
