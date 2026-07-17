# Expert Simulation Full Evaluation Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 将模拟专家评价改为全量候选评价，并把评分维度调整为更主观的科研阅读辅助视角。

**Architecture:** 单篇专家模拟仍由 `review_pipeline/evaluation/expert_simulation.py` 负责 prompt 输入、输出解析与落盘；矩阵层由 `review_pipeline/experiments/expert_simulation_matrix.py` 直接从主 judge 分数表汇总出全量候选清单，不再执行抽样选择。文档同步更新 README 与当前架构快照，目标规范不变。

**Tech Stack:** Python 标准库、现有 unittest/pytest 测试、PowerShell + `conda run -n mac_auto_review python -X utf8`。

---

### Task 1: 更新专家模拟维度合同

**Files:**
- Modify: `tests/test_expert_simulation.py`
- Modify: `review_pipeline/evaluation/expert_simulation.py`
- Modify: `prompts/review_expert_simulation.md`

**Step 1: Write the failing test**

更新 `mock_payload()` 和解析测试，期望维度为：

```python
{
    "research_inspiration_value",
    "reading_efficiency_gain",
    "scholarly_support_value",
}
```

并新增旧维度 `cross_paper_synthesis`、`grounding` 被拒绝的回归测试。

**Step 2: Run test to verify it fails**

Run:

```powershell
chcp 65001 > $null
conda run --no-capture-output -n mac_auto_review python -X utf8 -m unittest tests.test_expert_simulation
```

Expected: FAIL，旧实现仍要求 `cross_paper_synthesis / grounding`。

**Step 3: Write minimal implementation**

更新 `EXPERT_DIMENSION_KEYS`、中文别名、legacy 维度列表、mock 输出与 prompt 文案。

**Step 4: Run test to verify it passes**

Run 同 Step 2，Expected: PASS。

### Task 2: 将矩阵调度改为全量候选评价

**Files:**
- Modify: `tests/test_judge_matrix.py`
- Modify: `review_pipeline/experiments/expert_simulation_matrix.py`
- Modify: `review_pipeline/experiments/__init__.py`

**Step 1: Write the failing test**

新增或改写矩阵测试，断言：

```python
len(result["rows"]) == 全量候选数 * len(judge_profiles)
```

并断言不再返回 `selection_csv_path / selection_json_path / selected_rows`，输出行也不含 `selection_reason`。

**Step 2: Run test to verify it fails**

Run:

```powershell
chcp 65001 > $null
conda run --no-capture-output -n mac_auto_review python -X utf8 -m unittest tests.test_judge_matrix
```

Expected: FAIL，旧实现仍抽样并输出 selection 文件。

**Step 3: Write minimal implementation**

删除抽样选择链路，保留按 `(run_id, candidate_id)` 汇总主 judge 行的全量候选构造。`run_expert_simulation_matrix()` 遍历全量候选，不写 selected candidates 文件。

**Step 4: Run test to verify it passes**

Run 同 Step 2，Expected: PASS。

### Task 3: 同步文档与最终验证

**Files:**
- Modify: `README.md`
- Modify: `docs/architecture/current-system-architecture.md`

**Step 1: Update docs**

将专家模拟说明从“抽样 / selected candidates”改为“全量候选评价”，并更新 3 个专家模拟维度说明。

**Step 2: Run focused tests**

```powershell
chcp 65001 > $null
conda run --no-capture-output -n mac_auto_review python -X utf8 -m unittest tests.test_expert_simulation tests.test_judge_matrix tests.test_experiment_aggregation
```

Expected: PASS。

**Step 3: Review docs maintenance scope**

确认本次不改 `review_pipeline/agent_contracts/*.py`，因此无需重新导出 `docs/architecture/agent-io-contracts.md`；目标规范不变，因此无需更新 `docs/plans/07-target-multi-agent-implementation-spec.md`。
