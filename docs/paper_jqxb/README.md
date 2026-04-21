# 情报学报论文资料目录

本目录用于集中维护面向《情报学报》的论文写作材料，服务当前这条收窄后的研究主线：

`在自动综述生成任务中，相比仅使用摘要信息，额外向生成系统提供研究亮点信息，能否稳定提升综述质量。`

当前采用的收窄口径如下：

1. 论文定位为《情报学报》的方法型实证论文，更接近“情报技术与应用”栏目，而不是“情报综述与述评”栏目。
2. “有研究亮点”条件统一定义为：在摘要之外追加作者提供的研究亮点条目；在多智能体条件下，各阶段智能体均可在任务输入中使用该信息。
3. “无研究亮点”条件统一定义为：整个生成过程中只使用摘要等常规文本信息。
4. 输入组织细节的细粒度差异暂不作为正文主线，只作为后续扩展或补充材料保留。

目录说明：

1. [01_positioning.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/01_positioning.md)：论文定位、工作标题、核心论点与写作边界。
2. [02_outline_and_claims.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/02_outline_and_claims.md)：论文提纲、关键表述、图表草案与待补材料。
3. [03_manuscript_draft.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/03_manuscript_draft.md)：论文草稿正文。
4. [04_experiment_design.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/04_experiment_design.md)：实验条件、多模型绝对评分维度与统计分析计划。
5. [05_related_work_directions.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/05_related_work_directions.md)：第二章相关研究写作底稿，包含 `2.1 / 2.2 / 2.3` 结构、核心文献与跨章节转移建议。
6. [06_single_agent_baseline_spec.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/06_single_agent_baseline_spec.md)：单智能体基线任务定义、输入输出合同与运行规范。
7. [07_single_agent_prompts.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/07_single_agent_prompts.md)：`SA-A` 与 `SA-H` 两套正式提示词草案。
8. [08_judge_rubric.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/08_judge_rubric.md)：judge 评分维度、打分锚点、prompt 模板与 JSON 输出格式。
9. [09_result_table_templates.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/09_result_table_templates.md)：实验记录表、多模型绝对评分表和论文主文表模板。
10. [10_experiment_runbook.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/10_experiment_runbook.md)：从生成候选综述到汇总论文结果的执行手册。
11. [11_figure_generation_prompts.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/11_figure_generation_prompts.md)：论文插图生成提示词与绘制要求。
12. [12_chapter2_reference_map.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/12_chapter2_reference_map.md)：第二章文献映射表，按“文献 -> 论点 -> 章节落位 -> 优先级”管理引用职责。
13. [templates/论文模板_中文.docx](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/templates/论文模板_中文.docx)：中文论文模板原件。
14. [output/研究亮点信息增强的自动综述生成方法研究_模板成稿.docx](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/output/研究亮点信息增强的自动综述生成方法研究_模板成稿.docx)：按模板整理的 `.docx` 成稿。
15. [2026-04-17-single-agent-baseline-minimal-implementation-plan.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/plans/2026-04-17-single-agent-baseline-minimal-implementation-plan.md)：单智能体基线的最小代码任务清单。

当前状态：

1. 正文结构已按标准中文论文写法收束，研究问题与总体思路已并入引言和方法部分。
2. 方法与实验部分已统一使用自然语言描述研究亮点输入设定，不再突出内部实现术语。
3. 图 1 与图 2 已插入主稿和 `.docx` 成稿，图 3 当前不作为正式结果图保留。
4. 第四、五章已按 `A` 方案收口为“多模型评价器绝对评分”主线，不再把引用审计和专家角色模拟评价作为正文正式结果层。
5. 第一、二、三、四章已补入参考文献，主稿唯一参考文献条目数已扩展到 `31` 条，并统一按 `GB/T 7714-2015` 风格整理。
6. `.docx` 成稿已同步最新主稿内容，并对第四、第五章的大表与标题间距做了定点排版修正；后续主要剩作者、基金等元数据与全篇通排。
