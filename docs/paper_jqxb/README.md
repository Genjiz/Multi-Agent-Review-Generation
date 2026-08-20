# 情报学报论文资料目录

本目录用于集中维护面向《情报学报》的论文写作材料，服务当前这条收窄后的研究主线：

`在综述自动生成任务中，相比仅使用摘要信息，额外向生成系统提供研究亮点信息，会对综述质量的哪些维度产生影响，以及这种影响在单智能体与多智能体架构下有何差异。`

当前采用的收窄口径如下：

1. 论文定位为《情报学报》的方法型实证论文，更接近“情报技术与应用”栏目，而不是“情报综述与述评”栏目。
2. “有研究亮点”统一定义为：在摘要之外追加作者提供的研究亮点条目；在多智能体架构下，各阶段智能体均可在任务输入中使用该信息。
3. “无研究亮点”实验组合统一定义为：整个生成过程中只使用摘要等常规文本信息。
4. 输入组织细节的细粒度差异暂不作为正文主线，只作为后续扩展或补充材料保留。

目录说明：

1. [01_positioning.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/01_positioning.md)：论文定位、工作标题、核心论点与写作边界。
2. [02_outline_and_claims.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/02_outline_and_claims.md)：论文提纲、关键表述、图表草案与待补材料。
3. [03_manuscript_draft.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/03_manuscript_draft.md)：论文草稿正文。
4. [04_experiment_design.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/04_experiment_design.md)：实验组合、大模型多维评分维度与统计分析计划。
5. [05_related_work_directions.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/05_related_work_directions.md)：第二章相关研究写作底稿，包含 `2.1 / 2.2 / 2.3` 结构、核心文献与跨章节转移建议。
6. [06_single_agent_baseline_spec.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/06_single_agent_baseline_spec.md)：单智能体基线任务定义、输入输出合同与运行规范。
7. [07_single_agent_prompts.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/07_single_agent_prompts.md)：`SA-A` 与 `SA-H` 两套正式提示词草案。
8. [08_judge_rubric.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/08_judge_rubric.md)：评价器评分维度、打分锚点、prompt 模板与 JSON 输出格式。
9. [09_result_table_templates.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/09_result_table_templates.md)：实验记录表、大模型多维评分表和论文主文表模板。
10. [10_experiment_runbook.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/10_experiment_runbook.md)：从生成候选综述到汇总论文结果的执行手册。
11. [11_figure_generation_prompts.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/11_figure_generation_prompts.md)：论文插图生成提示词与绘制要求。
12. [12_chapter2_reference_map.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/12_chapter2_reference_map.md)：第二章文献映射表，按“文献 -> 论点 -> 章节落位 -> 优先级”管理引用职责。
13. [13_model_level_results.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/13_model_level_results.md)：生成模型层面的结果补充分析。
14. [14_combined_condition_analysis.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/14_combined_condition_analysis.md)：合并实验组合主效应与边际均值补充分析。
15. [15_candidate_level_condition_results.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/15_candidate_level_condition_results.md)：以每篇候选综述为观测单元的实验组合级补充分析。
16. [16_expert_simulation_analysis.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/16_expert_simulation_analysis.md)：模拟专家评价的全量结果、实验组合差异、评价器风格与大模型多维评分对照的补充分析。
17. [18_general_academic_writing_constraints.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/18_general_academic_writing_constraints.md)：论文相关材料的通用学术写作约束。
18. [19_jqxb_paper_specific_constraints.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/19_jqxb_paper_specific_constraints.md)：当前《情报学报》论文的专用写作约束。
19. [20_受控研究亮点注入后的项目改动与论文修改思路.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/20_受控研究亮点注入后的项目改动与论文修改思路.md)：旧稿与当前五种实验组合的差异核对、受控注入机制要点、章节修改路线和写作边界。
20. [templates/论文模板_中文.docx](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/templates/论文模板_中文.docx)：中文论文模板原件。
21. [output/多智能体驱动与研究亮点增强的综述自动生成研究_模板成稿.docx](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/output/多智能体驱动与研究亮点增强的综述自动生成研究_模板成稿.docx)：按模板整理的 `.docx` 成稿。
22. [2026-04-17-single-agent-baseline-minimal-implementation-plan.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/plans/2026-04-17-single-agent-baseline-minimal-implementation-plan.md)：单智能体基线的最小代码任务清单。

当前状态：

1. 正文结构已按标准中文论文写法收束，摘要、引言与第二章的职责边界已进一步明确。
2. 引言已补入研究问题、实验框架、评价证据与主要发现方向的概述，避免与第二章过度重叠。
3. 第二章已删除正文元话语，并将多阶段写作框架的相关表述收束为机制性假设，而非预设性结论。
4. 方法与实验部分已统一使用自然语言描述研究亮点输入设定，不再突出内部实现术语。
5. 图 1 与图 2 已插入主稿和 `.docx` 成稿，图 3 当前不作为正式结果图保留。
6. 第四、五章当前采用“大模型多维评分主线 + 全量模拟专家评价补充证据”的写法；引用审计仍不进入正文正式结果层。
7. 主稿已统一采用“综述自动生成”“实验组合”“评价器”等口径，`4.4` 已补入模拟专家评价维度表，`5.4` 已将典型案例表重构为“大模型多维评分 + 模拟专家评价”的两类证据对照，并保留“中间态权衡”案例与流程改进展望。
8. `18_general_academic_writing_constraints.md` 与 `19_jqxb_paper_specific_constraints.md` 现作为后续论文改写的优先规范来源。
9. 模型级结果、合并主效应和候选综述级复核结果继续作为补充分析材料保留，不直接改写为正文独立结果板块。
10. `.docx` 成稿将继续同步到 `多智能体驱动与研究亮点增强的综述自动生成研究_模板成稿.docx`；后续主要剩作者、基金等元数据与全篇通排。
11. 凡涉及当前正式实验所用具体模型，正文与说明文档统一使用实际版本名：生成侧为 `deepseek-reasoner / glm-5 / MiniMax-M2.7`，评价侧为 `glm-5 / kimi-k2.5 / qwen3.5-plus`。
12. 新增 `20_受控研究亮点注入后的项目改动与论文修改思路.md`，用于记录 MA-H-Controlled 实现后旧稿需要进行的结构性调整；该分析底稿不替代论文主稿，原有论文口径和模型说明仍需在正式改写时统一更新。
