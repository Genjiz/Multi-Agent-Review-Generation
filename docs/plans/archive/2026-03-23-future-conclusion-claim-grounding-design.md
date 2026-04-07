# Future / Conclusion Claim Grounding Design

**背景**

当前真实链路中，`section_writer` 在 `future` 与 `conclusion` 章节容易产出“高层综合性论断”，这些论断虽然有 `claim_text` 与 `cited_paper_ids`，但经常缺少可追溯的 `evidence_spans`。这会导致：

1. `claim_citation` 与正文的可审计性下降。
2. `auditor` 将相当一部分论断判定为 unsupported。
3. 最终综述在“总结/展望”章节中出现证据约束不足的问题。

**目标**

在不重构整体 agent 流程的前提下，为 `future` 与 `conclusion` 章节建立更严格的 claim grounding 闭环，使 `section_writer` 能够：

1. 优先生成带有明确 `evidence_spans` 的总结/展望型论断。
2. 在首次输出不合格时，自动对当前章节执行一次局部修复。
3. 在修复仍失败时，至少保证合同与局部质量规则一致，不再静默放过明显失配的 claim。

## 方案比较

### 方案 A：仅靠 prompt 收紧

优点：
1. 改动最小。
2. 不引入新的运行时逻辑。

缺点：
1. 无法稳定应对真实模型漂移。
2. 失败时没有自动补救手段。

### 方案 B：prompt 收紧 + 运行时局部验证 + 单次局部修复

优点：
1. 保留当前 per-section 调用结构，不引入新 agent。
2. 能把问题尽量收敛在 `section_writer` 内部，而不是推迟到 `auditor`。
3. 失败路径清晰，可控。

缺点：
1. 会让 `section_writer` 增加一次可选重试。
2. 需要为修复回合引入额外输入语义。

### 方案 C：新增独立 claim-grounder agent

优点：
1. 职责更纯。
2. 长期更适合做复杂证据对齐。

缺点：
1. 当前阶段过重。
2. 会扩大主流程改动面与实验变量。

**推荐：方案 B。**

## 设计决策

### 1. 在 `section_writer` 中保留 claim grounding 闭环

`claim_citation` 当前由 `section_writer` 首次产出，因此 `future` / `conclusion` 的 grounding 问题也应首先在这一层解决，而不是交给 `auditor` 做被动报错。

### 2. 为 `section_writer` 输入合同增加可选修复上下文

在 `SectionWriterInput` 中增加两个可选字段：

1. `revision_request`
2. `previous_output`

语义如下：

1. 默认为空，表示首次写作。
2. 若存在，则表示这是对同一 `section` 的单次局部修复。
3. `revision_request` 用于告诉模型哪些 claim 或正文段落不满足 grounding 要求。
4. `previous_output` 用于让模型在原结果基础上修，而不是整章重写。

### 3. 为 `future` / `conclusion` 定义更严格的局部校验规则

仅对 `section_id in {"future", "conclusion"}` 的章节启用附加规则：

1. 若某条 claim 的 `status == "supported"`，则 `evidence_spans` 不能为空。
2. 若某条 claim 缺少 `cited_paper_ids`，直接视为无效 claim。
3. `future` 中的 claim 必须能够追溯到已识别的局限、空白或趋势，不允许纯口号式表述。
4. `conclusion` 中不允许新增前文未出现过、又没有证据支撑的新发现。

### 4. 运行时只允许一次局部修复

每个 section 的执行流程改为：

1. 首次调用 `section_writer`
2. 规范化与合同校验
3. 对 `future` / `conclusion` 执行局部 grounding 校验
4. 若失败，则带上 `revision_request + previous_output` 再调用一次
5. 若仍失败，则抛错，不静默吞掉问题

这样可以避免无限修复循环，同时保持错误暴露明确。

### 5. Prompt 要显式区分首次写作与修复回合

`prompts/section_writer.md` 需要补充两类规则：

1. `future` / `conclusion` 的 claim-grounding 规则。
2. 若输入包含 `revision_request` 与 `previous_output`，则必须优先做局部修复，而不是重写无关部分。

## 测试策略

1. 先补运行时回归测试，复现 `future` section 首次输出缺少 `evidence_spans`，第二次修复成功的路径。
2. 补 prompt 回归测试，确保 `section_writer` prompt 明确写出 `future` / `conclusion` grounding 规则。
3. 跑全量测试。
4. 用真实链路重跑 `section_writer -> intro_conclusion_writer -> auditor`。

## 文档影响

这次会影响正式输入合同与当前实现说明，因此需要更新：

1. `docs/architecture/agent-io-contracts.md`
2. `docs/architecture/current-system-architecture.md`

如果 README 中的 agent 行为说明发生变化，也要同步补充。
