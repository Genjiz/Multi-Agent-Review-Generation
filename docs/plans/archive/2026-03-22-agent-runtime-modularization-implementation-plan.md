# Agent Runtime 模块化重构 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 将 5 个 agent 从 `review_pipeline/orchestrator.py` 中拆成可独立运行的执行模块，同时保留 `orchestrator` 作为全流程总控，并让每个 agent 的输出都可落盘复用。

**Architecture:** 在 `review_pipeline/agents/` 下新增运行时执行层，`agent_contracts` 继续作为 I/O 主真值。每个 agent 模块提供核心运行函数与 `main()`；`orchestrator.py` 改为调用这些模块，而不是内联每个阶段的输入组装、mock 和落盘逻辑。

**Tech Stack:** Python, argparse, pathlib, unittest, 现有 `review_pipeline` 包层、现有 `agent_contracts`、现有 prompt/schema 导出快照

---

### Task 1: 建立 agent 运行时基础设施

**Files:**
- Create: `review_pipeline/agents/__init__.py`
- Create: `review_pipeline/agents/runtime.py`
- Create: `review_pipeline/agents/registry.py`
- Test: `tests/test_agent_runtime_registry.py`

**Step 1: 写失败测试**

```python
import unittest

from review_pipeline.agents.registry import get_agent_registry


class TestAgentRuntimeRegistry(unittest.TestCase):
    def test_registry_contains_all_five_agents(self) -> None:
        registry = get_agent_registry()
        self.assertEqual(
            set(registry.keys()),
            {"planner", "comparator", "section_writer", "intro_conclusion_writer", "auditor"},
        )
```

**Step 2: 运行测试并确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_runtime_registry -v
```

Expected:

```text
FAIL or ERROR because review_pipeline.agents.registry does not exist yet
```

**Step 3: 写最小实现**

实现：

1. `review_pipeline/agents/__init__.py`
2. `review_pipeline/agents/runtime.py`
   - 定义 `AgentRunRequest`
   - 定义 `AgentRunResult`
   - 提供共享路径解析和中间产物读取辅助函数
3. `review_pipeline/agents/registry.py`
   - 定义 `get_agent_registry()`
   - 注册 5 个 agent 名称和模块入口

**Step 4: 运行测试并确认通过**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_runtime_registry -v
```

Expected:

```text
OK
```

**Step 5: 提交**

当前工作区不是 git 仓库，跳过提交。  
如果后续进入 git 仓库，建议提交信息：

```bash
git commit -m "feat: add agent runtime registry"
```

---

### Task 2: 拆出独立可运行的 Planner 模块

**Files:**
- Create: `review_pipeline/agents/planner.py`
- Modify: `review_pipeline/orchestrator.py`
- Test: `tests/test_agent_planner_runtime.py`

**Step 1: 写失败测试**

```python
import unittest

from review_pipeline.agents.planner import run_planner_agent


class TestPlannerRuntime(unittest.TestCase):
    def test_run_planner_agent_returns_output_and_writes_artifact(self) -> None:
        result = run_planner_agent(...)
        self.assertEqual(result.agent_name, "planner")
        self.assertTrue(result.artifacts["planner_outline"].exists())
```

**Step 2: 运行测试并确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_planner_runtime -v
```

Expected:

```text
FAIL or ERROR because planner runtime does not exist yet
```

**Step 3: 写最小实现**

实现：

1. 在 `review_pipeline/agents/planner.py` 中提供：
   - `run_planner_agent(...)`
   - `parse_args()`
   - `main()`
2. 将原 `orchestrator.py` 中 planner 阶段的：
   - 输入组装
   - mock 返回
   - 输出校验
   - `planner_outline.json` 落盘
   移入该模块
3. `orchestrator.py` 改为直接调用 `run_planner_agent(...)`

**Step 4: 运行测试并确认通过**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_planner_runtime tests.test_run_pipeline_mock -v
```

Expected:

```text
OK
```

**Step 5: 提交**

```bash
git commit -m "feat: extract planner runtime module"
```

---

### Task 3: 依次拆出 Comparator 与 Section Writer 模块

**Files:**
- Create: `review_pipeline/agents/comparator.py`
- Create: `review_pipeline/agents/section_writer.py`
- Modify: `review_pipeline/orchestrator.py`
- Test: `tests/test_agent_comparator_runtime.py`
- Test: `tests/test_agent_section_writer_runtime.py`

**Step 1: 写失败测试**

为两个模块分别补测试，至少覆盖：

1. 能从 `run_dir` 读取上游产物
2. 能生成自己的输出模型
3. 能把中间产物写回约定位置

**Step 2: 运行测试并确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_comparator_runtime tests.test_agent_section_writer_runtime -v
```

Expected:

```text
FAIL or ERROR because runtime modules do not exist yet
```

**Step 3: 写最小实现**

实现：

1. `review_pipeline/agents/comparator.py`
   - 复用 `planner_outline.json`
   - 写回 `comparison_matrix.json`
2. `review_pipeline/agents/section_writer.py`
   - 复用 `planner_outline.json`、`comparison_matrix.json`、`reference_registry_final.json`
   - 写回 `section_draft.json` 与 `claim_citation_final.json`
3. `orchestrator.py`
   - 改为调用上述两个模块

**Step 4: 运行测试并确认通过**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_comparator_runtime tests.test_agent_section_writer_runtime tests.test_run_pipeline_mock -v
```

Expected:

```text
OK
```

**Step 5: 提交**

```bash
git commit -m "feat: extract comparator and section writer runtimes"
```

---

### Task 4: 拆出 Intro / Conclusion Writer 与 Auditor 模块

**Files:**
- Create: `review_pipeline/agents/intro_conclusion_writer.py`
- Create: `review_pipeline/agents/auditor.py`
- Modify: `review_pipeline/orchestrator.py`
- Test: `tests/test_agent_intro_conclusion_runtime.py`
- Test: `tests/test_agent_auditor_runtime.py`

**Step 1: 写失败测试**

至少覆盖：

1. 能从 `run_dir` 读取所需上游产物
2. 能写回最终 review / audit 产物
3. mock 模式下可独立运行

**Step 2: 运行测试并确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_intro_conclusion_runtime tests.test_agent_auditor_runtime -v
```

Expected:

```text
FAIL or ERROR because runtime modules do not exist yet
```

**Step 3: 写最小实现**

实现：

1. `review_pipeline/agents/intro_conclusion_writer.py`
   - 写回 `intro_conclusion_draft.json`
   - 写回 `review_final.md`
2. `review_pipeline/agents/auditor.py`
   - 写回 `auditor_report.json`
   - 写回 `audit_summary.json`
3. `orchestrator.py`
   - 改为调用上述两个模块

**Step 4: 运行测试并确认通过**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_intro_conclusion_runtime tests.test_agent_auditor_runtime tests.test_run_pipeline_mock -v
```

Expected:

```text
OK
```

**Step 5: 提交**

```bash
git commit -m "feat: extract intro conclusion and auditor runtimes"
```

---

### Task 5: 为每个 agent 增加独立 CLI 入口

**Files:**
- Modify: `review_pipeline/agents/planner.py`
- Modify: `review_pipeline/agents/comparator.py`
- Modify: `review_pipeline/agents/section_writer.py`
- Modify: `review_pipeline/agents/intro_conclusion_writer.py`
- Modify: `review_pipeline/agents/auditor.py`
- Test: `tests/test_agent_runtime_cli.py`

**Step 1: 写失败测试**

```python
import importlib
import unittest


class TestAgentRuntimeCli(unittest.TestCase):
    def test_agent_modules_expose_main(self) -> None:
        module = importlib.import_module("review_pipeline.agents.planner")
        self.assertTrue(callable(module.main))
```

**Step 2: 运行测试并确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_runtime_cli -v
```

Expected:

```text
FAIL because agent runtime module does not yet expose main()
```

**Step 3: 写最小实现**

为 5 个 agent 模块统一补：

1. `parse_args()`
2. `main()`
3. 统一参数：
   - `--run-config`
   - `--run-dir`（planner 可选，其余通常必需）
   - `--mock`

**Step 4: 运行测试并确认通过**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_runtime_cli -v
```

Expected:

```text
OK
```

**Step 5: 提交**

```bash
git commit -m "feat: add standalone cli entrypoints for agent runtimes"
```

---

### Task 6: 让 orchestrator 完全退化为总控并补文档

**Files:**
- Modify: `review_pipeline/orchestrator.py`
- Modify: `docs/plans/07-target-multi-agent-implementation-spec.md`
- Modify: `docs/architecture/current-system-architecture.md`
- Modify: `README.md`
- Modify: `docs/architecture/agent-io-contracts.md`（如合同模型未变，仅重新导出即可）
- Test: `tests/test_pipeline_orchestrator.py`

**Step 1: 写失败测试**

补一条回归测试，锁定：

1. `orchestrator.py` 不再内联 5 个 agent 的主要运行逻辑
2. 全流程仍能按原顺序跑通并返回同样的产物键

**Step 2: 运行测试并确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_orchestrator -v
```

Expected:

```text
FAIL because orchestrator still contains old runtime assumptions
```

**Step 3: 写最小实现**

实现：

1. `orchestrator.py` 只保留：
   - 共享上下文准备
   - `reference_registry` 构建
   - 调用 5 个 agent runtime
   - 最终结果汇总
2. 更新 `07-target`，把 `review_pipeline/agents/*.py` 纳入目标态
3. 更新 `current-system-architecture.md`
4. 评估并更新 `README.md`

**Step 4: 运行验证**

Run:

```powershell
conda run -n mac_auto_review python -m unittest discover -s tests -p "test_*.py"
conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/run.yaml --mock
conda run --no-capture-output -n mac_auto_review python -m review_pipeline.agents.planner --run-config configs/run.yaml --mock
```

Expected:

```text
全量测试通过，mock 全流程通过，planner 可独立运行并写出 planner_outline.json
```

**Step 5: 提交**

```bash
git commit -m "refactor: modularize agent runtimes and simplify orchestrator"
```
