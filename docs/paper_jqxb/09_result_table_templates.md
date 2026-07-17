# 结果表模板与记录字段

## 1. 文档目的

本文档用于统一多模型正式实验中的原始记录表、聚合表与论文主文表字段，避免后续出现：

1. 运行完成后无法稳定聚合
2. 大模型多维评分字段与论文表格口径不一致
3. 论文主文仍保留已删除的补充评价表格

## 2. 原始运行登记表

建议文件名：

`experiment_run_registry.csv`

建议字段：

| 字段名 | 含义 |
|---|---|
| `run_id` | 单次生成运行唯一标识；候选综述级统计建议以该字段作为唯一键 |
| `candidate_id` | 条件内候选综述编号，可跨生成模型重复，不宜单独作为全局唯一键 |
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
| `reference_registry_file` | 参考文献注册表路径 |

## 3. 大模型多维评分记录表

建议文件名：

`judge_absolute_scores.csv`

建议字段：

| 字段名 | 含义 |
|---|---|
| `run_id` | 对应生成运行唯一标识；候选综述级统计建议以该字段作为唯一键 |
| `candidate_id` | 条件内候选综述编号，可跨生成模型重复，不宜单独作为全局唯一键 |
| `topic_id` | 主题标识 |
| `generator_profile` | 生成模型档案 |
| `judge_profile` | 评价器模型档案 |
| `condition_id` | 实验组合标识（字段名沿用 `condition_id`） |
| `architecture` | 生成架构 |
| `representation` | 输入表征 |
| `review_file` | 被评分综述路径 |
| `judge_model` | 评价器实际模型名 |
| `coverage` | 关键信息覆盖度 |
| `contribution_recognition` | 核心贡献识别准确性 |
| `cross_paper_synthesis` | 跨文献综合与比较深度 |
| `structure_coherence` | 结构逻辑与篇章连贯性 |
| `academic_writing` | 学术表达规范性 |
| `grounding` | 事实依据充分性 |
| `overall_mean` | 6 个维度均值 |
| `confidence_mean` | 评价器自报置信度 |

## 4. 聚合结果文件

建议文件：

1. `experiment_summary.json`
2. `paper_tables/condition_summary.csv`
3. `paper_tables/pairwise_tests.csv`
4. `paper_tables/dimension_summary.csv`
5. `paper_tables/expert_simulation_summary.csv`

`experiment_summary.json` 至少应包含以下键：

1. `condition_summary`
2. `pairwise_tests`
3. `dimension_summary`
4. `expert_simulation_summary`

## 5. 论文主文表模板

### 表 1 正式实验矩阵

| 条件 | 架构 | 输入信息 | 生成模型 | 重复次数 |
|---|---|---|---|---:|
| SA-A | 单智能体 | 摘要与基础元数据 | deepseek-reasoner / glm-5 / MiniMax-M2.7 | 3 |
| SA-H | 单智能体 | 摘要、基础元数据与研究亮点 | deepseek-reasoner / glm-5 / MiniMax-M2.7 | 3 |
| MA-A | 多智能体 | 摘要与基础元数据 | deepseek-reasoner / glm-5 / MiniMax-M2.7 | 3 |
| MA-H | 多智能体 | 摘要、基础元数据与研究亮点 | deepseek-reasoner / glm-5 / MiniMax-M2.7 | 3 |

### 表 2 大模型多维评分维度定义

| 维度 | 核心含义 | 评分关注点 | 典型失分表现 |
|---|---|---|---|
| 关键信息覆盖度 | 是否覆盖主题下主要研究方向与代表性工作 | 是否遗漏关键类别、代表性论文与主要技术脉络 | 只罗列局部论文或忽略重要方向 |
| 核心贡献识别准确性 | 是否准确概括各论文的主要贡献与差异 | 是否把背景叙述误当作贡献，是否存在贡献混淆 | 贡献错配、贡献泛化过度 |
| 跨文献综合与比较深度 | 是否形成跨论文比较而非逐篇罗列 | 是否能概括共性、差异、演进关系与研究空白 | 只有串行摘要，缺少比较句 |
| 结构逻辑与篇章连贯性 | 是否具备清晰章节组织与上下文衔接 | 是否存在结构跳跃、段落失衡或论述断裂 | 章节失衡、过渡生硬 |
| 学术表达规范性 | 是否符合综述写作风格与学术语言要求 | 是否表述准确、克制、规范且避免口语化 | 口语化、主观化或模板化表达 |
| 事实依据充分性 | 论述是否与输入论文内容保持一致 | 是否存在过度概括、事实漂移或支撑不足 | 超出原文信息、结论漂移 |

### 表 3 大模型多维评分结果表

| 实验组合 | 评分记录数 | 覆盖度 | 贡献识别 | 跨文献综合 | 结构连贯 | 学术表达 | 事实依据 | 总体均值 | 95% 置信区间 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| SA-A |  |  |  |  |  |  |  |  |  |
| SA-H |  |  |  |  |  |  |  |  |  |
| MA-A |  |  |  |  |  |  |  |  |  |
| MA-H |  |  |  |  |  |  |  |  |  |

### 表 4 关键成对比较结果

| 实验组合对 | 比较重点 | 评分记录数(A) | 评分记录数(B) | 均值(A) | 均值(B) | 差值 | t 值 | p 值 | 效应量(d) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| MA-H vs MA-A | 研究亮点在多智能体中的增益 |  |  |  |  |  |  |  |  |
| SA-H vs SA-A | 研究亮点在单智能体中的增益 |  |  |  |  |  |  |  |  |
| MA-H vs SA-H | 架构差异在引入研究亮点输入时的表现 |  |  |  |  |  |  |  |  |
| MA-A vs SA-A | 架构差异在未引入研究亮点输入时的表现 |  |  |  |  |  |  |  |  |

### 表 5 全量模拟专家评价结果表

| 实验组合 | 评分记录数 | 总体均值 | 研究启发价值 | 阅读效率增益 | 科研辅助价值 | 95% 置信区间 |
|---|---:|---:|---:|---:|---:|---|
| SA-A |  |  |  |  |  |  |
| SA-H |  |  |  |  |  |  |
| MA-A |  |  |  |  |  |  |
| MA-H |  |  |  |  |  |  |

### 表 6 代表性案例分析模板

| 条件 | 生成模型 | 原始研究亮点 | 代表性综述段落 | 对应评分维度 | 说明 |
|---|---|---|---|---|---|
| MA-H |  |  |  |  |  |

## 6. 填表顺序建议

建议按以下顺序回填：

1. 先生成 `experiment_run_registry.csv`
2. 再生成 `judge_absolute_scores.csv`
3. 由聚合脚本导出 `experiment_summary.json` 与 `paper_tables/*.csv`
4. 最后按表 1 至表 5 的顺序回填论文主文
