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

当前资料中的评价设计可分为一层主评价与两类补充材料：

1. 主 judge 评价：覆盖全部 36 篇综述，用于主结果表与统计分析
2. 审计指标：独立报告 `claim-level citation coverage`、`unsupported claim rate` 等可靠性指标，但不进入当前主稿正式结果
3. LLM 专家角色模拟评价：覆盖全部 36 篇候选综述，作为科研辅助使用视角下的补充性证据

两套文本评分的分工需要明确区分：

1. 主 judge 负责回答“这篇综述整体写得是否更好”，因此覆盖面必须更宽，既看内容覆盖、贡献识别、综合深度，也看结构、表达与 grounding。
2. LLM 专家角色模拟评价负责回答“这篇综述作为科研辅助材料是否更有用、是否能提高阅读和选题效率”，因此只保留研究启发价值、阅读效率增益与科研辅助价值三类高层判断，不再重复考察 coverage、结构或语言规范性。

需要明确的是：

1. 本轮不把模拟专家评价写成人工盲评
2. 本轮不把 pairwise judge 作为主结果线
3. 本轮不把审计指标与主 judge 分数混算

## 3. 主 judge 绝对评分协议

### 3.1 适用模型

主 judge 固定为以下三个模型家族：

1. `glm-5`
2. `kimi-k2.5`
3. `qwen3.5-plus`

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
  "judge_model": "glm-5",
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

该评价覆盖全部 `36` 篇候选综述。每篇候选综述由 `glm-5 / kimi-k2.5 / qwen3.5-plus` 三个评价器各评价 `1` 次，因此共形成 `108` 条评分记录。

全量覆盖原则：

1. 输入表固定使用 `runs/topics/<topic_id>/summaries/judge_absolute_scores.csv`。
2. 以 `run_id` 作为候选综述唯一键；`candidate_id` 只作为实验组合内部编号，不作为全局唯一键。
3. 对主评分表中的候选综述去重后，逐一读取对应 `review_file` 进行模拟专家评价。
4. 汇总结果正式落盘到：
   - `runs/topics/<topic_id>/summaries/llm_expert_simulation_scores.csv`
   - `runs/topics/<topic_id>/summaries/llm_expert_simulation_scores.json`
5. 本轮不再生成 `llm_expert_simulation_selected_candidates.*`，也不再使用 `condition_median / high_risk` 抽样标记。

### 4.3 模拟评价维度

固定为 3 个维度：

1. `research_inspiration_value`：研究启发价值
2. `reading_efficiency_gain`：阅读效率增益
3. `scholarly_support_value`：科研辅助价值

保留这 3 个维度的原因是：

1. `research_inspiration_value` 对应专家阅读综述时最关注的“是否能形成后续研究问题、比较角度或选题线索”。
2. `reading_efficiency_gain` 用于判断综述是否降低文献筛选、重点识别和横向比较成本。
3. `scholarly_support_value` 直接回答该综述是否值得作为研究起点、选题参考或文献梳理辅助材料。
4. `coverage`、`structure_coherence` 和 `academic_writing` 已在主 judge 中系统考察，模拟专家评价不再重复打分，避免把补充证据变成主评价的缩写版。

### 4.4 评分锚点

模拟评价各维度同样统一使用 `1-10` 分制：

1. `1-3 分`：明显不足，作为科研辅助材料的可靠性或可用性较低。
2. `4-7 分`：基本可用，但仍存在明显短板或证据不足。
3. `8-10 分`：整体表现强，综合扎实、依据充分、辅助价值高；只有在非常稳定且说服力强时才可给 `9-10` 分。

### 4.5 模拟评价 JSON 输出格式

```json
{
  "judge_family": "kimi",
  "judge_model": "kimi-k2.5",
  "topic_id": "自然语言处理关键任务与方法研究主题下的50篇论文",
  "candidate_id": "MA-H_run02",
  "scores": {
    "research_inspiration_value": 8,
    "reading_efficiency_gain": 7,
    "scholarly_support_value": 9
  },
  "dimension_reasons": {
    "research_inspiration_value": "...",
    "reading_efficiency_gain": "...",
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
2. 不再把主评价写成单一模型 judge
3. 明确区分“主 judge 分数”“审计指标”“LLM 专家角色模拟评价”
4. 说明单智能体在审计指标上的口径限制
