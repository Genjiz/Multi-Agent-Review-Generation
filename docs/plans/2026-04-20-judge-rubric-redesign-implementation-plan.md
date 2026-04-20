# 主 judge 与专家角色模拟评价 rubric 重构 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 将主 judge 与专家角色模拟评价统一升级为 `1-10` 分制、删除 `research_gap_quality` 维度，并把统一 rubric 内嵌到真实 prompt 中。

**Architecture:** 保持现有“prompt 定义评分协议、解析器做结构校验、矩阵脚本负责批量调度、聚合脚本负责汇总”的分层，不改生成链路。已有生成结果继续复用，但所有旧协议下的评价结果视为失效并清理重跑。

**Tech Stack:** Python 3、现有 `review_pipeline/evaluation` 与 `review_pipeline/experiments` 模块、Markdown 文档、PowerShell、`unittest`。

---

### Task 1: 重构主 judge 协议与解析校验

**Files:**
- Modify: `prompts/review_absolute_judge.md`
- Modify: `review_pipeline/evaluation/absolute_judge.py`
- Test: `tests/test_review_absolute_judge.py`

**Step 1: Write the failing tests**

在 `tests/test_review_absolute_judge.py` 中新增或改写测试，覆盖：

1. `parse_absolute_judge_output()` 只接受 6 个维度
2. 分数范围必须在 `1-10`
3. 旧字段 `research_gap_quality` 不再被接受为必需字段
4. 新 prompt 版本仍能聚合 `scores_mean / scores_min / scores_max`

最小测试形状示例：

```python
def test_parse_absolute_judge_output_uses_six_dimensions(self) -> None:
    payload = {
        "judge_model": "deepseek-reasoner",
        "topic_id": "topic_001",
        "candidate_id": "MA-H_run01",
        "scores": {
            "coverage": 8,
            "contribution_recognition": 8,
            "cross_paper_synthesis": 9,
            "structure_coherence": 8,
            "academic_writing": 8,
            "grounding": 7,
        },
        "dimension_reasons": {
            "coverage": "…",
            "contribution_recognition": "…",
            "cross_paper_synthesis": "…",
            "structure_coherence": "…",
            "academic_writing": "…",
            "grounding": "…",
        },
        "overall_summary": "…",
        "confidence": 0.8,
    }
    normalized = parse_absolute_judge_output(payload)
    assert "research_gap_quality" not in normalized["scores"]
```

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_review_absolute_judge
```

Expected:

1. 旧实现仍要求 `research_gap_quality`
2. 旧实现仍把分数上限限制在 `5`

**Step 3: Write minimal implementation**

实现要求：

1. `DIMENSION_KEYS` 改为 6 维
2. 中文别名表中删除“研究空白提炼质量”
3. 分数范围校验改为 `1-10`
4. `prompts/review_absolute_judge.md` 内嵌维度定义、`1-3 / 4-7 / 8-10` 锚点与评分约束
5. 注释统一使用中文

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_review_absolute_judge
```

Expected:

1. 主 judge 输出只接受 6 维
2. `1-10` 校验通过
3. 聚合逻辑仍正常写出 `aggregate.json/csv`

**Step 5: Commit**

```bash
git add prompts/review_absolute_judge.md review_pipeline/evaluation/absolute_judge.py tests/test_review_absolute_judge.py
git commit -m "feat: redesign absolute judge rubric"
```

### Task 2: 重构专家角色模拟评价协议与解析校验

**Files:**
- Modify: `prompts/review_expert_simulation.md`
- Modify: `review_pipeline/evaluation/expert_simulation.py`
- Test: `tests/test_expert_simulation.py`

**Step 1: Write the failing tests**

在 `tests/test_expert_simulation.py` 中改写测试，覆盖：

1. 专家角色模拟评价只接受 3 个维度
2. 删除 `research_gap_quality`
3. 分数范围改为 `1-10`

最小测试形状示例：

```python
def test_expert_simulation_parses_three_dimensions(self) -> None:
    payload = parse_expert_simulation_output(mock_payload())
    assert set(payload["scores"].keys()) == {
        "cross_paper_synthesis",
        "grounding",
        "scholarly_support_value",
    }
```

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_expert_simulation
```

Expected:

1. 旧实现仍要求 `research_gap_quality`
2. 旧实现仍限制在 `1-5`

**Step 3: Write minimal implementation**

实现要求：

1. `EXPERT_DIMENSION_KEYS` 改为 3 维
2. 校验范围改为 `1-10`
3. `prompts/review_expert_simulation.md` 增加维度说明、分档锚点与补充性证据定位
4. 结果 JSON/CSV 仍保持单对象与单行格式稳定

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_expert_simulation
```

Expected:

1. 专家角色模拟评价输出只接受 3 维
2. `1-10` 校验通过
3. JSON/CSV 落盘仍成功

**Step 5: Commit**

```bash
git add prompts/review_expert_simulation.md review_pipeline/evaluation/expert_simulation.py tests/test_expert_simulation.py
git commit -m "feat: redesign expert simulation rubric"
```

### Task 3: 校正矩阵输出与聚合输入口径

**Files:**
- Modify: `review_pipeline/experiments/judge_matrix.py`
- Modify: `review_pipeline/experiments/expert_simulation_matrix.py`
- Modify: `review_pipeline/experiments/aggregation.py`
- Test: `tests/test_judge_matrix.py`
- Test: `tests/test_experiment_aggregation.py`

**Step 1: Write the failing tests**

新增或改写测试，确保：

1. judge 矩阵导出的 CSV 不再包含 `research_gap_quality`
2. `overall_mean` 会按新维度数自动计算
3. expert simulation 汇总表不再包含旧维度假设

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_judge_matrix tests.test_experiment_aggregation
```

Expected:

1. 旧行结构仍隐含旧维度集合
2. 相关断言与新协议不一致

**Step 3: Write minimal implementation**

实现要求：

1. 所有导出字段以 `DIMENSION_KEYS` / `EXPERT_DIMENSION_KEYS` 为唯一来源
2. 不在聚合层硬编码被删除的维度
3. 不修改 pairwise、ICC、audit summary 的统计方法

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_judge_matrix tests.test_experiment_aggregation
```

Expected:

1. judge 行结构与 expert 行结构都与新协议一致
2. 聚合脚本仍能输出 `condition_summary / pairwise_tests / judge_icc / audit_summary / expert_simulation_summary`

**Step 5: Commit**

```bash
git add review_pipeline/experiments/judge_matrix.py review_pipeline/experiments/expert_simulation_matrix.py review_pipeline/experiments/aggregation.py tests/test_judge_matrix.py tests/test_experiment_aggregation.py
git commit -m "fix: align experiment outputs with new rubrics"
```

### Task 4: 更新实验文档、结果模板与系统文档

**Files:**
- Modify: `docs/paper_jqxb/04_experiment_design.md`
- Modify: `docs/paper_jqxb/08_judge_rubric.md`
- Modify: `docs/paper_jqxb/09_result_table_templates.md`
- Modify: `docs/paper_jqxb/10_experiment_runbook.md`
- Modify: `README.md`
- Modify: `docs/architecture/current-system-architecture.md`

**Step 1: Write the failing checks**

Run:

```powershell
rg -n "研究空白提炼质量|1-5|1 到 5|1-5 分" docs/paper_jqxb README.md docs/architecture/current-system-architecture.md
```

Expected:

1. 仍能搜到旧维度
2. 仍能搜到旧分值范围

**Step 2: Write minimal implementation**

文档更新要求：

1. 主 judge 明确为 6 维、`1-10`
2. 专家角色模拟评价明确为 3 维、`1-10`
3. 运行手册明确指出旧评价结果作废，需要清理后重跑
4. README 与架构文档同步记录新 rubric 口径

**Step 3: Run checks to verify they pass**

Run:

```powershell
rg -n "研究空白提炼质量|1-5|1 到 5|1-5 分" docs/paper_jqxb README.md docs/architecture/current-system-architecture.md
rg -n "1-10|事实依据充分性|科研辅助价值|跨文献综合质量" docs/paper_jqxb README.md docs/architecture/current-system-architecture.md
```

Expected:

1. 旧表述已清掉
2. 新 rubric 口径已落地

**Step 4: Commit**

```bash
git add docs/paper_jqxb/04_experiment_design.md docs/paper_jqxb/08_judge_rubric.md docs/paper_jqxb/09_result_table_templates.md docs/paper_jqxb/10_experiment_runbook.md README.md docs/architecture/current-system-architecture.md
git commit -m "docs: update evaluation protocol to new rubric"
```

### Task 5: 清理旧评价结果并重新验证执行链路

**Files:**
- Verify: `runs/**/evaluation/*_absolute/`
- Verify: `runs/**/evaluation/*_expert_simulation/`
- Verify: `scripts/run_judge_matrix.py`
- Verify: `scripts/run_llm_expert_simulation.py`
- Verify: `scripts/aggregate_experiment_results.py`

**Step 1: 清理旧协议下的评价结果**

删除以下产物：

1. `runs/**/evaluation/*_absolute/`
2. `runs/**/evaluation/*_expert_simulation/`
3. `runs/judge_absolute_scores.csv`
4. `runs/judge_absolute_scores.json`
5. `runs/llm_expert_simulation_scores.csv`
6. `runs/llm_expert_simulation_scores.json`
7. `runs/aggregated/`

清理前必须再次确认目标路径都在仓库 `runs/` 目录内。

**Step 2: 运行定向自动化测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_review_absolute_judge tests.test_expert_simulation tests.test_judge_matrix tests.test_experiment_aggregation
```

Expected:

1. 全部通过
2. 无旧维度断言残留

**Step 3: 运行一轮 mock 验证**

Run:

```powershell
conda run -n mac_auto_review python scripts/run_judge_matrix.py --run-config configs/run.yaml --judge-profiles deepseek minimax glm --run-registry runs/experiment_run_registry.csv --experiment-root runs --mock
conda run -n mac_auto_review python scripts/run_llm_expert_simulation.py --run-config configs/run.yaml --judge-profiles deepseek minimax glm --judge-scores runs/judge_absolute_scores.csv --experiment-root runs --mock
conda run -n mac_auto_review python scripts/aggregate_experiment_results.py --experiment-root runs
```

Expected:

1. `judge_absolute_scores.csv` 能生成
2. `llm_expert_simulation_scores.csv` 能生成
3. `aggregated/experiment_summary.json` 能生成

**Step 4: Final commit**

```bash
git add .
git commit -m "feat: redesign judge rubrics and reset evaluation outputs"
```
