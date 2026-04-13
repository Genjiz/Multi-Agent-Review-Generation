# 运行 Manifest 并入 Phase-0 设计方案

## 0. 文档目的

本文定义本仓库下一步对 `runs/<run_id>/manifest.json` 的收口方案。

目标不是在这一轮清理整个 `scripts/` 目录，也不是同步重做 workbench 的任务编排，而是先把“运行级复现快照”从独立工具收口为主流程 phase-0 的标准步骤，同时保留现有脚本入口作为兼容壳。

本文是设计方案，不是实施计划。

截至 2026-04-14，本文中的术语已与当前实现保持一致：`scripts/freeze_config.py` 指兼容 wrapper，主真值实现为包内 `review_pipeline/run_manifest.py`。

---

## 1. 问题定义

当前仓库里存在两类不同语义的 `manifest`：

1. `data/topics/<topic_id>/highlight_representations/manifest.json`
2. `runs/<run_id>/manifest.json`

第一类是 topic 级预计算工件的索引，属于主流程运行前必须准备好的实验输入。
第二类是运行级冻结快照，理论上应该记录“这一次 run 实际使用的配置、prompt、模型与输出绑定”，用于复现和审计。

当前真实实现的问题在于：

1. `freeze_config` 仍是独立脚本与 workbench 高级工具，不会在 `python -m review_pipeline` 主流程中自动执行。
2. 用户可以先手动 freeze，再修改 `run.yaml` / prompt / strategy 再跑主流程，导致 run 目录下的 manifest 与实际运行脱钩。
3. 运行级 manifest 的语义被错误地塑造成“额外预处理任务”，而不是 run 级 phase-0 标配。
4. `scripts/freeze_config.py` 当前仍按旧配置形态从 `paths.prompts` 收集 prompt hash，而当前 `run.yaml` 的 prompt 真值已经在 `agents.*.prompt`。

因此，当前“单独执行 freeze_config”在工程上只有有限调试价值，没有主路径价值。

---

## 2. 设计目标与非目标

### 2.1 本轮目标

1. 将 `runs/<run_id>/manifest.json` 的生成并入主流程 phase-0。
2. 将 manifest 生成逻辑收口到包内模块，而不是继续把 `scripts/freeze_config.py` 作为主真值实现。
3. 让主流程运行与单 agent replay 共用同一套 manifest 写入逻辑。
4. 修正 prompt hash 的真值来源，改为 `agents.*.prompt`。
5. 保留 `scripts/freeze_config.py` 作为兼容 CLI wrapper。

### 2.2 本轮非目标

1. 不删除 workbench 中的 `freeze_config` 任务。
2. 不删除 `configs/run.yaml` 里的 `paths.scripts.freeze_config`。
3. 不系统清理整个 `scripts/` 目录。
4. 不重设计 run manifest 的完整 schema，只做必要收口与真值修正。
5. 不在这一轮同步调整 `07-target-multi-agent-implementation-spec.md`，因为目标规范本来就要求 manifest 属于 phase-0。

---

## 3. 核心设计结论

### 3.1 运行级 manifest 必须并入主流程

`runs/<run_id>/manifest.json` 的定位应从“手动导出当前 run.yaml 的快照”改成：

`一次具体运行在进入第一个 agent 之前自动写入的不可变复现快照`

这意味着：

1. 它不是 topic 级预处理工件。
2. 它不是给普通用户显式点击的强入口任务。
3. 它应由主流程与共享 runtime 自动生成。

### 3.2 挂载点选 shared runtime，而不是仅选 orchestrator

本轮推荐的主调用点是 `review_pipeline/agents/runtime.py` 中的 `build_agent_run_request(...)`，不是只在 `review_pipeline/orchestrator.py` 内做一次性补丁。

原因：

1. 当前 phase-0 的真实装配已经集中在 shared runtime：解析配置、确定 `run_id/run_dir`、读取 `papers.jsonl`、加载 highlight 工件、构造 `reference_registry`、绑定 prompt/schema。
2. 主流程运行与单 agent replay 都复用 `build_agent_run_request(...)`。
3. 如果只在 `orchestrator.py` 中写 manifest，则单 agent replay 仍会绕过 manifest，run 级复现语义不完整。

结论：manifest 写入应视为 shared runtime 的标准装配步骤。

### 3.3 写入时机

manifest 写入时机应满足两个条件：

1. 本次运行输入已经被锁定。
2. 第一个 agent 尚未开始执行。

因此推荐顺序为：

1. 解析并规范化 `run.yaml`
2. 解析 `run_id` / `run_dir`
3. 加载并锁定本次使用的 highlight 工件
4. 读取 `papers.jsonl`
5. 构建 `reference_registry`
6. 绑定 prompt/schema
7. 写 `runs/<run_id>/manifest.json`
8. 初始化模型并进入 agent 调用

这一定义下，manifest 表达的是“这次 run 的实际输入与绑定状态”，而不是“主流程结束后的回顾报告”。

### 3.4 输出路径

本轮保持目标路径不变：

`runs/<run_id>/manifest.json`

不改为 `00_prepare/manifest.json`，原因是：

1. 当前目标规范已经按 run 根目录声明该文件。
2. 现有认知里“run manifest”就是 run 根目录级元数据。
3. 这一轮只处理语义收口，不引入额外路径迁移成本。

### 3.5 `scripts/freeze_config.py` 继续保留，但降级为兼容 wrapper

保留该脚本的原因不是它仍然是核心能力，而是为了：

1. 保留旧命令入口。
2. 支持调试 / dry-run 场景。
3. 让后续 `scripts/` 整体清理可以在单独轮次完成。

保留后的要求是：

1. 主真值实现移入包内，例如 `review_pipeline/run_manifest.py`
2. `scripts/freeze_config.py` 只做参数解析和包内函数转调
3. 不允许脚本层继续拥有独立业务逻辑分叉

---

## 4. Manifest 真值与字段来源

### 4.1 保持最小 schema 变动

本轮不重做 manifest schema，优先保留现有顶层结构：

1. `manifest_version`
2. `generated_at_utc`
3. `source_config`
4. `project`
5. `runtime`
6. `experiment`
7. `outputs`
8. `hashes`

这样可以把变更范围控制在“写入位置”和“字段来源修正”，而不是引入新的文档合同与下游兼容压力。

### 4.2 Prompt hash 的真值来源改为 `agents.*.prompt`

本轮必须修正的点是 prompt hash 来源。

当前 `run.yaml` 的 prompt 真值已经在：

1. `agents.planner.prompt`
2. `agents.comparator.prompt`
3. `agents.section_writer.prompt`
4. `agents.intro_conclusion_writer.prompt`
5. `agents.review_editor.prompt`
6. `agents.auditor.prompt`

因此：

1. manifest 生成逻辑必须从 `agents.*.prompt` 取路径
2. 不再依赖旧的 `paths.prompts.*`
3. 缺失 prompt 文件时应仍保留 `MISSING` 型 hash 记录，避免静默忽略

---

## 5. 模块边界设计

### 5.1 新的包内模块

推荐新增：

`review_pipeline/run_manifest.py`

职责：

1. 构建 manifest payload
2. 计算 config hash
3. 计算 prompt file hashes 与 aggregate prompt hash
4. 将 manifest 写到指定路径
5. 为 CLI wrapper 提供复用入口

### 5.2 `run_layout.py`

当前 `review_pipeline/run_layout.py` 已收口 run 级路径。
本轮应补充 run manifest 路径，使其成为 layout 的一部分，而不是在多个模块里手拼 `run_dir / "manifest.json"`。

### 5.3 `build_agent_run_request(...)`

shared runtime 中新增步骤：

1. 写 `resolved_config.json`
2. 写 `reference_registry_v1.json`
3. 写最终 `reference_registry_final.json`
4. 写 `runs/<run_id>/manifest.json`

写完后应把该路径加入 `artifact_paths`，以便：

1. `run_pipeline(...)` 返回值可直接暴露
2. `run_index.json` 自动索引到 manifest
3. 后续 workbench 可复用同一路径

---

## 6. 测试策略

### 6.1 必做回归

1. mock pipeline run 自动生成 `runs/<run_id>/manifest.json`
2. manifest 路径被纳入 runtime artifact 索引
3. prompt hash 从 `agents.*.prompt` 收集
4. `scripts/freeze_config.py` 与包内实现产出一致

### 6.2 推荐测试分层

1. 单元测试：`review_pipeline/run_manifest.py`
2. runtime 集成测试：`build_agent_run_request(...)` / `run_pipeline(..., use_mock=True)`
3. 兼容测试：`scripts/freeze_config.py`

---

## 7. 文档更新要求

实现完成后，至少需要同步：

1. `README.md`
2. `docs/architecture/current-system-architecture.md`

更新点：

1. 说明 run manifest 已并入主流程 phase-0
2. 说明 `scripts/freeze_config.py` 仅为兼容 / 调试入口
3. 说明 `freeze_config` 不再是推荐手动前置步骤

`docs/plans/07-target-multi-agent-implementation-spec.md` 本轮原则上不需要更新，因为目标规范已经要求 manifest 属于 phase-0。

---

## 8. 风险与后续工作

### 8.1 本轮风险

1. 当前 workbench 仍会把 `freeze_config` 暴露成高级工具，短期内界面认知会略滞后于实现语义。
2. 若后续外部脚本依赖 `scripts.freeze_config` 的 Python import 行为，降级为 thin wrapper 后可能触发隐性兼容问题。

### 8.2 后续建议

这一轮完成后，再单独处理：

1. workbench 移除 `freeze_config` 常规任务入口
2. `configs/run.yaml` 中 `paths.scripts.freeze_config` 的清理
3. `scripts/` 目录整体瘦身与包内 CLI 迁移

---

## 9. 结论

本轮建议采纳的方案是：

1. 将 run manifest 冻结并入 shared runtime phase-0
2. 新增包内 manifest 模块作为唯一主真值
3. 保留 `scripts/freeze_config.py` 作为兼容 wrapper
4. 暂不清理 workbench 与 `paths.scripts.freeze_config`

这是一个收口主语义、但不提前绑死后续 `scripts/` 清理节奏的最小可行方案。
