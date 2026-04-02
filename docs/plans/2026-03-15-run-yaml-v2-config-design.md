# Run YAML v2 配置设计说明

## 0. 文档定位

本文档定义项目下一阶段的 `run.yaml` 正式配置设计，目标是把当前偏“线性脚本配置”的 `v1` 配置，收敛为适配 `LangChain + LangGraph` 的“图执行策略配置”。

它回答的问题是：

1. `run.yaml` 应该负责描述什么，不应该负责描述什么？
2. 在引入 `LangGraph` 后，执行顺序、循环、阈值、启停策略应如何体现在配置中？
3. 当前 `v1` 配置应如何迁移到新的 `v2` 结构？

本文档是**设计说明**，不是当前代码实现快照。当前真实实现仍以：

- `configs/run.yaml`
- `review_pipeline/orchestrator.py`
- `docs/architecture/current-system-architecture.md`

为准。

---

## 1. 设计目标

`run.yaml v2` 的目标不是把整个执行图写成一门 YAML 小语言，而是让配置承担“实验策略与运行约束”的职责，让 Python / LangGraph 承担“图编译与执行”的职责。

具体目标如下：

1. 支持 `LangGraph` 作为正式编排后端。
2. 支持显式局部循环，但不在 YAML 中硬编码边和路由函数。
3. 明确区分：
   - 运行时后端配置
   - 实验变量配置
   - 图执行策略配置
   - agent 资源绑定配置
   - 校验与产物配置
4. 让 `run.yaml` 能稳定服务于：
   - 单次运行
   - 多 seed 运行
   - 后续批量实验执行
   - 可复现实验记录
5. 避免继续把当前过渡实现固化为长期接口。

---

## 2. 非目标

`run.yaml v2` 明确不负责以下内容：

1. 不直接声明完整图的节点边集合与条件表达式。
2. 不在 YAML 中写“如果 Auditor 报某类错误就跳回某节点”的可执行逻辑。
3. 不把每个 agent 的完整 prompt 直接内联到配置里。
4. 不承担最终实验批处理器的全部职责。
5. 不取代 schema、prompt、Python 编排三者共同定义系统的现实。

一句话概括：

`run.yaml v2` 应描述策略，不应成为执行引擎本身。

---

## 3. 设计原则

### 3.1 配置描述“意图”，代码负责“落地”

配置应表达：

1. 使用哪类执行图
2. 哪些 agent 启用
3. 哪些循环允许发生
4. 循环最多跑几轮
5. 哪些验证必须执行
6. 本次运行如何组织输入、输出与记录

代码应表达：

1. 图节点实现
2. 节点之间的真实路由
3. 状态合并与回写逻辑
4. 基于审计结果的条件跳转

### 3.2 配置保留稳定外观，内部编排允许演进

未来即使图内部节点增减、边调整、状态结构收口，只要 `graph_profile` 和核心策略字段语义不变，配置文件就不应频繁重写。

### 3.3 将“图模板”与“实验变量”拆开

以下内容不应混写：

1. `graph_profile`：说明采用哪套编排蓝图
2. `highlight_strategy`：说明实验变量与注入策略
3. `llm`：说明模型与调用后端
4. `validation`：说明硬门槛与校验要求

### 3.4 YAML 不应变成 DSL

如果将完整图结构、每条边、每个条件分支都写进 YAML，短期看灵活，长期会把配置系统变成难维护的小语言。因此 `v2` 明确不走“完全声明式执行图”路线。

---

## 4. 配置职责边界

### 4.1 `run.yaml` 负责什么

1. 运行模式
2. 后端选择
3. 图模板选择
4. agent 资源绑定
5. 局部循环上限与触发类别
6. 实验变量
7. 输入输出路径
8. 硬性验证阈值

### 4.2 Python 编排层负责什么

1. 读取并解析 `run.yaml`
2. 根据 `graph_profile` 构建图
3. 将 `enabled_agents` 与 `revision_loops` 编译成具体图行为
4. 管理图状态对象
5. 执行落盘、审计、最终汇总

### 4.3 `LangChain` 负责什么

1. 模型适配
2. prompt 调用
3. 输出解析
4. 节点内部的链式处理

### 4.4 `LangGraph` 负责什么

1. 节点调度
2. 条件路由
3. 局部循环
4. 检查点与恢复
5. 图状态推进

---

## 5. 推荐的 `run.yaml v2` 顶层结构

```yaml
version: 2

project:
  name: highlight_aware_multi_agent_review
  run_id: dev_topic001

runtime:
  orchestrator:
    backend: langgraph
    graph_profile: focused_review_v1
    checkpointing:
      enabled: false
      backend: memory
  llm:
    adapter: langchain_openai.ChatOpenAI
    provider: openai_compatible
    model: glm-4.7
    base_url: https://dashscope.aliyuncs.com/compatible-mode/v1
    api_key_env: DASHSCOPE_API_KEY
    stream: true
    stream_print: true
    extra_body:
      enable_thinking: true

execution:
  mode: single_run
  seeds: [42, 43, 44]
  resume: false

input:
  topic_id: topic_001
  papers_file: data/topics/topic_001/papers.jsonl
  use_highlights: true
  highlight_field: auto_highlights

experiment:
  highlight_strategy:
    strategy_id: hs_rb_paw_v1
    representation: raw_bullets
    source: auto_highlights
    injection_mode: planner_and_writer
    planner_view: abstract_plus_highlights
    notes: planner_and_writer is the default robust setting; switch in ablation only.

graph:
  enabled_agents:
    - planner
    - comparator
    - section_writer
    - intro_conclusion_writer
    - auditor
  revision_loops:
    planner:
      enabled: true
      max_rounds: 2
      triggers:
        - coverage_gap
        - section_conflict
        - citation_slot_missing
    section_writer:
      enabled: true
      max_rounds_per_section: 2
      triggers:
        - off_topic
        - unsupported_claim
        - missing_citation
        - wrong_citation
    intro_conclusion_writer:
      enabled: true
      max_rounds: 2
      triggers:
        - intro_body_inconsistency
        - conclusion_body_inconsistency
        - unsupported_global_claim

agents:
  planner:
    prompt: prompts/planner.md
    output_schema: schemas/outline.schema.json
  comparator:
    prompt: prompts/comparator.md
    output_schema: schemas/comparison_matrix.schema.json
  section_writer:
    prompt: prompts/section_writer.md
    output_schema: schemas/claim_citation.schema.json
  intro_conclusion_writer:
    prompt: prompts/intro_conclusion_writer.md
  auditor:
    prompt: prompts/auditor.md
    output_schema: schemas/audit_report.schema.json

validation:
  enabled: true
  run_claim_citation_validator: true
  run_reference_consistency_validator: true
  thresholds:
    min_claim_level_citation_coverage: 0.90
    max_unsupported_claim_rate: 0.10

paths:
  run_root: runs
  scripts:
    build_reference_registry: scripts/build_reference_registry.py
    freeze_config: scripts/freeze_config.py
    validate_claim_citation: scripts/validate_claim_citation.py
    validate_reference_consistency: scripts/validate_reference_consistency.py

outputs:
  layout: staged_v1
  keep_intermediate: true
  final_review_file: final/review_final.md
  claim_citation_file: final/claim_citation_final.json
  reference_registry_file: final/reference_registry_final.json
  audit_summary_file: final/audit_summary.json
```

---

## 6. 顶层字段说明

### 6.1 `version`

用于区分配置语义版本。

要求：

1. `v1` 表示当前线性编排时代的配置结构
2. `v2` 表示图执行策略化配置

建议：

1. 迁移阶段允许 `v1` 与 `v2` 共存
2. Python 侧用显式转换层把 `v1` 映射为内部统一配置对象

### 6.2 `project`

用途：

1. 定义项目名
2. 定义本次运行的逻辑标识 `run_id`

说明：

1. `run_id` 应只负责标识本次运行
2. 是否追加 seed、resume 后缀，由执行层决定

### 6.3 `runtime`

#### `runtime.orchestrator`

用途：

1. 指定编排后端
2. 选择图模板
3. 控制是否启用检查点

字段建议：

1. `backend`: `langgraph`
2. `graph_profile`: 如 `focused_review_v1`
3. `checkpointing.enabled`
4. `checkpointing.backend`

说明：

1. 当前 `runtime.orchestrator: langgraph` 只是字符串，占位意义大于执行意义
2. `v2` 中必须升级为对象，否则无法表达图相关策略

#### `runtime.llm`

用途：

1. 统一声明默认模型调用配置
2. 为节点内部 `LangChain` 调用提供共享基线

保留字段：

1. `adapter`
2. `provider`
3. `model`
4. `base_url`
5. `api_key_env`
6. `temperature`
7. `max_tokens`
8. `stream`
9. `stream_print`
10. `extra_body`

说明：

1. `v2` 不要求立即支持“每个 agent 独立模型配置”
2. 如后续需要，可扩展 `agents.<agent>.llm_override`

### 6.4 `execution`

用途：

1. 收纳运行模式
2. 收纳 seed 配置
3. 收纳 resume 策略

字段建议：

1. `mode`: `single_run` / `multi_seed` / `batch_experiment`
2. `seeds`
3. `resume`

说明：

1. 当前 `runtime.seeds` 放置位置不理想
2. `seeds` 更接近执行策略，不属于模型运行时本身

### 6.5 `input`

用途：

1. 指定本次 topic
2. 指定输入数据位置
3. 控制是否使用 highlights

保留字段：

1. `topic_id`
2. `papers_file`
3. `use_highlights`
4. `highlight_field`

说明：

1. 该部分与当前配置相对稳定，可基本保留

### 6.6 `experiment`

用途：

1. 描述实验变量
2. 描述 `highlight_strategy`

保留字段：

1. `strategy_id`
2. `representation`
3. `source`
4. `injection_mode`
5. `planner_view`
6. `notes`

说明：

1. 这是当前系统里最稳定的实验契约之一
2. `v2` 应继续保持它是独立配置块

### 6.7 `graph`

用途：

1. 声明图级启停策略
2. 声明允许发生的循环类别
3. 提供图编译所需的高层控制信息

#### `graph.enabled_agents`

用途：

1. 控制某些 agent 是否参与当前图

说明：

1. 它不是线性执行顺序
2. 真正顺序来自 `graph_profile` 对应的图定义

#### `graph.revision_loops`

用途：

1. 描述哪些局部循环被允许
2. 限制最大轮次
3. 声明哪些审计问题类别能触发回写

说明：

1. 触发类别是“语义标签”，不是可执行表达式
2. Python / LangGraph 路由层负责解释这些标签

### 6.8 `agents`

用途：

1. 为每个 agent 绑定 prompt
2. 为每个 agent 绑定输出 schema

说明：

1. `agents` 在 `v2` 中不再承担顺序表达职责
2. 它更像资源注册表，而不是流程定义区

### 6.9 `validation`

用途：

1. 声明是否启用整体验证
2. 声明是否自动运行两个独立验证器
3. 声明硬阈值

新增字段建议：

1. `run_claim_citation_validator`
2. `run_reference_consistency_validator`

说明：

1. 这与目标规范中的最终验收阶段一致
2. 未来编排器应根据此配置把验证器作为主流程正式步骤执行

### 6.10 `paths`

用途：

1. 定义运行根目录
2. 保留脚本路径兼容信息

说明：

1. 在完全迁入包层前，保留 `scripts.*` 是合理的过渡方案
2. 后续如果验证器和 `freeze_config` 全部包内化，可逐步收缩该区块

### 6.11 `outputs`

用途：

1. 声明产物布局策略
2. 声明关键产物文件名

新增字段建议：

1. `layout`: 如 `staged_v1`、`agent_versioned_v1`

说明：

1. 当前仍是 `intermediate/ + final/`
2. 因此 `layout` 字段能帮助后续平滑迁移，而不要求一次性重写全部路径约定

---

## 7. 图执行语义

`run.yaml v2` 的核心不是“给出一串顺序”，而是给出图执行所需的高层策略。

推荐语义如下：

1. `graph_profile` 决定基础节点集与基础边结构。
2. `enabled_agents` 决定图中哪些可选节点启用。
3. `revision_loops` 决定哪些回路允许存在，以及允许跑几轮。
4. `validation` 决定最终验收阶段是否自动接入两个独立验证器。
5. `execution.mode` 决定这次是单次运行还是多 seed / 批量运行。

这意味着：

1. `agent order` 不是配置核心
2. `loop policy` 才是配置核心之一
3. `LangGraph` 编译出的图才是实际执行顺序来源

---

## 8. 当前 `v1` 到 `v2` 的字段迁移映射

| 当前 `v1` 字段 | `v2` 目标位置 | 迁移说明 |
|---|---|---|
| `runtime.orchestrator: langgraph` | `runtime.orchestrator.backend` | 从字符串升级为对象 |
| `runtime.seeds` | `execution.seeds` | 从运行时迁到执行策略 |
| `paths.prompts.*` | `agents.*.prompt` | agent 资源绑定化 |
| `paths.schemas.*` | `agents.*.output_schema` 与 `validation` 相关字段 | 按 agent 输出契约拆分 |
| `agents.order` | 移除 | 顺序由 `graph_profile` 决定 |
| `agents.loops.*` | `graph.revision_loops.*` | 从通用字段升级为带触发类别的 loop policy |
| `validation.thresholds.*` | 保留在 `validation.thresholds.*` | 语义稳定 |
| `outputs.*` | 基本保留，补充 `outputs.layout` | 便于过渡目录结构 |

---

## 9. 推荐迁移策略

### 9.1 第一阶段：配置兼容，不改执行图

目标：

1. 保持当前线性编排代码可运行
2. 先引入 `v2` 结构和解析层

做法：

1. 允许 `v1` / `v2` 共存
2. 在 Python 中把配置统一转换为内部配置对象
3. 先不立即切换到 `LangGraph`

### 9.2 第二阶段：图编译接管顺序

目标：

1. 让 `graph_profile` 成为真实调度源
2. 废弃 `agents.order`

做法：

1. 按 `graph_profile` 构建基础图
2. 按 `enabled_agents` 过滤可选节点
3. 将 `revision_loops` 编译为条件回路

### 9.3 第三阶段：将验证器与 `manifest` 并入主流程

目标：

1. 收口复现链路
2. 收口最终验收闭环

做法：

1. 将 `freeze_config` 纳入运行阶段 0
2. 将两个独立验证器纳入最终阶段

---

## 10. 当前推荐结论

对于下一阶段实现，推荐采纳以下结论：

1. 继续保留 `run.yaml`，但其定位从“线性编排配置”转为“图执行策略配置”。
2. 不再把 `agents.order` 视为长期字段。
3. `graph_profile + enabled_agents + revision_loops` 应成为后续图编排的核心配置组合。
4. `highlight_strategy` 保持独立，不与图结构字段混杂。
5. `validation` 应显式声明两个独立验证器是否并入主流程。
6. `outputs.layout` 应作为目录迁移的缓冲层字段。

---

## 11. 与后续工作的关系

本设计说明会直接影响以下后续工作：

1. `review_pipeline/__main__.py` 的正式入口设计
2. `review_pipeline/orchestrator.py` 的职责注释与后续收口
3. `LangGraph` 图编译层的接口设计
4. `run.yaml` 迁移与兼容层实现

本说明本身不等于实现计划；若后续开始落地，应基于本文再单独写实现计划。
