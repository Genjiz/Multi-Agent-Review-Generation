# 情报学报多模型实验与评价体系升级 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 为当前自动综述研究补齐三模型生成、三模型主 judge、抽样 `LLM 专家角色模拟评价`、统计聚合与论文回填所需的配置层、批处理脚本、聚合脚本和文稿更新。

**Architecture:** 保持现有“单次 runner 负责跑一次、批处理脚本负责矩阵调度、聚合脚本负责统计与抽样”的分层。模型差异通过 `.env + llm profile` 统一解析；多智能体、单智能体和 judge 入口全部复用现有执行链路，只增加必要的运行时覆盖与实验登记表。

**Tech Stack:** Python 3、现有 `review_pipeline` 包层、PowerShell CLI、`pytest`、现有 JSON/CSV 工件格式、Markdown 论文草稿。

---

### Task 1: 引入 `.env` 驱动的 llm profile 解析层

**Files:**
- Create: `review_pipeline/llm/profiles.py`
- Modify: `review_pipeline/config.py`
- Modify: `review_pipeline/orchestrator.py`
- Modify: `review_pipeline/single_agent_baseline.py`
- Modify: `review_pipeline/evaluation/absolute_judge.py`
- Test: `tests/test_llm_profiles.py`
- Test: `tests/test_pipeline_run_config.py`
- Test: `tests/test_review_absolute_judge.py`

**Step 1: Write the failing tests**

```python
def test_resolve_deepseek_profile_from_env(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_MODEL", "deepseek-reasoner")
    monkeypatch.setenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dummy")
    resolved = resolve_llm_profile("deepseek")
    assert resolved["model"] == "deepseek-reasoner"
    assert resolved["base_url"] == "https://api.deepseek.com"
    assert resolved["api_key_env"] == "DEEPSEEK_API_KEY"


def test_run_config_accepts_llm_profile_without_inline_model(tmp_path):
    config_path = tmp_path / "run.yaml"
    config_path.write_text(
        "version: 2\nruntime:\n  llm:\n    adapter: langchain_openai.ChatOpenAI\n    profile: deepseek\n",
        encoding="utf-8",
    )
    resolved = load_run_config(config_path)
    assert resolved["runtime"]["llm"]["profile"] == "deepseek"
```

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m pytest tests/test_llm_profiles.py tests/test_pipeline_run_config.py tests/test_review_absolute_judge.py -v
```

Expected:

1. 缺少 `resolve_llm_profile`
2. `load_run_config` 仍要求 `model/base_url/api_key_env`
3. `absolute_judge` 仍写死 `deepseek_absolute`

**Step 3: Write minimal implementation**

```python
PROFILE_ENV_MAP = {
    "deepseek": ("DEEPSEEK_MODEL", "DEEPSEEK_BASE_URL", "DEEPSEEK_API_KEY"),
    "minimax": ("MINIMAX_MODEL", "MINIMAX_BASE_URL", "MINIMAX_API_KEY"),
    "glm": ("GLM_MODEL", "GLM_BASE_URL", "GLM_API_KEY"),
}


def resolve_llm_profile(profile: str) -> dict[str, str]:
    model_env, base_url_env, api_key_env = PROFILE_ENV_MAP[profile]
    return {
        "profile": profile,
        "model": os.environ[model_env],
        "base_url": os.environ[base_url_env],
        "api_key_env": api_key_env,
    }
```

实现要求：

1. `runtime.llm.profile` 成为正式字段。
2. 如果配置里仍提供 `model/base_url/api_key_env`，保留 legacy 回退。
3. 多智能体、单智能体、judge 三条链路统一走同一解析函数。
4. 所有文本读取与写入保持 `utf-8`。

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m pytest tests/test_llm_profiles.py tests/test_pipeline_run_config.py tests/test_review_absolute_judge.py -v
```

Expected:

1. `deepseek/minimax/glm` profile 都可解析
2. 旧配置仍可运行
3. judge 输出目录不再强绑定 DeepSeek 命名

**Step 5: Commit**

```bash
git add review_pipeline/llm/profiles.py review_pipeline/config.py review_pipeline/orchestrator.py review_pipeline/single_agent_baseline.py review_pipeline/evaluation/absolute_judge.py tests/test_llm_profiles.py tests/test_pipeline_run_config.py tests/test_review_absolute_judge.py
git commit -m "feat: add env-driven llm profiles"
```

### Task 2: 为单次 runner 增加运行时 profile 与 run_id 覆盖

**Files:**
- Modify: `review_pipeline/orchestrator.py`
- Modify: `review_pipeline/single_agent_baseline.py`
- Modify: `review_pipeline/evaluation/absolute_judge.py`
- Modify: `scripts/run_pipeline.py`
- Modify: `scripts/run_single_agent_baseline.py`
- Modify: `scripts/run_review_absolute_judge.py`
- Test: `tests/test_run_pipeline_mock.py`
- Test: `tests/test_single_agent_baseline_cli.py`
- Test: `tests/test_review_absolute_judge.py`

**Step 1: Write the failing tests**

```python
def test_orchestrator_accepts_llm_profile_and_run_id_override(tmp_path):
    result = main([
        "--run-config", str(tmp_path / "run.yaml"),
        "--llm-profile", "glm",
        "--run-id", "exp__glm__ma-a__run01",
        "--mock",
    ])
    assert "exp__glm__ma-a__run01" in str(result["run_dir"])


def test_single_agent_cli_accepts_topic_title_override(tmp_path):
    result = main([
        "--run-config", str(tmp_path / "run.yaml"),
        "--representation", "r1",
        "--llm-profile", "minimax",
        "--run-id", "exp__minimax__sa-h__run02",
        "--topic-title", "自然语言处理关键任务与方法研究",
        "--mock",
    ])
    assert result["review_title"]
```

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m pytest tests/test_run_pipeline_mock.py tests/test_single_agent_baseline_cli.py tests/test_review_absolute_judge.py -v
```

Expected:

1. CLI 尚无 `--llm-profile`
2. CLI 尚无 `--run-id`
3. judge 尚无独立 profile 覆盖

**Step 3: Write minimal implementation**

```python
parser.add_argument("--llm-profile", default=None)
parser.add_argument("--run-id", default=None)
```

实现要求：

1. 运行时覆盖只影响当前执行，不回写原始 `run.yaml`。
2. `run_id` 覆盖要同时进入 run 目录命名和 manifest。
3. judge 的输出目录命名应包含 judge profile，避免三类 judge 互相覆盖。

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m pytest tests/test_run_pipeline_mock.py tests/test_single_agent_baseline_cli.py tests/test_review_absolute_judge.py -v
```

Expected:

1. 三条单次 runner 都支持 profile 覆盖
2. mock 模式下 run_id 落盘正确
3. judge 输出目录按 profile 隔离

**Step 5: Commit**

```bash
git add review_pipeline/orchestrator.py review_pipeline/single_agent_baseline.py review_pipeline/evaluation/absolute_judge.py scripts/run_pipeline.py scripts/run_single_agent_baseline.py scripts/run_review_absolute_judge.py tests/test_run_pipeline_mock.py tests/test_single_agent_baseline_cli.py tests/test_review_absolute_judge.py
git commit -m "feat: add runtime llm profile overrides"
```

### Task 3: 新增生成实验矩阵调度层

**Files:**
- Create: `review_pipeline/experiments/__init__.py`
- Create: `review_pipeline/experiments/generation_matrix.py`
- Create: `scripts/run_generation_matrix.py`
- Test: `tests/test_generation_matrix.py`

**Step 1: Write the failing tests**

```python
def test_generation_matrix_builds_36_jobs():
    jobs = build_generation_jobs(
        generator_profiles=["deepseek", "minimax", "glm"],
        repeats=3,
        topic_title="自然语言处理关键任务与方法研究",
    )
    assert len(jobs) == 36
    assert {job["condition_id"] for job in jobs} == {"SA-A", "SA-H", "MA-A", "MA-H"}


def test_generation_matrix_assigns_stable_run_ids():
    job = build_generation_jobs(["deepseek"], repeats=1, topic_title="X")[0]
    assert "__run01" in job["run_id"]
```

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m pytest tests/test_generation_matrix.py -v
```

Expected:

1. 无 `generation_matrix` 模块
2. 无批处理 job 构造逻辑

**Step 3: Write minimal implementation**

```python
CONDITIONS = [
    {"condition_id": "SA-A", "architecture": "single_agent", "representation": "none"},
    {"condition_id": "SA-H", "architecture": "single_agent", "representation": "r1"},
    {"condition_id": "MA-A", "architecture": "multi_agent", "representation": "none", "injection_mode": "none"},
    {"condition_id": "MA-H", "architecture": "multi_agent", "representation": "r1", "injection_mode": "all_highlight_consumers"},
]
```

实现要求：

1. 生成层只负责构建 job 和顺序调度。
2. 多智能体调用现有 orchestrator，单智能体调用现有 baseline runner。
3. 每次运行后写入统一 `experiment_run_registry.csv`。
4. 所有路径与输出记录必须是稳定、可重放的。

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m pytest tests/test_generation_matrix.py tests/test_run_pipeline_mock.py tests/test_single_agent_baseline.py -v
```

Expected:

1. 36 个 job 构造正确
2. `SA-*` 和 `MA-*` 的调用分流正确
3. `run_id`、`topic_title`、`generator_profile` 都写入登记表

**Step 5: Commit**

```bash
git add review_pipeline/experiments/__init__.py review_pipeline/experiments/generation_matrix.py scripts/run_generation_matrix.py tests/test_generation_matrix.py
git commit -m "feat: add generation matrix runner"
```

### Task 4: 新增主 judge 矩阵与 LLM 专家角色模拟评价调度层

**Files:**
- Create: `review_pipeline/evaluation/expert_simulation.py`
- Create: `review_pipeline/experiments/judge_matrix.py`
- Create: `review_pipeline/experiments/expert_simulation_matrix.py`
- Create: `scripts/run_judge_matrix.py`
- Create: `scripts/run_llm_expert_simulation.py`
- Create: `prompts/review_expert_simulation.md`
- Test: `tests/test_judge_matrix.py`
- Test: `tests/test_expert_simulation.py`

**Step 1: Write the failing tests**

```python
def test_judge_matrix_builds_108_jobs():
    jobs = build_judge_jobs(candidate_rows=make_candidate_rows(36), judge_profiles=["deepseek", "minimax", "glm"])
    assert len(jobs) == 108


def test_select_median_candidate_per_generator_condition():
    selected = select_representative_candidates(make_three_runs_per_layer())
    assert len(selected) == 12
    assert all(row["selection_reason"] == "median_overall" for row in selected)


def test_expert_simulation_parses_four_dimensions():
    payload = parse_expert_simulation_output(mock_payload())
    assert set(payload["scores"].keys()) == {
        "cross_paper_synthesis",
        "research_gap_quality",
        "grounding",
        "scholarly_support_value",
    }
```

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m pytest tests/test_judge_matrix.py tests/test_expert_simulation.py -v
```

Expected:

1. 无 `expert_simulation` 模块
2. 无“按层取总分居中样本”逻辑
3. 无专家角色模拟 prompt 与 JSON 解析

**Step 3: Write minimal implementation**

```python
def select_representative_candidates(rows):
    grouped = group_by(rows, keys=["generator_profile", "condition_id"])
    return [sorted(items, key=lambda item: item["overall_mean"])[len(items) // 2] for items in grouped.values()]
```

实现要求：

1. 主 judge 与专家角色模拟评价的 prompt 分离。
2. 专家角色模拟评价输出单独落盘为 `llm_expert_simulation_scores.csv/json`。
3. 不允许把该模块输出命名为 `human_review` 或 `expert_blind_review`。
4. 选择样本时必须使用主评价总分居中，而不是最高分。

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m pytest tests/test_judge_matrix.py tests/test_expert_simulation.py tests/test_review_absolute_judge.py -v
```

Expected:

1. 主 judge 任务数为 108
2. 每层抽出 1 篇居中样本，共 12 篇
3. 专家角色模拟评价输出格式稳定

**Step 5: Commit**

```bash
git add review_pipeline/evaluation/expert_simulation.py review_pipeline/experiments/judge_matrix.py review_pipeline/experiments/expert_simulation_matrix.py scripts/run_judge_matrix.py scripts/run_llm_expert_simulation.py prompts/review_expert_simulation.md tests/test_judge_matrix.py tests/test_expert_simulation.py
git commit -m "feat: add judge matrix and llm expert simulation"
```

### Task 5: 新增实验聚合与统计脚本

**Files:**
- Create: `review_pipeline/experiments/aggregation.py`
- Create: `scripts/aggregate_experiment_results.py`
- Test: `tests/test_experiment_aggregation.py`

**Step 1: Write the failing tests**

```python
def test_aggregate_outputs_condition_level_summary(tmp_path):
    summary = aggregate_experiment_results(
        run_registry=tmp_path / "experiment_run_registry.csv",
        judge_scores=tmp_path / "judge_absolute_scores.csv",
        expert_scores=tmp_path / "llm_expert_simulation_scores.csv",
    )
    assert "condition_summary" in summary
    assert "pairwise_tests" in summary
    assert "judge_icc" in summary


def test_pairwise_selection_keeps_mah_vs_maa():
    stats = compute_pairwise_tests(make_summary_rows())
    assert ("MA-H", "MA-A") in {(row["condition_a"], row["condition_b"]) for row in stats}
```

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m pytest tests/test_experiment_aggregation.py -v
```

Expected:

1. 无聚合模块
2. 无条件级 summary
3. 无 pairwise/ICC 结果结构

**Step 3: Write minimal implementation**

```python
summary = {
    "condition_summary": ...,
    "pairwise_tests": ...,
    "judge_icc": ...,
    "judge_stability": ...,
    "audit_summary": ...,
    "expert_simulation_summary": ...,
}
```

实现要求：

1. 输出 `experiment_summary.json`。
2. 输出论文可直接消费的 `paper_tables/*.csv`。
3. 主评价的 descriptive stats、pairwise tests、ICC、judge stability 统一在此阶段产出。
4. 审计指标单独汇总，不与 judge 分数混算。
5. 所有统计结果附带样本量、方法名与必要的说明字段，避免后续正文失去来源。

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m pytest tests/test_experiment_aggregation.py tests/test_judge_matrix.py -v
```

Expected:

1. 聚合脚本能输出条件级 summary
2. 能生成 `MA-H vs MA-A`、`SA-H vs SA-A` 等关键对比
3. 能区分主 judge、审计指标和专家角色模拟评价

**Step 5: Commit**

```bash
git add review_pipeline/experiments/aggregation.py scripts/aggregate_experiment_results.py tests/test_experiment_aggregation.py
git commit -m "feat: add experiment aggregation and statistics"
```

### Task 6: 更新论文草稿、实验文档与项目文档

**Files:**
- Modify: `docs/paper_jqxb/03_manuscript_draft.md`
- Modify: `docs/paper_jqxb/04_experiment_design.md`
- Modify: `docs/paper_jqxb/08_judge_rubric.md`
- Modify: `docs/paper_jqxb/09_result_table_templates.md`
- Modify: `docs/paper_jqxb/10_experiment_runbook.md`
- Modify: `README.md`
- Modify: `docs/architecture/current-system-architecture.md`

**Step 1: Write the failing tests or checks**

这里以文档一致性检查替代单元测试。先明确需要失败的检查点：

1. 仍出现 `topic_001` 作为论文正文主题表述
2. 仍把模拟专家评价写成人类评价
3. 仍把 judge 体系写成单一 DeepSeek
4. README 和架构文档未记录 profile 机制与矩阵脚本

**Step 2: Run checks to verify they fail**

Run:

```powershell
rg -n "topic_001|人工盲评|DeepSeek judge|单次运行|单主题" docs/paper_jqxb README.md docs/architecture/current-system-architecture.md
```

Expected:

1. 能搜到旧表述
2. 结果章节仍是开发级叙述

**Step 3: Write minimal implementation**

文稿必须完成以下改写：

1. 主题从 `topic_001` 改为“自然语言处理关键任务与方法研究主题下的 50 篇论文”。
2. 结果章节重组为“主评价结果 / 审计指标 / LLM 专家角色模拟评价 / 案例分析”。
3. 方法节补入研究亮点注入机制与关键 prompt 示例说明。
4. 摘要、结论与图表模板同步改成三模型正式实验口径。
5. README 与架构文档说明新增 profile 机制和批量脚本入口。

**Step 4: Run checks to verify they pass**

Run:

```powershell
rg -n "LLM 专家角色模拟评价|自然语言处理关键任务与方法研究|DeepSeek / MiniMax / GLM|36 篇综述" docs/paper_jqxb README.md docs/architecture/current-system-architecture.md
```

Expected:

1. 主文稿与实验文档统一采用新口径
2. README 与架构文档已反映新脚本和新配置
3. 不再出现把模拟评价误写成人工专家的表述

**Step 5: Commit**

```bash
git add docs/paper_jqxb/03_manuscript_draft.md docs/paper_jqxb/04_experiment_design.md docs/paper_jqxb/08_judge_rubric.md docs/paper_jqxb/09_result_table_templates.md docs/paper_jqxb/10_experiment_runbook.md README.md docs/architecture/current-system-architecture.md
git commit -m "docs: update manuscript and experiment docs for multi-model evaluation"
```

### Task 7: 全量验证与实验演练

**Files:**
- Verify: `scripts/run_generation_matrix.py`
- Verify: `scripts/run_judge_matrix.py`
- Verify: `scripts/run_llm_expert_simulation.py`
- Verify: `scripts/aggregate_experiment_results.py`

**Step 1: Run mock end-to-end**

Run:

```powershell
conda run -n mac_auto_review python scripts/run_generation_matrix.py --run-config configs/run.yaml --generator-profiles deepseek minimax glm --repeats 3 --topic-title "自然语言处理关键任务与方法研究" --mock
conda run -n mac_auto_review python scripts/run_judge_matrix.py --run-config configs/run.yaml --judge-profiles deepseek minimax glm
conda run -n mac_auto_review python scripts/run_llm_expert_simulation.py --run-config configs/run.yaml --judge-profiles deepseek minimax glm
conda run -n mac_auto_review python scripts/aggregate_experiment_results.py --experiment-root runs
```

Expected:

1. 生成 `36` 条运行记录
2. 生成 `108` 条主评价记录
3. 生成 `36` 条专家角色模拟评价记录
4. 生成 `experiment_summary.json` 和 `paper_tables/*.csv`

**Step 2: Run targeted automated tests**

Run:

```powershell
conda run -n mac_auto_review python -m pytest tests/test_llm_profiles.py tests/test_generation_matrix.py tests/test_judge_matrix.py tests/test_expert_simulation.py tests/test_experiment_aggregation.py tests/test_review_absolute_judge.py tests/test_run_pipeline_mock.py tests/test_single_agent_baseline_cli.py -v
```

Expected:

1. 全部通过
2. 无编码报错
3. 无路径覆盖错误

**Step 3: Final commit**

```bash
git add .
git commit -m "feat: upgrade jqxb experiment pipeline for multi-model evaluation"
```
