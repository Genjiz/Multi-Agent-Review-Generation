# Single-Agent Baseline Minimal Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 增加一条最小可运行的单智能体基线路径，支持 `SA-A` 与 `SA-H` 两个条件，能够基于现有 `papers.jsonl` 和 LLM 适配层生成最终综述 Markdown 与结构化 JSON 输出，而不改动当前多智能体主流程。

**Architecture:** 采用“独立 runner 模块 + 独立 prompt 文件 + 独立 CLI wrapper”的最小实现。复用现有 `load_run_config`、`.env` 加载、`llm.adapter` JSON 调用和 UTF-8 产物写入能力，但不接入 `review_pipeline/orchestrator.py`、`agent_contracts`、workbench task catalog 或 batch runner。这样能把单智能体基线清晰隔离为实验辅助路径，降低对主流程的回归风险。

**Tech Stack:** Python 3、`unittest`、现有 `review_pipeline.config`、`review_pipeline.llm.adapter`、`review_pipeline.artifacts`、PowerShell + `conda run -n mac_auto_review`.

---

## Scope

本计划只覆盖以下能力：

1. 读取 `run.yaml` 中的 `runtime.llm.*` 与 `input.*`
2. 加载 `papers.jsonl`
3. 生成 `SA-A` 与 `SA-H` 两个单智能体输入包
4. 单次调用模型输出单篇完整综述
5. 将结果落盘为 `input_payload.json`、`prompt.txt`、`output_raw.txt`、`output_parsed.json`、`review_final.md`
6. 提供一个 CLI 入口
7. 为上述能力补最小测试

明确不在本轮范围内：

1. 不接入 workbench UI / API
2. 不修改 `review_pipeline/orchestrator.py` 的多智能体执行链
3. 不新增 `agent_contracts/single_agent_*`
4. 不做 judge 自动评分脚本
5. 不做多 topic / 多 seed 批处理
6. 不做 schema 导出与 `agent-io-contracts.md` 导出

---

### Task 1: 固定单智能体输入输出合同并先写失败测试

**Files:**
- Create: `review_pipeline/single_agent_baseline.py`
- Test: `tests/test_single_agent_baseline.py`

**Step 1: 写失败测试，固定两个条件的输入包差异**

在 `tests/test_single_agent_baseline.py` 中新增测试，至少覆盖：

1. `build_single_agent_input(..., condition="SA-A")` 不包含 `author_highlights`
2. `build_single_agent_input(..., condition="SA-H")` 包含 `author_highlights`
3. 两个条件都固定 `required_sections = ["引言", "比较分析", "研究空白", "未来方向", "结论"]`
4. 两个条件都固定目标字数区间

示例测试骨架：

```python
def test_build_single_agent_input_omits_highlights_for_sa_a(self) -> None:
    payload = build_single_agent_input(
        topic_id="topic_001",
        topic_title="Test Topic",
        papers=_build_test_papers(),
        condition="SA-A",
    )
    self.assertNotIn("author_highlights", payload["papers"][0])


def test_build_single_agent_input_includes_highlights_for_sa_h(self) -> None:
    payload = build_single_agent_input(
        topic_id="topic_001",
        topic_title="Test Topic",
        papers=_build_test_papers(),
        condition="SA-H",
    )
    self.assertIn("author_highlights", payload["papers"][0])
```

**Step 2: 写失败测试，固定输出解析最小要求**

在同一个测试文件中新增用例，要求 `parse_single_agent_output(...)`：

1. 必须要求存在 `review_title`
2. 必须要求存在 `review_markdown`
3. 必须要求存在 5 个必需章节
4. 缺少任一关键字段时抛出错误

**Step 3: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_single_agent_baseline -v
```

Expected:

1. 失败，提示 `build_single_agent_input` / `parse_single_agent_output` 尚未实现。

**Step 4: 在 `review_pipeline/single_agent_baseline.py` 中写最小实现**

只实现以下函数：

1. `load_papers_jsonl(path: Path) -> list[dict[str, Any]]`
2. `build_single_agent_input(...) -> dict[str, Any]`
3. `parse_single_agent_output(payload: dict[str, Any]) -> dict[str, Any]`

实现策略：

1. 不抽公共 helper 到别处
2. 不改现有 `orchestrator.py` 私有函数
3. 只在该模块内最小重复 `JSONL` 读取和章节检查逻辑

**Step 5: 重新运行测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_single_agent_baseline -v
```

Expected:

1. 新增输入包与输出解析测试通过

---

### Task 2: 增加单智能体 runner 与独立 prompt 文件

**Files:**
- Modify: `review_pipeline/single_agent_baseline.py`
- Create: `prompts/single_agent_review.md`
- Test: `tests/test_single_agent_baseline.py`

**Step 1: 写失败测试，固定 runner 的落盘产物**

在 `tests/test_single_agent_baseline.py` 中新增用例，要求 `run_single_agent_baseline(...)` 成功后至少写出：

1. `input_payload.json`
2. `prompt.txt`
3. `output_raw.txt`
4. `output_parsed.json`
5. `review_final.md`

示例测试骨架：

```python
def test_run_single_agent_baseline_writes_expected_artifacts(self) -> None:
    result = run_single_agent_baseline(
        config_path=self.fixture.config_path,
        condition="SA-H",
        use_mock=True,
        run_dir_override=self.run_dir,
    )
    self.assertTrue((self.run_dir / "input_payload.json").exists())
    self.assertTrue((self.run_dir / "review_final.md").exists())
    self.assertIn("review_markdown", result)
```

**Step 2: 在 `prompts/single_agent_review.md` 中写正式 prompt 模板**

要求：

1. 只保留单智能体共用行为约束
2. 运行时由 Python 注入 `condition_label` 与输入包
3. 明确 JSON-only 输出
4. 明确引用格式为 `[@paper_id]`

**Step 3: 实现 `run_single_agent_baseline(...)`**

在 `review_pipeline/single_agent_baseline.py` 中增加：

1. 读取 `run.yaml`
2. 加载 `.env`
3. 读取 `papers.jsonl`
4. 根据 `condition` 构造 `SA-A` 或 `SA-H` 输入包
5. 读取 `prompts/single_agent_review.md`
6. 复用 `LLMRuntimeConfig`、`create_model`、`invoke_json`
7. 将 request / raw response 直接写到固定路径
8. 写出 `output_parsed.json` 和 `review_final.md`

实现边界：

1. `use_mock=True` 时可在模块内提供本地 mock responder，直接返回最小合法 JSON
2. 不复用 `build_agent_run_request`
3. 不写 `claim_citation`、`audit_summary` 等多智能体专属产物

**Step 4: 固定运行目录结构**

本轮最小目录建议如下：

```text
runs/single_agent/<run_id>/
  input_payload.json
  prompt.txt
  output_raw.txt
  output_parsed.json
  review_final.md
```

若 `run_dir_override` 传入，则优先使用 override 路径。

**Step 5: 跑测试确认通过**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_single_agent_baseline -v
```

Expected:

1. runner 测试通过
2. `review_final.md` 为 UTF-8 写入

---

### Task 3: 提供 CLI wrapper，不修改主包入口

**Files:**
- Create: `scripts/run_single_agent_baseline.py`
- Test: `tests/test_single_agent_baseline_cli.py`

**Step 1: 写失败测试，固定 CLI 参数**

在 `tests/test_single_agent_baseline_cli.py` 中新增用例，要求 wrapper 至少支持：

1. `--run-config`
2. `--condition`
3. `--mock`
4. `--run-dir`

并验证 wrapper 调用的是包内 `run_single_agent_baseline(...)`。

**Step 2: 实现 wrapper**

在 `scripts/run_single_agent_baseline.py` 中：

1. 解析 CLI 参数
2. 调用 `review_pipeline.single_agent_baseline.run_single_agent_baseline`
3. 打印最终 `review_final.md` 路径和 `output_parsed.json` 路径

说明：

1. 不修改 `review_pipeline/__main__.py`
2. 不把单智能体塞进现有 `python -m review_pipeline` 子命令

**Step 3: 跑测试确认通过**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_single_agent_baseline_cli -v
```

Expected:

1. CLI 测试通过

---

### Task 4: 增加一个 mock 冒烟测试，锁定 `SA-A` / `SA-H` 两个条件都能跑通

**Files:**
- Modify: `tests/test_single_agent_baseline.py`

**Step 1: 新增两个条件的 mock 冒烟用例**

要求：

1. `SA-A` 能成功写出最终稿
2. `SA-H` 能成功写出最终稿
3. 两个条件最终写出的 `input_payload.json` 在是否包含 `author_highlights` 上确实不同

**Step 2: 跑组合测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_single_agent_baseline tests.test_single_agent_baseline_cli -v
```

Expected:

1. 两个条件的 mock 路径都通过
2. 没有依赖真实 API

---

### Task 5: 只补最小文档，不提前接 UI / 实验编排

**Files:**
- Modify: `README.md`
- Modify: `docs/paper_jqxb/06_single_agent_baseline_spec.md`
- Modify: `docs/architecture/current-system-architecture.md`

**Step 1: 在 `README.md` 增加单智能体运行命令**

至少补：

```powershell
conda run -n mac_auto_review python scripts/run_single_agent_baseline.py --run-config configs/run.yaml --condition SA-A --mock
conda run -n mac_auto_review python scripts/run_single_agent_baseline.py --run-config configs/run.yaml --condition SA-H --mock
```

**Step 2: 在论文文档中把“待实现”改为“已实现的最小版本”**

更新：

1. [06_single_agent_baseline_spec.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/paper_jqxb/06_single_agent_baseline_spec.md)

至少说明：

1. 当前单智能体只支持 CLI 运行
2. 尚未接入 judge 自动化
3. 尚未接入 workbench

**Step 3: 更新当前架构文档**

在 [current-system-architecture.md](/C:/Users/10564/Desktop/Multi-Agent-Review-Generation/docs/architecture/current-system-architecture.md) 中补一小节，说明：

1. 当前仓库新增了独立单智能体基线入口
2. 它不属于主多智能体 orchestrator
3. 它的运行目录与主流程分开

**Step 4: 跑最终最小验证**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_single_agent_baseline tests.test_single_agent_baseline_cli -v
conda run -n mac_auto_review python scripts/run_single_agent_baseline.py --run-config configs/run.yaml --condition SA-A --mock
conda run -n mac_auto_review python scripts/run_single_agent_baseline.py --run-config configs/run.yaml --condition SA-H --mock
```

Expected:

1. 测试通过
2. 两个 mock 命令都能生成 UTF-8 编码的最终稿

---

## File Summary

**Create:**

1. `review_pipeline/single_agent_baseline.py`
2. `prompts/single_agent_review.md`
3. `scripts/run_single_agent_baseline.py`
4. `tests/test_single_agent_baseline.py`
5. `tests/test_single_agent_baseline_cli.py`

**Modify (after implementation lands):**

1. `README.md`
2. `docs/paper_jqxb/06_single_agent_baseline_spec.md`
3. `docs/architecture/current-system-architecture.md`

## Lowest-Risk Execution Order

1. 先做 `Task 1`，锁定输入输出合同
2. 再做 `Task 2`，打通 runner
3. 再做 `Task 3`，加 CLI
4. 再做 `Task 4`，补两条件冒烟
5. 最后做 `Task 5`，补文档

## Success Criteria

满足以下条件即可视为“最小单智能体基线代码版本完成”：

1. `SA-A` 与 `SA-H` 都有独立 CLI 运行入口
2. 两个条件都能在 mock 模式下生成最终综述
3. 结果目录能稳定写出 `input_payload.json` 与 `review_final.md`
4. 单元测试锁定输入差异、输出结构和 CLI 参数
5. 主多智能体流水线未被改动
