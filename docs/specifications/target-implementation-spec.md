# 多智能体目标实现规范（Target Spec）

## 0. 文档目的

本文档用于定义项目后续要收敛到的**目标实现规范**，面向“利用研究亮点”的多智能体自动综述框架，重点是 `A` 粒度的论断级引用落地。

它回答的是：

`系统最终应该长成什么样，才能支持可复现、可审计、可做正式实验的多智能体自动综述框架？`

本文档**不是当前代码实现快照**。当前真实实现请看：

`docs/architecture/current-system-architecture.md`

因此，这份文档和当前实现文档的分工是：

1. 本文档：目标态、应然架构、后续重构方向
2. `current-system-architecture.md`：当前态、实然架构、真实代码与真实产物

关于 `run.yaml` 的字段语义与配置分层，默认以：

`docs/plans/archive/2026-03-15-run-yaml-v2-config-design.md`

作为本规范的补充设计说明。

关于 agent 输入输出契约如何从当前“prompt + schema + Python 并行定义”收口为统一工程表达，默认以：

`docs/plans/archive/2026-03-17-agent-contract-model-design.md`

作为本规范的补充设计说明。

在编码前，先回答三个落地问题：

1. 哪些文件是绝对必需的？
2. 之前提出的哪些文件是冗余的，可以删除或合并？
3. 还缺哪些文件，必须补齐才能保证可复现与可审计？

---

## 1. 目标规范基线：必需 / 可合并 / 需补充

## 1.1 目标基线中的必需文件（主实验运行前必须存在）

1. `configs/run.yaml`（`v2` 语义）
2. `data/topics/<topic_id>/papers.jsonl`
3. `prompts/planner.md`
4. `prompts/comparator.md`
5. `prompts/section_writer.md`
6. `prompts/intro_conclusion_writer.md`
7. `prompts/review_editor.md`
8. `prompts/auditor.md`
9. `schemas/outline.schema.json`
10. `schemas/comparison_matrix.schema.json`
11. `schemas/claim_citation.schema.json`
12. `schemas/reference_registry.schema.json`
13. `schemas/audit_report.schema.json`
14. `review_pipeline/__main__.py`
15. `review_pipeline/orchestrator.py`
16. `review_pipeline/agents/runtime.py`
17. `review_pipeline/agents/registry.py`
18. `review_pipeline/agents/planner.py`
19. `review_pipeline/agents/comparator.py`
20. `review_pipeline/agents/section_writer.py`
21. `review_pipeline/agents/intro_conclusion_writer.py`
22. `review_pipeline/agents/review_editor.py`
23. `review_pipeline/agents/auditor.py`
24. `review_pipeline/data/reference_registry.py`
25. `review_pipeline/validation/claim_citation.py`
26. `review_pipeline/validation/reference_consistency.py`
27. `review_pipeline/agent_contracts/common.py`
28. `review_pipeline/agent_contracts/planner.py`
29. `review_pipeline/agent_contracts/comparator.py`
30. `review_pipeline/agent_contracts/section_writer.py`
31. `review_pipeline/agent_contracts/intro_conclusion_writer.py`
32. `review_pipeline/agent_contracts/review_editor.py`
33. `review_pipeline/agent_contracts/auditor.py`
34. `review_pipeline/agent_contracts/format_instructions.py`
35. `review_pipeline/agent_contracts/schema_export.py`
36. `review_pipeline/agent_contracts/doc_export.py`

理由：如果缺少以上任一项，目标系统无法稳定完成“生成 -> 引用约束 -> 一致性校验”的闭环。

对于 highlight-aware 开发实验，运行前还必须存在预计算的表征工件目录，例如：

1. `data/topics/<topic_id>/highlight_representations/manifest.json`
2. `data/topics/<topic_id>/highlight_representations/<representation>.json`

这些工件不是五个主 agent 临时生成的中间结果，而是主流程运行前已经冻结的实验输入。

## 1.2 可删除或可合并文件（目标基线中的非硬性必需项）

1. `configs/pipeline.yaml` 可并入 `configs/run.yaml`。
2. `scripts/run_pipeline.py`、`scripts/validate_claim_citation.py`、`scripts/validate_reference_consistency.py` 如保留，只应作为兼容性 wrapper，而不是目标基线依赖。
3. `schemas/paper_record.schema.json` 建议保留用于开发质量控制，但不是最小运行依赖。
4. `templates/review_section_template.md` 在最小可运行版本阶段可由更强的 `Section Writer` 提示词约束替代。
5. `templates/review_outline_template.json` 如果 `Planner` 已稳定输出固定 JSON 结构，可暂时省略。

## 1.3 目标系统需要补齐的能力与文件

说明：下面列的是目标规范要求补齐的能力。其中部分文件在当前仓库中已经出现，但还未完全并入主流程。

1. `run.yaml v2` 的稳定解析与校验层  
用于支持 `runtime.orchestrator.backend`、`graph_profile`、`execution`、`graph.revision_loops`、`agents.*` 等目标语义。
2. 图编译层  
用于根据 `graph_profile + enabled_agents + revision_loops` 构建真实 `LangGraph` 执行图。
3. 包内正式 CLI 入口  
用于以 `python -m review_pipeline --run-config configs/run.yaml` 作为正式运行方式，而不是继续依赖 `scripts/run_pipeline.py`。
4. 独立 agent 运行模块与单 agent 调试入口  
用于支持 `python -m review_pipeline.agents.<agent>` 直接运行单个阶段，并复用 `run_dir` 中的上游中间产物。
5. 运行前冻结能力  
用于写入不可变 `manifest`（`model/prompt_hash/seed/config_hash`），保障复现。
6. 将 `claim_citation` 校验与 `reference_consistency` 校验自动并入主流程最终验收阶段。
7. 将局部循环和修订任务分发真正落地到图路由层，而不是只停留在配置字段中。
8. Python 合同模型层  
用于作为 agent 输入输出结构与字段语义的唯一主真值，并为 prompt 格式说明、schema 导出与 I/O 文档导出提供统一来源。
9. 预计算的 highlight representation 构建与加载层  
用于将作者 `highlights` 在运行前冻结为 `R1/R3/R5` 三种表征工件，而不是在 prompt 中临时解释。
10. 注入硬门控层  
用于把 `planner_only / section_writer_only / planner_and_section_writer / all_highlight_consumers` 编译为 agent 可见性矩阵，并由 runtime 严格执行。
11. 去策略化 prompt 层  
用于让 prompt 回到“行为说明 + 输出约束”的职责，不再承担 `representation / injection_mode` 的执行逻辑。

---

## 2. 核心数据契约

目标态要求：

1. agent 输入输出结构的唯一主真值放在 Python 合同模型中。
2. prompt 只保留行为说明、输出约束与证据使用规则，不再承担 `representation / injection_mode / planner_view` 等实验变量分支。
3. `schemas/*.schema.json` 应由合同模型导出，或至少严格从属于合同模型。
4. `docs/architecture/agent-io-contracts.md` 应由合同模型自动导出，不再作为手工维护的独立真值副本。

## 2.1 `papers.jsonl`（输入数据）

上游原始输入表格应与 `papers.jsonl` 同 topic 托管，推荐位置为 `data/topics/<topic_id>/source_table.xlsx`。主流程运行时直接消费 `papers.jsonl`，但目标态目录结构应保留原始表格与派生产物的一对一对应关系。

每篇论文最少字段：

1. `paper_id`
2. `title`
3. `abstract`
4. `author_highlights`
5. `metadata`（`year`、`venue`、`doi` 可选）
6. `reference_entry`
7. `auto_highlights`（可选，保留给未来扩展，不作为本轮核心实验输入）

## 2.2 `highlight_representations/<representation>.json`（预计算表征工件）

用途：把作者 `highlights` 在主流程运行前冻结为可复用、可审计的结构化输入。

当前目标实验线固定为：

1. `R1 = abstract + raw author highlights`
2. `R3 = abstract + facet-tagged author highlights`
3. `R5 = abstract + evidence-linked claim cards`

额外约束：

1. 三种表征都保留 `abstract`，避免把“是否使用摘要”混入表征变量。
2. `R3` 与 `R5` 当前共用受控标签集。
3. `R5` 的证据主真值应通过 `evidence_refs` 表达，而不是只保留裸文本或来源字符串。
4. 这些工件必须独立于五个主 agent 预先构建并落盘。

## 2.3 `reference_registry.json`（派生并校验）

用途：作为唯一真值表，维护 `paper_id -> 参考文献条目` 映射。

## 2.4 `claim_citation.json`（核心中间产物）

用途：把综述中的关键论断映射到支撑文献和证据片段。

最小字段：

1. `claim_id`
2. `section_id`
3. `claim_text`
4. `cited_paper_ids`
5. `evidence_spans`
6. `support_level`
7. `status`（`supported` / `weak` / `unsupported`）

## 2.5 模型可见输入与落盘元数据分层

目标态要求把“模型推理上下文”和“runtime 追踪元数据”明确分层：

1. agent 的模型可见输入应收口为最小语义视图，只保留真正帮助推理的字段。
2. `notes`、`schema_version`、`artifact_path`、派生 `strategy_id`、运行时 `version` 等字段默认不进入模型上下文。
3. persisted artifact、manifest、validator、审计报告仍可保留这些字段，用于复现、追踪与一致性校验。
4. 下游 agent 消费上游产物时，也应优先消费去元数据后的模型视图，而不是完整落盘对象。

---

## 3. 端到端多智能体执行流程

本节描述的是**目标态工作流**。当前代码可能只实现了其中一部分。

目标态要求：

1. 正式入口为 `python -m review_pipeline --run-config configs/run.yaml`
2. `configs/run.yaml` 采用 `v2` 语义
3. `LangGraph` 根据 `graph_profile + enabled_agents + revision_loops` 构建执行图
4. `agents.order` 不再作为长期保留字段
5. agent 输入输出结构由 `review_pipeline/agent_contracts/*.py` 定义
6. 6 个 agent 的运行逻辑由 `review_pipeline/agents/*.py` 提供，`orchestrator.py` 只负责总控与调度
7. 每个 agent 模块应支持独立运行，并将自己的产物写回 `run_dir`
8. highlights 相关实验变量必须通过“预计算表征工件 + runtime 可见性矩阵”执行，而不是通过 prompt 分支软执行
9. 当前目标态实验变量固定为：
   - 正式无 highlight 基线：`representation = none` 且 `injection_mode = none`
   - highlight 条件：`R1/R3/R5 × planner_only / section_writer_only / planner_and_section_writer / all_highlight_consumers`

## 3.1 阶段 0：运行前构建

步骤 `T0.0` 解析并校验 `run.yaml v2`  
输入：`configs/run.yaml`  
输出：内存中的统一运行配置对象（必要时可落盘为 `resolved_config.json`）

步骤 `T0.1` 解析实验条件并加载预计算表征工件  
输入：`configs/run.yaml`、`data/topics/<topic_id>/highlight_representations/manifest.json`  
输出：本次运行选定的 `highlight_payload`

步骤 `T0.2` 构建参考文献注册表  
输入：`papers.jsonl`  
输出：`reference_registry.json`

步骤 `T0.3` 冻结实验配置  
输入：`configs/run.yaml`、提示词文件、模型配置  
输出：`runs/<run_id>/manifest.json`

步骤 `T0.4` 初始化运行目录  
输入：`run_id`  
输出：`runs/<run_id>/...` 目录结构

## 3.2 `Planner`

步骤 `P1` 正文章节结构初稿  
输入：主题任务说明、`agent_papers`（基础论文视图）、可选 `highlight_payload`、正文约束  
输出：`01_planner/outline_v1.json`

步骤 `P2` 正文章节覆盖规划  
输入：`outline_v1.json`、`agent_papers`、可选 `highlight_payload`  
输出：`01_planner/coverage_plan_v1.json`

说明：

1. `Planner` 只负责正文结构，不再负责引言与结论。
2. `coverage_plan` 只负责描述正文章节到论文集合的粗覆盖关系，不再由 `Planner` 提前给出最终 `comparison_dimensions` 或 `claim_slots`。
3. 默认正文 canonical section title 为 `比较分析 / 研究空白 / 未来方向`；如需扩展，应在正文集合内扩展，而不是重新把引言/结论并入 planner。
4. planner 约束字段名为 `constraints.required_body_sections`；兼容层可读取旧的 `required_sections`，但目标态落盘对象统一使用 `required_body_sections`。

步骤 `P3` 规划修订循环（由 `Auditor` 触发）  
输入：`05_auditor/patch_tasks_planner_v*.json`  
输出：`outline_v2+.json`、`coverage_plan_v2+.json`

## 3.3 `Comparator`

步骤 `C1` 候选论断抽取  
输入：`papers.jsonl`、`coverage_plan_v*.json`  
输出：`02_comparator/claim_bank_v1.json`

步骤 `C2` 跨论文对齐与比较矩阵生成  
输入：`claim_bank_v1.json`  
输出：`02_comparator/comparison_matrix_v1.json`

说明：

1. 最终比较维度与比较性论断组织职责由 `Comparator` 负责，而不是依赖 `Planner` 预先输出 `claim_slots`。
2. `comparison_matrix_v*.json` 的顶层真值应为 `section_matrices[]`，每个元素对应一个 `section_id`，并在该章节包内持有自己的 `dimensions / items / claim_bank`。
3. `ComparisonMatrixItem` 与 `ClaimBankItem` 不再需要在每个条目上重复携带 `section_id`；章节归属由外层 `section_matrix.section_id` 表达。

步骤 `C3` 证据链接  
输入：`claim_bank_v1.json`、摘要/亮点证据片段  
输出：`02_comparator/evidence_bank_v1.json`

步骤 `C4` 初始 claim seed 构建  
输入：`comparison_matrix_v1.json`、`evidence_bank_v1.json`  
输出：为 `comparison_matrix_v1.json` 补齐 `section_claim_seeds[]`

## 3.4 `Section Writer`

步骤 `S1` 单章节草稿生成  
输入：当前章节的 `section_task`、`section_matrix`、`section_claim_seed`、`reference_registry.json`  
输出：`03_sections/section_<section_id>_draft_v1.md`

步骤 `S2` 章节 claim trace 回填  
输入：章节草稿、当前章节的 `section_claim_seed`  
输出：`03_sections/section_claim_trace_<section_id>_v1.json`

步骤 `S3` 章节修订循环  
输入：`patch_tasks_section_<section_id>_v*.json`、上一轮章节输出  
输出：`section_<section_id>_draft_v2+.md`、`section_claim_trace_<section_id>_v2+.json`

说明：

1. `Section Writer` 在单章节调用中应直接消费当前 `section_id` 对应的 `section_task / section_matrix / section_claim_seed`，而不是再从全局扁平 `items / claim_bank` 中做二次过滤。
2. `comparison_matrix_v*.json` 顶层仍可携带共享 `evidence_bank`，供当前章节内的条目、seed 与 trace 追溯证据片段。
3. 全局 `claim_citation` 不再要求由 `Section Writer` 单次模型输出直接生成，而是由 runtime 聚合全部 `section_claim_trace_<section_id>_v*.json` 后形成，再交给下游 agent 消费。

## 3.5 `Intro/Conclusion Writer`

步骤 `I1` runtime 构造全局叙事视图  
输入：`planner_outline`、全部章节草稿、全局 `claim_citation`  
输出：`storyline_seed + body_sections`

步骤 `I2` 标题、引言、结论与全局叙事写作  
输入：`storyline_seed`、`body_sections`、裁剪后的 `reference_registry`、可选 `highlight_payload`  
输出：`04_intro_conclusion/intro_conclusion_draft_v1.json`

步骤 `I3` runtime 装配结构化成稿  
输入：`intro_conclusion_draft_v1.json`、正文 `body_sections`  
输出：`04_intro_conclusion/review_structured_draft_v1.md`

步骤 `I4` 全局修订循环  
输入：`patch_tasks_intro_conclusion_v*.json`  
输出：`intro_conclusion_draft_v2+.json`

说明：

1. `review_title + 引言 + 结论` 由 `Intro/Conclusion Writer` 独占生成。
2. `Intro/Conclusion Writer` 的模型可见输入应收口为 `storyline_seed + body_sections + reference_registry + optional highlight_payload`，不再直接透传 `planner_outline / section_drafts / claim_citation`。
3. 该阶段的结构化真值应收口为 `review_title + global_storyline + intro_markdown + conclusion_markdown + intro_conclusion_claim_links + used_paper_ids`。
4. `future_directions` 如果属于 `required_body_sections`，它就是正文 canonical section，只能由 `Section Writer` 负责，不再由 `Intro/Conclusion Writer` 生成第二份真值。
5. 全文 markdown 的装配权属于 runtime，不属于 `Intro/Conclusion Writer`。

## 3.6 `Review Editor`

步骤 `E1` 全文一致性修订  
输入：`04_intro_conclusion/review_structured_draft_v1.md`、`review_structure`、`claim_guardrails`、`allowed_citation_ids`  
输出：`05_review_editor/review_editor_draft_v1.json`、`final/review_final.md`

步骤 `E2` 编辑修订循环  
输入：`patch_tasks_review_editor_v*.json`  
输出：`review_editor_draft_v2+.json`

说明：

1. `Review Editor` 只负责表达层一致性、术语统一与跨章节衔接修订，不新增核心 claim，也不改变引用归属。
2. 它的模型可见输入应收口为 `review_markdown + review_structure + claim_guardrails + allowed_citation_ids`，不再直接暴露 `planner_outline / section_drafts / claim_citation / reference_registry / highlight_payload`。
3. runtime 需要保留至少三类硬校验：不能新增 citation id、不能改坏 heading 结构、不能突破正文 claim 护栏。

## 3.7 `Auditor`

步骤 `A1` 结构审计  
输入：编辑后的综述草稿 + 大纲 + 章节草稿 + 引言/结论  
输出：`06_auditor/audit_structure_v1.json`

步骤 `A2` 论断-证据审计  
输入：编辑后的综述草稿 + `claim_citation_v*.json`  
输出：`06_auditor/audit_claim_evidence_v1.json`

步骤 `A3` 引用-参考文献一致性审计  
输入：编辑后的综述草稿 + `reference_registry.json`  
输出：`06_auditor/audit_reference_consistency_v1.json`

步骤 `A4` 修订任务分发  
输入：A1/A2/A3 报告  
输出：面向 `planner/section/intro-conclusion/review-editor` 的修订任务文件

---

## 4. 局部循环策略（固定）

本节是目标执行策略，不代表当前代码已自动触发这些循环。

这些循环策略应在 `run.yaml v2` 中以 `graph.revision_loops.*` 声明，并由 `LangGraph` 路由层解释执行，而不是作为仅记录用途的配置字段存在。

1. `Planner` 循环最大轮次：`2`
2. `Section Writer` 循环最大轮次：每章 `2`
3. `Intro/Conclusion Writer` 循环最大轮次：`1-2`

触发条件：

1. 必覆盖项缺失
2. 关键论断无支撑
3. 漏引或错引
4. 文内引用与文末参考文献不一致

---

## 5. 最终装配与硬性验收门槛

目标态要求：`F3` 与 `F4` 应该作为主流程的自动执行步骤，而不是主流程之外的手工补充命令。

步骤 `F1` 合并标题、章节、引言、结论  
输出：`04_intro_conclusion/review_structured_draft_v1.md`

步骤 `F2` 运行 `review_editor` 全文修订  
输出：`05_review_editor/review_editor_draft_v1.json`、`final/review_final.md`

步骤 `F3` 运行 `claim-citation` 校验  
输出：`final/claim_citation_validation.json`

步骤 `F4` 运行 `reference_consistency` 校验  
输出：`final/reference_consistency_validation.json`

步骤 `F5` 产出最终交付物  
输出：

1. `final/review_final.md`
2. `final/claim_citation_final.json`
3. `final/reference_registry_final.json`
4. `final/audit_summary.json`

硬门槛：

1. 关键论断的 `claim_level_citation_coverage` 达到阈值。
2. `unsupported_claim_rate` 不高于配置阈值。
3. 文内 `citation_key` 必须能在最终 `references` 中完全解析。

---

## 6. 最小可编码目录脚手架（最小可运行版本）

这是**目标目录结构**。当前仓库如果仍使用更扁平的 `intermediate/` 与 `final/` 目录，只能视为过渡实现，而不是最终规范。

```text
project_root/
  configs/
    run.yaml
  data/
    topics/
      topic_001/
        source_table.xlsx
        papers.jsonl
        highlight_representations/
          manifest.json
          r1_author_highlights.json
          r3_author_highlights.json
          r5_author_highlights.json
  prompts/
    planner.md
    comparator.md
    section_writer.md
    intro_conclusion_writer.md
    review_editor.md
    auditor.md
  schemas/
    outline.schema.json
    comparison_matrix.schema.json
    claim_citation.schema.json
    reference_registry.schema.json
    audit_report.schema.json
  review_pipeline/
    __main__.py
    orchestrator.py
    agent_contracts/
      common.py
      planner.py
      comparator.py
      section_writer.py
      intro_conclusion_writer.py
      review_editor.py
      auditor.py
      format_instructions.py
      schema_export.py
      doc_export.py
    highlight_representation/
      builder.py
      loader.py
      policy.py
    data/
      reference_registry.py
    validation/
      claim_citation.py
      reference_consistency.py
    graph/
      builder.py
      profiles/
        focused_review_v1.py
  runs/
    <run_id>/
      manifest.json
      01_planner/
      02_comparator/
      03_sections/
      04_intro_conclusion/
      05_review_editor/
      06_auditor/
      final/
      logs/
```

---

## 7. 第一轮编码冲刺（建议顺序）

1. 先实现 `run.yaml v2` 的解析/校验层，以及 `review_pipeline/__main__.py` 正式入口。
2. 再引入 `review_pipeline/agent_contracts/*`，让 agent 契约收口到 Python 合同模型。
3. 然后实现 `graph_profile` 编译层，使 `LangGraph` 成为真实调度源。
4. 接着打通 `Planner + Comparator`，并让 `claim_citation` 从 `Comparator` 到 `Auditor` 形成端到端链路。
5. 将 `manifest` 冻结与两个独立验证器并入主流程。
6. 先做单主题全流程试跑（先关闭循环），通过后再开启循环。

这个顺序可以先稳定“配置语义 + 契约真值 + 图骨架 + 引用骨架”，再扩展生成质量。

---

## 8. 与当前实现文档的关系

后续维护时，建议始终同时检查两份文档：

1. 如果代码已经改成符合本规范，应同步缩小 `current-system-architecture.md` 中记录的差异清单。
2. 如果代码暂时不能符合本规范，不要直接修改本规范去迎合现状，而应把偏差记录到当前实现文档中。
3. 只有当研究设计本身改变，或你明确决定放弃某个目标能力时，才修改本规范。
