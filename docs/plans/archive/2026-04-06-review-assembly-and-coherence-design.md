# Review Assembly And Coherence Design

## 背景

基于 2026-04-06 的 `R1` 真实流程产物，可以明确看到当前综述生成链路存在以下结构性问题：

1. 最终综述缺少稳定的全文标题。
2. 引言正文直接出现在文件开头，没有显式的“引言”标题。
3. `Comparison`、`Research Gaps`、`Future Directions` 等英文标题来自当前系统内置的 canonical section title，而不是偶发生成行为。
4. `auditor` 当前只负责放行判断，不负责回写修改。
5. 现有链路没有单独的“全文编辑/一致性修订”角色来检查整篇综述的表达连贯性、逻辑衔接和术语一致性。

进一步分析当前代码后，可以把问题源头归纳为三类：

1. **结构装配过于信任自由生成文本**：当前 final review 主要信任 `intro_conclusion_writer` 直接返回的 `review_markdown`，缺少稳定的结构收口。
2. **章节标题规范源头是英文**：`REQUIRED_SECTION_TITLES` 与 planner 约束使用英文，导致标题自然向英文对齐。
3. **角色分工缺少全文编辑环节**：`intro_conclusion_writer` 虽然能看到全文结构，但其职责被限定为“首尾叙事与组装”；`auditor` 又被定义为只审不改，因此中间缺了一个全文一致性修订层。

## 目标

本轮设计希望在不直接进入代码实现的前提下，先冻结以下设计决策：

1. 明确“全文标题由谁负责”。
2. 明确“章节标题由谁负责”。
3. 将默认 canonical section title 从英文切换为中文。
4. 让最终综述的结构装配可控、可验证，而不是完全依赖自由生成的整篇 markdown。
5. 明确 `auditor` 是否参与修改。
6. 为“全文连贯性与逻辑一致性”新增明确的责任归属。

## 非目标

本轮设计暂不处理以下问题：

1. 不调整 `claim_citation` 的所有权归属。
2. 不修改 `auditor` 的阈值逻辑与审计指标。
3. 不引入自动修订闭环。
4. 不一次性重构 `section_writer` 对所有章节的职责，只聚焦标题、装配和全文一致性。
5. 不在本轮决定 `future` 章节是否应完全迁出 `section_writer`。

## 方案比较

### 方案一：最小结构补丁

做法：

1. 保留当前 agent 边界。
2. 只在 runtime 强制补一个总标题和“引言”标题。
3. 把英文章节标题直接翻译成中文。
4. 不新增全文编辑角色。

优点：

1. 改动面最小。
2. 能快速修复“没有标题”和“标题是英文”这两个显性问题。

缺点：

1. 只能修结构，不能系统解决全文连贯性问题。
2. 仍然缺少专门的全文编辑环节。
3. 仍然过度依赖自由生成的 `review_markdown`。

### 方案二：结构收口 + 全文编辑层

做法：

1. 将 canonical section title 统一改为中文。
2. 由 `intro_conclusion_writer` 新增 `review_title`，明确负责全文标题。
3. 由 runtime 根据结构化字段装配最终综述，而不是直接信任自由生成的整篇 markdown。
4. 在 `intro_conclusion_writer` 后、`auditor` 前新增 `review_editor`，专门负责全文衔接、逻辑一致性和术语统一。
5. `auditor` 保持只审不改。

优点：

1. 能同时解决标题、中文章节名和全文一致性三个核心问题。
2. 责任边界清晰：写作、编辑、审计三段分离。
3. 后续更容易做“编辑不过关”和“审计不过关”的区别分析。

缺点：

1. 比方案一多出一个新 agent 和一层运行时装配逻辑。
2. 需要新增合同、prompt、测试与主流程编排。

### 方案三：把全文编辑职责塞回 `intro_conclusion_writer`

做法：

1. 不新增角色。
2. 让 `intro_conclusion_writer` 同时负责标题、装配、全文润色和逻辑修订。

优点：

1. 主流程最短。
2. 看起来实现成本最低。

缺点：

1. 角色职责混杂。
2. 它既负责生成又负责自审，难以界定失败来源。
3. 容易在改正文时破坏 `section_drafts` 与 `claim_citation` 的对齐关系。

## 推荐方案

推荐采用**方案二：结构收口 + 全文编辑层**。

理由：

1. 这是唯一能同时解决“标题缺失 / 英文标题 / 全文连贯性责任缺失”的方案。
2. 它保留了当前多 agent 串行链路的总体形态，不需要马上进入更激进的架构重写。
3. 它能把“审计失败”和“编辑失败”分层定位，利于后续调试和质量分析。

---

## Section 1：标题与章节名的责任归属

### 1.1 全文标题归 `intro_conclusion_writer`

本轮冻结如下责任：

1. 全文标题由 `intro_conclusion_writer` 负责生成。
2. 输出字段新增 `review_title`。
3. 该标题应基于 `planner_outline + section_drafts + claim_citation` 的整体主题形成，而不是只看某个局部章节。

原因：

1. `planner` 只负责结构骨架和覆盖范围，不负责最终成稿表达。
2. `section_writer` 只看局部章节，不适合决定全文标题。
3. `intro_conclusion_writer` 是当前最接近“全局叙事汇总者”的角色，因此最适合承担标题生成。

### 1.2 章节标题归 `planner`

本轮冻结如下责任：

1. canonical section title 由 `planner` 负责。
2. `section_writer` 只消费 `planner` 已确定的章节标题，不再自行命名。
3. runtime 在最终装配时优先信任 planner/section draft 的结构化标题，不依赖正文自由生成的 heading。

### 1.3 canonical section title 统一改为中文

建议将当前默认章节标题改为：

1. `引言`
2. `比较分析`
3. `研究空白`
4. `未来方向`
5. `结论`

同时保留稳定的 `section_id`，例如：

1. `sec_intro`
2. `sec_comp`
3. `sec_gaps`
4. `sec_future`
5. `sec_concl`

也就是说，内部标识可以继续保持中性英文样式，但用户可见标题统一使用中文。

---

## Section 2：最终综述的装配策略

### 2.1 final review 不再直接信任自由生成的 `review_markdown`

当前问题的根因之一，是 `review_markdown` 被当作最终真值直接落盘，导致：

1. 有时没有总标题。
2. 有时没有“引言”标题。
3. 有时章节标题语言不一致。
4. 后续很难对整篇结构做稳定校验。

因此本轮设计建议：

1. `review_markdown` 仍可保留，作为 agent 自带的整稿预览字段。
2. `final_review.md` 的正式落盘版本改为由 runtime 结构化装配生成。

### 2.2 runtime 装配的固定骨架

建议固定为：

```markdown
# {review_title}

## 引言
{intro_markdown}

## 比较分析
{comparison body}

## 研究空白
{gaps body}

## 未来方向
{future body}

## 结论
{conclusion_markdown}
```

如果正文中还需要小节，如“文本分类方法比较”“情感分析技术比较”，则继续作为 `比较分析` 之下的二级或三级标题存在。

### 2.3 `review_markdown` 的定位下调

建议将 `review_markdown` 从“最终真值”降级为：

1. agent 生成的整稿候选文本
2. 调试与人工比对材料
3. 可选的 editor 输入之一

正式产物则以 runtime 基于结构化字段重建后的版本为准。

---

## Section 3：新增全文编辑角色

### 3.1 新角色：`review_editor`

新增 `review_editor`，放在：

`planner -> comparator -> section_writer -> intro_conclusion_writer -> review_editor -> auditor`

### 3.2 `review_editor` 的职责

它负责：

1. 检查全文表达是否连贯。
2. 检查章节之间过渡是否自然。
3. 检查术语、风格、标题语言是否一致。
4. 对不改变事实含义的表达层问题进行统一修订。

它不负责：

1. 新增核心 claim。
2. 修改引用归属。
3. 重做章节规划。
4. 审计放行。

### 3.3 为什么不让 `auditor` 来做这件事

因为 `auditor` 的职责应该保持单一：

1. 它是质量门，而不是修改器。
2. 审计角色一旦兼任修订，`ok=false` 与“修完了再放行”的边界会变得模糊。
3. 保持 `auditor` 只审不改，才便于后续引入自动回流机制时维持清晰的控制流。

### 3.4 为什么不让 `intro_conclusion_writer` 兼任这件事

因为这会造成：

1. 标题生成、首尾写作、整稿组装、全文润色四种职责混在一个 agent 里。
2. 出问题时难以判断是“首尾内容差”还是“全文编辑差”。
3. 当它修改正文表达时，容易破坏上游 `section_drafts` 与 `claim_citation` 的对应关系。

---

## Section 4：角色边界冻结

本轮建议冻结如下角色边界：

### Planner

负责：

1. 章节结构规划
2. 中文 canonical section title
3. 覆盖论文分配

不负责：

1. 全文标题
2. 正文润色

### Section Writer

负责：

1. 按章节生成正文草稿
2. 同步产出对齐的 `claim_citation`

不负责：

1. 全文标题
2. 全文一致性修订
3. 自行决定 canonical section title

### Intro / Conclusion Writer

负责：

1. 生成 `review_title`
2. 撰写引言
3. 撰写结论
4. 生成整稿候选 `review_markdown`

不负责：

1. 作为最终全文编辑真值
2. 审计放行

### Review Editor

负责：

1. 全文表达层统一
2. 标题语言一致性
3. 跨章节逻辑与衔接修订

不负责：

1. 新增事实
2. 改写引用归属
3. 审计

### Auditor

负责：

1. 最终质量审计
2. 阈值判定
3. 问题定位与放行判断

不负责：

1. 修改正文
2. 修正结构
3. 生成标题

---

## Section 5：需要同步修改的规范点

若后续按本设计进入实现，至少需要同步以下规范：

1. `runtime.py` 中默认 `required_sections`
2. `planner` prompt 中对章节标题与 required sections 的说明
3. `intro_conclusion_writer` 合同与 prompt
4. 最终 review 的 runtime 装配逻辑
5. 主流程编排顺序
6. `auditor` 文档和测试中“只审不改”的角色说明

## Section 6：本轮明确不做

本设计当前明确不做：

1. 不把 `auditor` 改造成修订器。
2. 不引入自动审计失败回流。
3. 不在本轮重写 `claim_citation` 生产逻辑。
4. 不在本轮决定 `future` 与 `conclusion` 是否完全迁出 `section_writer`。
5. 不在本轮处理中文标题之外的版式美化问题。

## 总结

本轮设计的核心结论是：

1. **全文标题应交给 `intro_conclusion_writer`。**
2. **章节标题应交给 `planner`，并统一切换为中文 canonical title。**
3. **`auditor` 应保持只审不改。**
4. **需要新增 `review_editor` 来承担全文连贯性与逻辑一致性修订。**
5. **正式的 `final_review.md` 应由 runtime 基于结构化字段装配，而不是直接信任自由生成的整篇 markdown。**

