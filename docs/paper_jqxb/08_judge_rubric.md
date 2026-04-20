# Judge Rubric 与评分协议

## 1. 文档目的

本文档用于冻结本轮正式实验的评价协议，统一：

1. 主 judge 绝对评分 rubric
2. LLM 专家角色模拟评价 rubric
3. 输出 JSON 字段与论文表格字段口径

需要特别说明：

1. 从 `2026-04-20` 起，真实执行 prompt 已内嵌 rubric，本文件是冻结说明文档，不再是模型唯一可见的 rubric 载体。
2. 旧协议下已落盘的主 judge、专家角色模拟评价与聚合结果不再与当前协议兼容，必须清理后重跑。

## 2. 评价体系分层

本轮正式评价分为三层：

1. 主 judge 评价：覆盖全部 36 篇综述，用于主结果表与统计分析
2. 审计指标：独立报告 `claim-level citation coverage`、`unsupported claim rate` 等可靠性指标
3. LLM 专家角色模拟评价：覆盖 12 篇抽样综述，用于补充性证据

需要明确的是：

1. 本轮不把模拟专家评价写成人工盲评
2. 本轮不把 pairwise judge 作为主结果线
3. 本轮不把审计指标与主 judge 分数混算

## 3. 主 judge 绝对评分协议

### 3.1 适用模型

主 judge 固定为以下三个模型家族：

1. `DeepSeek`
2. `MiniMax`
3. `GLM`

三者共享同一套 rubric 与同一套 JSON 输出结构。

### 3.2 主评价维度

主评价维度固定为 6 个：

1. `coverage`：关键信息覆盖度
2. `contribution_recognition`：核心贡献识别准确性
3. `cross_paper_synthesis`：跨文献综合与比较深度
4. `structure_coherence`：结构逻辑与篇章连贯性
5. `academic_writing`：学术表达规范性
6. `grounding`：事实依据充分性

### 3.3 维度定义

1. `coverage`：是否覆盖了主题下主要方向、代表性方法、关键发现与重要差异。
2. `contribution_recognition`：是否准确识别各论文真正的研究贡献，而不是把背景、常识或次要细节误判为核心贡献。
3. `cross_paper_synthesis`：是否进行了跨论文归纳、比较、联系与整合，而不是逐篇复述。
4. `structure_coherence`：章节组织、段落推进与整体论证是否清楚、稳定、连贯。
5. `academic_writing`：语言是否符合中文学术综述风格，术语、表述与行文是否规范。
6. `grounding`：关键判断、总结和比较是否能被给定材料支撑，是否存在无依据延伸、夸大或错配。

### 3.4 评分锚点

主 judge 各维度统一使用 `1-10` 分制，并采用同一套分档锚点：

1. `1-3 分`：明显不足，存在实质性缺陷或大面积缺失。
2. `4-7 分`：基本可用，但仍有明显短板、遗漏、不稳定之处或证据不足。
3. `8-10 分`：表现强，证据充分，整体稳定且说服力高；只有在非常扎实时才可给 `9-10` 分。

### 3.5 主 judge 操作规则

Judge 在打分时必须遵守以下规则：

1. 只能基于给定候选综述及其输入材料评分。
2. 不得用外部知识补全综述未体现的信息。
3. 不得因文风流畅而忽略 grounding 风险。
4. 必须给出逐维理由与总体评价。
5. 输出必须是单个 JSON 对象。

### 3.6 主 judge JSON 输出格式

```json
{
  "judge_family": "glm",
  "judge_model": "glm-4.5",
  "topic_id": "自然语言处理关键任务与方法研究主题下的50篇论文",
  "candidate_id": "MA-H_run02",
  "scores": {
    "coverage": 8,
    "contribution_recognition": 8,
    "cross_paper_synthesis": 9,
    "structure_coherence": 8,
    "academic_writing": 8,
    "grounding": 7
  },
  "dimension_reasons": {
    "coverage": "...",
    "contribution_recognition": "...",
    "cross_paper_synthesis": "...",
    "structure_coherence": "...",
    "academic_writing": "...",
    "grounding": "..."
  },
  "overall_summary": "...",
  "confidence": 0.82
}
```

## 4. LLM 专家角色模拟评价协议

### 4.1 定位

LLM 专家角色模拟评价的定位是：

1. 更接近“专家阅读视角”的补充性评价
2. 不进入主结果表的核心统计结论
3. 用于帮助解释主结果与案例分析

### 4.2 适用样本

该评价只在抽样得到的 12 篇代表性综述上执行。

抽样原则：

1. 按“生成模型 × 条件”分层
2. 每层 3 篇候选中选择主评价总分居中的 1 篇
3. 每篇入选样本再由 `DeepSeek / MiniMax / GLM` 各评价 1 次

### 4.3 模拟评价维度

固定为 3 个维度：

1. `cross_paper_synthesis`：跨文献综合质量
2. `grounding`：事实依据充分性
3. `scholarly_support_value`：科研辅助价值

### 4.4 评分锚点

模拟评价各维度同样统一使用 `1-10` 分制：

1. `1-3 分`：明显不足，作为科研辅助材料的可靠性或可用性较低。
2. `4-7 分`：基本可用，但仍存在明显短板或证据不足。
3. `8-10 分`：整体表现强，综合扎实、依据充分、辅助价值高；只有在非常稳定且说服力强时才可给 `9-10` 分。

### 4.5 模拟评价 JSON 输出格式

```json
{
  "judge_family": "deepseek",
  "judge_model": "deepseek-reasoner",
  "topic_id": "自然语言处理关键任务与方法研究主题下的50篇论文",
  "candidate_id": "MA-H_run02",
  "scores": {
    "cross_paper_synthesis": 8,
    "grounding": 7,
    "scholarly_support_value": 9
  },
  "dimension_reasons": {
    "cross_paper_synthesis": "...",
    "grounding": "...",
    "scholarly_support_value": "..."
  },
  "overall_summary": "...",
  "confidence": 0.79
}
```

## 5. 与审计指标的关系

审计指标不属于 judge rubric，但正文必须与本文件协同解释：

1. `claim-level citation coverage`
2. `unsupported claim rate`
3. 审计是否通过
4. 引文注册表一致性

这些指标用于回答“文本是否可靠、是否存在弱支撑论断”，而不是回答“语言质量是否更好”。

## 6. 输出记录字段

本轮需要稳定记录的 judge 元数据包括：

1. `judge_family`
2. `judge_model`
3. `judge_prompt_version`
4. `topic_id`
5. `candidate_id`
6. `condition_id`
7. `confidence`

对于主 judge，还需要进一步聚合得到：

1. 各维度均值
2. 总分均值
3. judge 一致性（ICC）
4. judge 稳定性说明

## 7. 写作约束

论文正文中关于评价体系的表述必须满足：

1. 不再使用“人工盲评”描述 LLM 专家角色模拟评价
2. 不再把主评价写成单一 `DeepSeek judge`
3. 明确区分“主 judge 分数”“审计指标”“LLM 专家角色模拟评价”
4. 说明单智能体在审计指标上的口径限制
