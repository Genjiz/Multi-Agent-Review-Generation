# 结果表模板与记录字段

## 1. 文档目的

本文档用于统一多模型正式实验中的原始记录表、聚合表与论文主文表字段，避免后续出现：

1. 运行完成后无法稳定聚合
2. 主 judge、审计指标与补充性评价字段彼此混淆
3. 论文表格与脚本导出字段不一致

## 2. 原始运行登记表

建议文件名：

`experiment_run_registry.csv`

建议字段：

| 字段名 | 含义 |
|---|---|
| `run_id` | 单次生成运行标识 |
| `candidate_id` | 候选综述编号 |
| `topic_id` | 主题标识 |
| `topic_title` | 论文正文使用的主题表述 |
| `generator_profile` | 生成模型档案名 |
| `condition_id` | `SA-A / SA-H / MA-A / MA-H` |
| `architecture` | `single_agent / multi_agent` |
| `representation` | `none / r1` |
| `highlight_injection_mode` | `none / all_highlight_consumers` 等 |
| `run_index` | 同层重复编号 |
| `run_dir` | 运行目录 |
| `review_file` | 最终综述路径 |
| `reference_registry_file` | 引文注册表路径 |
| `claim_citation_file` | claim trace 路径（单智能体可为空） |
| `audit_summary_file` | 审计结果路径（单智能体可为空） |
| `claim_level_citation_coverage` | 论断级引用覆盖率 |
| `unsupported_claim_rate` | 弱支撑论断比例 |
| `audit_passed` | 审计是否通过 |
| `reference_registry_consistency` | 引文注册表一致性 |

## 3. 主 judge 评分记录表

建议文件名：

`judge_absolute_scores.csv`

建议字段：

| 字段名 | 含义 |
|---|---|
| `run_id` | 对应生成运行标识 |
| `candidate_id` | 候选综述编号 |
| `topic_id` | 主题标识 |
| `generator_profile` | 生成模型档案 |
| `judge_profile` | judge 模型档案 |
| `condition_id` | 实验条件 |
| `architecture` | 生成架构 |
| `representation` | 输入表征 |
| `review_file` | 被评分综述路径 |
| `reference_registry_file` | 被评分注册表路径 |
| `judge_model` | judge 实际模型名 |
| `coverage` | 关键信息覆盖度 |
| `contribution_recognition` | 核心贡献识别准确性 |
| `cross_paper_synthesis` | 跨文献综合与比较深度 |
| `structure_coherence` | 结构逻辑与篇章连贯性 |
| `academic_writing` | 学术表达规范性 |
| `research_gap_quality` | 研究空白提炼质量 |
| `grounding` | 事实依据充分性 |
| `overall_mean` | 7 个维度均值 |
| `confidence_mean` | judge 自报置信度 |

## 4. LLM 专家角色模拟评价记录表

建议文件名：

`llm_expert_simulation_scores.csv`

建议字段：

| 字段名 | 含义 |
|---|---|
| `run_id` | 对应生成运行标识 |
| `candidate_id` | 候选综述编号 |
| `topic_id` | 主题标识 |
| `generator_profile` | 生成模型档案 |
| `condition_id` | 实验条件 |
| `judge_profile` | 模拟专家评价模型档案 |
| `selection_reason` | 抽样原因，固定为 `median_overall` |
| `cross_paper_synthesis` | 跨文献综合质量 |
| `research_gap_quality` | 研究空白提炼质量 |
| `grounding` | 事实依据充分性 |
| `scholarly_support_value` | 科研辅助价值 |
| `overall_mean` | 4 个维度均值 |

## 5. 聚合结果文件

建议文件：

1. `experiment_summary.json`
2. `paper_tables/condition_summary.csv`
3. `paper_tables/pairwise_tests.csv`
4. `paper_tables/audit_summary.csv`
5. `paper_tables/expert_simulation_summary.csv`

`experiment_summary.json` 至少应包含以下键：

1. `condition_summary`
2. `pairwise_tests`
3. `judge_icc`
4. `judge_stability`
5. `audit_summary`
6. `expert_simulation_summary`

## 6. 论文主文表模板

### 表 1 正式实验矩阵

| 条件 | 架构 | 输入信息 | 生成模型 | 重复次数 |
|---|---|---|---|---:|
| SA-A | 单智能体 | 摘要与基础元数据 | DeepSeek / MiniMax / GLM | 3 |
| SA-H | 单智能体 | 摘要、基础元数据与研究亮点 | DeepSeek / MiniMax / GLM | 3 |
| MA-A | 多智能体 | 摘要与基础元数据 | DeepSeek / MiniMax / GLM | 3 |
| MA-H | 多智能体 | 摘要、基础元数据与研究亮点 | DeepSeek / MiniMax / GLM | 3 |

### 表 2 主 judge 条件级结果表

| 条件 | n | Coverage | Contribution | Synthesis | Structure | Writing | Gap | Grounding | Overall | 95% CI |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| SA-A |  |  |  |  |  |  |  |  |  |  |
| SA-H |  |  |  |  |  |  |  |  |  |  |
| MA-A |  |  |  |  |  |  |  |  |  |  |
| MA-H |  |  |  |  |  |  |  |  |  |  |

### 表 3 关键成对比较结果

| 条件对 | 方法 | n(A) | n(B) | Mean(A) | Mean(B) | Statistic | p 值 | Effect Size |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| MA-H vs MA-A |  |  |  |  |  |  |  |  |
| SA-H vs SA-A |  |  |  |  |  |  |  |  |
| MA-H vs SA-H |  |  |  |  |  |  |  |  |
| MA-A vs SA-A |  |  |  |  |  |  |  |  |

### 表 4 审计指标结果表

| 条件 | n | Claim-Level Citation Coverage | Unsupported Claim Rate | Audit Pass Rate |
|---|---:|---:|---:|---:|
| MA-A |  |  |  |  |
| MA-H |  |  |  |  |

注：单智能体条件当前不提供与多智能体对齐的 claim trace，因此不进入该表的严格对照。

### 表 5 LLM 专家角色模拟评价结果表

| 条件 | n | Cross-Paper Synthesis | Research Gap Quality | Grounding | Scholarly Support Value | Overall |
|---|---:|---:|---:|---:|---:|---:|
| SA-A |  |  |  |  |  |  |
| SA-H |  |  |  |  |  |  |
| MA-A |  |  |  |  |  |  |
| MA-H |  |  |  |  |  |  |

### 表 6 Judge 一致性与稳定性表

| 指标 | 方法 | 数值 | 说明 |
|---|---|---:|---|
| 主评价总分一致性 | ICC(2,1) |  | DeepSeek / MiniMax / GLM 三类 judge |
| Judge 稳定性 |  |  | 若无重复打分则明确写“本轮无额外重复” |

## 7. 案例分析模板

### 表 A1 弱支撑论断案例链路

| 条件 | 生成模型 | 原始研究亮点 | 比较维度/比较陈述 | 最终研究空白句 | unsupported 标记 |
|---|---|---|---|---|---|
| MA-H |  |  |  |  |  |

## 8. 填表顺序建议

建议按以下顺序回填：

1. 先生成 `experiment_run_registry.csv`
2. 再生成 `judge_absolute_scores.csv`
3. 再生成 `llm_expert_simulation_scores.csv`
4. 由聚合脚本导出 `experiment_summary.json` 与 `paper_tables/*.csv`
5. 最后把论文主文表回填到稿件
