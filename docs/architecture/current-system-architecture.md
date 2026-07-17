# 当前系统架构说明（Current System Architecture）

## 0. 文档定位

本文档描述的是仓库当前已经落地的实现态，而不是目标态蓝图。

阅读顺序建议如下：

1. `docs/plans/archive/03-final-research-direction-decision.md`
2. `docs/plans/archive/04-formal-research-design.md`
3. `docs/architecture/current-system-architecture.md`
4. `docs/plans/07-target-multi-agent-implementation-spec.md`
5. `docs/plans/archive/2026-03-15-run-yaml-v2-config-design.md`
6. `docs/plans/archive/2026-03-17-agent-contract-model-design.md`
7. `docs/architecture/agent-io-contracts.md`
8. `README.md`

如果“目标规范”和“当前实现”冲突：

1. 以当前代码与真实运行产物为准
2. 用本文档记录当前状态
3. 用 `07-target-...` 记录后续要收敛到的目标结构

---

## 1. 当前研究对象

当前项目服务的研究问题可以概括为：

`在固定论文集场景下，验证 highlight-aware 多智能体自动综述框架是否能稳定提升 focused academic review 的生成质量、引用质量与科研辅助价值。`

这一定义与以下研究文档保持一致：

- `archive/03-final-research-direction-decision.md`
- `archive/04-formal-research-design.md`

当前代码直接围绕以下研究对象工作：

1. 输入按 topic 目录组织；截至 2026-07-17，仓库内已整理的数据目录采用 `data/topics/<topic_id>_<topic_name>/` 物理命名。现有 workbench 与 runtime 仍按 `data/topics/<topic_id>/` 派生路径，相关解析尚待后续重构；通过当前 workbench 新上传的 topic 仍会按旧规则托管 `source_table.xlsx` 并生成同目录下的 `papers.jsonl`
2. 当前通过仓库内转换脚本生成的单篇论文记录会包含 `paper_id / title / abstract / author_highlights / auto_highlights / metadata / reference_entry`
3. 输出是最终综述、`claim_citation`、`reference_registry` 与审计结果
4. 当前最稳定、最明确落地的实验变量是 `architecture + representation + injection_mode` 组合；多智能体运行时会把它解析为 resolved `highlight_strategy`
5. 系统重点是“固定论文集 + 结构化中间产物 + 可追踪引用”，不是联网检索或 system review 全流程自动化

补充说明：

1. 当前主流程已经不再把原始 highlights 直接作为 `papers` 字段透传给 agent。
2. highlights 相关实验输入现在要求以 `data/topics/<topic_id>/highlight_representations/` 下的预计算工件形式提供。
3. `scripts/convert_xlsx_to_papers_jsonl.py` 当前会把 Excel `highlights` 同时落盘为 `author_highlights` 与兼容字段 `auto_highlights`，用于把真实数据源形状收口到当前实验线。
4. 更早生成的历史 `papers.jsonl` 仍可能只保留 `auto_highlights`；这属于源数据遗留形态，不再代表当前 runtime 对 agent 的实际输入视图。
5. 截至 2026-04-05，`topic_001` 的主真值输入已经收口为 `论文详细数据_筛选后_50篇.xlsx` 派生出的 50 篇 `papers.jsonl`。
6. 截至 2026-04-13，workbench 已支持上传 `.xlsx` 并创建新的 `topic_id`；上传接口会把表格复制到 `data/topics/<topic_id>/source_table.xlsx`，随后生成同目录下的 `papers.jsonl`，并允许再手动切换为当前输入。

---

## 2. 文档分工

| 文档 | 作用 | 类型 |
|---|---|---|
| `docs/plans/archive/03-final-research-direction-decision.md` | 研究方向、边界与决策理由 | 研究决策 |
| `docs/plans/archive/04-formal-research-design.md` | RQ / 假设 / 变量 / 实验与评测协议 | 正式研究设计 |
| `docs/plans/07-target-multi-agent-implementation-spec.md` | 目标态多智能体实现规范 | 目标架构 |
| `docs/plans/archive/2026-03-15-run-yaml-v2-config-design.md` | `run.yaml v2` 的目标语义与配置分层 | 目标配置设计 |
| `docs/plans/archive/2026-03-17-agent-contract-model-design.md` | agent 输入输出契约收口到 Python 合同模型的设计说明 | 目标契约设计 |
| `docs/architecture/current-system-architecture.md` | 当前代码真实如何工作 | 当前实现 |
| `docs/architecture/agent-io-contracts.md` | 从合同模型自动导出的 6 个 agent 输入输出字段说明 | 当前 I/O 文档快照 |
| `README.md` | 运行入口、环境与快速导航 | 使用说明 |

原则很简单：

1. `plans/` 主要回答“应该做什么”
2. `architecture/` 主要回答“现在实际上做成了什么”
3. `README.md` 主要回答“怎么跑、去哪看”

---

## 3. 当前系统概览

截至 2026-04-26，仓库已经是一个可运行的端到端原型，核心能力包括：

1. `xlsx -> papers.jsonl` 数据准备
2. `papers.jsonl -> reference_registry.json` 引用注册表构建
3. 6-agent 串行主流程编排
4. LLM 输出 JSON-only 门控
5. 运行时 schema 校验
6. `run.yaml v2` 配置语义的最小落地
7. runtime experiment override 与 resolved `highlight_strategy` 一致性检查
8. claim-citation 与引用一致性离线校验
9. 包内 CLI 入口与 mock 模式下的离线冒烟运行
10. 6 个 agent 主调用链已接入 `review_pipeline/agent_contracts/*.py` 合同模型与运行时格式说明
11. `schemas/*.schema.json` 已改为从合同模型导出的仓库内快照
12. `docs/architecture/agent-io-contracts.md` 已改为从合同模型自动导出的文档快照
13. `highlight_representation` 模块已提供预计算工件模型、加载器与注入策略编译
14. shared runtime 已实现 `agent_papers` 裁剪与 `highlight_payload` 的 agent 级硬门控
15. `section_writer` / `intro_conclusion_writer` 已接入按论文子集裁剪的 `highlight_payload` 与 `reference_registry`
16. `comparator` 的持久化输出已收口为按章节组织的 `section_matrices + section_claim_seeds + evidence_bank`，`section_writer` 单次调用只消费当前章节的 `section_task + section_matrix + section_claim_seed`
17. 独立单智能体基线 runner 已可在 `representation = none / r1 / r3 / r5` 条件下生成最小可评测综述工件
18. 多智能体与单智能体最终综述都会在落盘前统一转成顺序编码制引文，并额外落盘 `reference_citation_map.json`
19. 已新增 `.env` 驱动的 `review_pipeline/llm/profiles.py`，多智能体、单智能体与 judge 共享同一套模型档案解析逻辑
20. 已新增 `review_pipeline/evaluation/absolute_judge.py` 与 `scripts/run_review_absolute_judge.py`，支持 `DeepSeek / MiniMax / GLM / Qwen / Kimi` 主 judge 绝对评分及聚合
21. 已新增 `review_pipeline/evaluation/expert_simulation.py`，支持 LLM 专家角色模拟评价的独立 prompt、结果解析与落盘
22. 已新增 `review_pipeline/experiments/` 包与 `run_generation_matrix / run_judge_matrix / run_llm_expert_simulation / aggregate_experiment_results` 四个批处理脚本
23. workbench 任务目录已接入 `review_absolute_judge` 与 `llm_expert_simulation`，评测任务可以按当前 topic 与模型 profile 发起
24. workbench 配置页已收口为只读运行配置摘要；topic、模型 profile、表征方式与注入方式改由四个顶层任务入口按任务选择

当前系统更准确的定义是：

`单次 runner 串行编排 / run.yaml v2 已落地 / .env 模型档案可切换 / 正式实验批处理脚本已补齐 / Workbench 任务级 topic/profile/策略选择 / 包内 CLI 可用 / 中间产物可落盘 / 支持 mock 演练的实现态`

它还不是完整的实验执行平台，也还不是 `07-target-...` 中的图式执行系统。

补充说明：

1. 单智能体基线当前作为独立实验路径存在，不进入 6-agent `orchestrator` 主链。
2. 它现在会复用统一 `highlight_payload` 加载链路，但仍保持单次调用、单目录落盘的独立协议。
3. `SA-A / SA-H` 更适合作为论文报表里的派生标签，而不是单智能体运行时真值开关。
4. 它当前已能输出统一引用格式的最小可评测工件，并可直接接入主 judge、批量矩阵调度与实验聚合脚本。

---

## 4. 当前目录与分层

| 层级 | 路径 | 当前职责 |
|---|---|---|
| 研究与目标规范 | `docs/plans/` | 研究问题、正式实验设计、目标态实现规范 |
| 当前实现文档 | `docs/architecture/` | 当前真实架构、数据流、模块职责、限制 |
| 运行配置 | `configs/run.yaml` | 当前承载稳定运行配置；高频实验轴通过 Workbench 任务表单或 CLI override 注入 |
| 输入数据 | 当前整理目录：`data/topics/<topic_id>_<topic_name>/`；现有代码假设：`data/topics/<topic_id>/` | `source_table.xlsx`、`papers.jsonl`、预计算 `highlight_representations/` 与 topic 数据；目录解析迁移尚未实施 |
| Prompt 层 | `prompts/*.md` | 6 个 agent 与单智能体基线的行为约束与输出要求 |
| Schema 层 | `schemas/*.schema.json` | 由合同模型导出的兼容 schema 快照，供运行时校验链读取 |
| 运行包层 | `review_pipeline/` | 当前主流程与可复用运行时逻辑 |
| CLI / 兼容层 | `scripts/*.py` | 薄命令入口、兼容性 wrapper、少量未迁移脚本 |
| 运行产物 | `runs/topics/<topic_id>/`、`runs/archive/`、`runs/tmp/` | 正式多智能体 / 单智能体运行工件、topic 级 summaries、历史归档与临时工件 |
| 测试 | `tests/` | 单元测试与 mock 集成测试 |

需要特别注意：

1. 当前系统不是“只有 `scripts/` 就能解释清楚”
2. 真正的运行契约仍由 `review_pipeline + prompts + run.yaml + 运行产物约定` 一起定义
3. 当前实现里，agent I/O 结构真值已经收口到 Python 合同模型，prompt 为行为层，schema 为导出快照
4. 但如果要理解运行顺序、落盘方式和过渡实现，仍必须结合 `orchestrator.py` 与本文档一起看

---

## 5. `review_pipeline/` 包层职责地图

phase-2 完成后，当前包层已经形成以下结构：

| 模块 | 当前职责 |
|---|---|
| `review_pipeline/__main__.py` | 当前正式 CLI 入口 |
| `review_pipeline/config.py` | `run.yaml v2` 加载、规范化与运行时覆盖 |
| `review_pipeline/agent_contracts/*.py` | agent 输入输出合同模型、字段语义、格式说明，以及 schema / 文档导出辅助 |
| `review_pipeline/highlight_representation/*.py` | 预计算 highlights 工件模型、构建器、加载器与注入策略编译 |
| `review_pipeline/orchestrator.py` | 主流程编排、agent 调用、产物落盘 |
| `review_pipeline/contracts.py` | 中间 payload 规范化、字段收口、`highlight_strategy` 一致性检查 |
| `review_pipeline/artifacts.py` | 运行目录下的输出路径解析与文件写入 |
| `review_pipeline/runtime_env.py` | `.env` 解析与环境变量回填 |
| `review_pipeline/llm/adapter.py` | 适配模型、调用模型、提取 JSON、处理流式输出 |
| `review_pipeline/llm/profiles.py` | `.env` 模型档案解析、legacy `runtime.llm` 回退与统一 runtime config 构造 |
| `review_pipeline/single_agent_baseline.py` | 单智能体基线输入包构造、prompt 调用、最小输出校验与工件落盘 |
| `review_pipeline/citation_formatting.py` | 把最终综述中的 `[@paper_id]` 引文转换为顺序编码制，并生成映射表 |
| `review_pipeline/evaluation/absolute_judge.py` | 多模型主 judge 绝对评分、结果解析、重复调用聚合与 CSV 导出 |
| `review_pipeline/evaluation/expert_simulation.py` | LLM 专家角色模拟评价、结果解析与 CSV/JSON 导出 |
| `review_pipeline/experiments/*.py` | 生成矩阵、judge 矩阵、专家角色模拟评价矩阵与统计聚合 |
| `review_pipeline/validation/schema_runtime.py` | schema 加载与运行时验证，优先 `jsonschema`，否则 fallback |
| `review_pipeline/validation/claim_citation.py` | `claim_citation` 质量与结构校验逻辑 |
| `review_pipeline/validation/reference_consistency.py` | 综述文本引用与 `reference_registry` 一致性校验逻辑 |
| `review_pipeline/data/reference_registry.py` | 从 `papers.jsonl` 构建 `reference_registry` |

结论：

1. 当前主流程与核心运行时逻辑已经主要迁入包层
2. `review_pipeline/` 是当前系统的真实实现中心
3. 后续重构应优先继续完善包层，而不是再往 `scripts/` 堆逻辑

---

## 6. `scripts/` 目录职责地图

截至 phase-2，`scripts/` 更准确的定位是“CLI / 兼容层 + 少量未迁移脚本”。

### 6.1 已收口为 thin wrapper 的脚本

| 脚本 | 当前职责 | 实际实现位置 |
|---|---|---|
| `scripts/run_pipeline.py` | 保留兼容 CLI 入口与旧导入路径 | `review_pipeline/orchestrator.py` |
| `scripts/run_single_agent_baseline.py` | 单智能体基线 CLI 入口 | `review_pipeline/single_agent_baseline.py` |
| `scripts/llm_adapter.py` | 保留旧导入路径 | `review_pipeline/llm/adapter.py` |
| `scripts/schema_runtime_validator.py` | 保留旧导入路径 | `review_pipeline/validation/schema_runtime.py` |
| `scripts/build_reference_registry.py` | 保留 CLI 与旧导入路径 | `review_pipeline/data/reference_registry.py` |
| `scripts/build_highlight_representation.py` | 研究亮点表征包构建 CLI | `review_pipeline/highlight_representation/*.py` |
| `scripts/generate_highlight_responses.py` | 逐篇生成 `R3/R5` 表征缓存目录 | `review_pipeline/highlight_representation/generator.py` |
| `scripts/run_review_absolute_judge.py` | 主 judge CLI 入口 | `review_pipeline/evaluation/absolute_judge.py` |
| `scripts/run_generation_matrix.py` | 生成矩阵 CLI 入口 | `review_pipeline/experiments/generation_matrix.py` |
| `scripts/run_judge_matrix.py` | 主 judge 矩阵 CLI 入口 | `review_pipeline/experiments/judge_matrix.py` |
| `scripts/run_llm_expert_simulation.py` | LLM 专家角色模拟评价矩阵 CLI 入口 | `review_pipeline/experiments/expert_simulation_matrix.py` |
| `scripts/aggregate_experiment_results.py` | 实验聚合与表格导出 CLI 入口 | `review_pipeline/experiments/aggregation.py` |
| `scripts/validate_claim_citation.py` | 保留 CLI 与旧 helper 名称 | `review_pipeline/validation/claim_citation.py` |
| `scripts/validate_reference_consistency.py` | 保留 CLI 与旧 helper 名称 | `review_pipeline/validation/reference_consistency.py` |

### 6.2 仍保留主要实现逻辑的脚本

| 脚本 | 当前职责 |
|---|---|
| `scripts/build_highlight_representation.py` | 构建 `R1/R3/R5` 研究亮点表征工件，并落盘 `manifest.json` |
| `scripts/generate_highlight_responses.py` | 逐篇调用模型生成 `R3/R5` 表征缓存文件，供后续聚合 |
| `scripts/convert_xlsx_to_papers_jsonl.py` | 将 Excel 论文表清洗为 `papers.jsonl`，并同时落盘 `author_highlights` 与兼容字段 `auto_highlights` |
| `scripts/freeze_config.py` | 兼容 / 调试 CLI wrapper，转调包内 `review_pipeline.run_manifest` 写出 `manifest.json` |

因此，当前对 `scripts/` 的判断应更新为：

1. 它不再是主流程逻辑的主要承载层
2. 它主要负责命令入口与兼容性
3. 真正还值得继续迁移的，只剩少量脚本

---

## 7. 端到端数据流

### 7.1 数据准备流

```text
论文详细数据_筛选后_50篇.xlsx
  -> scripts/convert_xlsx_to_papers_jsonl.py
  -> data/topics/<topic_id>/papers.jsonl
  -> scripts/generate_highlight_responses.py
  -> highlight_representations/r3_responses|r5_responses
  -> scripts/build_highlight_representation.py
  -> highlight_representations/manifest.json + *_author_highlights.json
  -> scripts/build_reference_registry.py
  -> review_pipeline/data/reference_registry.py
  -> reference_registry.json
```

当前主流程只直接消费 `papers.jsonl`。`reference_registry` 也可以在主流程运行时再次生成。

当前转换脚本写出的 `papers.jsonl` 会把同一份原始研究亮点同时放进 `author_highlights` 与 `auto_highlights`，以兼容当前实验线和历史字段消费者。

### 7.2 主流程运行入口

当前推荐主流程入口命令是：

```powershell
conda run --no-capture-output -n AutoReview python -m review_pipeline --run-config configs/run.yaml
```

兼容命令仍可使用：

```powershell
conda run -n AutoReview python scripts/run_pipeline.py --run-config configs/run.yaml
```

实际执行路径如下：

1. `review_pipeline.__main__` 或 `scripts/run_pipeline.py` 启动
2. 调用 `review_pipeline.orchestrator.run_pipeline(...)`
3. 编排器通过 `review_pipeline.config.load_run_config(...)` 读取并规范化 `configs/run.yaml`
4. 如 CLI 传入 `--highlight-representation / --highlight-injection-mode`，会先在 runtime 层覆盖本次实验组合，并生成 resolved `highlight_strategy`
5. 规范化过程内部当前仍依赖 `review_pipeline.config_parser.parse_simple_yaml`
6. 读取项目根目录 `.env`
7. 读取 `papers.jsonl`
8. 当本次 resolved `representation != none` 时，根据 `highlight_strategy.representation` 加载 `highlight_representations/manifest.json` 与对应工件
9. shared runtime 将原始论文记录裁剪为不含 raw highlights 的 `agent_papers`
10. shared runtime 根据 `highlight_strategy.injection_mode` 预先编译五个研究亮点消费者 agent 的 `highlight_payload` 可见性矩阵；`review_editor` 当前不默认消费 `highlight_payload`
11. 调用 `review_pipeline.data.reference_registry.build_registry(...)` 生成 `reference_registry`
12. 基于 `agents.*` 绑定加载 prompts 与输出 schema，并在模型初始化前自动写 `runs/topics/<topic_id>/multi_agent/<run_id>/manifest.json`
13. 非 mock 模式下初始化 `review_pipeline.llm.adapter` 中的模型对象
14. 当前仍按固定顺序调用 `planner -> comparator -> section_writer -> intro_conclusion_writer -> review_editor -> auditor`
15. `comparator` 阶段当前仍接收全量 `planner_outline + papers` 上下文，但运行时对模型可见 request view 已去掉顶层 `highlight_strategy`、`claim_bank_seed` 与 `planner_outline` 内嵌的高亮策略元数据
16. 其中 `section_writer` 阶段不再是单次写完整篇章节草稿，而是按 `planner_outline.sections` 逐章多次调用；单次模型输出为 `section_draft + section_claim_trace`，最终由 runtime 聚合回 `section_drafts + claim_citation`
17. 对 `future` / `conclusion` 章节，`section_writer` 当前会在首次输出 grounding 不合格时自动触发一次局部修复回合
18. 6 个 agent 当前都已提供 `review_pipeline/agents/*.py` 下的独立运行模块，可通过共享 `run_dir` 复用上游产物做阶段性调试
19. `section_writer` 在逐章调用前，会按当前 `section_paper_ids` 同步裁剪 `papers`、`highlight_payload` 与 `reference_registry`，并把 comparator 结果进一步收口为“当前章节唯一 `section_matrix` + 对应 `section_claim_seed` + 相关 `evidence_bank`”
20. `intro_conclusion_writer` 在组装输入前，会按 `section_drafts.used_paper_ids ∪ claim_citation.claims[].cited_paper_ids` 裁剪 `reference_registry`，并在 highlight 可见模式下同步裁剪 `highlight_payload`
21. `review_editor` 当前优先消费 `04_intro_conclusion/review_structured_draft_v1.md`，模型可见输入已收口为 `review_markdown + review_structure + claim_guardrails + allowed_citation_ids`；runtime 还会阻止其引入新的 `paper_id`、改坏 heading 结构或移除正文 claim 的章节内引用
22. 每个 agent 在调用前先通过 `review_pipeline/agent_contracts/*.py` 组装输入，并按可见性矩阵选择性附带 `highlight_payload`
23. 每一步都做必要的：
   - payload 规范化
   - `highlight_strategy` 一致性检查
   - schema 校验
   - 中间产物落盘
24. 汇总生成最终产物

### 7.3 当前数据流概括

```text
run.yaml + runtime experiment override + .env + prompts + schemas + papers.jsonl + highlight_representations
  -> review_pipeline.__main__ / scripts.run_pipeline
  -> review_pipeline/orchestrator.py
  -> resolved highlight_strategy
  -> shared runtime: agent_papers + highlight_payload visibility
  -> planner
  -> planner_outline.json
  -> comparator
  -> comparison_matrix.json
  -> section_writer
  -> section_draft.json + claim_citation_final.json(runtime aggregated from section_claim_trace)
  -> intro_conclusion_writer
  -> intro_conclusion_draft.json + review_structured_draft_v1.md + review_final.md(compat mirror)
  -> review_editor
  -> review_editor_draft.json + review_final.md(edited final)
  -> auditor
  -> auditor_report.json + audit_summary.json
```

此外，共享运行时会为每次 agent 调用额外落盘一组调试日志：
`runs/topics/<topic_id>/multi_agent/<run_id>/logs/<seq>_<agent>_request.txt` 与
`runs/topics/<topic_id>/multi_agent/<run_id>/logs/<seq>_<agent>_response_raw.txt`。

### 7.4 单智能体基线独立执行流

当前单智能体基线使用独立入口：

```powershell
conda run -n AutoReview python scripts/run_single_agent_baseline.py --run-config configs/run.yaml --representation none
```

实际执行路径如下：

1. `scripts/run_single_agent_baseline.py` 启动
2. 调用 `review_pipeline.single_agent_baseline.run_single_agent_baseline(...)`
3. 读取并规范化 `configs/run.yaml`
4. 读取当前 `topic_id` 对应的 `papers.jsonl`
5. 根据 `representation` 决定是否加载统一 `highlight_payload`
6. 构造单智能体 `input_payload`；其 `papers` 与多智能体一样都是不含 raw highlights 的基础论文视图
7. 读取 `prompts/single_agent_review.md`
8. 在 mock 或 live 模式下完成单次模型调用
9. 校验最小输出合同
10. 基于统一 `reference_registry` 将最终综述转换为顺序编码制，并落盘 `reference_citation_map.json`
11. 落盘 `input_payload.json / prompt.txt / output_raw.txt / output_parsed.json / reference_registry.json / review_final.md`

---

## 8. 当前 agent 输入输出

如果你需要逐字段理解各 agent 输出 JSON 的语义，请结合：

[`agent-io-contracts.md`](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/architecture/agent-io-contracts.md)

本文这一节保留输入输出概览，不再重复展开每个字段的详细含义。

### Planner

输入：

1. `topic_id`
2. `highlight_strategy`
3. `papers`（当前为裁剪后的 `AgentPaperContext`）
4. `highlight_payload`（仅在可见条件下注入；`none + none` 基线不会加载）
5. 固定的字数与章节约束

输出：

1. `sections`
2. `coverage_plan`
3. `constraints`

补充说明：

1. `coverage_plan` 当前只负责章节到 `paper_ids` 的粗覆盖关系，不再由 `Planner` 提前输出 `comparison_dimensions` 或 `claim_slots`。

### Comparator

输入：

1. `topic_id`
2. `planner_outline`
3. `papers`（当前为裁剪后的 `AgentPaperContext`）
4. `highlight_payload`（仅在可见条件下注入）

输出：

1. `section_matrices`
2. `section_claim_seeds`
3. `evidence_bank`

补充说明：

1. `section_matrices` 是当前比较矩阵的顶层真值；每个 `section_matrix` 内部再持有该章节自己的 `dimensions / items / claim_bank`。
2. `section_claim_seeds` 提供给 `section_writer` 直接消费的章节级初始论断 seed，并显式保留章节归属与基础证据映射。
3. `ComparisonMatrixItem` 与 `ClaimBankItem` 不再在顶层扁平列表中重复携带 `section_id`，章节归属由外层 `section_matrix.section_id` 表达。
4. 运行时会兼容旧版扁平 `dimensions / items / claim_bank` LLM 输出，并在落盘前自动归一化到 `section_matrices + section_claim_seeds + evidence_bank`。
5. 当前 comparator 的模型可见 request view 不再暴露顶层 `highlight_strategy` 或 `claim_bank_seed`。

### Section Writer

输入：

1. `section_task`
2. `section_matrix`
3. `section_claim_seed`
4. `reference_registry`
5. `papers`（当前为裁剪后的 `AgentPaperContext`）
6. `highlight_payload`（仅在可见条件下注入）
7. `revision_request / previous_section_output`（仅在局部修复回合出现）

输出：

1. `section_draft`
2. `section_claim_trace`

补充说明：
1. 当前运行时会按 `planner_outline.sections` 逐章调用 `section_writer`
2. 单次调用只看到当前章节的 `section_task`、`section_matrix`、`section_claim_seed`、`papers` 与 `reference_registry`
3. `section_claim_seed` 优先消费 comparator 显式输出的 `section_claim_seeds`；旧运行目录若缺失该字段，runtime 会短期兼容地从 `claim_bank + evidence_bank` 回放生成
4. 若当前注入策略允许 `section_writer` 可见 highlights，则对应 `highlight_payload` 也会按同一 `section_paper_ids` 子集裁剪
5. 多次调用结果会在运行时重新聚合为最终的 `section_drafts` 与全局 `claim_citation`
6. 对 `future` 章节，运行时会在首次输出存在 grounding 问题时带上 `revision_request + previous_section_output` 自动重试一次；`conclusion` 不再属于 `section_writer` 职责域
7. 当前 prompt 已显式要求正文与 `claim_text` 默认使用中文学术写作；引用标签、`paper_id`、论文标题、模型名与必要英文术语可保留原文

### Intro / Conclusion Writer

输入：

1. `storyline_seed`
2. `body_sections`
3. `reference_registry`
4. `highlight_payload`（仅在可见条件下注入）

输出：

1. `review_title`
2. `global_storyline`
3. `intro_markdown`
4. `conclusion_markdown`
5. `intro_conclusion_claim_links`
6. `used_paper_ids`

补充说明：
1. 当前 prompt 已显式要求 `review_title`、`global_storyline`、`intro_markdown` 与 `conclusion_markdown` 默认使用中文学术写作
2. runtime 会先从 `planner_outline + section_drafts + claim_citation` 提炼 `storyline_seed + body_sections`，不再把整份阶段对象直接暴露给模型
3. `reference_registry` 当前会按正文实际使用到的论文子集裁剪，避免把未使用论文的引用条目整份透传给该阶段
4. 在 `all_highlight_consumers` 等允许可见 highlights 的模式下，`highlight_payload` 也会按正文实际使用到的论文子集同步裁剪
5. 该阶段不再生成 `future_directions` 或 `review_markdown`；runtime 会基于 `review_title + 引言 + body_sections + 结论` 装配 `04_intro_conclusion/review_structured_draft_v1.md`
6. `intro_conclusion_claim_links` 只允许把首尾总结句回链到正文已有 claim，不再生成第二份独立 claim trace
7. 引用标签、`paper_id`、论文标题、模型名与必要英文术语允许保留原文

### Review Editor

输入：

1. `review_markdown`
2. `review_structure`
3. `claim_guardrails`
4. `allowed_citation_ids`

输出：

1. `edited_review_markdown`
2. `edit_notes`

补充说明：
1. 当前 `review_editor` 位于 `intro_conclusion_writer` 与 `auditor` 之间，负责全文表达层统一，而不是新增事实或修改引用归属
2. 模型可见输入不再直接暴露 `planner_outline`、`section_drafts`、`claim_citation`、`reference_registry` 或任意高亮工件
3. runtime 会阻止 `review_editor` 引入新的 `paper_id`
4. runtime 还会校验 heading 结构不漂移，并要求正文 claim 所在章节继续保留原有章节内引用
5. `final/review_final.md` 当前由 `review_editor` 的编辑后整稿覆盖写回

### Auditor

输入：

1. `review_markdown` 与 `review_file`
2. `claim_citation`
3. `reference_registry`
4. 阈值配置
5. `highlight_strategy`
6. `highlight_payload` / `highlight_payload_meta`（仅在可见条件下注入）

输出：

1. `ok`
2. `stats`
3. `errors`
4. `warnings`
5. `details`

补充说明：
1. `errors` 与 `warnings` 当前不再是纯字符串列表，而是结构化 issue 对象列表，至少包含 `type` 与 `description`
2. 当模型返回更丰富的问题定位信息时，`location` 与 `context` 会保留在审计结果中
3. `details` 当前允许保留更细粒度的结构化 bucket，便于离线分析真实模型输出
4. `auditor` 当前只审不改：输入只消费最终稿与结构化引用产物，输出不提供正文回写通道

---

## 9. 当前关键数据契约

### 9.1 `papers.jsonl`

当前主流程依赖的最小字段：

1. `paper_id`
2. `title`
3. `abstract`
4. `metadata`
5. `reference_entry`

补充说明：

1. 当前 runtime 仍从 `papers.jsonl` 读取完整论文记录，但传给 agent 的 `papers` 已收口为不含 raw highlights 的 `AgentPaperContext`。
2. 研究亮点实验输入不再依赖 agent 自己读取 `papers[*].auto_highlights` 或 `papers[*].author_highlights`。
3. 当前仓库内的 Excel 转换脚本会预先补齐 `author_highlights`，因此后续 `R1/R3/R5` 工件构建都不必再对 `topic_001` 做手工字段迁移。

### 9.2 `highlight_representations`

当前 runtime 会在运行前加载：

1. `data/topics/<topic_id>/highlight_representations/manifest.json`
2. `data/topics/<topic_id>/highlight_representations/<representation>_author_highlights.json`

这些工件是当前研究亮点实验的真实运行输入；如果目录缺失，shared runtime 会直接报错，而不会再回退为空映射。

当前 `scripts/build_highlight_representation.py` 的行为是：

1. 默认只构建 `R1`
2. 可通过 `--representations r1 r3 r5` 一次性批量构建多个表征
3. `scripts/generate_highlight_responses.py` 可按论文逐篇调用模型，分别生成 `r3_responses/` 与 `r5_responses/`
4. 若模型输出不满足约定 JSON 合同，生成器会对该论文重试，而不是做输出形状兼容；已存在的 `<paper_id>.json` 默认会被跳过，便于断点续跑
5. 构建 `R3/R5` 时，分别从 `--r3-response-dir` / `--r5-response-dir` 读取按 `<paper_id>.json` 命名的逐篇表征缓存并聚合
6. 每次运行都会重写 `manifest.json`，其中 `artifacts` 仅记录本次实际落盘的 representation

### 9.3 `reference_registry`

当前由 `review_pipeline/data/reference_registry.py` 生成，核心职责是：

1. 维护 `paper_id -> reference_entry` 映射
2. 为每篇论文分配 `citation_index`
3. 生成 `citation_tag_numeric` 与 `citation_tag_id`

### 9.4 `highlight_strategy`

这是当前系统最稳定的实验变量追踪结构。它会：

1. 从 `run.yaml` 注入主流程
2. 透传到每个 agent
3. 保留在关键中间产物中
4. 被 `assert_strategy_equal(...)` 强制检查
5. 被独立验证模块继续校验

### 9.5 `claim_citation`

当前 `claim_citation` 是最关键的中间产物之一，用于连接：

1. 文本中的关键论断
2. 被引用的 `paper_id`
3. 证据片段
4. 支持状态

当前实现里，它由 `Section Writer` 输出，而不是由 `Comparator` 独立产出。

---

## 10. 当前运行产物

| 路径 | 当前生成者 | 用途 |
|---|---|---|
| `runs/topics/<topic_id>/multi_agent/<run_id>/01_planner/outline_v1.json` | Planner | 保存大纲、coverage plan 与规划约束 |
| `runs/topics/<topic_id>/multi_agent/<run_id>/02_comparator/comparison_matrix_v1.json` | Comparator | 保存按章节组织的 `section_matrices`、`section_claim_seeds` 与共享 `evidence_bank` |
| `runs/topics/<topic_id>/multi_agent/<run_id>/03_sections/section_draft_v1.json` | Section Writer | 保存全部正文章节草稿；全局 `claim_citation` 独立落盘 |
| `runs/topics/<topic_id>/multi_agent/<run_id>/04_intro_conclusion/intro_conclusion_draft_v1.json` | Intro / Conclusion Writer | 保存标题、`global_storyline`、引言、结论与 `intro_conclusion_claim_links` |
| `runs/topics/<topic_id>/multi_agent/<run_id>/04_intro_conclusion/review_structured_draft_v1.md` | runtime（由 `intro_conclusion_writer` 阶段装配并落盘） | 供 `review_editor` 优先消费的结构化成稿 |
| `runs/topics/<topic_id>/multi_agent/<run_id>/05_review_editor/review_editor_draft_v1.json` | Review Editor | 保存表达层编辑结果与 `edit_notes` |
| `runs/topics/<topic_id>/multi_agent/<run_id>/06_auditor/auditor_report_v1.json` | Auditor | 保存审计结果，包含结构化 `errors` / `warnings` 与细粒度 `details` |
| `runs/topics/<topic_id>/multi_agent/<run_id>/logs/<seq>_<agent>_request.txt` | shared runtime | 保存每次 agent 调用的完整 request，便于调试 prompt、format instructions 与运行时输入 |
| `runs/topics/<topic_id>/multi_agent/<run_id>/logs/<seq>_<agent>_response_raw.txt` | shared runtime | 保存每次 agent 调用返回的原始 response，便于排查 JSON 提取与合同校验问题 |
| `runs/topics/<topic_id>/multi_agent/<run_id>/final/review_final.md` | `review_pipeline/agents/review_editor.py` | 最终综述文本 |
| `runs/topics/<topic_id>/multi_agent/<run_id>/final/claim_citation_final.json` | `review_pipeline/agents/section_writer.py` | 最终 claim-citation 文件 |
| `runs/topics/<topic_id>/multi_agent/<run_id>/final/reference_registry_final.json` | shared runtime | 最终引用注册表 |
| `runs/topics/<topic_id>/multi_agent/<run_id>/final/reference_citation_map.json` | shared runtime | `paper_id -> [n]` 顺序编码映射与重排后的注册表快照 |
| `runs/topics/<topic_id>/multi_agent/<run_id>/final/audit_summary.json` | `review_pipeline/agents/auditor.py` | 最终审计摘要，字段形状与 `auditor_report.json` 保持一致 |
| `runs/topics/<topic_id>/multi_agent/<run_id>/evaluation/<judge_profile>_absolute/` | `review_pipeline/evaluation/absolute_judge.py` | 主 judge 请求、原始响应、逐轮结果与聚合结果 |
| `runs/topics/<topic_id>/multi_agent/<run_id>/evaluation/<judge_profile>_expert_simulation/` | `review_pipeline/evaluation/expert_simulation.py` | LLM 专家角色模拟评价输入、原始响应与评分结果 |

单智能体基线当前另有一组独立产物：

| 路径 | 当前生成者 | 用途 |
|---|---|---|
| `runs/topics/<topic_id>/single_agent/<base_run_id>__<representation>/input_payload.json` | `review_pipeline/single_agent_baseline.py` | 固化单智能体输入包，供后续 judge 与论文复盘使用 |
| `runs/topics/<topic_id>/single_agent/<base_run_id>__<representation>/prompt.txt` | `review_pipeline/single_agent_baseline.py` | 保存单次调用的最终 prompt |
| `runs/topics/<topic_id>/single_agent/<base_run_id>__<representation>/output_raw.txt` | `review_pipeline/single_agent_baseline.py` | 保存模型原始响应 |
| `runs/topics/<topic_id>/single_agent/<base_run_id>__<representation>/output_parsed.json` | `review_pipeline/single_agent_baseline.py` | 保存经过最小合同校验的结构化输出 |
| `runs/topics/<topic_id>/single_agent/<base_run_id>__<representation>/reference_registry.json` | `review_pipeline/single_agent_baseline.py` | 单智能体最终引用注册表 |
| `runs/topics/<topic_id>/single_agent/<base_run_id>__<representation>/reference_citation_map.json` | `review_pipeline/single_agent_baseline.py` | 单智能体 `paper_id -> [n]` 顺序编码映射 |
| `runs/topics/<topic_id>/single_agent/<base_run_id>__<representation>/review_final.md` | `review_pipeline/single_agent_baseline.py` | 保存可直接给 judge 或人工阅读的顺序编码制综述正文 |
| `runs/topics/<topic_id>/single_agent/<base_run_id>__<representation>/evaluation/<judge_profile>_absolute/` | `review_pipeline/evaluation/absolute_judge.py` | 单智能体主 judge 请求、原始响应与聚合结果 |

当前还存在但未自动并入主流程的产物：

1. `claim_citation_validation.json`
2. `reference_consistency_report.json`
3. `runs/topics/<topic_id>/summaries/experiment_run_registry.csv`
4. `runs/topics/<topic_id>/summaries/judge_absolute_scores.csv`
5. `runs/topics/<topic_id>/summaries/llm_expert_simulation_scores.csv`
6. `runs/topics/<topic_id>/summaries/aggregated/experiment_summary.json`

---

## 11. 当前实现与目标规范的主要差异

| 维度 | 目标规范 | 当前实现 | 影响 |
|---|---|---|---|
| 正式入口 | `review_pipeline/__main__.py` + `python -m review_pipeline` | 包内正式入口已可用，`scripts/run_pipeline.py` 仍保留为兼容 wrapper | 该差异已显著收敛，但兼容层尚未移除 |
| 编排方式 | `LangGraph` + 显式局部循环 | 普通 Python 串行函数链 | 当前仍是可运行原型，不是图式编排系统 |
| 包层结构 | 完整模块化工程结构 | phase-2 已形成主包层，但仍有少量脚本未迁移 | 结构清晰度已显著提升 |
| agent 运行模块层 | `review_pipeline/agents/*.py` 提供 6 个可独立运行的 agent 执行模块，既可被 `orchestrator` 调用，也可单独调试并复用中间产物 | 当前 6 个 agent 都已拆为独立运行模块，`orchestrator` 只负责共享 request 的串行编排 | 单 agent 调试与阶段性回放已经可用，但图编排仍未落地 |
| agent 契约真值 | `review_pipeline/agent_contracts/*.py` 作为唯一主真值，prompt 为行为层，schema 为派生/兼容层，`agent-io-contracts.md` 为自动导出的文档快照 | 当前 6 个 agent 的主调用链已接入 `agent_contracts`，`schemas/*.schema.json` 与 `agent-io-contracts.md` 都已同步为导出快照 | 契约主真值、schema 快照与文档快照已全部收口到代码生成 |
| highlights 运行时注入 | 预计算工件 + runtime 硬门控，禁止通过原始 `papers` 泄漏 highlights | 当前 shared runtime 已加载 `highlight_representations/` 并按 agent 可见性矩阵注入 `highlight_payload`；但主流程不会自动构建这些工件 | 注入硬门控已落地，工件预计算仍是运行前前置步骤 |
| 运行配置语义 | `run.yaml v2`：`graph_profile + enabled_agents + revision_loops + execution` | 当前已切到 `v2` 字段结构，但仍通过最小规范化层消费，且依赖 `parse_simple_yaml` | 配置外形已对齐，图语义执行仍未落地 |
| agent 调度 | 由 `graph_profile + enabled_agents + revision_loops` 编译出的图驱动 | 当前按 `graph.enabled_agents` 过滤后仍由 `review_pipeline/orchestrator.py` 固定顺序调度 | 已去掉 `agents.order` 依赖，但仍不是图编译调度 |
| 局部循环 | 在 `run.yaml v2` 中声明，并由 `LangGraph` 路由执行 | 当前没有自动回路 | 无法支持完整修订实验 |
| manifest 冻结 | 作为主流程阶段 0 标配 | shared runtime 已自动写 `runs/topics/<topic_id>/multi_agent/<run_id>/manifest.json`，`freeze_config.py` 仅保留兼容 wrapper | 该差异已收口，run 级复现链路与 artifact 索引已对齐 |
| `claim_citation` 归属 | 由 Comparator 提供初始 seed，并由后续阶段回填最终 trace | 当前由 runtime 聚合各章 `section_claim_trace` 形成最终全局 `claim_citation` | 与目标边界已基本对齐，仍保留旧运行目录兼容层 |
| 独立验证接入 | 自动并入主流程 | 当前仍是独立 CLI | 主流程完成后仍需额外显式验证 |
| 运行目录结构 | 分 agent、带版本化目录 | 当前已使用 `00_prepare/` 到 `06_auditor/` 的分阶段版本化目录，并保留 `final/` 稳定交付路径 | 与目标态已经大体对齐，仍需继续收口 legacy 输出配置兼容层 |
| 多次实验运行 | 由正式批处理入口与实验运行组织策略驱动 | 当前仅保留 `execution.mode`，`execution.seeds` 已删除 | 还不是正式实验执行器 |

简化判断：

1. `07-target-...` 描述的是未来要达到的目标架构
2. 当前代码实现的是“已切到 `run.yaml v2` 外形、但仍以串行编排跑通单次端到端链路”的过渡阶段
3. 两者之间的差距，就是后续重构与扩展工作的主战场

---

## 12. 当前测试覆盖

截至 2026-03-15，以下测试已经覆盖当前包层、`run.yaml v2` 加载层与 wrapper 兼容边界：

1. `tests/test_pipeline_contracts.py`
2. `tests/test_pipeline_artifacts.py`
3. `tests/test_pipeline_runtime_env.py`
4. `tests/test_pipeline_reference_registry.py`
5. `tests/test_pipeline_schema_runtime.py`
6. `tests/test_pipeline_validate_claim_citation.py`
7. `tests/test_llm_adapter.py`
8. `tests/test_validate_reference_consistency.py`
9. `tests/test_run_pipeline_mock.py`
10. `tests/test_pipeline_run_config.py`
11. `tests/test_pipeline_orchestrator.py`

当前仍未直接覆盖的重点脚本或模块：

1. `scripts/convert_xlsx_to_papers_jsonl.py`

本轮 phase-2 已经让以下模块进入直接或间接测试覆盖范围：

1. `review_pipeline/llm/adapter.py`
2. `review_pipeline/validation/schema_runtime.py`
3. `review_pipeline/validation/claim_citation.py`
4. `review_pipeline/validation/reference_consistency.py`
5. `review_pipeline/data/reference_registry.py`
6. 各自对应的 `scripts/*.py` wrapper

本轮补充覆盖：

1. `tests/test_convert_xlsx_to_papers_jsonl.py`
2. `tests/test_build_highlight_representation_cli.py`
3. `tests/test_highlight_response_generator.py`
4. `tests/test_generate_highlight_responses_cli.py`

已验证的命令包括：

```powershell
conda run -n AutoReview python -m unittest discover -s tests -p "test_*.py"
conda run --no-capture-output -n AutoReview python scripts/run_pipeline.py --run-config configs/run.yaml --mock
conda run --no-capture-output -n AutoReview python -m review_pipeline --run-config configs/run.yaml --mock
conda run -n AutoReview python scripts/convert_xlsx_to_papers_jsonl.py --input-xlsx 论文详细数据_筛选后_50篇.xlsx --output-jsonl data/topics/topic_001/papers.jsonl
conda run -n AutoReview python scripts/generate_highlight_responses.py --run-config configs/run.yaml --representation r3 --output-dir data/topics/topic_001/highlight_representations/r3_responses
conda run -n AutoReview python scripts/generate_highlight_responses.py --run-config configs/run.yaml --representation r5 --output-dir data/topics/topic_001/highlight_representations/r5_responses
conda run -n AutoReview python scripts/build_highlight_representation.py --topic-id topic_001 --papers-file data/topics/topic_001/papers.jsonl --output-dir data/topics/topic_001/highlight_representations
conda run -n AutoReview python scripts/build_highlight_representation.py --topic-id topic_001 --papers-file data/topics/topic_001/papers.jsonl --output-dir data/topics/topic_001/highlight_representations --representations r1 r3 r5 --r3-response-dir data/topics/topic_001/highlight_representations/r3_responses --r5-response-dir data/topics/topic_001/highlight_representations/r5_responses
conda run --no-capture-output -n AutoReview python -m review_pipeline --run-config configs/_tmp_dev_topic001_live_20260403.yaml
```

---

## 13. 当前已知注意点

### 13.1 当前仍是 prompt / schema / Python 多源共同定义系统

不能只看 `review_pipeline/orchestrator.py` 就认为已经理解系统。

原因是：

1. Python 定义编排顺序与落盘逻辑
2. prompt 定义 agent 行为语义
3. schema 定义中间产物边界

任意一层变化，都可能改变系统契约。

需要注意的是：

1. 这描述的是当前实现态，而不是新的目标态。
2. 当前实现里的 agent 契约层已经收口为“Python 合同模型主真值，prompt 为行为层，schema 与 I/O 文档为派生/兼容快照”。
3. 但图编排、局部循环与主流程验收闭环等目标能力仍未落地，所以不能把整个系统误解为已经完全达到目标态。

### 13.2 `parse_simple_yaml` 仍是受限 YAML 解析器

当前主流程仍依赖 `review_pipeline/config_parser.py` 中的 `parse_simple_yaml`。

这意味着：

1. `run.yaml` 不能随意引入复杂 YAML 特性
2. 如果配置持续复杂化，应优先考虑稳定 YAML 依赖，而不是继续堆自定义解析补丁
3. 虽然当前已经消费 `run.yaml v2` 外形，但更复杂的配置语义仍会受到它的限制

### 13.3 mock 运行只证明链路打通

`--mock` 的价值是：

1. 冒烟测试
2. 中间产物结构验证
3. 离线开发

它不能替代真实模型实验，也不能直接作为研究结论证据。

### 13.4 当前 Auditor 不等于最终实验验收闭环

真正完整的闭环仍至少缺少：

1. 自动执行 `validate_claim_citation.py`
2. 自动执行 `validate_reference_consistency.py`
3. 将校验报告纳入主流程产物
4. 根据审计结果触发局部修订

### 13.5 长上下文压力已收敛到更小范围，但 live 上限仍待验证

截至 2026-04-06，围绕真实 `topic_001` live run 的上下文治理已经有以下进展：

1. `planner` 仍保持全量 highlight 注入，作为规划阶段的完整上下文入口
2. `section_writer` 已改为按当前章节 `section_paper_ids` 裁剪 `papers`、`highlight_payload` 与 `reference_registry`
3. `intro_conclusion_writer` 已改为按正文实际使用与引用到的论文子集裁剪 `reference_registry`，并在 highlight 可见模式下同步裁剪 `highlight_payload`
4. `comparator` 仍是全量章节上下文输入，尚未引入按章节 scoped pruning；但其落盘输出已改为 section-scoped `section_matrices`

这说明当前长上下文问题已经从“所有 highlight consumer 都可能整份吞入工件”收敛为“需要继续验证 `section_writer` 新裁剪策略对真实 live run 的缓解效果，并评估 `comparator` 全量输入在更大 topic 上的上限问题”。

---

## 14. 维护规则

只要触发以下任一项，就应该评估并更新本文档：

1. `review_pipeline/` 模块边界变化
2. `scripts/` 文件职责变化
3. agent 输入输出结构变化
4. `run.yaml` 字段语义变化
5. `runs/` 目录结构变化
6. `highlight_strategy` 契约变化
7. 独立校验脚本被并入或移出主流程
8. 当前实现与目标规范的差异发生明显收敛或扩大

建议把本文档视为：

`当前系统实现的单一解释入口`

而不是把这些信息重新分散回 `README.md` 或 `07-target-...` 中。
## 2026-04-13 实现补充

以下内容补充并纠正本文较早阶段的实现描述；若与文中仍保留的旧表述冲突，以本节为准。

### 本地可视化工作台

当前仓库已经包含第一版本地可视化工作台：

1. 后端位于 `review_pipeline/workbench_api/`
2. 前端位于 `workbench_ui/`
3. 已落地页面包括配置、预处理、综述生成、评测、维护与校验、实验对比台、运行结果页
4. 后端启动入口为 `scripts/run_workbench_api.py`
5. 前端开发态通过 `workbench_ui/vite.config.ts` 将 `/api` 代理到 `http://127.0.0.1:8000`
6. 仓库根目录提供 `start_workbench.bat` 作为 Windows 本地便捷启动入口，会分别拉起后端和前端开发服务器，并自动打开工作台页面
7. 为了规避 Windows 批处理对复杂嵌套命令的解析问题，`start_workbench.bat` 内部会转调 `scripts/start_workbench_api.bat` 与 `scripts/start_workbench_ui.bat`
8. `scripts/start_workbench_api.bat` 优先解析 PATH 中的 Conda；当前 CMD 未初始化 Conda 时，回退到 `C:\ProgramData\miniconda3\Scripts\conda.exe`
9. 工作台默认首先进入配置页，而不是任一任务入口
10. 配置页当前只读展示运行配置摘要，不再提供 `run.yaml` 写回表单
11. 配置页“运行配置摘要”只展示 `project.run_id`、`runtime.llm.profile/model`、`input.topic_id/papers_file` 与 `validation.thresholds.*`
12. `runtime.llm.base_url / api_key_env` 由 `.env` 模型档案控制，不在前端页面编辑
13. `experiment.architecture / representation / injection_mode` 不再保存在配置页本地状态，而是由四个顶层任务入口中的具体任务表单提供
14. 配置页新增“表格 Topic”面板，支持上传 `.xlsx`、为每次上传创建新的 `topic_id`、托管 `source_table.xlsx`、生成 `papers.jsonl`，并在 topic 列表中执行“设为当前输入”
15. 后端新增 `/api/topics`、`/api/topics/upload` 与 `/api/topics/{topic_id}/activate`，用于 topic 托管、状态读取与当前输入切换
16. `runtime.llm.provider`、`runtime.llm.adapter`、`experiment.highlight_strategy.strategy_id/source/notes`、`graph.enabled_agents`、`graph.revision_loops`、`runtime.orchestrator.*` 与 `outputs` 当前只出现在“未启用配置”只读诊断区
17. 其中 `graph.enabled_agents` 当前并不是稳定可用的执行图裁剪入口；当前主流程仍由 `review_pipeline/orchestrator.py` 固定顺序调用 6 个 agent

### 2026-04-26 工作台收口修正

以下内容修正本节里更早阶段的工作台描述：

1. 工作台默认首页是配置页，不是任一任务入口。
2. 配置页只读展示运行配置摘要、表格 Topic 和未启用配置诊断，不再保存模型、输入或实验组合字段。
3. 原任务操作台已拆为“预处理 / 综述生成 / 评测 / 维护与校验”四个顶层入口，并与“配置 / 实验对比台 / 运行结果”平级。
4. 预处理入口包括：`生成/更新标准论文语料`、`R3/R5` 逐篇表征缓存生成、研究亮点表征包构建。
5. 综述生成入口包括：主流程运行、单智能体基线运行、单 agent 回放。
6. 评测入口包括：`review_absolute_judge` 与 `llm_expert_simulation`。
7. 维护与校验入口包括：`validate_claim_citation`、`validate_reference_consistency`、运行时 schema 导出、agent 合同文档导出。
8. 所有任务启动 payload 都带有外层 `topic_id`；需要模型调用的任务额外选择 `llm_profile`，需要研究亮点变量的任务额外选择 `representation` 和必要的 `injection_mode`。
9. `运行主流程`、`运行单智能体基线`、单 agent 回放与各 agent CLI 均支持 `--topic-id` 与 `--llm-profile` 运行时覆盖。
10. 维护校验任务默认路径从当前 topic 下的 workbench 多智能体运行目录派生，不再使用 `runs/dev_topic001` 作为 Workbench 默认值。
11. 界面文案统一使用“研究亮点”表示实验里的 highlight，不再使用“高亮”作为中文翻译。
12. `scripts/freeze_config.py` 仍保留为兼容 / 调试 CLI，不再作为 workbench 独立高级工具暴露。

### 当前运行目录结构

当前真实运行目录已经按 `topic_id` 收口，`runs/` 根目录只保留 `topics/`、`archive/`、`tmp/` 三类入口：

```text
runs/
  topics/
    <topic_id>/
      multi_agent/
        <run_id>/
          run_index.json
          task_history.json
          logs/
          00_prepare/
          01_planner/
          02_comparator/
          03_sections/
          04_intro_conclusion/
          05_review_editor/
          06_auditor/
          final/
      single_agent/
        <base_run_id>__<representation>/
      summaries/
        experiment_run_registry.csv
        judge_absolute_scores.csv
        llm_expert_simulation_scores.csv
        aggregated/
        logs/
  archive/
    <legacy_dev_or_live_run>/
  tmp/
    mock/
      topics/
        <topic_id>/
    tests/
    schema_runtime/
```

其中：

1. 正式多智能体默认写入 `runs/topics/<topic_id>/multi_agent/<run_id>/`
2. 正式单智能体默认写入 `runs/topics/<topic_id>/single_agent/<base_run_id>__<representation>/`
3. topic 级实验汇总默认写入 `runs/topics/<topic_id>/summaries/`
4. `run_index.json` 仍为 workbench 的 run 列表、对比和详情页提供机器可读摘要
5. `task_history.json` 仍为任务历史和运行时间线提供统一入口
6. 各阶段中间产物仍采用 `_v1` 命名
7. `final/` 继续保留稳定最终交付路径

### 当前单智能体基线目录结构

独立单智能体基线不再写入旧的 `runs/single_agent/` 根目录，而是写到：

```text
runs/topics/<topic_id>/single_agent/<base_run_id>__<representation>/
  input_payload.json
  prompt.txt
  output_raw.txt
  output_parsed.json
  review_final.md
```

其中：

1. `<base_run_id>` 默认取自 `runtime.run_id`
2. `<representation>` 当前直接反映单智能体基线的 `none / r1 / r3 / r5` 选择
3. mock 运行改为进入 `runs/tmp/mock/topics/<topic_id>/single_agent/<base_run_id>__<representation>__mock/`

### 过渡兼容清单

当前仍保留的最小兼容点如下：

1. 如果 CLI 显式传入旧的 `runs/experiment_run_registry.csv`、`runs/judge_absolute_scores.csv`、`runs/llm_expert_simulation_scores.csv` 等旧路径，批处理脚本仍会读取。
2. workbench 仍继续扫描 `runs/**/run_index.json`，因此能够同时列出旧 run 和新 run。
3. topic 状态面板会优先选正式 multi-agent run；`runs/archive/` 与 `runs/tmp/` 不属于正式统计树。

当前明确不再兼容的行为：

1. 新运行不会再同时写新路径和旧根目录路径。
2. 批处理脚本默认不会再把 summaries 写回 `runs/` 根目录。
3. 旧 `_mock/`、`tmp_artifacts/`、`_tmp_*` 与旧 root summaries 只通过一次性迁移脚本处理，不再保留长期默认读取。

### 新增文档

当前与 workbench 直接相关的架构补充文档为：

1. `docs/architecture/workbench-api-overview.md`

## 2026-04-26 顶层任务入口实现补充

截至 2026-04-26，workbench 已将原任务操作台按任务目标拆成四个顶层入口，并补齐任务级 topic/profile/策略选择：

1. 任务参数不再让主入口任务手填 topic 内部文件路径，而是统一从当前 `topic_id` 推导。
2. 任务页新增按 topic 维度的状态汇总，用于展示 `未处理 / 已完成 / 已过期 / 运行中 / 失败`。

当前实现细节如下：

1. `review_pipeline/workbench_api/task_catalog.py` 已将任务目录拆为 `preprocessing / generation / evaluation / maintenance` 四组。
2. `review_pipeline/workbench_api/task_status.py` 新增 topic 级状态解析，综合任务运行记录与托管产物时间戳判断状态。
3. `GET /api/tasks/catalog` 会返回分组元数据与任务元数据，前端不再硬编码“主入口 / 高级工具”。
4. `GET /api/tasks/status?topic_id=<id>` 会返回 topic 状态、输入输出路径、最近处理时间，以及 `R3/R5` 分表征状态或主流程最近一次 `run_id`。
5. `App.tsx` 将 `preprocessing / generation / evaluation / maintenance` 注册为顶层导航面板，和配置、实验对比台、运行结果平级。
6. `TaskWorkbenchPage` 接收当前顶层入口的 `groupId`，只展示该组任务；页面内 topic 切换会复用 `/api/topics/{topic_id}/activate`，因此任务页选择的 topic 会同步成为当前输入。
7. `TaskCatalogNav` 左侧渲染当前入口对应的 catalog group 与任务，并显示状态徽标。
8. `TaskFormPanel` 只渲染当前任务自己的参数；原配置页实验组合状态已移除。
9. `highlight_response_generate` 的 UI 当前只保留 `llm_profile / representation`，`run_config` 使用后端默认的 `configs/run.yaml`，并按 `representation` 展示 `r3/r5` 子状态。
10. `pipeline_run` 与 `single_agent_baseline_run` 分别在任务内选择 `llm_profile`、表征方式、运行 id 与 mock 开关；多智能体额外选择 `injection_mode`。
11. `review_absolute_judge` 可基于 run 目录自动派生 `review_file / reference_registry / candidate_id / condition_id`；`llm_expert_simulation` 默认消费 `runs/topics/<topic_id>/summaries/judge_absolute_scores.csv`。
12. 维护校验任务默认输入输出路径从当前 topic 下的默认 workbench 多智能体运行目录派生。

当前状态判定链路为：

1. `生成/更新标准论文语料`：`source_table.xlsx -> papers.jsonl`
2. `生成 R3/R5 逐篇表征缓存`：`papers.jsonl -> highlight_representations/<representation>_responses/`
3. `构建研究亮点表征包`：`papers.jsonl -> highlight_representations/manifest.json`
4. `运行主流程`：`papers.jsonl -> runs/topics/<topic_id>/multi_agent/<run_id>/run_index.json`

## 2026-04-14 Planner / Highlight 收口结果补充

截至 2026-04-14，以下收口已经同步到当前实现：

1. 正式支持 `representation = none` 且 `injection_mode = none` 的无 highlight 基线；在该条件下 runtime 不会尝试加载 `highlight_payload`。
2. `planner_view` 已退出当前运行时与校验链路；prompt 也不再承担 `representation / injection_mode / planner_view` 的实验变量分支。
3. planner / comparator / section_writer / intro_conclusion_writer 在调用模型前都会使用 request view 递归剥离 `highlight_payload_meta.*`、`highlight_strategy.notes`、`strategy_id`、`schema_version`、嵌套上游产物里的 `version / generated_at_utc` 等 runtime 元数据；持久化产物仍保留完整 `highlight_strategy` 与必要版本字段。
4. `planner` 当前只负责正文结构，默认约束字段为 `required_body_sections`；runtime 会兼容读取旧的 `required_sections`，但统一落盘为 `required_body_sections`，并过滤引言/结论。
5. `section_writer` 不再处理 `结论`，只写 planner 指定的正文章节；`intro_conclusion_writer` 独占 `review_title + 引言 + 结论` 的生成，最终成稿只保留一份引言和一份结论。

## 2026-04-16 Comparator Scoped Boundary 收口补充

截至 2026-04-16，围绕 comparator / section_writer 边界又完成了以下收口：

1. `ComparatorInput` 已移除过时的顶层 `highlight_strategy` 与 `claim_bank_seed`；模型可见 request view 也会同步剥离 `planner_outline.highlight_strategy`。
2. `ComparatorOutput` 已统一为顶层 `section_matrices + section_claim_seeds + evidence_bank`；每个章节包内部独立维护 `dimensions / items / claim_bank`。
3. runtime 会兼容旧版扁平 comparator 输出，并在合同校验前自动归一化为新的 section-scoped 结构，同时补齐章节级 `section_claim_seeds`。
4. `section_writer` 单次调用不再从扁平 `items / claim_bank` 中按 `section_id` 做过滤，而是直接消费当前章节的 `section_task + section_matrix + section_claim_seed`，最终全局 `claim_citation` 由 runtime 聚合。

## 2026-04-20 Judge Rubric 重构补充

截至 2026-04-20，评价链路又完成了以下收口：

1. `review_pipeline/evaluation/absolute_judge.py` 已切换为 6 维、`1-10` 分制主 judge 协议，删除旧的“研究空白”评分维度。
2. `review_pipeline/evaluation/expert_simulation.py` 已切换为 3 维、`1-10` 分制专家角色模拟评价协议，维度为 `research_inspiration_value / reading_efficiency_gain / scholarly_support_value`；其中前两项偏专家读后主观判断，避免与主 judge 的 `cross_paper_synthesis / grounding` 绝对评分维度重叠。
3. `prompts/review_absolute_judge.md` 与 `prompts/review_expert_simulation.md` 当前都会直接向模型暴露维度定义、评分锚点与操作规则，不再只依赖仓库文档描述 rubric。
4. `review_pipeline/experiments/judge_matrix.py`、`review_pipeline/experiments/expert_simulation_matrix.py` 与聚合测试口径已同步到新维度集合；专家模拟矩阵自 2026-04-28 起直接评价主 judge 分数表中的全量候选，不再抽样，也不再落盘 `llm_expert_simulation_selected_candidates.*`。
5. 旧协议下已落盘的 `runs/**/evaluation/*_absolute/`、`runs/**/evaluation/*_expert_simulation/`、旧根目录 `runs/judge_absolute_scores.*`、`runs/llm_expert_simulation_scores.*` 与 `runs/aggregated/` 当前应视为失效结果，必须清理后重跑，不能与新的 `runs/topics/<topic_id>/summaries/` 结果混用。
