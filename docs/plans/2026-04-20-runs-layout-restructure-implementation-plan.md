# Runs Layout Restructure Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 将 `runs/` 重构为按 `topic_id` 分区的正式运行目录，并把 archive/tmp/mock/test 产物从正式统计路径中剥离出去。

**Architecture:** 通过新增统一的 runs 路径规划层，把多智能体、单智能体、实验 summaries、聚合结果和日志目录都收口到同一套解析函数上。新运行只写新结构；旧路径只保留最小兼容读取，并在文档与代码注释中显式记录为过渡债务。

**Tech Stack:** Python 3、`unittest`、PowerShell、现有 `review_pipeline`/`scripts` 模块、Markdown 文档。

---

### Task 1: 引入统一的 runs 路径规划层

**Files:**
- Create: `review_pipeline/run_paths.py`
- Modify: `tests/test_pipeline_orchestrator.py`
- Modify: `tests/test_single_agent_baseline.py`

**Step 1: Write the failing tests**

在 `tests/test_pipeline_orchestrator.py` 与 `tests/test_single_agent_baseline.py` 中新增测试，覆盖：

1. 多智能体正式 run 路径为 `runs/topics/<topic_id>/multi_agent/<run_id>/`
2. 多智能体 mock 路径为 `runs/tmp/mock/topics/<topic_id>/multi_agent/<run_id>__mock/`
3. 单智能体正式 run 路径为 `runs/topics/<topic_id>/single_agent/<run_id>__<representation>/`
4. 单智能体 mock 路径为 `runs/tmp/mock/topics/<topic_id>/single_agent/<run_id>__<representation>__mock/`

最小测试形状示例：

```python
def test_resolve_multi_agent_run_dir_uses_topic_scoped_layout(self) -> None:
    from review_pipeline.run_paths import resolve_multi_agent_run_dir

    result = resolve_multi_agent_run_dir(
        project_root=self.root,
        topic_id="topic_001",
        run_id="exp__deepseek__ma_a__run01",
        use_mock=False,
    )

    self.assertEqual(
        result,
        self.root / "runs" / "topics" / "topic_001" / "multi_agent" / "exp__deepseek__ma_a__run01",
    )
```

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_orchestrator tests.test_single_agent_baseline
```

Expected:

1. 旧实现仍返回 `runs/_mock/` 或 `runs/single_agent/` 目录
2. 新路径断言失败

**Step 3: Write minimal implementation**

实现要求：

1. 新增 `review_pipeline/run_paths.py`
2. 提供多智能体、单智能体、topic summaries、topic logs、archive、tmp 的统一路径解析函数
3. 中文注释说明该模块是 runs 重构的唯一主入口

最小实现示例：

```python
def resolve_topic_root(project_root: Path, topic_id: str) -> Path:
    return (project_root / "runs" / "topics" / topic_id).resolve()
```

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_orchestrator tests.test_single_agent_baseline
```

Expected:

1. 多智能体与单智能体的新 run 路径断言通过
2. mock 路径断言通过

**Step 5: Commit**

```bash
git add review_pipeline/run_paths.py tests/test_pipeline_orchestrator.py tests/test_single_agent_baseline.py
git commit -m "refactor: centralize runs path resolution"
```

### Task 2: 切换多智能体与单智能体运行目录到新结构

**Files:**
- Modify: `review_pipeline/agents/runtime.py`
- Modify: `review_pipeline/single_agent_baseline.py`
- Modify: `tests/test_run_pipeline_mock.py`
- Modify: `tests/test_single_agent_baseline_cli.py`

**Step 1: Write the failing tests**

补充或改写测试，覆盖：

1. `build_agent_run_request()` 在正式/`mock` 下都使用新路径
2. `run_pipeline()` 返回的 `run_dir` 指向新结构
3. `run_single_agent_baseline()` 默认输出目录切到 topic scoped 结构

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_run_pipeline_mock tests.test_single_agent_baseline tests.test_single_agent_baseline_cli
```

Expected:

1. 旧代码仍写到 `runs/_mock/` 和 `runs/single_agent/`
2. 新断言失败

**Step 3: Write minimal implementation**

实现要求：

1. `review_pipeline/agents/runtime.py` 改为调用 `review_pipeline.run_paths`
2. `review_pipeline/single_agent_baseline.py` 改为调用 `review_pipeline.run_paths`
3. 所有 mock 运行移到 `runs/tmp/mock/topics/...`
4. 代码中所有旧路径兼容注释统一用中文标记 `过渡兼容：...`

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_run_pipeline_mock tests.test_single_agent_baseline tests.test_single_agent_baseline_cli
```

Expected:

1. 多智能体与单智能体运行产物落到新目录
2. mock 目录不再与正式结果混放

**Step 5: Commit**

```bash
git add review_pipeline/agents/runtime.py review_pipeline/single_agent_baseline.py tests/test_run_pipeline_mock.py tests/test_single_agent_baseline.py tests/test_single_agent_baseline_cli.py
git commit -m "refactor: move run outputs into topic scoped layout"
```

### Task 3: 切换实验 summaries 与聚合默认路径

**Files:**
- Modify: `review_pipeline/experiments/generation_matrix.py`
- Modify: `review_pipeline/experiments/judge_matrix.py`
- Modify: `review_pipeline/experiments/expert_simulation_matrix.py`
- Modify: `review_pipeline/experiments/aggregation.py`
- Modify: `scripts/run_generation_matrix.py`
- Modify: `scripts/run_judge_matrix.py`
- Modify: `scripts/run_llm_expert_simulation.py`
- Modify: `scripts/aggregate_experiment_results.py`
- Modify: `tests/test_generation_matrix.py`
- Modify: `tests/test_judge_matrix.py`
- Modify: `tests/test_experiment_aggregation.py`

**Step 1: Write the failing tests**

补测试覆盖：

1. `experiment_run_registry.csv` 默认写到 `runs/topics/<topic_id>/summaries/`
2. `judge_absolute_scores.*` 默认写到 `runs/topics/<topic_id>/summaries/`
3. `llm_expert_simulation_scores.*` 默认写到 `runs/topics/<topic_id>/summaries/`
4. `aggregated/` 默认写到 `runs/topics/<topic_id>/summaries/aggregated/`
5. 显式传入旧路径参数时仍能读取旧文件

最小测试形状示例：

```python
def test_generation_matrix_writes_registry_to_topic_summaries(self) -> None:
    result = run_generation_matrix(...)
    self.assertEqual(
        Path(result["registry_path"]),
        self.root / "runs" / "topics" / "topic_001" / "summaries" / "experiment_run_registry.csv",
    )
```

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_generation_matrix tests.test_judge_matrix tests.test_experiment_aggregation
```

Expected:

1. 旧实现仍把 summaries 写到 `runs/` 根目录
2. 新断言失败

**Step 3: Write minimal implementation**

实现要求：

1. 默认 summaries 路径统一从 `review_pipeline.run_paths` 获取
2. `scripts/*.py` 默认参数改为 topic scoped summaries
3. 仅当用户显式传入旧路径时，保留读取兼容
4. 在兼容读取处添加中文注释 `过渡兼容：兼容旧 runs 根目录 summaries 输入，待迁移完成后删除。`

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_generation_matrix tests.test_judge_matrix tests.test_experiment_aggregation
```

Expected:

1. 所有默认 summaries 输出都进入 topic 目录
2. 聚合脚本仍可基于显式旧路径完成读取

**Step 5: Commit**

```bash
git add review_pipeline/experiments/generation_matrix.py review_pipeline/experiments/judge_matrix.py review_pipeline/experiments/expert_simulation_matrix.py review_pipeline/experiments/aggregation.py scripts/run_generation_matrix.py scripts/run_judge_matrix.py scripts/run_llm_expert_simulation.py scripts/aggregate_experiment_results.py tests/test_generation_matrix.py tests/test_judge_matrix.py tests/test_experiment_aggregation.py
git commit -m "refactor: move experiment summaries into topic directories"
```

### Task 4: 更新 workbench 读取逻辑与临时目录约束

**Files:**
- Modify: `review_pipeline/workbench_api/task_status.py`
- Modify: `review_pipeline/workbench_api/run_index.py`
- Modify: `tests/test_workbench_run_index.py`
- Modify: `tests/test_workbench_runs_api.py`
- Modify: `tests/test_workbench_task_catalog.py`

**Step 1: Write the failing tests**

补测试覆盖：

1. workbench 仍能发现新路径下的 `run_index.json`
2. archive/tmp 下的目录不会被误当成当前 topic 的正式 summaries
3. topic 状态读取仍能正确返回最近一次正式 pipeline run

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_workbench_run_index tests.test_workbench_runs_api tests.test_workbench_task_catalog
```

Expected:

1. 旧路径假设导致状态断言失败，或测试需要更新

**Step 3: Write minimal implementation**

实现要求：

1. 继续保留 `runs/**/run_index.json` 扫描能力
2. topic status 如果读取 summaries 或日志路径，应改为新路径
3. 中文注释说明 archive/tmp 不属于正式统计树

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_workbench_run_index tests.test_workbench_runs_api tests.test_workbench_task_catalog
```

Expected:

1. workbench 仍可列出运行结果
2. 新目录结构下的状态解析通过

**Step 5: Commit**

```bash
git add review_pipeline/workbench_api/task_status.py review_pipeline/workbench_api/run_index.py tests/test_workbench_run_index.py tests/test_workbench_runs_api.py tests/test_workbench_task_catalog.py
git commit -m "fix: align workbench run discovery with topic scoped runs"
```

### Task 5: 编写一次性迁移/清理脚本并更新文档

**Files:**
- Create: `scripts/reorganize_runs_layout.py`
- Modify: `README.md`
- Modify: `docs/architecture/current-system-architecture.md`
- Modify: `tests/test_pipeline_artifacts.py`
- Create: `tests/test_reorganize_runs_layout.py`

**Step 1: Write the failing tests**

新增测试覆盖：

1. 正式 run 能迁到 `runs/topics/topic_001/multi_agent|single_agent/`
2. 4 个 dev/live 目录能迁到 `runs/archive/`
3. mock、旧 evaluation、`tmp_artifacts`、`_tmp_*` 能被清理
4. `generation_matrix_*.log` 能迁到 `runs/topics/topic_001/summaries/logs/`
5. `tests/test_pipeline_artifacts.py` 不再依赖正式 `runs/tmp_artifacts/`

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_artifacts tests.test_reorganize_runs_layout
```

Expected:

1. 旧测试仍依赖 `runs/tmp_artifacts/`
2. 新迁移脚本测试因实现缺失而失败

**Step 3: Write minimal implementation**

实现要求：

1. `scripts/reorganize_runs_layout.py` 只在仓库 `runs/` 范围内操作
2. 迁移前校验所有目标路径都在 `runs/` 下
3. 文档同步更新为新路径结构，并新增“过渡兼容清单”说明
4. `README.md` 与 `current-system-architecture.md` 明确新结构和旧兼容债务

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_artifacts tests.test_reorganize_runs_layout
```

Expected:

1. 迁移/清理脚本测试通过
2. 测试临时目录不再污染正式 `runs/`

**Step 5: Commit**

```bash
git add scripts/reorganize_runs_layout.py README.md docs/architecture/current-system-architecture.md tests/test_pipeline_artifacts.py tests/test_reorganize_runs_layout.py
git commit -m "feat: add runs layout migration tooling"
```

### Task 6: 执行迁移并完成端到端验证

**Files:**
- Verify: `runs/topics/topic_001/`
- Verify: `runs/archive/`
- Verify: `runs/tmp/`
- Verify: `scripts/run_generation_matrix.py`
- Verify: `scripts/run_judge_matrix.py`
- Verify: `scripts/run_llm_expert_simulation.py`
- Verify: `scripts/aggregate_experiment_results.py`

**Step 1: 运行迁移脚本**

Run:

```powershell
conda run -n mac_auto_review python scripts/reorganize_runs_layout.py --topic-id topic_001
```

Expected:

1. 正式 run 被迁入 `runs/topics/topic_001/...`
2. 4 个 dev/live 目录被迁入 `runs/archive/`
3. mock、旧 evaluation、旧 summaries、`tmp_artifacts` 与 `_tmp_*` 被清理

**Step 2: 运行定向自动化测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_orchestrator tests.test_run_pipeline_mock tests.test_single_agent_baseline tests.test_generation_matrix tests.test_judge_matrix tests.test_experiment_aggregation tests.test_workbench_run_index tests.test_workbench_runs_api tests.test_reorganize_runs_layout
```

Expected:

1. 所有 runs 路径相关测试通过

**Step 3: 运行一轮最小 mock 验证**

Run:

```powershell
conda run -n mac_auto_review python scripts/run_generation_matrix.py --run-config configs/run.yaml --generator-profiles deepseek minimax glm --repeats 3 --topic-title "自然语言处理关键任务与方法研究" --topic-id topic_001 --experiment-root runs --mock
conda run -n mac_auto_review python scripts/run_judge_matrix.py --run-config configs/run.yaml --judge-profiles deepseek minimax glm --run-registry runs/topics/topic_001/summaries/experiment_run_registry.csv --experiment-root runs --topic-id topic_001 --mock
conda run -n mac_auto_review python scripts/run_llm_expert_simulation.py --run-config configs/run.yaml --judge-profiles deepseek minimax glm --judge-scores runs/topics/topic_001/summaries/judge_absolute_scores.csv --experiment-root runs --topic-id topic_001 --mock
conda run -n mac_auto_review python scripts/aggregate_experiment_results.py --experiment-root runs --topic-id topic_001
```

Expected:

1. 新的 `summaries/` 与 `aggregated/` 产物在 topic 目录下生成
2. 根目录不再出现新的正式 summaries

**Step 4: Final commit**

```bash
git add .
git commit -m "refactor: reorganize runs layout by topic"
```
