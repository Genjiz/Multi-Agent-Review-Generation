# Section Writer Claim Trace Boundary Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 收口 `section_writer` 的输入输出边界，让它只负责单章节写作与章节 claim trace 回填，并为 `claim_citation` 的初始构建前移到 `comparator` 提供兼容迁移路径。

**Architecture:** 先通过测试固定章节级 I/O 合同与 runtime 适配层，再把 `section_writer` 从“阶段级聚合输出”迁移到“单章节输出 + runtime 聚合”。第一阶段允许 runtime 从现有 `section_matrix.claim_bank + evidence_bank` 临时组装 `section_claim_seed`；第二阶段再把初始 claim seed 正式前移到 comparator。

**Tech Stack:** Python 3 in `mac_auto_review`, `unittest`, `review_pipeline/agent_contracts/*`, `review_pipeline/agents/section_writer.py`, `review_pipeline/agents/comparator.py`, `review_pipeline/contracts.py`, prompts in `prompts/`, dated docs in `docs/plans/`, exported docs in `docs/architecture/`.

---

### Task 1: 固定 `section_writer` 的章节级合同真值

**Files:**
- Modify: `review_pipeline/agent_contracts/section_writer.py`
- Modify: `tests/test_agent_contracts_section_writer.py`
- Modify: `tests/test_agent_contract_schema_export.py`

**Step 1: 写失败测试，固定章节级输入输出结构**

新增或扩展测试，要求：

1. `SectionWriterInput` 或新的章节级输入模型不再要求整份 `PlannerOutput`
2. 输入改为显式 `section_task / section_matrix / section_claim_seed`
3. 单次输出改为 `section_draft + section_claim_trace`
4. 阶段级聚合对象与章节级模型显式分层

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_section_writer tests.test_agent_contract_schema_export -v
```

Expected: FAIL，因为当前合同仍然是 `planner_outline + comparison_matrix -> section_drafts + claim_citation`。

**Step 3: 最小实现章节级合同**

实现内容：

1. 在 `review_pipeline/agent_contracts/section_writer.py` 中新增章节任务模型
2. 新增章节级 claim seed / claim trace 模型
3. 将单次调用输出收口为单章节对象
4. 保留阶段级聚合对象用于 runtime 落盘兼容

**Step 4: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_section_writer tests.test_agent_contract_schema_export -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/agent_contracts/section_writer.py tests/test_agent_contracts_section_writer.py tests/test_agent_contract_schema_export.py
git commit -m "refactor: add section-scoped writer contracts"
```

---

### Task 2: 新增章节视图 builder 与 seed 兼容适配层

**Files:**
- Modify: `review_pipeline/contracts.py`
- Modify: `review_pipeline/agents/section_writer.py`
- Modify: `tests/test_agent_section_writer_runtime.py`
- Modify: `tests/test_pipeline_contracts.py`

**Step 1: 写失败测试，固定 runtime 章节视图语义**

新增或扩展测试，要求：

1. runtime 能从 `planner_outline` 构造 `section_task`
2. runtime 能从 `comparison_matrix.section_matrices` 提取单个 `section_matrix`
3. 在 comparator 尚未正式产出初始 claim seed 时，runtime 能从 `claim_bank + evidence_bank` 临时组装 `section_claim_seed`
4. 模型可见 payload 不再出现整份 `planner_outline` 与整份 `comparison_matrix`

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_section_writer_runtime tests.test_pipeline_contracts -v
```

Expected: FAIL，因为当前 runtime 仍向模型暴露阶段级命名对象。

**Step 3: 最小实现章节视图 builder**

实现内容：

1. 在 `review_pipeline/contracts.py` 中新增章节级视图构建 helper
2. 从 `planner_outline` 提取 `section_task`
3. 从 `comparison_matrix` 提取当前 `section_matrix`
4. 临时从 `section_matrix.claim_bank + evidence_bank` 构造 `section_claim_seed`

**Step 4: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_section_writer_runtime tests.test_pipeline_contracts -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/contracts.py review_pipeline/agents/section_writer.py tests/test_agent_section_writer_runtime.py tests/test_pipeline_contracts.py
git commit -m "refactor: build section-scoped writer runtime views"
```

---

### Task 3: 迁移 `section_writer` prompt 与单章节执行逻辑

**Files:**
- Modify: `prompts/section_writer.md`
- Modify: `review_pipeline/agents/section_writer.py`
- Modify: `tests/test_agent_section_writer_runtime.py`
- Modify: `tests/test_prompt_highlight_policy.py`

**Step 1: 写失败测试，固定 prompt 与输出语义**

新增或扩展测试，要求：

1. prompt 明确输入是 `section_task / section_matrix / section_claim_seed`
2. prompt 明确输出是 `section_draft + section_claim_trace`
3. prompt 不再要求模型直接产出阶段级 `claim_citation`
4. future grounding repair 规则改为针对当前章节 trace 的局部修复

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_section_writer_runtime tests.test_prompt_highlight_policy -v
```

Expected: FAIL，因为当前 prompt 仍按旧合同描述输入输出。

**Step 3: 最小实现 prompt 与执行逻辑迁移**

实现内容：

1. 更新 `prompts/section_writer.md`
2. 调整 `run_section_writer_agent` 的单章节 payload 结构
3. 将 future repair 输入改为 `previous_section_output`
4. 保留章节级输出的规范化与校验

**Step 4: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_section_writer_runtime tests.test_prompt_highlight_policy -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add prompts/section_writer.md review_pipeline/agents/section_writer.py tests/test_agent_section_writer_runtime.py tests/test_prompt_highlight_policy.py
git commit -m "refactor: switch section writer to section claim trace outputs"
```

---

### Task 4: 聚合章节 trace 为最终 `claim_citation`

**Files:**
- Modify: `review_pipeline/agents/section_writer.py`
- Modify: `review_pipeline/validation/claim_citation.py`
- Modify: `tests/test_agent_section_writer_runtime.py`
- Modify: `tests/test_run_pipeline_mock.py`

**Step 1: 写失败测试，固定聚合语义**

新增或扩展测试，要求：

1. runtime 能把多个 `section_claim_trace` 聚合成最终全局 `claim_citation`
2. 聚合后的全局对象继续满足现有 validator 约束
3. 下游 `intro_conclusion_writer / auditor` 继续消费最终全局 `claim_citation`
4. 单章节输出不会被直接误当成最终 `claim_citation`

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_section_writer_runtime tests.test_run_pipeline_mock -v
```

Expected: FAIL，因为当前实现仍默认单次模型输出直接携带阶段级 `claim_citation`。

**Step 3: 最小实现聚合层**

实现内容：

1. 修改 `run_section_writer_agent` 的聚合逻辑
2. 把所有章节 trace 合并为最终 `claim_citation`
3. 对聚合后的全局对象继续执行 schema 校验
4. 保持落盘文件路径与下游读取方式兼容

**Step 4: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_section_writer_runtime tests.test_run_pipeline_mock -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/agents/section_writer.py review_pipeline/validation/claim_citation.py tests/test_agent_section_writer_runtime.py tests/test_run_pipeline_mock.py
git commit -m "refactor: aggregate section traces into final claim citation"
```

---

### Task 5: 正式把初始 claim seed 前移到 comparator

**Files:**
- Modify: `review_pipeline/agent_contracts/comparator.py`
- Modify: `review_pipeline/agents/comparator.py`
- Modify: `review_pipeline/agents/section_writer.py`
- Modify: `tests/test_agent_contracts_comparator.py`
- Modify: `tests/test_agent_comparator_runtime.py`
- Modify: `tests/test_agent_section_writer_runtime.py`

**Step 1: 写失败测试，固定 comparator 新职责**

新增或扩展测试，要求：

1. comparator 显式产出章节级初始 claim seed 集合
2. `section_writer` 不再依赖 runtime 从 `claim_bank` 临时拼 seed
3. 初始 seed 能保留章节归属与基础证据映射
4. 兼容层在比较阶段升级后可以被删除或降级

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_comparator tests.test_agent_comparator_runtime tests.test_agent_section_writer_runtime -v
```

Expected: FAIL，因为当前 comparator 还没有独立的 seed 输出。

**Step 3: 最小实现 comparator seed 输出**

实现内容：

1. 为 comparator 合同增加初始 claim seed 输出字段
2. 在 comparator runtime 中生成并落盘该字段
3. 让 `section_writer` 优先读取 comparator 显式 seed
4. 保留短期兼容逻辑，确保旧运行目录仍可重放

**Step 4: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_comparator tests.test_agent_comparator_runtime tests.test_agent_section_writer_runtime -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/agent_contracts/comparator.py review_pipeline/agents/comparator.py review_pipeline/agents/section_writer.py tests/test_agent_contracts_comparator.py tests/test_agent_comparator_runtime.py tests/test_agent_section_writer_runtime.py
git commit -m "feat: move initial claim seeds into comparator"
```

---

### Task 6: 收口导出文档、目标规范与说明文档

**Files:**
- Modify: `review_pipeline/agent_contracts/doc_export.py`
- Modify: `review_pipeline/agent_contracts/schema_export.py`
- Modify: `docs/architecture/agent-io-contracts.md`
- Modify: `docs/architecture/current-system-architecture.md`
- Modify: `docs/plans/07-target-multi-agent-implementation-spec.md`
- Modify: `README.md`
- Modify: `tests/test_agent_contract_doc_export.py`
- Modify: `tests/test_agent_contract_schema_export.py`

**Step 1: 写失败测试，固定导出文档真值**

新增或扩展测试，要求：

1. `agent-io-contracts.md` 能正确反映 `section_writer` 的章节级 I/O
2. schema 导出能区分章节级合同与最终聚合对象
3. 目标规范与当前实现文档的表述与新职责边界一致

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contract_doc_export tests.test_agent_contract_schema_export -v
```

Expected: FAIL，因为当前导出与文档仍描述旧的 `section_writer` 阶段级输入输出。

**Step 3: 最小实现文档收口**

实现内容：

1. 更新导出逻辑与快照
2. 重新导出 `docs/architecture/agent-io-contracts.md`
3. 更新 `docs/architecture/current-system-architecture.md`
4. 评估并更新 `docs/plans/07-target-multi-agent-implementation-spec.md`
5. 评估并更新 `README.md`

**Step 4: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contract_doc_export tests.test_agent_contract_schema_export -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/agent_contracts/doc_export.py review_pipeline/agent_contracts/schema_export.py docs/architecture/agent-io-contracts.md docs/architecture/current-system-architecture.md docs/plans/07-target-multi-agent-implementation-spec.md README.md tests/test_agent_contract_doc_export.py tests/test_agent_contract_schema_export.py
git commit -m "docs: align section writer claim trace contracts"
```

---

### Task 7: 完整回归与真实运行核对

**Files:**
- Verify only: `review_pipeline/agents/comparator.py`
- Verify only: `review_pipeline/agents/section_writer.py`
- Verify only: `review_pipeline/orchestrator.py`
- Verify only: `docs/architecture/current-system-architecture.md`

**Step 1: 跑完整回归**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_comparator tests.test_agent_contracts_section_writer tests.test_agent_comparator_runtime tests.test_agent_section_writer_runtime tests.test_run_pipeline_mock tests.test_agent_contract_doc_export tests.test_agent_contract_schema_export tests.test_pipeline_contracts tests.test_prompt_highlight_policy -v
```

Expected: PASS

**Step 2: 视情况跑一次真实 run**

Run:

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/run.yaml
```

重点检查：

1. `section_writer` request 已切换为章节级对象
2. comparator 已显式产出初始 claim seed
3. `section_writer` 单章输出为 `section_draft + section_claim_trace`
4. 最终全局 `claim_citation` 仍能被下游正常消费与校验

**Step 3: 最终 Commit**

```powershell
git add review_pipeline/agent_contracts/comparator.py review_pipeline/agent_contracts/section_writer.py review_pipeline/agents/comparator.py review_pipeline/agents/section_writer.py review_pipeline/contracts.py review_pipeline/validation/claim_citation.py review_pipeline/agent_contracts/doc_export.py review_pipeline/agent_contracts/schema_export.py prompts/section_writer.md docs/architecture/agent-io-contracts.md docs/architecture/current-system-architecture.md docs/plans/07-target-multi-agent-implementation-spec.md README.md tests/test_agent_contracts_comparator.py tests/test_agent_contracts_section_writer.py tests/test_agent_comparator_runtime.py tests/test_agent_section_writer_runtime.py tests/test_run_pipeline_mock.py tests/test_pipeline_contracts.py tests/test_prompt_highlight_policy.py tests/test_agent_contract_doc_export.py tests/test_agent_contract_schema_export.py
git commit -m "refactor: scope section writer around claim trace backfill"
```

---

Plan complete and saved to `docs/plans/2026-04-16-section-writer-claim-trace-boundary-implementation-plan.md`. Two execution options:

**1. Subagent-Driven (this session)** - I dispatch fresh subagent per task, review between tasks, fast iteration

**2. Parallel Session (separate)** - Open new session with executing-plans, batch execution with checkpoints

**Which approach?**
