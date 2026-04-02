# 中文综述语言约束设计

## 1. 背景

当前真实链路中，`section_writer` 与 `intro_conclusion_writer` 生成的正文存在明显的中英混写问题。根因不是单一 agent 突然漂移，而是：

1. prompt 没有明确要求正文必须使用中文学术写作；
2. `section_writer` 已经会生成英文正文片段；
3. `intro_conclusion_writer` 会继续吸收上游 `section_drafts` 的语言分布，从而把全局引言、结论与最终 `review_markdown` 一并带向英文。

## 2. 目标

将最终综述的正文语言约束收紧为：

1. `section_writer` 生成的 `section_drafts[].markdown` 默认使用中文学术写作；
2. `section_writer` 生成的 `claim_citation.claim_text` 与正文语言一致，默认使用中文；
3. `intro_conclusion_writer` 生成的 `intro_markdown`、`conclusion_markdown`、`review_markdown` 默认使用中文学术写作；
4. 引用标签、`paper_id`、英文论文标题、模型名、缩写和必要术语可以保留原文，不强制翻译。

## 3. 设计决策

本次优先选择“收紧 prompt 行为约束”，而不是增加运行时后处理翻译层。

原因：

1. 语言问题发生在生成阶段，不是结构校验阶段；
2. 用后处理强行翻译会破坏引用标签、术语和 claim 对齐；
3. 当前架构里 prompt 本来就承担 agent 行为层语义，语言策略属于 prompt 应负责的范围。

## 4. 实现范围

本次只做以下改动：

1. 修改 `prompts/section_writer.md`；
2. 修改 `prompts/intro_conclusion_writer.md`；
3. 新增一个回归测试文件，检查这两个 prompt 中存在明确的中文输出约束与允许保留原文的例外说明；
4. 更新 `README.md` 与 `docs/architecture/current-system-architecture.md` 中对当前输出语言策略的说明。

本次不做以下改动：

1. 不修改 `review_pipeline/agent_contracts/*.py`；
2. 不修改 `schemas/*.schema.json`；
3. 不修改 `docs/architecture/agent-io-contracts.md`；
4. 不修改 `docs/plans/07-target-multi-agent-implementation-spec.md`。

## 5. 验证方式

验证分两层：

1. 离线回归测试：确保 prompt 文本中存在稳定的中文输出要求；
2. 真实链路回放：复用已有 `runs/dev_topic001` 的上游产物，重新运行 `section_writer` 与 `intro_conclusion_writer`，检查新产出的正文是否切回中文。
