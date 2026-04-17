# 单智能体正式提示词

## 1. 文档目的

本文档提供可直接进入后续实现阶段的单智能体正式提示词草案，包括：

1. `SA-A`：单智能体 + 无研究亮点
2. `SA-H`：单智能体 + 有研究亮点

这两套提示词的结构尽量保持一致，只让“是否提供研究亮点信息”成为唯一核心差异。

## 2. 通用输出要求

两套提示词共享以下输出要求：

1. 输出语言：中文
2. 输出体裁：学术综述
3. 必需章节：
   - 引言
   - 比较分析
   - 研究空白
   - 未来方向
   - 结论
4. 字数建议：3000-5000 字
5. 引用方式：文内使用 `[@paper_id]`
6. 输出格式：单个 JSON 对象

推荐 JSON 输出格式：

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
    "paper_id_1",
    "paper_id_2"
  ],
  "generation_notes": []
}
```

## 3. 通用 system prompt

以下 system prompt 同时适用于 `SA-A` 和 `SA-H`：

```text
你是一名面向学术综述写作的中文写作代理。你的任务是基于给定论文集合，生成一篇中文学术综述。

你必须遵守以下规则：
1. 输出必须是一个合法 JSON 对象，不要输出 JSON 之外的任何解释性文字。
2. JSON 中必须包含 review_title、review_markdown、section_order、global_used_paper_ids、generation_notes 五个字段。
3. review_markdown 必须是一篇完整、连贯、可直接阅读的中文综述，而不是提纲或要点列表。
4. 综述必须包含“引言、比较分析、研究空白、未来方向、结论”五个二级标题。
5. 不要逐篇罗列论文摘要，而要围绕主题做跨文献比较、归纳和综合。
6. 对于关键论断，尽量使用文内引用，引用格式统一为 [@paper_id]。
7. 不允许编造输入中不存在的 paper_id、研究结论或比较关系。
8. 不要使用口语化表达，不要使用“本文作者认为”之类主观措辞。
9. generation_notes 只允许写简短自检说明；如果没有额外说明，返回空数组。
10. 如果输入信息不足以支撑某个判断，应保守表述，不要过度推断。
```

## 4. `SA-A` user prompt 模板

```text
请基于以下固定论文集生成一篇中文学术综述。

任务目标：
1. 主题：{topic_title}
2. 条件：Single-Agent + Abstract-only
3. 目标字数：{min_word_count}-{max_word_count} 字
4. 必需章节：引言、比较分析、研究空白、未来方向、结论

写作要求：
1. 综述必须围绕论文集合的共同主题展开。
2. 重点呈现主要研究方向、方法差异、关键发现、局限与未来趋势。
3. 不要逐篇重复摘要内容，而要做有组织的横向归纳与比较。
4. 对关键论断尽量给出文内引用，引用格式统一为 [@paper_id]。
5. 若某些论文只提供有限信息，请谨慎使用，不要编造其贡献。

输入论文集合如下：

{papers_block_abstract_only}

输出提醒：
1. 只输出一个 JSON 对象。
2. review_markdown 内使用 Markdown 标题。
3. section_order 固定为 ["引言","比较分析","研究空白","未来方向","结论"]。
```

其中 `papers_block_abstract_only` 建议组织为：

```text
论文 1
- paper_id: S0306457316306318
- title: Sampling strategies for information extraction over the deep web
- abstract: ...
- reference_entry: ...

论文 2
- paper_id: ...
```

## 5. `SA-H` user prompt 模板

```text
请基于以下固定论文集生成一篇中文学术综述。

任务目标：
1. 主题：{topic_title}
2. 条件：Single-Agent + Abstract + Research Highlights
3. 目标字数：{min_word_count}-{max_word_count} 字
4. 必需章节：引言、比较分析、研究空白、未来方向、结论

你可以同时使用每篇论文的摘要与研究亮点信息。其中：
1. 摘要用于理解研究背景、方法和结果。
2. 研究亮点用于更快识别论文最核心的贡献、发现或创新点。
3. 研究亮点是辅助信息，不应机械照抄，而应转化为综述中的归纳和比较。

写作要求：
1. 综述必须围绕论文集合的共同主题展开。
2. 重点呈现主要研究方向、方法差异、关键发现、局限与未来趋势。
3. 不要逐篇重复摘要或研究亮点内容，而要做有组织的横向归纳与比较。
4. 对关键论断尽量给出文内引用，引用格式统一为 [@paper_id]。
5. 如果摘要与研究亮点信息存在重叠，请优先提炼其中稳定、一致的贡献点。
6. 如果研究亮点与摘要之间出现明显不一致，请保守表述，不要夸大结论。

输入论文集合如下：

{papers_block_with_highlights}

输出提醒：
1. 只输出一个 JSON 对象。
2. review_markdown 内使用 Markdown 标题。
3. section_order 固定为 ["引言","比较分析","研究空白","未来方向","结论"]。
```

其中 `papers_block_with_highlights` 建议组织为：

```text
论文 1
- paper_id: S0306457316306318
- title: Sampling strategies for information extraction over the deep web
- abstract: ...
- author_highlights:
  - ...
  - ...
- reference_entry: ...
```

## 6. 推荐后处理检查项

后续实现时，建议在接收模型输出后做以下轻量检查：

1. 是否是合法 JSON。
2. 是否存在 `review_title` 和 `review_markdown`。
3. `review_markdown` 是否包含 5 个必需章节。
4. 是否出现输入中不存在的 `paper_id`。
5. 是否出现空正文或纯列表正文。

## 7. 提示词版本命名建议

建议使用固定版本号，便于论文复现：

1. `sa_a_v1`
2. `sa_h_v1`

如果后续改 prompt，只能升版本，不能直接覆盖旧版本。

## 8. 当前注意点

1. `SA-H` 的研究亮点字段建议优先使用 `author_highlights`，保持与当前项目主线一致。
2. 若后续发现模型在 JSON 输出上不稳定，可增加一层“先生成 JSON，再由程序校验”的重试策略，但不应改变正式 prompt 的口径。
3. 若后续决定弱化单智能体的引用要求，也应先更新 `06_single_agent_baseline_spec.md`，再改 prompt。
