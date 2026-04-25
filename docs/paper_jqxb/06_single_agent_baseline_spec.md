# 单智能体基线规范

## 1. 文档目的

本文档用于冻结论文主实验中的单智能体基线定义，确保后续实现时不再反复修改：

1. 单智能体基线到底解决什么任务。
2. 单智能体与多智能体如何保持可比性。
3. 单智能体的输入、输出、运行参数和记录字段如何统一。

本文档以实验规范冻结为主；截至 2026-04-17，仓库中已落地对应的最小实现，但尚未接入批量实验与自动评测流水线。

## 2. 单智能体基线在论文中的角色

单智能体基线不是本文的唯一主角，但它承担两个关键作用：

1. 提供比多智能体更低结构化的生成参照。
2. 帮助区分“研究亮点信息的增益”和“多阶段架构本身的增益”。

因此，单智能体基线必须尽量做到：

1. 输入口径与多智能体一致。
2. 输出任务与多智能体一致。
3. 只在必要处简化，不在关键评价维度上故意降低要求。

## 3. 实验组合定义

单智能体基线包含两个正式实验组合：

### 3.1 `SA-A`

定义：`Single-Agent + Abstract-only`

输入字段：

1. `paper_id`
2. `title`
3. `abstract`
4. `metadata`
5. `reference_entry`

不提供：

1. `author_highlights`
2. `auto_highlights`
3. 任意研究亮点聚合工件

### 3.2 `SA-H`

定义：`Single-Agent + Abstract + Highlights`

输入字段：

1. `paper_id`
2. `title`
3. `abstract`
4. `author_highlights`
5. `metadata`
6. `reference_entry`

约束：

1. 研究亮点统一采用 `R1`，即直接使用原始研究亮点条目。
2. 不再引入 `R3/R5` 等额外表征。
3. 不讨论局部注入，因为单智能体不存在多阶段注入问题。

## 4. 任务定义

单智能体基线的任务定义如下：

`给定固定主题下的论文集合，单次调用大模型，直接生成一篇中文学术综述。`

该综述应同时满足：

1. 主题明确。
2. 结构完整。
3. 能做跨文献比较，而不是简单逐篇摘要。
4. 尽量使用文内引用标注来源。

单智能体不应输出以下中间产物：

1. 章节级比较矩阵
2. 章节级 claim trace
3. 审计报告

这些能力属于多智能体框架，不应强行映射到单智能体基线中。

## 5. 可比性原则

为确保与多智能体实验组合可比较，单智能体必须遵守以下原则：

1. 使用相同 `topic_id` 与相同论文集。
2. 使用相同语言要求：中文学术表达。
3. 使用相同正文结构：引言、比较分析、研究空白、未来方向、结论。
4. 使用相近字数范围。
5. 使用相同引用标记风格，推荐 `[@paper_id]`。
6. 单智能体的“有无研究亮点”差异只能体现在输入信息，不应同时变更章节模板或输出要求。

## 6. 输入包规范

建议每次单智能体运行都构造统一输入包，字段如下：

```json
{
  "topic_id": "topic_001",
  "topic_title": "待补，可人工指定或从任务命名推导",
  "condition_id": "SA-A or SA-H",
  "language": "zh-CN",
  "target_word_count": {
    "min": 3000,
    "max": 5000
  },
  "required_sections": [
    "引言",
    "比较分析",
    "研究空白",
    "未来方向",
    "结论"
  ],
  "papers": [
    {
      "paper_id": "S0306457316306318",
      "title": "...",
      "abstract": "...",
      "author_highlights": ["..."],
      "reference_entry": "..."
    }
  ]
}
```

说明：

1. `SA-A` 条件下不传 `author_highlights`。
2. `SA-H` 条件下传 `author_highlights`。
3. `target_word_count` 建议固定，避免不同条件因篇幅差异影响评分。
4. `required_sections` 必须写入输入包，避免模型自行换结构。

## 7. 输出规范

建议单智能体正式输出采用“JSON 包裹 Markdown 正文”的方式，便于后续记录、评分和汇总。

推荐输出合同：

```json
{
  "review_title": "综述标题",
  "review_markdown": "# 标题\n\n## 引言\n...\n",
  "section_order": [
    "引言",
    "比较分析",
    "研究空白",
    "未来方向",
    "结论"
  ],
  "global_used_paper_ids": [
    "S0306457316306318"
  ],
  "generation_notes": [
    "可选，用于记录模型自检说明"
  ]
}
```

强制要求：

1. `review_markdown` 必须是完整可读的中文综述。
2. 综述正文必须包含全部必需章节。
3. 文内引用统一写为 `[@paper_id]`。
4. 不得捏造未出现在输入中的 `paper_id`。

弱要求：

1. `global_used_paper_ids` 建议提供，但若模型稳定性不足，后续也可从正文引用反向抽取。
2. `generation_notes` 仅作调试记录，不进入论文主结果。

## 8. 建议提示词约束

单智能体提示词必须明确写出以下约束：

1. 不要逐篇罗列文献内容。
2. 必须围绕共性主题组织综述。
3. 必须用中文学术写作风格。
4. 每个核心论断尽量给出对应引用。
5. 不允许使用输入中不存在的文献编号。
6. 不要把研究亮点照抄成条目列表，而要融入综述叙事。

## 9. 运行参数冻结建议

建议每个正式条件冻结以下参数：

1. `model_family`
2. `model_name`
3. `temperature`
4. `max_tokens`
5. `top_p`
6. `seed`
7. `prompt_version`

建议默认记录表中显式保存这些字段，不要只把它们写在代码配置里。

## 10. 运行目录与命名约定

当前最小实现已经将单智能体产物统一落到如下结构：

```text
runs/single_agent/
  <base_run_id>__<condition_id>[__mock]/
    input_payload.json
    prompt.txt
    output_raw.txt
    output_parsed.json
    review_final.md
```

命名规则：

1. `<base_run_id>` 默认取自 `configs/run.yaml` 中的 `runtime.run_id`。
2. `<condition_id>` 当前只允许 `sa-a` 或 `sa-h`。
3. mock 冒烟运行会额外追加 `__mock` 后缀。

当前这样落盘的好处是：

1. 能与多智能体运行目录区分开。
2. 后续 judge 和表格汇总可以直接按路径批量读取。
3. 原始输入、提示词和输出都能回溯。

## 11. 当前未决事项

单智能体基线仍有三项需要在正式大规模开跑前最终拍板：

1. 不同模型族在 live 模式下的 JSON 稳定性是否足以统一使用严格解析。
2. 正式论文实验中单智能体的目标字数是否与多智能体完全一致。
3. judge 阶段默认读取 `output_parsed.json`、`review_final.md`，还是两者都保留为并行证据源。

当前建议：

1. 正式口径仍以 `JSON + Markdown` 为主。
2. 在论文主实验开跑前，先对目标模型各做一次 live 冒烟，验证 JSON 服从性。
3. judge 汇总默认以 `review_final.md` 为主文本，以 `output_parsed.json` 做结构化辅助校对。

## 12. 当前最小实现映射

截至 2026-04-17，仓库内已经有与本规范对应的最小实现，主要包括：

1. `review_pipeline/single_agent_baseline.py`
   负责单智能体输入包构造、prompt 加载、mock/live 调用、最小输出合同校验与工件落盘。
2. `scripts/run_single_agent_baseline.py`
   负责单智能体 CLI 入口与参数转发。
3. `prompts/single_agent_review.md`
   负责单智能体正式提示词模板。
4. `tests/test_single_agent_baseline.py`
   负责输入包、输出解析与 mock 落盘行为测试。
5. `tests/test_single_agent_baseline_cli.py`
   负责 CLI 参数与 wrapper 行为测试。

当前实现边界也需要明确：

1. 单智能体基线仍是独立实验路径，不接入 `review_pipeline/orchestrator.py`。
2. 当前不自动接入 workbench，也不自动批量调度多个条件。
3. 当前不包含 judge 自动评分、统计分析或论文表格导出脚本。
