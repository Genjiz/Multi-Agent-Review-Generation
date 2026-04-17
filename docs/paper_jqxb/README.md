# 情报学报论文资料目录

本目录用于集中维护面向《情报学报》的论文写作材料，服务当前这条收窄后的研究主线：

`在自动综述生成任务中，相比仅使用摘要信息，额外向生成系统提供研究亮点信息，能否稳定提升综述质量。`

当前采用的收窄口径如下：

1. 论文定位为《情报学报》的方法型实证论文，更接近“情报技术与应用”栏目，而不是“情报综述与述评”栏目。
2. 多智能体主实验中的“有研究亮点”条件固定为 `R1 + all_highlight_consumers`。
3. 多智能体主实验中的“无研究亮点”条件固定为 `representation = none` 且 `injection_mode = none`。
4. 表征方式与注入方式的细粒度差异暂不作为正文主线，只作为后续扩展或补充材料保留。

这里的 `all_highlight_consumers` 采用仓库当前实现口径，表示当前全部研究亮点消费节点可见研究亮点信息；`review_editor` 默认不消费 `highlight_payload`。

目录说明：

1. [01_positioning.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/01_positioning.md)：论文定位、工作标题、核心论点与写作边界。
2. [02_outline_and_claims.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/02_outline_and_claims.md)：论文提纲、关键表述、图表草案与待补材料。
3. [03_manuscript_draft.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/03_manuscript_draft.md)：论文草稿正文。
4. [04_experiment_design.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/04_experiment_design.md)：实验条件、评价维度、评分协议与统计分析计划。
5. [05_related_work_directions.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/05_related_work_directions.md)：相关工作补充方向、检索词与待补文献槽位。
6. [06_single_agent_baseline_spec.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/06_single_agent_baseline_spec.md)：单智能体基线任务定义、输入输出合同与运行规范。
7. [07_single_agent_prompts.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/07_single_agent_prompts.md)：`SA-A` 与 `SA-H` 两套正式提示词草案。
8. [08_judge_rubric.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/08_judge_rubric.md)：judge 评分维度、打分锚点、prompt 模板与 JSON 输出格式。
9. [09_result_table_templates.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/09_result_table_templates.md)：实验记录表、judge 评分表和论文主文表模板。
10. [10_experiment_runbook.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/10_experiment_runbook.md)：从生成候选综述到汇总论文结果的执行手册。
11. [2026-04-17-single-agent-baseline-minimal-implementation-plan.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/plans/2026-04-17-single-agent-baseline-minimal-implementation-plan.md)：单智能体基线的最小代码任务清单。

当前状态：

1. 引言可直接继续打磨。
2. 方法部分已能支撑论文初稿。
3. 单智能体基线、judge rubric、结果表模板和运行手册已形成首版冻结文档。
4. 实验结果与结果分析仍需等待后续运行产物补齐。
5. 相关工作已拆成可逐步补全的方向清单，便于后续按主题检索和充实。
