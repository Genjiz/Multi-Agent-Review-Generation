# Workbench 实验组合与单智能体入口 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 为 workbench 引入统一实验组合模型、配置页只读摘要、多智能体 `none` 组合与独立单智能体基线入口，同时把实验轴从 `run.yaml` 移到运行时参数，并继续保留 manifest 级复现快照。

**Architecture:** 先用前端测试固定实验组合模型、只读摘要与新任务入口，再让 workbench API 用组合参数构造命令。随后为多智能体和单智能体分别补 CLI 覆盖与 runtime 适配，使实验组合不再依赖 `run.yaml`，但仍会在每次运行前冻结为 `manifest` / `resolved_config`。

**Tech Stack:** React + Vite + TypeScript (`workbench_ui`), FastAPI task catalog/workbench API, Python 3 (`mac_auto_review`), `unittest`, `vitest`, dated docs under `docs/plans/`, architecture docs and README.

---

### Task 1: 固定前端实验组合模型与本地持久化 helper

**Files:**
- Create: `workbench_ui/src/lib/experimentSelection.ts`
- Create: `workbench_ui/src/lib/experimentSelection.test.ts`
- Modify: `workbench_ui/src/test/setup.ts`

**Step 1: Write the failing test**

新增测试，至少覆盖：

```ts
test("normalize selection defaults to multi-agent r1 + planner_and_section_writer", () => {
  expect(normalizeExperimentSelection(null)).toEqual({
    architecture: "multi_agent",
    representation: "r1",
    injectionMode: "planner_and_section_writer"
  });
});

test("single-agent selection clears injection mode", () => {
  expect(normalizeExperimentSelection({
    architecture: "single_agent",
    representation: "r3",
    injectionMode: "all_highlight_consumers"
  })).toEqual({
    architecture: "single_agent",
    representation: "r3",
    injectionMode: null
  });
});
```

**Step 2: Run test to verify it fails**

Run:

```powershell
npm test -- --run experimentSelection
```

Expected: FAIL，因为 helper 尚未存在。

**Step 3: Write minimal implementation**

实现 `ExperimentSelection`、默认值、`normalizeExperimentSelection`、`loadExperimentSelection`、`saveExperimentSelection`，并明确：

1. `representation` 支持 `none / r1 / r3 / r5`
2. `single_agent` 下 `injectionMode = null`
3. `multi_agent` 下默认 `planner_and_section_writer`

**Step 4: Run test to verify it passes**

Run:

```powershell
npm test -- --run experimentSelection
```

Expected: PASS

**Step 5: Commit**

```powershell
git add workbench_ui/src/lib/experimentSelection.ts workbench_ui/src/lib/experimentSelection.test.ts workbench_ui/src/test/setup.ts
git commit -m "feat: add workbench experiment selection state"
```

---

### Task 2: 先用测试收口配置页的只读摘要与实验组合区

**Files:**
- Modify: `workbench_ui/src/components/config/EffectiveConfigForm.tsx`
- Modify: `workbench_ui/src/pages/ConfigPage.tsx`
- Modify: `workbench_ui/src/pages/ConfigPage.test.tsx`

**Step 1: Write the failing test**

扩展配置页测试，要求：

1. 页面显示“当前配置摘要”或等价只读区域
2. 只读区能看到 `project.run_id / runtime.llm.* / input.* / validation.thresholds.*`
3. 页面新增实验组合编辑区
4. `representation=none` 可选
5. `architecture=single_agent` 时不显示 `injection_mode`
6. `architecture=multi_agent` 时显示 `injection_mode`

**Step 2: Run test to verify it fails**

Run:

```powershell
npm test -- --run ConfigPage
```

Expected: FAIL，因为当前配置页既没有摘要区，也没有统一实验组合区。

**Step 3: Write minimal implementation**

最小实现包括：

1. 在 `EffectiveConfigForm` 中新增只读摘要块
2. 把 `representation/injectionMode` 从 `run.yaml` 保存表单中剥离
3. 新增实验组合编辑 UI，并使用 `experimentSelection` helper 读写 `localStorage`
4. 保留现有 diagnostics 面板

**Step 4: Run test to verify it passes**

Run:

```powershell
npm test -- --run ConfigPage
```

Expected: PASS

**Step 5: Commit**

```powershell
git add workbench_ui/src/components/config/EffectiveConfigForm.tsx workbench_ui/src/pages/ConfigPage.tsx workbench_ui/src/pages/ConfigPage.test.tsx
git commit -m "feat: add config summary and experiment composition panel"
```

---

### Task 3: 为任务操作台新增单智能体基线入口并注入实验组合

**Files:**
- Modify: `workbench_ui/src/pages/TaskWorkbenchPage.tsx`
- Modify: `workbench_ui/src/pages/TaskWorkbenchPage.test.tsx`
- Modify: `workbench_ui/src/components/tasks/TaskFormPanel.tsx`

**Step 1: Write the failing test**

扩展任务页测试，要求：

1. 任务列表新增 `single_agent_baseline_run`
2. 选择该任务后显示单智能体基线说明
3. 页面摘要或参数区能看见当前实验组合
4. `pipeline_run` 预览时会把实验组合参数带进 payload
5. `single_agent_replay` 继续保留，不和基线入口混淆

**Step 2: Run test to verify it fails**

Run:

```powershell
npm test -- --run TaskWorkbenchPage
```

Expected: FAIL，因为当前任务页还没有单智能体基线任务，也不会注入组合参数。

**Step 3: Write minimal implementation**

最小实现包括：

1. 任务页从 `localStorage` 读取当前实验组合
2. 中部摘要展示“当前实验组合”
3. 启动 `pipeline_run` / `single_agent_baseline_run` 时，把组合参数并入 API payload
4. 保留 `single_agent_replay` 现有行为

**Step 4: Run test to verify it passes**

Run:

```powershell
npm test -- --run TaskWorkbenchPage
```

Expected: PASS

**Step 5: Commit**

```powershell
git add workbench_ui/src/pages/TaskWorkbenchPage.tsx workbench_ui/src/pages/TaskWorkbenchPage.test.tsx workbench_ui/src/components/tasks/TaskFormPanel.tsx
git commit -m "feat: wire experiment selection into task workbench"
```

---

### Task 4: 收口 workbench task catalog，新增单智能体基线任务与命令构造

**Files:**
- Modify: `review_pipeline/workbench_api/task_catalog.py`
- Modify: `tests/test_workbench_task_catalog.py`
- Modify: `tests/test_workbench_tasks_api.py`

**Step 1: Write the failing test**

新增或扩展测试，要求：

1. 目录中存在 `single_agent_baseline_run`
2. `pipeline_run` 需要接收 `representation` 与 `injection_mode`
3. `single_agent_baseline_run` 需要接收 `representation`
4. `multi_agent + none + none` 能生成无研究亮点命令
5. `single_agent + r3` 能生成单智能体 payload 表征命令

**Step 2: Run test to verify it fails**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_workbench_task_catalog tests.test_workbench_tasks_api -v
```

Expected: FAIL，因为当前 catalog 既没有单智能体基线任务，也没有新的组合参数。

**Step 3: Write minimal implementation**

最小实现包括：

1. 新增 `single_agent_baseline_run` `TaskSpec`
2. 调整 `pipeline_run` `command_builder`，接受组合覆盖参数
3. 调整 task preview/start 所需参数名称与默认值

**Step 4: Run test to verify it passes**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_workbench_task_catalog tests.test_workbench_tasks_api -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/workbench_api/task_catalog.py tests/test_workbench_task_catalog.py tests/test_workbench_tasks_api.py
git commit -m "feat: add single-agent baseline task and experiment-aware commands"
```

---

### Task 5: 让多智能体 CLI 与 runtime 支持实验组合覆盖，并继续产出 manifest

**Files:**
- Modify: `review_pipeline/orchestrator.py`
- Modify: `review_pipeline/agents/runtime.py`
- Modify: `review_pipeline/run_manifest.py`
- Modify: `review_pipeline/config.py`
- Modify: `tests/test_pipeline_orchestrator.py`
- Modify: `tests/test_run_manifest.py`
- Modify: `tests/test_run_pipeline_mock.py`

**Step 1: Write the failing test**

新增或扩展测试，要求：

1. 在 `run.yaml` 不提供 `experiment.highlight_strategy` 时，CLI 覆盖参数仍能派生有效 `highlight_strategy`
2. `representation=none + injection_mode=none` 会短路高亮工件加载
3. 运行产出的 `manifest` 仍保留本次派生实验组合
4. 现有 mock 主流程仍能跑通

**Step 2: Run test to verify it fails**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_orchestrator tests.test_run_manifest tests.test_run_pipeline_mock -v
```

Expected: FAIL，因为当前 runtime 仍强依赖 `run.yaml.experiment.highlight_strategy`。

**Step 3: Write minimal implementation**

最小实现包括：

1. 为 `review_pipeline` CLI 增加 `--highlight-representation`、`--highlight-injection-mode`
2. 在 runtime 中根据 CLI 参数派生 `highlight_strategy`
3. 保留 `manifest` 输出，并把派生后的 experiment 写进去

**Step 4: Run test to verify it passes**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_orchestrator tests.test_run_manifest tests.test_run_pipeline_mock -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/orchestrator.py review_pipeline/agents/runtime.py review_pipeline/run_manifest.py review_pipeline/config.py tests/test_pipeline_orchestrator.py tests/test_run_manifest.py tests/test_run_pipeline_mock.py
git commit -m "feat: derive multi-agent highlight strategy from runtime overrides"
```

---

### Task 6: 让单智能体统一消费 `highlight_payload`

**Files:**
- Modify: `review_pipeline/single_agent_baseline.py`
- Modify: `scripts/run_single_agent_baseline.py`
- Modify: `prompts/single_agent_review.md`
- Modify: `tests/test_single_agent_baseline.py`
- Modify: `tests/test_single_agent_baseline_cli.py`

**Step 1: Write the failing test**

新增或扩展测试，要求：

1. `representation=none` 时输入包不包含 `highlight_payload`
2. `representation=r1/r3/r5` 时单智能体会加载对应 payload
3. prompt 明确说明 `highlight_payload` 为可选辅助信号
4. CLI 不再要求 `condition`，而改为接收 `representation`

**Step 2: Run test to verify it fails**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_single_agent_baseline tests.test_single_agent_baseline_cli -v
```

Expected: FAIL，因为当前单智能体仍使用 `condition=SA-A/SA-H` 和原始 `author_highlights` 分支。

**Step 3: Write minimal implementation**

最小实现包括：

1. 单智能体输入包新增可选 `highlight_payload`
2. 删除 `condition` 作为运行真值
3. CLI 改为接收 `representation`
4. prompt 改成“有 payload 就用，没有就只看 papers”

**Step 4: Run test to verify it passes**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_single_agent_baseline tests.test_single_agent_baseline_cli -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/single_agent_baseline.py scripts/run_single_agent_baseline.py prompts/single_agent_review.md tests/test_single_agent_baseline.py tests/test_single_agent_baseline_cli.py
git commit -m "refactor: make single-agent baseline consume unified highlight payloads"
```

---

### Task 7: 更新配置投影、README 与当前架构文档

**Files:**
- Modify: `review_pipeline/workbench_api/config_projection.py`
- Modify: `tests/test_workbench_config_projection.py`
- Modify: `README.md`
- Modify: `docs/architecture/current-system-architecture.md`

**Step 1: Write the failing test**

新增或扩展测试，要求：

1. `config_projection` 不再把 `experiment.highlight_strategy.representation/injection_mode` 当作 `run.yaml` 可编辑字段
2. 只读摘要和稳定配置语义与当前实现一致
3. 文档文字不再把实验轴描述为 `run.yaml` 长期字段

**Step 2: Run test to verify it fails**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_workbench_config_projection -v
```

Expected: FAIL，因为当前配置投影仍把 `representation/injection_mode` 视为 `run.yaml` 生效字段。

**Step 3: Write minimal implementation**

最小实现包括：

1. 调整 `config_projection` 的可编辑字段集合与诊断文字
2. 更新 `README.md`
3. 更新 `current-system-architecture.md`
4. 评估 `docs/plans/07-target-multi-agent-implementation-spec.md`，若仅当前实现变化则不修改

**Step 4: Run test to verify it passes**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_workbench_config_projection -v
npm test -- --run App ConfigPage TaskWorkbenchPage
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/workbench_api/config_projection.py tests/test_workbench_config_projection.py README.md docs/architecture/current-system-architecture.md
git commit -m "docs: align workbench config projection with runtime experiment overrides"
```
