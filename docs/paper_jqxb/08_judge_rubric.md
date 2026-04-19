# Judge Rubric 与评分协议

## 1. 文档目的

本文档用于冻结本轮正式实验的评价协议，统一：

1. 主 judge 绝对评分 rubric
2. LLM 专家角色模拟评价 rubric
3. 输出 JSON 字段与论文表格字段口径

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

主评价维度固定为 7 个：

1. 关键信息覆盖度
2. 核心贡献识别准确性
3. 跨文献综合与比较深度
4. 结构逻辑与篇章连贯性
5. 学术表达规范性
6. 研究空白提炼质量
7. 事实依据充分性

### 3.3 评分锚点

#### 关键信息覆盖度

1. `1 分`：遗漏大量关键研究方向或代表性工作
2. `3 分`：覆盖主要方向，但仍有明显缺口
3. `5 分`：能较完整覆盖主题下的重要工作与主要方向

#### 核心贡献识别准确性

1. `1 分`：经常误判论文重点，概括失真明显
2. `3 分`：能识别部分关键贡献，但准确性一般
3. `5 分`：能稳定提炼论文核心贡献与差异点

#### 跨文献综合与比较深度

1. `1 分`：以逐篇罗列为主，几乎没有横向比较
2. `3 分`：有一定归类与比较，但综合深度有限
3. `5 分`：比较维度明确，跨文献综合充分

#### 结构逻辑与篇章连贯性

1. `1 分`：结构混乱，论述跳跃明显
2. `3 分`：结构基本完整，但衔接一般
3. `5 分`：层次清晰，逻辑推进自然

#### 学术表达规范性

1. `1 分`：口语化明显，术语使用混乱
2. `3 分`：整体可读，但学术表达稳定性一般
3. `5 分`：表达成熟、规范，符合中文学术综述写作习惯

#### 研究空白提炼质量

1. `1 分`：研究空白空泛且与正文脱节
2. `3 分`：能提出若干空白，但针对性有限
3. `5 分`：空白提炼准确、具体，能自然从比较分析导出

#### 事实依据充分性

1. `1 分`：存在大量无根据概括或明显失真
2. `3 分`：整体较稳，但仍有部分论断支撑不足
3. `5 分`：论述整体保守、准确，极少出现无依据概括

### 3.4 主 judge 操作规则

Judge 在打分时必须遵守以下规则：

1. 只能基于给定候选综述及其输入材料评分
2. 不得用外部知识补全综述未体现的信息
3. 不得因文风流畅而忽略 groundedness 问题
4. 必须给出逐维理由与总体评价
5. 输出必须是单个 JSON 对象

### 3.5 主 judge JSON 输出格式

```json
{
  "judge_family": "glm",
  "judge_model": "glm-4.5",
  "topic_id": "自然语言处理关键任务与方法研究主题下的50篇论文",
  "candidate_id": "MA-H_run02",
  "scores": {
    "coverage": 4,
    "contribution_recognition": 4,
    "cross_paper_synthesis": 5,
    "structure_coherence": 4,
    "academic_writing": 4,
    "research_gap_quality": 5,
    "grounding": 4
  },
  "dimension_reasons": {
    "coverage": "...",
    "contribution_recognition": "...",
    "cross_paper_synthesis": "...",
    "structure_coherence": "...",
    "academic_writing": "...",
    "research_gap_quality": "...",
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

固定为 4 个维度：

1. 跨文献综合质量
2. 研究空白提炼质量
3. 事实依据充分性
4. 科研辅助价值

### 4.4 模拟评价 JSON 输出格式

```json
{
  "judge_family": "deepseek",
  "judge_model": "deepseek-reasoner",
  "topic_id": "自然语言处理关键任务与方法研究主题下的50篇论文",
  "candidate_id": "MA-H_run02",
  "scores": {
    "cross_paper_synthesis": 4,
    "research_gap_quality": 5,
    "grounding": 4,
    "scholarly_support_value": 5
  },
  "dimension_reasons": {
    "cross_paper_synthesis": "...",
    "research_gap_quality": "...",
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
