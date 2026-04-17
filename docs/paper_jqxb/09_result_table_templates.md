# 结果表模板与记录字段

## 1. 文档目的

本文档用于统一后续实验记录、judge 评分记录和论文结果表的字段口径。

目标是避免后面出现以下问题：

1. 运行结果有了，但不知道怎么汇总。
2. judge 分数有了，但字段不统一。
3. 论文表格临时拼凑，导致条件名、指标名和实验日志不一致。

## 2. 原始运行记录表

建议文件名：

`single_multi_run_registry.csv`

建议字段：

| 字段名 | 含义 |
|---|---|
| `run_id` | 本次运行唯一标识 |
| `topic_id` | 主题编号 |
| `condition_id` | `SA-A / SA-H / MA-A / MA-H` |
| `architecture` | `single_agent / multi_agent` |
| `highlight_setting` | `abstract_only / abstract_plus_highlights` |
| `representation` | `none / r1` |
| `injection_mode` | `none / all_highlight_consumers / na_for_single_agent` |
| `generator_family` | 生成模型家族 |
| `generator_model` | 生成模型名称 |
| `seed` | 运行随机种子 |
| `prompt_version` | 生成提示词版本 |
| `input_path` | 输入包路径 |
| `output_json_path` | 解析后的输出 JSON 路径 |
| `output_markdown_path` | 最终综述 Markdown 路径 |
| `word_count` | 正文字数 |
| `status` | `success / fail / partial` |
| `notes` | 备注 |

## 3. Judge 绝对评分记录表

建议文件名：

`judge_absolute_scores.csv`

建议字段：

| 字段名 | 含义 |
|---|---|
| `judge_record_id` | 评分记录唯一标识 |
| `judge_family` | judge 模型家族 |
| `judge_model` | judge 模型名称 |
| `judge_prompt_version` | judge 提示词版本 |
| `topic_id` | 主题编号 |
| `candidate_id` | 候选结果编号 |
| `condition_id` | `SA-A / SA-H / MA-A / MA-H` |
| `coverage` | 关键信息覆盖度分数 |
| `contribution_recognition` | 核心贡献识别分数 |
| `cross_paper_synthesis` | 跨文献综合分数 |
| `structure_coherence` | 结构逻辑分数 |
| `academic_writing` | 学术表达分数 |
| `research_gap_quality` | 研究空白分数 |
| `grounding` | 事实依据分数 |
| `overall_summary` | 总体评价 |
| `confidence` | judge 自报置信度 |

## 4. Judge 成对比较记录表

建议文件名：

`judge_pairwise_preferences.csv`

建议字段：

| 字段名 | 含义 |
|---|---|
| `pair_record_id` | 成对比较记录唯一标识 |
| `judge_family` | judge 模型家族 |
| `judge_model` | judge 模型名称 |
| `topic_id` | 主题编号 |
| `candidate_a_id` | 候选 A |
| `candidate_b_id` | 候选 B |
| `condition_a` | 条件 A |
| `condition_b` | 条件 B |
| `pairwise_winner` | `A / B / tie` |
| `pairwise_margin` | `slight / clear / strong` |
| `coverage_pref` | 该维度偏好 |
| `contribution_pref` | 该维度偏好 |
| `synthesis_pref` | 该维度偏好 |
| `structure_pref` | 该维度偏好 |
| `writing_pref` | 该维度偏好 |
| `gap_pref` | 该维度偏好 |
| `grounding_pref` | 该维度偏好 |
| `overall_reason` | 总体理由 |
| `confidence` | judge 自报置信度 |

## 5. 人工评测记录表

建议文件名：

`human_review_scores.csv`

建议字段：

| 字段名 | 含义 |
|---|---|
| `reviewer_id` | 评审编号 |
| `topic_id` | 主题编号 |
| `candidate_id` | 候选结果编号 |
| `condition_id` | 条件编号 |
| `coverage` | 关键信息覆盖度 |
| `contribution_recognition` | 核心贡献识别 |
| `cross_paper_synthesis` | 跨文献综合 |
| `structure_coherence` | 结构逻辑 |
| `academic_writing` | 学术表达 |
| `research_gap_quality` | 研究空白 |
| `grounding` | 事实依据 |
| `overall_comment` | 总评 |

## 6. 论文主文表模板

### 表 1 实验条件定义表

| 条件编号 | 架构 | 输入信息 | 研究亮点设置 | 说明 |
|---|---|---|---|---|
| SA-A | 单智能体 | 摘要 | 无 | 单次调用生成完整综述 |
| SA-H | 单智能体 | 摘要+研究亮点 | `R1` | 单次调用生成完整综述 |
| MA-A | 多智能体 | 摘要 | `none + none` | 主流程中所有阶段不可见研究亮点 |
| MA-H | 多智能体 | 摘要+研究亮点 | `R1 + all_highlight_consumers` | 当前全部研究亮点消费节点可见研究亮点 |

### 表 2 评价维度与评分规则表

| 维度 | 含义 | 评分范围 | 是否进入主结果表 |
|---|---|---|---|
| 关键信息覆盖度 | 是否覆盖主要研究方向与代表性工作 | 1-5 | 是 |
| 核心贡献识别准确性 | 是否准确抓住论文贡献点 | 1-5 | 是 |
| 跨文献综合与比较深度 | 是否形成横向比较 | 1-5 | 是 |
| 结构逻辑与篇章连贯性 | 是否结构清晰、逻辑顺畅 | 1-5 | 是 |
| 学术表达规范性 | 是否符合中文学术综述表达 | 1-5 | 是 |
| 研究空白提炼质量 | 是否能提出有针对性的研究空白 | 1-5 | 可选 |
| 事实依据充分性 | 是否存在无根据概括 | 1-5 | 可选 |

### 表 3 主实验结果表

| 条件 | Coverage | Contribution | Synthesis | Structure | Writing | Gap | Grounding | Overall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SA-A |  |  |  |  |  |  |  |  |
| SA-H |  |  |  |  |  |  |  |  |
| MA-A |  |  |  |  |  |  |  |  |
| MA-H |  |  |  |  |  |  |  |  |

### 表 4 主效应与交互效应分析表

| 指标 | 架构主效应 | 研究亮点主效应 | 交互效应 | p 值 | 效应量 |
|---|---:|---:|---:|---:|---:|
| Coverage |  |  |  |  |  |
| Contribution |  |  |  |  |  |
| Synthesis |  |  |  |  |  |
| Structure |  |  |  |  |  |
| Writing |  |  |  |  |  |

### 表 5 失败案例分类表

| 失败类型 | 定义 | 常见于哪些条件 | 代表性表现 | 后续改进方向 |
|---|---|---|---|---|
| 逐篇罗列 | 只做文献拼接，缺少比较 |  |  |  |
| 贡献误判 | 没抓住论文真正重点 |  |  |  |
| 研究空白空泛 | 空白与正文脱节 |  |  |  |
| 无依据概括 | 出现支撑不足结论 |  |  |  |
| 结构松散 | 章节之间缺少推进关系 |  |  |  |

## 7. 附表模板

### 表 A1 Judge 模型一致性表

| 维度 | Judge 1 vs Judge 2 | Judge 1 vs Human | Judge 2 vs Human |
|---|---:|---:|---:|
| Coverage |  |  |  |
| Contribution |  |  |  |
| Synthesis |  |  |  |
| Structure |  |  |  |
| Writing |  |  |  |

### 表 A2 自动指标结果表

| 条件 | 章节完整率 | 长度合规率 | 引用覆盖率 | Unsupported Claim Rate | Reference Consistency |
|---|---:|---:|---:|---:|---:|
| SA-A |  |  |  |  |  |
| SA-H |  |  |  |  |  |
| MA-A |  |  |  |  |  |
| MA-H |  |  |  |  |  |

## 8. 结果填表顺序建议

建议后续按以下顺序填表：

1. 先填运行记录表
2. 再填 judge 原始评分表
3. 再计算聚合结果
4. 最后回填论文主文表

这样可以避免出现“论文表里有数字，但找不到来源记录”的问题。
