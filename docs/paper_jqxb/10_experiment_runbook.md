# 实验运行手册

## 1. 文档目的

本文档用于定义从“生成候选综述”到“得到论文结果表”的完整执行顺序。

目标是让后续实现和开跑都遵循同一套流程，而不是边跑边定规则。

## 2. 总体阶段

建议把实验拆成 6 个阶段：

1. 冻结实验输入
2. 生成四组候选综述
3. 做基础质量检查
4. 运行 judge 评分
5. 汇总与统计分析
6. 回填论文图表与案例

## 3. 阶段 1：冻结实验输入

### 3.1 输入对象

在正式开跑前，需要冻结以下内容：

1. `topic_id` 列表
2. 每个 `topic_id` 对应的 `papers.jsonl`
3. `SA-A`、`SA-H`、`MA-A`、`MA-H` 四个条件定义
4. 多智能体正式生成模型
5. 单智能体正式生成模型
6. judge 模型家族
7. prompt 版本号

### 3.2 输入冻结原则

1. 主实验集一旦确定，不再边跑边换主题。
2. 同一轮实验中，不得临时修改单智能体 prompt。
3. 同一轮实验中，不得临时修改 judge rubric。
4. 若必须修改，必须升版本并重新记录。

## 4. 阶段 2：生成四组候选综述

### 4.1 运行顺序建议

建议按以下顺序生成：

1. `MA-A`
2. `MA-H`
3. `SA-A`
4. `SA-H`

原因：

1. 多智能体两组是本文主结论核心，应优先跑通。
2. 单智能体两组作为补充对照，可在主线稳定后补齐。

### 4.2 每次运行必须保存的产物

无论是单智能体还是多智能体，每次运行都应保存：

1. 输入包
2. 实际 prompt 文本
3. 模型原始输出
4. 解析后的结构化输出
5. 最终综述 Markdown
6. 运行元数据

### 4.3 运行命名建议

建议统一使用：

`<condition_id>__<topic_id>__<model_name>__<seed_or_runindex>`

示例：

`MA-H__topic_001__deepseek_reasoner__run01`

## 5. 阶段 3：基础质量检查

在送 judge 之前，先做一轮轻量质量检查，避免明显坏样本直接进入评分。

### 5.1 必查项目

1. 是否成功生成正文
2. 是否包含 5 个必需章节
3. 是否明显低于最低字数要求
4. 是否出现输入中不存在的 `paper_id`
5. 是否存在整段英文或明显乱码

### 5.2 检查后处理

1. 若输出不合格，标记为 `fail` 或 `partial`
2. 若允许重试，必须记录重试次数
3. 不允许 silently overwrite 原始失败结果

## 6. 阶段 4：运行 judge 评分

### 6.1 评分顺序建议

建议先跑绝对评分，再跑成对比较。

顺序如下：

1. 所有候选综述做绝对评分
2. 对同一 `topic_id` 内的关键条件对做成对比较

### 6.2 推荐成对比较组合

至少应包含以下组合：

1. `MA-H` vs `MA-A`
2. `SA-H` vs `SA-A`
3. `MA-H` vs `SA-H`
4. `MA-A` vs `SA-A`

这样可以分别回答：

1. 研究亮点是否带来增益
2. 多智能体是否带来增益

### 6.3 匿名化要求

judge 输入时建议去掉：

1. 条件标签
2. 模型名
3. run 顺序信息

只保留匿名候选编号，避免 judge 因标签产生偏差。

## 7. 阶段 5：汇总与统计分析

### 7.1 先做的聚合

1. 每个条件按主题取均值
2. 每个条件按 judge 模型分别聚合
3. 比较不同 judge 家族的一致性

### 7.2 再做的分析

1. `架构` 主效应
2. `研究亮点信息` 主效应
3. `架构 × 研究亮点信息` 交互效应
4. 失败案例分布

### 7.3 建议保留的中间产物

1. 聚合前原始评分表
2. 按主题聚合后的主题级结果表
3. 最终进入论文的条件级结果表

## 8. 阶段 6：回填论文结果

在结果进入论文前，建议按以下顺序处理：

1. 先回填 [09_result_table_templates.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/09_result_table_templates.md) 中的主文表
2. 再更新 [03_manuscript_draft.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/03_manuscript_draft.md) 的“实验结果与分析”部分
3. 最后补充代表性案例和失败案例

## 9. 代表性案例选择建议

正文建议至少保留三类案例：

1. `MA-H` 明显优于 `MA-A` 的案例
2. `SA-H` 优于 `SA-A` 的案例
3. 研究亮点没有明显帮助甚至带来误导的失败案例

这样论文讨论部分才不会只剩“平均分更高”的结论。

## 10. 当前最小可开跑版本

如果资源有限，建议优先完成以下最小闭环：

1. 跑 `MA-A` 与 `MA-H`
2. 使用两类 judge 做绝对评分
3. 对 `MA-A` 与 `MA-H` 做成对比较
4. 做小规模人工复核

这是当前最小、但足够支撑论文主线的可执行版本。

## 11. 与代码实现的关系

当前阶段先写文档、不写代码时，本文档的作用是：

1. 帮后续代码实现确定输入输出合同
2. 帮后续脚本实现确定日志和结果表字段
3. 帮论文写作提前冻结实验组织方式

后续若开始写代码，应以本文档和以下文件为准：

1. [06_single_agent_baseline_spec.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/06_single_agent_baseline_spec.md)
2. [07_single_agent_prompts.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/07_single_agent_prompts.md)
3. [08_judge_rubric.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/08_judge_rubric.md)
4. [09_result_table_templates.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/09_result_table_templates.md)
