# Agent Runtime 模块化设计说明

## 0. 文档定位

本文档定义“5 个 agent 拆成独立运行模块，并支持中间产物复用”的目标设计。

它回答的是：

1. 为什么当前需要把 agent 运行逻辑从 `orchestrator.py` 中拆出？
2. 拆分后的目录结构、职责边界和 CLI 形态应该是什么？
3. 单独运行某个 agent 时，如何复用上游中间产物而不是重跑全流程？
4. 这次重构如何与现有 `agent_contracts`、提示词、schema 快照和 mock 机制协同？

本文档是**目标设计说明**，不是当前实现快照。当前真实实现仍以：

- `review_pipeline/orchestrator.py`
- `review_pipeline/__main__.py`
- `review_pipeline/agent_contracts/*.py`
- `docs/architecture/current-system-architecture.md`

为准。

---

## 1. 设计目标

本次重构的目标如下：

1. 将 5 个 agent 的运行逻辑从 `orchestrator.py` 中拆出，形成独立的运行模块。
2. 每个 agent 模块既能被 `orchestrator` 调用，也能被 `python -m review_pipeline.agents.<agent>` 单独运行。
3. 每个 agent 运行后都必须把自己的中间产物写入 `run_dir`，供下游 agent 复用。
4. `orchestrator.py` 退化为全流程总控，只负责共享上下文、顺序编排与最终汇总。
5. 不改变当前主流程的产物命名和目录布局，先保持兼容：
   - `intermediate/*.json`
   - `final/*.json`
   - `final/review_final.md`
6. 后续迁移到 `LangGraph` 时，当前独立 agent 模块可以直接映射成图节点运行单元。

---

## 2. 非目标

本轮不追求以下事项：

1. 不立即改成 `LangGraph` 图编排。
2. 不立即改动当前 `run_dir` 的目录布局。
3. 不为每个 agent 额外引入新的配置文件。
4. 不把 agent 拆成独立进程或子进程链路。
5. 不改变已经确定的合同模型真值层：`review_pipeline/agent_contracts/*.py` 继续作为 I/O 主真值。

---

## 3. 方案比较

### 方案 A：轻量函数拆分

仅把 `orchestrator.py` 内部的大段代码提取到不同文件，但输入组装、mock、落盘仍主要放在 `orchestrator`。

优点：

1. 改动小。
2. 风险低。

缺点：

1. 仍不方便单独调试某个 agent。
2. `orchestrator` 仍过重。
3. 未来迁移到图编排价值有限。

结论：不推荐。

### 方案 B：独立 agent 运行模块，推荐

在 `review_pipeline/agents/` 下为 5 个 agent 建立独立运行模块。每个模块包含：

1. 读取上游依赖产物的逻辑。
2. 组装本 agent `InputModel` 的逻辑。
3. 调用模型或 mock 的逻辑。
4. 用 `OutputModel` 校验与规范化结果的逻辑。
5. 写回本 agent 产物的逻辑。
6. `main()`，支持单独命令行运行。

`orchestrator.py` 只调用这些模块的核心函数。

优点：

1. 单独调试直观。
2. 全流程与单 agent 调试复用同一实现。
3. 中间产物天然可复用。
4. 很适合后续 LangGraph 节点化。

缺点：

1. 会改到较多运行时代码。
2. 需要补较多回归测试。

结论：推荐。

### 方案 C：独立进程式 agent

每个 agent 都是独立 CLI / 独立进程，`orchestrator` 通过外部命令串联。

优点：

1. 边界极硬。

缺点：

1. 当前项目过早复杂化。
2. 进程间参数与产物管理成本高。
3. 调试体验未必更好。

结论：不推荐。

---

## 4. 目标目录结构

建议新增：

```text
review_pipeline/
  agents/
    __init__.py
    runtime.py
    registry.py
    planner.py
    comparator.py
    section_writer.py
    intro_conclusion_writer.py
    auditor.py
```

各文件职责如下：

1. `runtime.py`
   提供 agent 运行共享能力：
   - 运行时请求对象
   - 产物读写辅助
   - prompt/schema/model 解析辅助
   - mock / 非 mock 调用统一入口

2. `registry.py`
   提供 5 个 agent 的注册表：
   - 名称
   - 默认产物路径键
   - 上游依赖
   - 调用函数

3. `planner.py` ~ `auditor.py`
   每个文件都提供：
   - `run_<agent>_agent(...)`
   - `parse_args()`
   - `main()`

---

## 5. 每个 agent 模块的职责边界

### 5.1 `planner.py`

输入来源：

1. `configs/run.yaml`
2. `papers.jsonl`
3. `highlight_strategy`
4. 规划约束

输出落盘：

1. `intermediate/planner_outline.json`

### 5.2 `comparator.py`

输入来源：

1. `planner_outline.json`
2. `papers.jsonl`
3. `highlight_strategy`

输出落盘：

1. `intermediate/comparison_matrix.json`

### 5.3 `section_writer.py`

输入来源：

1. `planner_outline.json`
2. `comparison_matrix.json`
3. `reference_registry_final.json`
4. `papers.jsonl`
5. `highlight_strategy`

输出落盘：

1. `intermediate/section_draft.json`
2. `final/claim_citation_final.json`

### 5.4 `intro_conclusion_writer.py`

输入来源：

1. `planner_outline.json`
2. `section_draft.json`
3. `claim_citation_final.json`
4. `reference_registry_final.json`
5. `highlight_strategy`

输出落盘：

1. `intermediate/intro_conclusion_draft.json`
2. `final/review_final.md`

### 5.5 `auditor.py`

输入来源：

1. `final/review_final.md`
2. `final/claim_citation_final.json`
3. `final/reference_registry_final.json`
4. 审计阈值配置
5. `highlight_strategy`

输出落盘：

1. `intermediate/auditor_report.json`
2. `final/audit_summary.json`

---

## 6. CLI 设计

本次设计确认采用“每个 agent 文件都可独立运行”的模式。

推荐命令形态：

```powershell
conda run -n mac_auto_review python -m review_pipeline.agents.planner --run-config configs/run.yaml --mock
conda run -n mac_auto_review python -m review_pipeline.agents.comparator --run-config configs/run.yaml --run-dir runs/_mock/dev_topic001__mock --mock
```

统一约束如下：

1. `planner` 可以在没有 `--run-dir` 的情况下直接起跑；如果未提供，则自行根据配置解析出本次 `run_dir`。
2. `comparator` 及其下游 agent 默认要求传入已存在的 `--run-dir`，从中读取上游产物。
3. 所有 agent 都支持 `--mock`。
4. 所有 agent 都沿用当前共享的配置与环境加载逻辑。

---

## 7. `orchestrator.py` 的新职责

重构后，`orchestrator.py` 应只负责：

1. 读取与规范化 `run.yaml`
2. 解析运行目录与共享资源
3. 构建 `reference_registry`
4. 按顺序调用 `planner -> comparator -> section_writer -> intro_conclusion_writer -> auditor`
5. 汇总产物路径与运行结果

它不再承担：

1. 每个 agent 的具体输入组装细节
2. 每个 agent 的 mock 输出定义
3. 每个 agent 的主要落盘逻辑

---

## 8. 与合同模型层的关系

本设计不改变当前已收口完成的合同模型分层：

1. `review_pipeline/agent_contracts/*.py` 继续作为唯一主真值
2. `prompts/*.md` 继续作为行为说明层
3. `schemas/*.schema.json` 继续作为导出快照
4. `docs/architecture/agent-io-contracts.md` 继续由合同模型自动导出

本次新增的 `review_pipeline/agents/*.py` 属于**运行时执行层**，不与 `agent_contracts` 重叠。

---

## 9. 中间产物复用原则

这是本次设计的强约束。

每个 agent 独立运行时，必须优先复用上游已保存的中间产物，而不是隐式重算：

1. `comparator` 复用 `planner_outline.json`
2. `section_writer` 复用 `planner_outline.json + comparison_matrix.json + reference_registry_final.json`
3. `intro_conclusion_writer` 复用 `section_draft.json + claim_citation_final.json`
4. `auditor` 复用 `review_final.md + claim_citation_final.json + reference_registry_final.json`

这样做的目的：

1. 方便逐 agent 调试
2. 方便保留失败现场
3. 方便以后做阶段性回放测试

---

## 10. 测试策略

本次重构必须遵守 TDD。

至少需要覆盖：

1. 每个 agent 模块的核心运行函数单测
2. 每个 agent CLI 的最小冒烟测试
3. `orchestrator` 调用 agent 模块后的端到端 mock 回归测试
4. schema 快照与文档快照回归测试
5. 关键产物写回 `run_dir` 的回归测试

---

## 11. 对目标规范的影响

该设计属于目标态架构变化，因此需要同步影响：

1. `docs/plans/07-target-multi-agent-implementation-spec.md`
2. 后续实现完成后的 `docs/architecture/current-system-architecture.md`

当前尚未实现之前，不应提前修改当前实现快照文档去伪装已完成状态。

---

## 12. 推荐实施顺序

推荐顺序如下：

1. 先建立 `review_pipeline/agents/` 基础设施
2. 先拆 `planner`
3. 再拆 `comparator`
4. 再拆 `section_writer`
5. 再拆 `intro_conclusion_writer`
6. 最后拆 `auditor`
7. 再让 `orchestrator.py` 完全退化为总控

理由：

1. 上游 agent 更适合作为运行时模式的模板
2. 可逐层验证中间产物复用是否成立
3. 失败面更容易控制
