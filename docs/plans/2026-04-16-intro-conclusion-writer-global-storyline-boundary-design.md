# Intro / Conclusion Writer 输入边界与全局叙事主线设计

## 0. 文档目的

本文用于冻结 `intro_conclusion_writer` 的输入边界、输出语义，以及它与 `section_writer / review_editor` 之间的职责边界。

本文是目标态设计，不代表当前代码已经完成实现。

---

## 1. 背景与问题

截至 2026-04-16，`planner / comparator / section_writer` 已分别完成正文边界、分章节比较矩阵与章节级 claim trace 的收口讨论，但 `intro_conclusion_writer` 仍存在五类问题：

1. 当前合同与 prompt 仍把它描述为“生成 `review_markdown` 的整篇组装者”，但 runtime 实际并不直接信任模型返回的 `review_markdown`，而是用结构化字段重新装配全文。
2. 当前输入仍直接暴露 `planner_outline + section_drafts + claim_citation` 这类阶段级大对象，模型看到的任务边界过宽，不利于表达它真正的职责是“全局叙事压缩 + 首尾写作”。
3. 当前输出仍包含 `future_directions`，但在新的正文边界下，`未来方向` 已可能属于 `required_body_sections` 中的 canonical body section，由 `section_writer` 负责写作；若 `intro_conclusion_writer` 再生成一份，会形成双重真值。
4. 当前系统缺少一个显式的“全局叙事主线”结构化对象，导致“标题、引言、结论为什么这样组织”只能从自由文本中反推，难以审计和复用。
5. 当前首尾文本中的总结性表述没有独立的结构化回链对象；如果首尾压缩或改写了正文 claim，下游很难判断这些表述究竟对应正文哪些既有论断。

如果不收口这五点，就会持续出现以下问题：

1. 很难解释 `intro_conclusion_writer` 到底是“首尾叙事代理”还是“全文第二写作者”。
2. 很难避免 `future_directions` 与正文 `未来方向` 章节形成重复真值。
3. 很难为 `review_editor` 提供稳定、轻量、可验证的上游输入。
4. 很难对首尾中的总结性论断做可追溯的语义回链。

---

## 2. 设计目标与非目标

### 2.1 本轮目标

1. 让 `intro_conclusion_writer` 的模型可见输入收口为“全局叙事种子 + 正文章节包”。
2. 把 `review_markdown` 从模型输出真值中移除，明确全文装配由 runtime 负责。
3. 把 `future_directions` 从 `intro_conclusion_writer` 的目标态输出中移除，避免与正文 `未来方向` 章节重复。
4. 引入显式的 `global_storyline` 结构化对象，承载首尾叙事主线。
5. 用“首尾 claim links”而不是第二份完整 `claim trace / claim_citation`，表达首尾总结句与正文既有 claim 之间的回链关系。

### 2.2 本轮非目标

1. 不在本轮改变 `section_writer` 对正文 canonical sections 的职责划分。
2. 不在本轮改变 `highlight_payload` 的三种具体表示内容定义。
3. 不在本轮把 `intro_conclusion_writer` 合并进 `review_editor`，或取消其独立 agent 形态。
4. 不在本轮引入新的 graph 编排方式或改变整条 agent 顺序。

---

## 3. 备选方案与选型

### 3.1 方案 A：保持当前阶段级输入输出，只做小幅字段删减

优点：

1. 改动最小。
2. 现有 runtime 与测试兼容成本最低。

缺点：

1. `planner_outline + section_drafts + claim_citation` 的阶段级暴露问题仍然存在。
2. `review_markdown` 仍会停留在合同中，继续制造“模型输出真值”和“runtime 装配真值”不一致的问题。
3. 无法从根本上解决 `future_directions` 与正文 `未来方向` 的双重真值风险。

### 3.2 方案 B：只删除 `review_markdown` 与 `future_directions`

优点：

1. 比方案 A 更接近真实职责。
2. 能较快消除两个最明显的重复字段。

缺点：

1. 输入边界仍然过宽。
2. 仍缺少显式 `global_storyline`。
3. 首尾总结句与正文 claim 的回链仍然只能隐含存在于自由文本中。

### 3.3 方案 C：引入 `storyline_seed + body_sections + intro_conclusion_claim_links`

这是本设计推荐方案。

优点：

1. `intro_conclusion_writer` 的任务边界与真实职责一致，回到“全局叙事压缩 + 首尾写作”。
2. `future_directions` 不再重复生产，正文职责边界保持单一真值。
3. `global_storyline` 可以为后续 `review_editor / auditor` 提供稳定的上游语义锚点。
4. `intro_conclusion_claim_links` 可以把首尾总结句明确回链到正文已有 claim，而不是再造一份新证据真值。

缺点：

1. 需要调整合同、runtime 视图 builder、prompt、测试与文档导出。
2. 需要设计从当前 `review_markdown` 兼容形态迁移到 runtime 装配形态的过渡路径。

---

## 4. 核心设计结论

### 4.1 `intro_conclusion_writer` 保持为独立 agent，但只负责首尾叙事

目标态中，`intro_conclusion_writer` 仍保留为独立 agent。

原因：

1. 标题、引言、结论与全局叙事主线天然属于整篇综述层面的写作任务。
2. 该职责与 `section_writer` 的“单章节正文生成”边界不同。
3. 该职责也不同于 `review_editor` 的“表达层统一修订”。

但它不再承担“整篇综述 markdown 真值生成者”的角色。

### 4.2 `intro_conclusion_writer` 的真实任务是“全局叙事压缩 + 标题/引言/结论写作”

目标态中，它负责：

1. 生成 `review_title`
2. 提炼 `global_storyline`
3. 撰写 `intro_markdown`
4. 撰写 `conclusion_markdown`
5. 给首尾中的总结性陈述建立回链关系

它不再负责：

1. 生成 `future_directions` 真值
2. 生成 `review_markdown` 真值
3. 重写正文 canonical sections
4. 生成第二份完整 `claim_citation`

### 4.3 `future_directions` 退出 `intro_conclusion_writer` 的目标态输出

目标态中，`future_directions` 不再属于 `intro_conclusion_writer` 的输出字段。

原因：

1. 在新的正文边界下，`未来方向` 已可能属于 `required_body_sections` 中的 canonical body section。
2. 该 canonical body section 由 `section_writer` 负责写作。
3. 若 `intro_conclusion_writer` 再生成一份结构化 `future_directions`，就会形成双重真值。

因此：

1. `未来方向` 正文内容的唯一主真值来自 `section_writer`。
2. 若下游仍需要结构化 future signals，应由 runtime 从正文 `未来方向` 章节或对应 `claim_citation` 派生，而不是由 `intro_conclusion_writer` 再生成一份。

### 4.4 模型可见输入应收口为最小语义视图

目标态中，`intro_conclusion_writer` 的模型可见输入应收口为：

1. `topic_id`
2. `storyline_seed`
3. `body_sections`
4. `reference_registry`
5. 可选 `highlight_payload`
6. 可选 `revision_request`
7. 可选 `previous_output`

其中：

1. `storyline_seed` 由 runtime 从 `planner_outline + section_drafts + claim_citation` 提炼，不再把整份阶段级对象直接暴露给模型。
2. `body_sections` 是按正文顺序组织的章节包，不再要求模型从全局 `section_drafts` 中自行推断叙事主线。
3. `reference_registry` 继续按实际涉及论文子集裁剪。
4. `highlight_payload` 仅作为辅助强调信号，不允许成为引入新核心结论的依据。

### 4.5 `storyline_seed` 应成为全局叙事主线的上游真值

`storyline_seed` 建议至少包含：

1. `review_scope`
2. `organizing_principle`
3. `body_section_summaries`
4. `shared_consensus`
5. `major_tensions`
6. `gap_signals`

它表达的是：

1. 正文已经建立起来的全局叙事骨架。
2. 标题、引言、结论应围绕什么主线组织。
3. 哪些共识、分歧、研究空白已经由正文和 `claim_citation` 支撑。

它不是最终文本，也不是新的证据真值层。

### 4.6 `body_sections` 应是显式的“正文章节包”

`body_sections[]` 建议至少包含：

1. `section_id`
2. `title`
3. `objective`
4. `markdown`
5. `used_paper_ids`
6. `key_claims`

其中：

1. `key_claims` 应来自正文与全局 `claim_citation` 的章节级提炼结果。
2. `body_sections` 只保留首尾写作真正需要的正文语义，而不是继续透传整份 `section_writer` 落盘对象。

### 4.7 `global_storyline` 应成为正式结构化输出

目标态中，`intro_conclusion_writer` 应显式输出 `global_storyline`。

建议它至少包含：

1. `scope_statement`
2. `organizing_principle`
3. `major_takeaways`
4. `open_tensions`

它的作用是：

1. 为 `review_title / intro_markdown / conclusion_markdown` 提供共同语义锚点。
2. 为 `review_editor` 与 `auditor` 提供“首尾叙事是否偏离正文主线”的可审计对象。

### 4.8 首尾只输出 `intro_conclusion_claim_links`，而不是第二份 `claim trace`

目标态中，不建议让 `intro_conclusion_writer` 再输出一份完整 `claim_trace`。

推荐改为更窄的 `intro_conclusion_claim_links`，建议每条至少包含：

1. `link_id`
2. `location`（`intro` 或 `conclusion`）
3. `claim_text`
4. `source_claim_ids`

它表达的是：

1. 首尾中的某条总结性表述，对应正文中的哪些既有 claim。
2. 首尾允许对正文 claim 做压缩、归纳、改写，但不能脱离正文另起新的事实真值层。

因此：

1. `intro_conclusion_claim_links` 是“语义回链对象”，不是第二份完整证据对象。
2. `cited_paper_ids / evidence_spans` 等更重的证据字段，可由 runtime 根据 `source_claim_ids` 追溯填充，不要求模型重复生成。

### 4.9 `review_markdown` 退出模型输出真值，全文装配由 runtime 负责

目标态中，`review_markdown` 不再属于 `IntroConclusionWriterOutput`。

原因：

1. 当前 runtime 已经通过结构化字段重新装配最终综述，这才是真正可信的阶段装配逻辑。
2. 继续保留 `review_markdown` 只会制造“模型自由组装全文”与“runtime 结构化装配全文”两套真值。

因此：

1. runtime 负责根据 `review_title + intro_markdown + body_sections + conclusion_markdown` 装配 `review_structured_draft.md`。
2. `intro_conclusion_writer` 只负责提供装配所需的结构化片段。

### 4.10 `highlight_payload` 可以保留，但只作为辅助强调信号

目标态中，`intro_conclusion_writer` 仍可在允许注入时接收 `highlight_payload`。

原因：

1. 当前高亮注入策略中，`intro_conclusion_writer` 仍属于正式 highlight consumer。
2. 在“全局叙事压缩”场景下，高亮可以帮助模型识别哪些贡献、局限或主题更值得在首尾强调。

但约束是：

1. `highlight_payload` 不能成为引入正文外新结论的依据。
2. 如果 `storyline_seed / body_sections / claim_citation` 未建立对应支撑，首尾不得凭高亮单独生成新的核心论断。

### 4.11 修订循环也应围绕“首尾局部对象”展开

目标态中，修订循环不再基于整篇综述大对象。

而应改为：

1. `revision_request` 只描述首尾叙事或标题相关问题。
2. `previous_output` 只携带上一轮 `review_title / global_storyline / intro_markdown / conclusion_markdown / intro_conclusion_claim_links`。

这样可以保证 intro/conclusion 修订保持局部、可解释。

### 4.12 需要明确区分模型可见合同与运行时装配产物

目标态建议为该阶段显式区分两层对象：

1. `IntroConclusionWriterInput / IntroConclusionWriterOutput`
2. `review_structured_draft.md` 等 runtime 装配产物

这样可以明确：

1. 模型负责生成结构化首尾片段。
2. runtime 负责把结构化片段装配为整篇结构化草稿。

---

## 5. 对各 agent 与产物的目标态影响

### 5.1 Section Writer

1. `section_writer` 继续独占正文 canonical sections，包括可能存在的 `未来方向` 章节。
2. `section_writer` 产出的 `claim_citation` 继续作为正文事实边界真值。

### 5.2 Intro / Conclusion Writer

1. 输入收口为 `storyline_seed + body_sections + reference_registry + optional highlight_payload`
2. 输出收口为 `review_title + global_storyline + intro_markdown + conclusion_markdown + intro_conclusion_claim_links + used_paper_ids`
3. 删除 `future_directions`
4. 删除 `review_markdown`

### 5.3 Review Editor

1. `review_editor` 不再需要重新理解整份 `planner_outline / section_drafts / claim_citation`
2. 它应直接消费 runtime 装配后的 `review_structured_draft` 与更轻量的编辑护栏对象

### 5.4 Auditor

1. `auditor` 可继续审计首尾是否偏离正文主线。
2. 若需要审计首尾中的总结句回链关系，可基于 `intro_conclusion_claim_links` 而不是第二份完整 `claim_trace`。

---

## 6. 兼容迁移策略

为避免一次性切断现有链路，本轮推荐两阶段迁移：

### 阶段 A：语义先收口

1. 从合同与 prompt 中删除 `future_directions`
2. 从合同与 prompt 中删除 `review_markdown`
3. 新增 `global_storyline`
4. 新增 `intro_conclusion_claim_links`
5. 在 runtime 中继续保留全文装配逻辑

### 阶段 B：输入视图与下游消费同步迁移

1. 在 runtime 中新增 `storyline_seed` 与 `body_sections` builder
2. `intro_conclusion_writer` 不再直接消费整份 `planner_outline / section_drafts / claim_citation`
3. `review_editor` 改为消费 runtime 装配后的结构化草稿与最小编辑护栏
4. 更新合同导出、schema 快照与目标规范
