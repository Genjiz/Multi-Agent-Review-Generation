# 主 judge 与专家角色模拟评价 rubric 重构设计

## 1. 背景

当前主 judge 与 `LLM 专家角色模拟评价` 已具备执行链路，但在真实开跑后暴露出三类直接问题：

1. 主 judge 采用 `1-5` 离散评分，分辨率偏低，容易出现高分聚集与满分饱和。
2. 实际 prompt 只给出维度名称，没有把维度定义、评分锚点和打分边界显式提供给模型。
3. 主 judge 与专家角色模拟评价都包含“研究空白提炼质量”，该维度过度绑定固定章节结构，不适合作为通用的整体质量维度。

其中第 2 点最关键。即使不调整分值范围，只靠维度名打分也会导致不同 judge 对维度含义各自脑补，从而削弱跨模型评分的一致性与可解释性。

## 2. 设计目标

本轮重构的目标是：

1. 把主 judge 与专家角色模拟评价统一升级为 `1-10` 分制。
2. 从两套评价体系中都移除“研究空白提炼质量”。
3. 把维度解释、评分锚点与操作规则直接写入真实执行 prompt，而不是只保存在文档中。
4. 使代码校验、结果表字段、rubric 文档和运行手册全部与新评分协议保持一致。
5. 明确当前已落盘的部分主 judge 结果在新协议下失效，后续需清理并重跑。

## 3. 核心设计决策

### 3.1 主 judge 维度收口

主 judge 从 7 维调整为 6 维：

1. `coverage`：关键信息覆盖度
2. `contribution_recognition`：核心贡献识别准确性
3. `cross_paper_synthesis`：跨文献综合与比较深度
4. `structure_coherence`：结构逻辑与篇章连贯性
5. `academic_writing`：学术表达规范性
6. `grounding`：事实依据充分性

删除：

1. `research_gap_quality`

删除理由：

1. 该维度过度依赖固定章节模板。
2. 它与“跨文献综合与比较深度”高度相关，容易形成重复奖励。
3. 它会把“写了研究空白段”误当作“整体综述更优”的通用证据。

### 3.2 专家角色模拟评价维度收口

专家角色模拟评价从 4 维调整为 3 维：

1. `cross_paper_synthesis`：跨文献综合质量
2. `grounding`：事实依据充分性
3. `scholarly_support_value`：科研辅助价值

同样删除：

1. `research_gap_quality`

这样可避免让补充性评价再次被固定章节结构牵引。

### 3.3 评分范围升级

主 judge 与专家角色模拟评价都改为 `1-10` 分制。

原因：

1. 为高分区样本提供更细的区分度。
2. 降低 `1-5` 分制下的饱和风险。
3. 提升后续均值、标准差、置信区间与成对比较的解释力。

### 3.4 Prompt 内嵌 rubric

真实执行 prompt 必须直接包含：

1. 每个维度的定义
2. `1-3 / 4-7 / 8-10` 的分档锚点
3. judge 只能基于输入综述及其给定材料打分，不得引入外部知识
4. 不能因语言流畅而忽略 grounding 风险
5. 输出必须是单个 JSON 对象

文档中的 [08_judge_rubric.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/08_judge_rubric.md) 继续作为冻结说明文档保留，但不再是模型唯一能看到的 rubric 承载体。

## 4. 对已有结果的影响

本轮重构不会影响：

1. 已完成的 36 篇生成综述
2. claim-citation 审计指标
3. 生成矩阵登记表 `runs/experiment_run_registry.csv`

本轮重构会直接使以下结果失效：

1. 当前所有旧协议下的 `evaluation/*_absolute/` 结果
2. 后续任何基于旧协议产生的 `judge_absolute_scores.csv/json`
3. 后续任何基于旧协议产生的 `llm_expert_simulation_scores.csv/json`
4. 旧协议下的 `runs/aggregated/` 聚合结果

因此，在新协议正式生效后，必须先清理旧评价结果，再重新运行主 judge、专家角色模拟评价和聚合脚本。

## 5. 受影响文件

预计至少涉及：

1. `prompts/review_absolute_judge.md`
2. `review_pipeline/evaluation/absolute_judge.py`
3. `tests/test_review_absolute_judge.py`
4. `prompts/review_expert_simulation.md`
5. `review_pipeline/evaluation/expert_simulation.py`
6. `tests/test_expert_simulation.py`
7. `review_pipeline/experiments/judge_matrix.py`
8. `review_pipeline/experiments/expert_simulation_matrix.py`
9. `docs/paper_jqxb/04_experiment_design.md`
10. `docs/paper_jqxb/08_judge_rubric.md`
11. `docs/paper_jqxb/09_result_table_templates.md`
12. `docs/paper_jqxb/10_experiment_runbook.md`
13. `README.md`
14. `docs/architecture/current-system-architecture.md`

## 6. 非目标

本轮不处理以下事项：

1. 不修改生成阶段的提示词与 agent 行为。
2. 不新增新的 judge 维度。
3. 不重新设计统计方法本身，只更新其输入字段。
4. 不在本轮把审计指标并入主 judge 打分。
5. 不修改论文正文中的具体数值结果，正文回填应在新一轮评价和聚合完成后进行。

## 7. 验收标准

完成后应满足：

1. 主 judge 与专家角色模拟评价都不再出现 `research_gap_quality`。
2. 两套评价都使用 `1-10` 分制，并在代码中强校验。
3. 实际 prompt 中包含维度解释与评分锚点，而不只列维度名称。
4. 相关测试通过，且旧 `1-5` / `research_gap_quality` 输出会被拒绝。
5. 文档、结果表模板和运行手册都与新口径一致。
6. 当前旧协议下的 partial judge 结果被清理，并按新协议重新开跑。
