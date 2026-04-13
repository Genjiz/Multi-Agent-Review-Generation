# 本地可视化工作台设计方案

## 0. 文档目的

本文档定义当前多智能体综述工程的第一版本地可视化工作台方案。

目标不是做一个通用平台，也不是一次性补齐图编排、自动回路、多用户与远程部署，而是先提供一个**本地单用户、可直接执行任务、可查看配置与产物、可对比已有实验结果**的工作台。

本文档是设计方案，不是实现计划。

---

## 1. 第一版目标与非目标

### 1.1 第一版目标

1. 提供任务操作台，可直接执行当前已有 CLI 任务。
2. 提供实验对比台，用于比较已有 `run` 的配置摘要、关键指标和产物。
3. 提供结果浏览能力，支持 JSON 结构化查看、Markdown 渲染查看、日志查看。
4. 将 `configs/run.yaml` 保持为唯一主真值，并提供“只展示当前真实生效配置”的可视化编辑界面。
5. 收口运行目录结构，使中间产物、最终产物和版本化文件更容易被界面读取与展示。

### 1.2 第一版非目标

1. 不做登录、权限、远程访问、多用户并发。
2. 不做完整图编排，不在本轮引入 `LangGraph` 执行图。
3. 不将两个 validator 自动并入主流程闭环。
4. 不在实验对比台中发起批量实验；实验运行仍全部由任务操作台触发。
5. 删除 `execution.seeds` 这种当前无实际执行语义的占位配置，并同步清理遗留引用。

---

## 2. 核心设计结论

### 2.1 总体架构

第一版采用**本地前后端分离**：

1. 前端：浏览器页面，负责任务操作、配置编辑、结果展示与实验对比。
2. 后端：本地 API 服务，负责命令执行、配置读写、产物索引、日志流转与运行状态管理。

虽然运行形态是前后端分离，但仍然只面向本机单用户，不引入任何多租户或网络部署复杂度。

### 2.2 技术栈建议

#### 前端

1. `React + Vite + TypeScript`
2. `Tailwind CSS + shadcn/ui`
3. `TanStack Table` 用于 run 列表与实验对比表
4. `react-markdown` 用于 Markdown 渲染

#### 后端

1. `FastAPI + Pydantic`
2. 使用本地子进程执行现有 CLI 命令
3. 使用 `SSE` 推送实时日志与任务状态

### 2.3 为什么不用 NiceGUI

本项目第一版虽然范围收敛，但后续仍很可能继续扩展任务类型、运行状态、目录浏览、结果对比和图编排可视化。相比 Python 一体化 UI，`React + FastAPI`：

1. 技术成熟度更高
2. 前端交互自由度更高
3. 后续扩展更稳
4. 更适合把任务执行、配置读写、结果浏览抽成长期可维护的边界

---

## 3. 页面信息架构

### 3.1 页面划分

第一版建议固定为 4 个主区域：

1. `任务操作台`
2. `实验对比台`
3. `运行结果`
4. `配置`

### 3.2 任务操作台

这是第一优先级页面。

#### 强入口任务

1. `xlsx -> papers.jsonl`
2. highlight 工件构建
3. `R3/R5` 响应生成
4. 主流程运行（mock / live）

#### 高级工具区

1. 单 agent 回放
2. `freeze_config`
3. validator
4. schema / 文档导出

#### 页面布局建议

采用三栏：

1. 左栏：任务分类与任务列表
2. 中栏：参数表单、命令预览、启动按钮
3. 右栏：当前任务状态、实时日志、最近产物入口

### 3.3 实验对比台

实验对比台只负责**比较已有 run**，不负责发起实验。

第一版最小能力：

1. 选择 2 个或多个 `run_id`
2. 展示每个 run 的有效配置摘要
3. 高亮关键配置差异
4. 展示关键指标差异
5. 提供跳转到对应结果页的入口

### 3.4 运行结果页

结果页负责浏览单个 run 的完整产物：

1. 目录树
2. JSON 树状查看
3. Markdown 渲染查看
4. 原始日志查看
5. 命令历史查看

### 3.5 配置页

配置页只编辑 `configs/run.yaml`，并且只显示**当前真实生效配置**。

另外提供一个折叠的“未启用配置”只读区，用于解释：

1. 哪些配置字段当前仍是占位
2. 为什么当前不在 UI 中提供编辑

---

## 4. 配置策略

### 4.1 单一主真值

`configs/run.yaml` 继续作为唯一主真值。

界面不维护第二份业务配置，也不生成额外的 UI 专用配置文件。

### 4.2 第一版默认可编辑的生效配置

建议界面默认展示并编辑以下字段：

1. `project.run_id`
2. `runtime.llm.*` 中当前真实被消费的字段
3. `input.*`
4. `experiment.highlight_strategy.*`
5. `graph.enabled_agents`
6. `validation.thresholds.*`
7. `outputs.*`

### 4.3 第一版只读诊断区

以下字段放入“未启用配置”诊断区：

1. `runtime.orchestrator.backend`
2. `runtime.orchestrator.checkpointing.*`
3. `graph.revision_loops.*`
4. `validation.run_claim_citation_validator`
5. `validation.run_reference_consistency_validator`

### 4.4 关于 `execution.seeds` 的处理

`execution.seeds` 不属于“暂未启用但保留观察”的字段，而属于第一版明确删除的占位配置。

因此本轮设计要求是：

1. 从 `configs/run.yaml` 删除该字段
2. 从配置解析、manifest 生成、测试、文档和界面逻辑中清理相关遗留引用
3. 不在“未启用配置”诊断区继续展示该字段

---

## 5. 任务执行模型

### 5.1 单任务执行

第一版同一时间只允许一个活跃任务。

不做：

1. 并行运行
2. 任务排队系统
3. 分布式执行

### 5.2 每个任务应具备的信息

1. 任务类型
2. 用户可读标题
3. 实际执行命令
4. 参数摘要
5. 运行状态
6. 开始/结束时间
7. 标准输出 / 错误输出
8. 关联 `run_id`
9. 产物入口

### 5.3 命令执行原则

后端不重写现有业务逻辑，而是优先复用现有 CLI：

1. `scripts/convert_xlsx_to_papers_jsonl.py`
2. `scripts/build_highlight_representation.py`
3. `scripts/generate_highlight_responses.py`
4. `python -m review_pipeline`
5. `review_pipeline.agents.<agent>`
6. `scripts/freeze_config.py`
7. 独立 validator 与导出脚本

### 5.4 命令展示原则

界面必须同时展示：

1. 用户友好的表单输入
2. 最终将要执行的完整命令

这样既方便直接操作，也方便手工复现。

---

## 6. 后端分层建议

### 6.1 API 层

负责暴露 HTTP 接口：

1. 任务启动
2. 任务状态与日志流
3. 配置读取与写回
4. run 列表
5. artifact 列表与内容读取
6. 实验对比数据聚合

### 6.2 Service 层

负责具体业务编排：

1. 命令构造
2. 子进程执行
3. 配置有效字段抽取
4. run 元数据索引
5. artifact 解析与格式转换
6. 对比视图汇总

### 6.3 Domain 层

建议抽出以下核心对象：

1. `TaskSpec`
2. `TaskRun`
3. `RunRecord`
4. `ArtifactRecord`
5. `EffectiveConfig`
6. `ConfigDiagnosticItem`
7. `RunComparison`

---

## 7. 运行目录收口方案

### 7.1 当前问题

当前目录结构偏扁平：

1. 大量产物落在 `intermediate/`
2. 最终产物落在 `final/`
3. 当后续引入修订回路或多轮输出时，版本信息不够清晰

### 7.2 第一版建议目标

按 agent 分目录，并对关键产物使用版本化命名。

建议结构：

```text
runs/<run_id>/
  manifest.json
  task_history.json
  logs/
  00_prepare/
    resolved_config.json
    reference_registry_v1.json
  01_planner/
    outline_v1.json
  02_comparator/
    comparison_matrix_v1.json
  03_sections/
    section_<section_id>_draft_v1.md
    section_claim_trace_<section_id>_v1.json
  04_intro_conclusion/
    intro_v1.md
    conclusion_v1.md
    intro_conclusion_draft_v1.json
  05_review_editor/
    review_editor_draft_v1.json
  06_auditor/
    audit_summary_v1.json
    auditor_report_v1.json
  tools/
    freeze_config/
    validators/
    exports/
  final/
    review_final.md
    claim_citation_final.json
    reference_registry_final.json
    audit_summary.json
```

### 7.3 收口原则

1. 主流程产物与高级工具产物分开
2. agent 级目录清晰可索引
3. 关键中间文件使用 `_v1/_v2/...`
4. 最终交付物保留稳定路径

---

## 8. 实验对比最小模型

第一版实验对比台不管理实验编排，只比较已有 run。

建议对比维度：

1. `run_id`
2. 时间
3. `topic_id`
4. `highlight_strategy`
5. 模型配置摘要
6. 启用 agent 摘要
7. `audit_summary.ok`
8. `errors / warnings` 数量
9. 覆盖率与 unsupported rate
10. 最终产物入口

---

## 9. 视觉与交互方向

### 9.1 风格方向

采用“本地研究工作台 / 工程控制台”风格，而不是通用 SaaS 仪表盘。

关键词：

1. 工具化
2. 工业化
3. 编辑器感
4. 高信息密度
5. 低装饰

### 9.2 交互优先级

1. 任务启动与状态感知
2. 命令可见性
3. 日志可追踪
4. 结果可回看
5. 配置差异可理解

### 9.3 不做的视觉方向

1. 夸张营销型 dashboard
2. 大量卡片装饰与无关动画
3. 情绪化品牌化界面

---

## 10. 实施优先顺序建议

1. 先收口运行目录结构与后端 run 索引能力
2. 再实现任务操作台后端 API 与单任务执行器
3. 然后实现前端任务操作台
4. 再补配置页
5. 再补结果浏览页
6. 最后补实验对比页

---

## 11. 本方案的最终判断

对于当前项目阶段，最合适的第一版方案是：

1. 本地单用户
2. 浏览器页面
3. `React + Vite + TypeScript` 前端
4. `FastAPI` 后端
5. 单任务执行模型
6. 任务操作台优先
7. 运行目录先收口
8. validator 继续保持为高级工具，不并入主流程
9. 暂不引入完整图编排与自动 revision loops

这套方案既能尽快把现有工程“看见、管住、跑起来”，又不会把第一版做成过重的平台。
## 实施状态补充（2026-04-13）

截至 2026-04-13，本设计中的第一版工作台核心范围已经基本落地：

1. `review_pipeline/workbench_api/` 已提供本地 FastAPI 后端
2. `workbench_ui/` 已提供任务操作台、实验对比台、运行结果页、配置页
3. `runs/<run_id>/` 已收口为按阶段分目录、按版本命名中间产物的结构
4. `run_index.json` 与 `task_history.json` 已作为 workbench 读取 run 摘要与任务历史的机器可读入口
5. 开发态前后端联调采用 Vite `/api` 代理到本地 FastAPI

本补充只记录设计与当前实现已经对齐的部分，不改变原设计对第一版边界和非目标的定义。
