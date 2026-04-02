# 当前系统架构说明（Current System Architecture）

## 0. 文档定位

本文档描述的是仓库当前已经落地的实现态，而不是目标态蓝图。

阅读顺序建议如下：

1. `docs/plans/03-final-research-direction-decision.md`
2. `docs/plans/04-formal-research-design.md`
3. `docs/architecture/current-system-architecture.md`
4. `docs/plans/07-target-multi-agent-implementation-spec.md`
5. `docs/plans/2026-03-15-run-yaml-v2-config-design.md`
6. `docs/plans/2026-03-17-agent-contract-model-design.md`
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

- `03-final-research-direction-decision.md`
- `04-formal-research-design.md`

当前代码直接围绕以下研究对象工作：

1. 输入是固定 topic 下的 `papers.jsonl`
2. 单篇论文至少包含 `paper_id / title / abstract / auto_highlights / metadata / reference_entry`
3. 输出是最终综述、`claim_citation`、`reference_registry` 与审计结果
4. 当前最稳定、最明确落地的实验变量是 `highlight_strategy`
5. 系统重点是“固定论文集 + 结构化中间产物 + 可追踪引用”，不是联网检索或 system review 全流程自动化

---

## 2. 文档分工

| 文档 | 作用 | 类型 |
|---|---|---|
| `docs/plans/03-final-research-direction-decision.md` | 研究方向、边界与决策理由 | 研究决策 |
| `docs/plans/04-formal-research-design.md` | RQ / 假设 / 变量 / 实验与评测协议 | 正式研究设计 |
| `docs/plans/07-target-multi-agent-implementation-spec.md` | 目标态多智能体实现规范 | 目标架构 |
| `docs/plans/2026-03-15-run-yaml-v2-config-design.md` | `run.yaml v2` 的目标语义与配置分层 | 目标配置设计 |
| `docs/plans/2026-03-17-agent-contract-model-design.md` | agent 输入输出契约收口到 Python 合同模型的设计说明 | 目标契约设计 |
| `docs/architecture/current-system-architecture.md` | 当前代码真实如何工作 | 当前实现 |
| `docs/architecture/agent-io-contracts.md` | 从合同模型自动导出的 5 个 agent 输入输出字段说明 | 当前 I/O 文档快照 |
| `README.md` | 运行入口、环境与快速导航 | 使用说明 |

原则很简单：

1. `plans/` 主要回答“应该做什么”
2. `architecture/` 主要回答“现在实际上做成了什么”
3. `README.md` 主要回答“怎么跑、去哪看”

---

## 3. 当前系统概览

截至 2026-03-15，仓库已经是一个可运行的端到端原型，核心能力包括：

1. `xlsx -> papers.jsonl` 数据准备
2. `papers.jsonl -> reference_registry.json` 引用注册表构建
3. 5-agent 串行主流程编排
4. LLM 输出 JSON-only 门控
5. 运行时 schema 校验
6. `run.yaml v2` 配置语义的最小落地
7. `highlight_strategy` 全链路透传与一致性检查
8. claim-citation 与引用一致性离线校验
9. 包内 CLI 入口与 mock 模式下的离线冒烟运行
10. 5 个 agent 主调用链已接入 `review_pipeline/agent_contracts/*.py` 合同模型与运行时格式说明
11. `schemas/*.schema.json` 已改为从合同模型导出的仓库内快照
12. `docs/architecture/agent-io-contracts.md` 已改为从合同模型自动导出的文档快照

当前系统更准确的定义是：

`单 topic / 单次运行 / 串行编排 / run.yaml v2 已落地 / 包内 CLI 可用 / agent 合同模型已接入主调用链 / 中间产物可落盘 / 支持 mock 冒烟的原型`

它还不是完整的实验执行平台，也还不是 `07-target-...` 中的图式执行系统。

---

## 4. 当前目录与分层

| 层级 | 路径 | 当前职责 |
|---|---|---|
| 研究与目标规范 | `docs/plans/` | 研究问题、正式实验设计、目标态实现规范 |
| 当前实现文档 | `docs/architecture/` | 当前真实架构、数据流、模块职责、限制 |
| 运行配置 | `configs/run.yaml` | 当前已切换为 `v2` 风格运行配置，但图语义只做了最小消费 |
| 输入数据 | `data/topics/<topic_id>/` | `papers.jsonl` 与 topic 数据 |
| Prompt 层 | `prompts/*.md` | 5 个 agent 的行为约束与输出要求 |
| Schema 层 | `schemas/*.schema.json` | 由合同模型导出的兼容 schema 快照，供运行时校验链读取 |
| 运行包层 | `review_pipeline/` | 当前主流程与可复用运行时逻辑 |
| CLI / 兼容层 | `scripts/*.py` | 薄命令入口、兼容性 wrapper、少量未迁移脚本 |
| 运行产物 | `runs/<run_id>/` | 中间 JSON、最终综述、审计结果 |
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
| `review_pipeline/config.py` | `run.yaml v2` 加载与规范化 |
| `review_pipeline/agent_contracts/*.py` | agent 输入输出合同模型、字段语义、格式说明，以及 schema / 文档导出辅助 |
| `review_pipeline/orchestrator.py` | 主流程编排、agent 调用、产物落盘 |
| `review_pipeline/contracts.py` | 中间 payload 规范化、字段收口、`highlight_strategy` 一致性检查 |
| `review_pipeline/artifacts.py` | 运行目录下的输出路径解析与文件写入 |
| `review_pipeline/runtime_env.py` | `.env` 解析与环境变量回填 |
| `review_pipeline/llm/adapter.py` | 适配模型、调用模型、提取 JSON、处理流式输出 |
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
| `scripts/llm_adapter.py` | 保留旧导入路径 | `review_pipeline/llm/adapter.py` |
| `scripts/schema_runtime_validator.py` | 保留旧导入路径 | `review_pipeline/validation/schema_runtime.py` |
| `scripts/build_reference_registry.py` | 保留 CLI 与旧导入路径 | `review_pipeline/data/reference_registry.py` |
| `scripts/validate_claim_citation.py` | 保留 CLI 与旧 helper 名称 | `review_pipeline/validation/claim_citation.py` |
| `scripts/validate_reference_consistency.py` | 保留 CLI 与旧 helper 名称 | `review_pipeline/validation/reference_consistency.py` |

### 6.2 仍保留主要实现逻辑的脚本

| 脚本 | 当前职责 |
|---|---|
| `scripts/convert_xlsx_to_papers_jsonl.py` | 将 Excel 论文表清洗为 `papers.jsonl` |
| `scripts/freeze_config.py` | 解析 `run.yaml`，并可生成 `manifest.json` |

因此，当前对 `scripts/` 的判断应更新为：

1. 它不再是主流程逻辑的主要承载层
2. 它主要负责命令入口与兼容性
3. 真正还值得继续迁移的，只剩少量脚本

---

## 7. 端到端数据流

### 7.1 数据准备流

```text
论文详情数据.xlsx
  -> scripts/convert_xlsx_to_papers_jsonl.py
  -> data/topics/<topic_id>/papers.jsonl
  -> scripts/build_reference_registry.py
  -> review_pipeline/data/reference_registry.py
  -> reference_registry.json
```

当前主流程只直接消费 `papers.jsonl`。`reference_registry` 也可以在主流程运行时再次生成。

### 7.2 主流程运行入口

当前推荐主流程入口命令是：

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/run.yaml
```

兼容命令仍可使用：

```powershell
conda run -n mac_auto_review python scripts/run_pipeline.py --run-config configs/run.yaml
```

实际执行路径如下：

1. `review_pipeline.__main__` 或 `scripts/run_pipeline.py` 启动
2. 调用 `review_pipeline.orchestrator.run_pipeline(...)`
3. 编排器通过 `review_pipeline.config.load_run_config(...)` 读取并规范化 `configs/run.yaml`
4. 规范化过程内部仍依赖 `scripts/freeze_config.parse_simple_yaml`
5. 读取项目根目录 `.env`
6. 读取 `papers.jsonl`
7. 调用 `review_pipeline.data.reference_registry.build_registry(...)` 生成 `reference_registry`
8. 基于 `agents.*` 绑定加载 prompts 与输出 schema
9. 非 mock 模式下初始化 `review_pipeline.llm.adapter` 中的模型对象
10. 当前仍按固定顺序调用 `planner -> comparator -> section_writer -> intro_conclusion_writer -> auditor`
11. 其中 `section_writer` 阶段不再是单次写完整篇章节草稿，而是按 `planner_outline.sections` 逐章多次调用后再聚合回 `section_drafts + claim_citation`
12. 对 `future` / `conclusion` 章节，`section_writer` 当前会在首次输出 grounding 不合格时自动触发一次局部修复回合
13. 5 个 agent 当前都已提供 `review_pipeline/agents/*.py` 下的独立运行模块，可通过共享 `run_dir` 复用上游产物做阶段性调试
14. 每个 agent 在调用前先通过 `review_pipeline/agent_contracts/*.py` 组装输入，并在调用后用对应输出模型校验结构
15. 每一步都做必要的：
   - payload 规范化
   - `highlight_strategy` 一致性检查
   - schema 校验
   - 中间产物落盘
13. 汇总生成最终产物

### 7.3 当前数据流概括

```text
run.yaml + .env + prompts + schemas + papers.jsonl
  -> review_pipeline.__main__ / scripts.run_pipeline
  -> review_pipeline/orchestrator.py
  -> planner
  -> planner_outline.json
  -> comparator
  -> comparison_matrix.json
  -> section_writer
  -> section_draft.json + claim_citation_final.json
  -> intro_conclusion_writer
  -> intro_conclusion_draft.json + review_final.md
  -> auditor
  -> auditor_report.json + audit_summary.json
```

此外，共享运行时会为每次 agent 调用额外落盘一组调试日志：
`runs/<run_id>/logs/<seq>_<agent>_request.txt` 与
`runs/<run_id>/logs/<seq>_<agent>_response_raw.txt`。

---

## 8. 当前 agent 输入输出

如果你需要逐字段理解各 agent 输出 JSON 的语义，请结合：

[`agent-io-contracts.md`](/C:/Users/10564/Desktop/多智能体自动综述/docs/architecture/agent-io-contracts.md)

本文这一节保留输入输出概览，不再重复展开每个字段的详细含义。

### Planner

输入：

1. `topic_id`
2. `highlight_strategy`
3. `papers`
4. 固定的字数与章节约束

输出：

1. `sections`
2. `coverage_plan`
3. `constraints`

补充说明：

1. `coverage_plan` 当前只负责章节到 `paper_ids` 的粗覆盖关系，不再由 `Planner` 提前输出 `comparison_dimensions` 或 `claim_slots`。

### Comparator

输入：

1. `topic_id`
2. `highlight_strategy`
3. `planner_outline`
4. `papers`

输出：

1. `dimensions`
2. `items`
3. `claim_bank`
4. `evidence_bank`

补充说明：

1. `dimensions` 是当前比较矩阵实际采用的最终比较维度真值。
2. `items` 与 `claim_bank` 当前都通过 `section_id` 绑定回对应章节，不再依赖 `Planner` 预先输出 `claim_slots`。

### Section Writer

输入：

1. `planner_outline`
2. `comparison_matrix`
3. `reference_registry`
4. `papers`

输出：

1. `section_drafts`
2. `claim_citation`

补充说明：
1. 当前运行时会按 `planner_outline.sections` 逐章调用 `section_writer`
2. 单次调用通常只看到当前章节作用域下裁剪后的 `planner_outline`、`comparison_matrix` 与 `papers`
3. 多次调用结果会在运行时重新聚合为最终的 `section_drafts` 与 `claim_citation`
4. 对 `future` / `conclusion` 章节，运行时会在首次输出存在 grounding 问题时带上 `revision_request + previous_output` 自动重试一次
5. 当前 prompt 已显式要求正文与 `claim_text` 默认使用中文学术写作；引用标签、`paper_id`、论文标题、模型名与必要英文术语可保留原文

### Intro / Conclusion Writer

输入：

1. `planner_outline`
2. `section_drafts`
3. `claim_citation`
4. `reference_registry`

输出：

1. `intro_markdown`
2. `conclusion_markdown`
3. `future_directions`
4. `review_markdown`

补充说明：
1. 当前 prompt 已显式要求 `intro_markdown`、`conclusion_markdown`、`review_markdown` 与 `future_directions` 默认使用中文学术写作
2. 引用标签、`paper_id`、论文标题、模型名与必要英文术语允许保留原文

### Auditor

输入：

1. `review_markdown` 与 `review_file`
2. `claim_citation`
3. `reference_registry`
4. 阈值配置
5. `highlight_strategy`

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

---

## 9. 当前关键数据契约

### 9.1 `papers.jsonl`

当前主流程依赖的最小字段：

1. `paper_id`
2. `title`
3. `abstract`
4. `auto_highlights`
5. `metadata`
6. `reference_entry`

### 9.2 `reference_registry`

当前由 `review_pipeline/data/reference_registry.py` 生成，核心职责是：

1. 维护 `paper_id -> reference_entry` 映射
2. 为每篇论文分配 `citation_index`
3. 生成 `citation_tag_numeric` 与 `citation_tag_id`

### 9.3 `highlight_strategy`

这是当前系统最稳定的实验变量追踪结构。它会：

1. 从 `run.yaml` 注入主流程
2. 透传到每个 agent
3. 保留在关键中间产物中
4. 被 `assert_strategy_equal(...)` 强制检查
5. 被独立验证模块继续校验

### 9.4 `claim_citation`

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
| `runs/<run_id>/intermediate/planner_outline.json` | Planner | 保存大纲、coverage plan 与规划约束 |
| `runs/<run_id>/intermediate/comparison_matrix.json` | Comparator | 保存比较矩阵、claim bank、evidence bank |
| `runs/<run_id>/intermediate/section_draft.json` | Section Writer | 保存章节草稿与 `claim_citation` |
| `runs/<run_id>/intermediate/intro_conclusion_draft.json` | Intro / Conclusion Writer | 保存引言、结论与完整 review markdown |
| `runs/<run_id>/intermediate/auditor_report.json` | Auditor | 保存审计结果，包含结构化 `errors` / `warnings` 与细粒度 `details` |
| `runs/<run_id>/logs/<seq>_<agent>_request.txt` | shared runtime | 保存每次 agent 调用的完整 request，便于调试 prompt、format instructions 与运行时输入 |
| `runs/<run_id>/logs/<seq>_<agent>_response_raw.txt` | shared runtime | 保存每次 agent 调用返回的原始 response，便于排查 JSON 提取与合同校验问题 |
| `runs/<run_id>/final/review_final.md` | `review_pipeline/agents/intro_conclusion_writer.py` | 最终综述文本 |
| `runs/<run_id>/final/claim_citation_final.json` | `review_pipeline/agents/section_writer.py` | 最终 claim-citation 文件 |
| `runs/<run_id>/final/reference_registry_final.json` | shared runtime | 最终引用注册表 |
| `runs/<run_id>/final/audit_summary.json` | `review_pipeline/agents/auditor.py` | 最终审计摘要，字段形状与 `auditor_report.json` 保持一致 |

当前还存在但未自动并入主流程的产物：

1. `manifest.json`
2. `claim_citation_validation.json`
3. `reference_consistency_report.json`

---

## 11. 当前实现与目标规范的主要差异

| 维度 | 目标规范 | 当前实现 | 影响 |
|---|---|---|---|
| 正式入口 | `review_pipeline/__main__.py` + `python -m review_pipeline` | 包内正式入口已可用，`scripts/run_pipeline.py` 仍保留为兼容 wrapper | 该差异已显著收敛，但兼容层尚未移除 |
| 编排方式 | `LangGraph` + 显式局部循环 | 普通 Python 串行函数链 | 当前仍是可运行原型，不是图式编排系统 |
| 包层结构 | 完整模块化工程结构 | phase-2 已形成主包层，但仍有少量脚本未迁移 | 结构清晰度已显著提升 |
| agent 运行模块层 | `review_pipeline/agents/*.py` 提供 5 个可独立运行的 agent 执行模块，既可被 `orchestrator` 调用，也可单独调试并复用中间产物 | 当前 5 个 agent 都已拆为独立运行模块，`orchestrator` 只负责共享 request 的串行编排 | 单 agent 调试与阶段性回放已经可用，但图编排仍未落地 |
| agent 契约真值 | `review_pipeline/agent_contracts/*.py` 作为唯一主真值，prompt 为行为层，schema 为派生/兼容层，`agent-io-contracts.md` 为自动导出的文档快照 | 当前 5 个 agent 的主调用链已接入 `agent_contracts`，`schemas/*.schema.json` 与 `agent-io-contracts.md` 都已同步为导出快照 | 契约主真值、schema 快照与文档快照已全部收口到代码生成 |
| 运行配置语义 | `run.yaml v2`：`graph_profile + enabled_agents + revision_loops + execution` | 当前已切到 `v2` 字段结构，但仍通过最小规范化层消费，且依赖 `parse_simple_yaml` | 配置外形已对齐，图语义执行仍未落地 |
| agent 调度 | 由 `graph_profile + enabled_agents + revision_loops` 编译出的图驱动 | 当前按 `graph.enabled_agents` 过滤后仍由 `review_pipeline/orchestrator.py` 固定顺序调度 | 已去掉 `agents.order` 依赖，但仍不是图编译调度 |
| 局部循环 | 在 `run.yaml v2` 中声明，并由 `LangGraph` 路由执行 | 当前没有自动回路 | 无法支持完整修订实验 |
| manifest 冻结 | 作为主流程阶段 0 标配 | `freeze_config.py` 仍是独立脚本 | 复现实验链路未完全收口 |
| `claim_citation` 归属 | 由 Comparator 形成或更早阶段定义 | 当前由 Section Writer 输出 | 数据流与目标规范仍有偏差 |
| 独立验证接入 | 自动并入主流程 | 当前仍是独立 CLI | 主流程完成后仍需额外显式验证 |
| 运行目录结构 | 分 agent、带版本化目录 | 当前是 `intermediate/` + `final/` | 可审计，但版本粒度不够 |
| 多次实验运行 | 由 `execution.mode + execution.seeds` 驱动 | `execution.seeds` 已存在，但主流程未消费 | 还不是正式实验执行器 |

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
2. `scripts/freeze_config.py`

本轮 phase-2 已经让以下模块进入直接或间接测试覆盖范围：

1. `review_pipeline/llm/adapter.py`
2. `review_pipeline/validation/schema_runtime.py`
3. `review_pipeline/validation/claim_citation.py`
4. `review_pipeline/validation/reference_consistency.py`
5. `review_pipeline/data/reference_registry.py`
6. 各自对应的 `scripts/*.py` wrapper

已验证的命令包括：

```powershell
conda run -n mac_auto_review python -m unittest discover -s tests -p "test_*.py"
conda run --no-capture-output -n mac_auto_review python scripts/run_pipeline.py --run-config configs/run.yaml --mock
conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/run.yaml --mock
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

当前主流程仍依赖 `scripts/freeze_config.py` 中的 `parse_simple_yaml`。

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
