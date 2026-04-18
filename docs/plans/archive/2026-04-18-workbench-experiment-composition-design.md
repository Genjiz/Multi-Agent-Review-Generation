# Workbench 实验组合与单智能体入口设计

## 0. 文档目的

本文用于冻结本地 workbench 后续实现的四项核心调整：

1. 配置页新增“当前配置”只读摘要，解决“保存后不知道当前配置是什么”的问题。
2. 把 `architecture + representation + injection_mode` 从 `configs/run.yaml` 中移出，不再让频繁变化的实验轴污染全局稳定配置。
3. 让多智能体和单智能体共享 `representation` 语义，并显式支持 `none` 作为“无研究亮点”组合。
4. 在任务操作台新增独立的“单智能体基线运行”入口，同时保留“单 agent 回放”作为高级调试工具。

本文描述的是本轮确认后的目标实现方案，不代表当前代码已经完成。

---

## 1. 背景与问题

截至 2026-04-18，当前 workbench 与运行链路存在六类不一致：

1. 配置页只有可编辑表单，没有“当前可编辑配置摘要”，保存后用户无法快速确认当前有效值。
2. `input.use_highlights` 在当前主流程里几乎不是决定性开关，真正起作用的是 `experiment.highlight_strategy.*`，界面语义容易误导。
3. 多智能体“无研究亮点”其实已经由 `representation=none + injection_mode=none` 支持，但配置页没有用清晰组合表达该能力。
4. 单智能体基线当前仍以 `condition=SA-A/SA-H` 为运行真值，和多智能体的 `representation` 轴分裂，后续难以平滑扩展到 `r3/r5`。
5. 任务操作台当前只有“单 agent 回放”，它是调试工具，不是单智能体基线入口，容易和论文中的单智能体实验条件混淆。
6. `architecture + representation + injection_mode` 属于高频变化实验轴，但当前仍绑在 `run.yaml` 上，不利于频繁切换实验组合。

如果继续保持当前状态，会持续出现以下问题：

1. 用户在配置页保存后无法快速核对当前值。
2. 多智能体 `none` 组合虽然存在，但在 UI 上不直观。
3. 单智能体与多智能体的“研究亮点表征”无法统一建模。
4. 频繁做对照实验时，不得不反复修改 `run.yaml`，容易把稳定配置和实验配置混在一起。
5. 任务台无法清楚区分“基线运行”和“agent 调试回放”。

---

## 2. 设计目标与非目标

### 2.1 本轮目标

1. 配置页新增一个只读摘要区域，只展示当前可编辑且真正生效的字段。
2. 把 `architecture + representation + injection_mode` 收口为 workbench 实验组合，而不是 `run.yaml` 中的长期字段。
3. 配置页能清楚表达以下组合：
   - `multi_agent + none + none`
   - `multi_agent + r1/r3/r5 + <injection_mode>`
   - `single_agent + none/r1/r3/r5`
4. 单智能体改为可选消费统一 `highlight_payload`，不再让 `condition` 充当底层运行真值。
5. 任务操作台新增独立的“单智能体基线运行”入口。
6. 运行时继续保留 `manifest` / `resolved_config`，保证每次运行都有完整实验快照。

### 2.2 本轮非目标

1. 不在本轮引入批量实验调度器。
2. 不在本轮重写 run 结果页或实验对比页的整体交互。
3. 不在本轮取消 `highlight_strategy` 作为多智能体运行时内部真值；本轮只改变它的来源。
4. 不在本轮引入数据库或复杂持久化层来保存 workbench UI 偏好。

---

## 3. 备选方案与选型

### 3.1 方案 A：继续把实验轴保留在 `run.yaml`

优点：

1. 改动最小。
2. 当前主流程与配置投影逻辑兼容成本最低。

缺点：

1. 频繁做实验切换时，需要不断覆盖全局配置。
2. 稳定运行配置与实验组合混在一起，语义不清。
3. 单智能体与多智能体实验轴仍难以统一。

### 3.2 方案 B：实验轴只存在于命令行，不保留结构化运行快照

优点：

1. 表面上最直接。
2. 不需要给配置页引入额外状态概念。

缺点：

1. 目录名和命令行字符串无法替代完整复现快照。
2. 后续无法可靠追溯某次运行的完整实验组合。
3. 结果页和调试页面缺乏统一结构化真值。

### 3.3 方案 C：实验轴移出 `run.yaml`，由 workbench 组合驱动命令行，并在运行前冻结为 manifest

这是本轮推荐方案。

优点：

1. 稳定配置继续留在 `run.yaml`，实验轴改为任务级组合，更符合使用频率。
2. 多智能体和单智能体可共享 `representation` 语义。
3. 运行前仍会写 `manifest` / `resolved_config`，复现链路完整。
4. 配置页和任务台都能直观看到“当前准备跑什么组合”。

缺点：

1. 需要同时调整前端、workbench API、CLI 和 runtime。
2. 配置页需要显式区分“保存到 run.yaml 的稳定配置”和“保存在 workbench 的实验组合”。

---

## 4. 核心设计结论

### 4.1 `run.yaml` 只保留稳定配置，不再长期保存实验轴

本轮目标态中，`configs/run.yaml` 只保留相对稳定的运行配置，例如：

1. `project.run_id`
2. `runtime.llm.*`
3. `input.topic_id / papers_file`
4. `validation.thresholds.*`
5. `paths / outputs / agents / graph`

以下字段从 `run.yaml` 中移出：

1. `architecture`
2. `experiment.highlight_strategy.representation`
3. `experiment.highlight_strategy.injection_mode`
4. 任何仅用于当前实验组合选择的 UI 字段

说明：

1. 多智能体运行时内部仍然需要 `highlight_strategy`。
2. 但它不再由 `run.yaml` 长期声明，而是由本次命令行覆盖参数在运行前派生。

### 4.2 实验组合的核心真值改为 `architecture + representation + injection_mode`

workbench 中统一使用以下组合表达实验条件：

1. `architecture`
   - `single_agent`
   - `multi_agent`
2. `representation`
   - `none`
   - `r1`
   - `r3`
   - `r5`
3. `injection_mode`
   - 仅在 `multi_agent` 下有意义
   - `none / planner_only / section_writer_only / planner_and_section_writer / all_highlight_consumers`

由此产生的典型组合包括：

1. `single_agent + none`
2. `single_agent + r1`
3. `multi_agent + none + none`
4. `multi_agent + r1 + planner_and_section_writer`
5. `multi_agent + r5 + all_highlight_consumers`

### 4.3 `condition` 不再是运行时输入真值

本轮目标态中，单智能体基线不再依赖 `condition=SA-A/SA-H` 作为底层运行开关。

结论：

1. 运行时只消费 `representation`。
2. `condition` 只在论文结果导出、对比页标签或运行命名中按需派生。
3. 如果后续单智能体扩展到 `r3/r5`，不需要再人为扩充新的底层 condition 枚举。

### 4.4 单智能体改为可选消费统一 `highlight_payload`

本轮目标态中，单智能体不再直接依赖“把 `author_highlights` 塞进每篇论文对象”的旧实现。

改为：

1. `representation=none` 时不加载 `highlight_payload`
2. `representation=r1/r3/r5` 时加载对应工件
3. prompt 采用和 `planner` 相同的处理模式：
   - 有 `highlight_payload` 时将其作为辅助信号
   - 无 `highlight_payload` 时只基于 `papers` 完成写作

这意味着：

1. 单智能体与多智能体共享 `representation` 轴。
2. `injection_mode` 仍然只属于多智能体。

### 4.5 配置页显式分成“稳定配置”和“实验组合”两层

配置页需要新增两个能力：

#### 4.5.1 当前可编辑配置只读摘要

新增一个只读摘要区域，展示：

1. 已保存到 `run.yaml` 的稳定配置
2. 当前实验组合

该区域只展示用户真正可以调整、并且当前会生效的字段，不展示诊断项。

#### 4.5.2 实验组合编辑区

新增一个单独的“实验组合”编辑区，支持：

1. 切换 `single_agent / multi_agent`
2. 切换 `representation = none / r1 / r3 / r5`
3. 在 `multi_agent` 下显示 `injection_mode`
4. 在 `single_agent` 下隐藏 `injection_mode`

这组值不回写到 `run.yaml`。

### 4.6 实验组合保存在 workbench 本地状态，而不是后端配置文件

为了避免再引入新的项目级配置文件，本轮推荐把实验组合保存在前端本地状态中，并持久化到浏览器 `localStorage`。

原因：

1. 该组合本质上是“当前 workbench 会话偏好”，不是项目稳定配置。
2. 配置页和任务台都运行在同一前端应用内，前端持久化成本最低。
3. 任务台在预览和启动任务时，会显式把该组合通过 API 参数传给后端，因此后端不需要另维护一份全局实验状态。

### 4.7 任务操作台新增独立的“单智能体基线运行”入口

任务台保留两类概念：

1. `single_agent_baseline_run`
   - 运行真正的单智能体基线
   - 使用当前实验组合中的 `representation`
2. `single_agent_replay`
   - 继续作为高级调试工具
   - 复用已有 `run_dir`
   - 不代表单智能体基线实验条件

这两个入口必须在文案和任务描述中明确区分，避免混淆。

### 4.8 命令预览和启动行为都由实验组合驱动

任务操作台中：

1. `multi_agent` 组合会生成主流程命令，并附带 CLI 覆盖参数
2. `single_agent` 组合会生成单智能体基线命令，并附带 `representation` 参数
3. `single_agent_baseline_run` 会成为新的显式任务
4. `pipeline_run` 只用于多智能体主流程

### 4.9 manifest / resolved_config 继续保留，目录名只做易读标签

尽管实验轴不再写入 `run.yaml`，运行时仍然必须在 run 目录中写出：

1. `manifest.json`
2. `resolved_config` 或等价快照文件

原因：

1. 目录名只能作为易读标签，不能承担完整复现职责。
2. `manifest` 需要记录本次实际运行时的组合、模型、输入、路径和 prompt hash。

目录名可以附带组合标签，例如：

1. `runs/single_agent/dev_topic001__r1__...`
2. `runs/dev_topic001__ma__r5__ahc__...`

但目录名不是唯一真值。

### 4.10 结果页和报表可按需派生 `SA-A / SA-H / MA-A / MA-H`

本轮不要求运行时持有 `condition` 字段。

如果后续结果页、论文汇总或导出脚本需要这些标签，可按以下规则派生：

1. `single_agent + none` => `SA-A`
2. `single_agent + r1` => `SA-H`
3. `multi_agent + none + none` => `MA-A`
4. `multi_agent + r1 + all_highlight_consumers` => `MA-H`

其他更细粒度组合，例如 `single_agent + r3`、`multi_agent + r5 + planner_only`，则直接使用组合本身，不强行压缩成旧四分类。

---

## 5. 对前后端与运行链路的影响

### 5.1 前端

需要新增或调整以下前端能力：

1. `ExperimentSelection` 前端模型
2. 本地持久化 helper（`localStorage`）
3. 配置页的只读摘要区
4. 配置页的实验组合编辑区
5. 任务页对实验组合的读取、展示、命令预览和启动参数注入
6. 新任务 `single_agent_baseline_run`

### 5.2 后端 API

后端需要支持：

1. `preview/start` 接收实验组合参数
2. `task_catalog` 根据参数生成不同 CLI 命令
3. 多智能体命令接受 `representation / injection_mode` 覆盖
4. 单智能体命令接受 `representation` 覆盖

### 5.3 多智能体 runtime

多智能体 runtime 需要：

1. 在 `run.yaml` 缺少 `experiment.highlight_strategy` 的前提下仍能启动
2. 通过 CLI 覆盖参数派生本次 `highlight_strategy`
3. 继续把派生结果写入 `manifest`

### 5.4 单智能体 runtime

单智能体 runtime 需要：

1. 支持 `representation=none/r1/r3/r5`
2. 按 representation 加载统一 `highlight_payload`
3. prompt 输入改为“可选消费 payload”的模式

---

## 6. 测试与文档策略

### 6.1 测试

本轮至少需要覆盖：

1. 配置页：
   - 只读摘要展示
   - `none` 组合展示
   - `single_agent / multi_agent` 条件渲染
2. 任务页：
   - 新增 `single_agent_baseline_run`
   - 组合驱动的命令预览
3. workbench API：
   - 任务目录新增单智能体任务
   - 组合参数注入到命令
4. runtime：
   - 多智能体 CLI 覆盖派生 `highlight_strategy`
   - 单智能体按 representation 加载或跳过 payload
5. manifest：
   - 运行快照保留本次组合

### 6.2 文档

本轮必须评估并同步：

1. `README.md`
2. `docs/architecture/current-system-architecture.md`

本轮需要重新评估但不一定修改：

1. `docs/plans/07-target-multi-agent-implementation-spec.md`
2. `docs/architecture/agent-io-contracts.md`

判断原则：

1. 如果只改变当前实现和 workbench 交互，不改变目标态架构，则只更新 `current-system-architecture.md`
2. 如果 agent 合同字段发生变化，再评估是否需要重新导出 `agent-io-contracts.md`

---

## 7. 本轮推荐实施顺序

1. 先冻结前端实验组合模型与本地持久化逻辑
2. 再调整配置页展示与任务页入口
3. 再改 workbench API 命令构造
4. 再改多智能体 / 单智能体 CLI 与 runtime
5. 最后更新 manifest、测试和文档

---

## 8. 设计结论摘要

本轮最终结论如下：

1. `architecture + representation + injection_mode` 从 `run.yaml` 中移出。
2. 配置页新增“当前可编辑配置摘要”，解决保存后无法确认当前配置的问题。
3. 多智能体显式支持 `representation=none + injection_mode=none`。
4. 单智能体改为可选消费统一 `highlight_payload`，不再让 `condition` 作为运行真值。
5. 任务台新增独立的“单智能体基线运行”入口；“单 agent 回放”继续保留为调试工具。
6. 运行前继续写 `manifest` / `resolved_config`，目录名只做易读标签。
