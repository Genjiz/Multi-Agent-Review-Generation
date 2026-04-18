# Comparator Section-Scoped Boundary Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 收口 comparator 的输入边界，移除过时输入字段，并把输出从扁平全局比较矩阵改为“全局一次运行、分章节组织”的比较矩阵。

**Architecture:** 先通过测试固定 comparator 的新合同与 prompt 语义，再分三层落地：输入边界收口、section-scoped output 合同与 runtime 归一化、section_writer 消费链迁移。过程中保留 persisted artifact 的追踪能力，但让模型可见层与下游消费层都对齐新的章节比较包语义。

**Tech Stack:** Python 3 in `mac_auto_review`, `unittest`, `review_pipeline/agent_contracts/*`, `review_pipeline/agents/comparator.py`, `review_pipeline/agents/section_writer.py`, contract/schema/doc export helpers, dated docs in `docs/plans/`, architecture docs in `docs/architecture/`.

---

### Task 1: 固定 comparator 输入边界真值

**Files:**
- Modify: `review_pipeline/agent_contracts/comparator.py`
- Modify: `prompts/comparator.md`
- Modify: `tests/test_agent_contracts_comparator.py`
- Modify: `tests/test_agent_comparator_runtime.py`
- Modify: `tests/test_prompt_highlight_policy.py`

**Step 1: 写失败测试，固定输入边界收口规则**

新增或扩展测试，要求：

1. `ComparatorInput` 不再包含 `claim_bank_seed`
2. comparator prompt 不再使用含混的“论文证据”总称
3. comparator prompt 明确 `papers` 与 `highlight_payload` 的边界
4. comparator runtime 请求中继续保证 `papers` 不含 `author_highlights / auto_highlights`

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_comparator tests.test_agent_comparator_runtime tests.test_prompt_highlight_policy -v
```

Expected: FAIL，因为当前合同、prompt 与测试快照仍保留 `claim_bank_seed` 或旧语义表述。

**Step 3: 最小实现输入边界收口**

实现内容：

1. 从 `ComparatorInput` 删除 `claim_bank_seed`
2. 更新 `prompts/comparator.md`，用显式字段语义替代“论文证据”表述
3. 保持 comparator 只消费 `topic_id / planner_outline / papers / optional highlight_payload`

**Step 4: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_comparator tests.test_agent_comparator_runtime tests.test_prompt_highlight_policy -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/agent_contracts/comparator.py prompts/comparator.md tests/test_agent_contracts_comparator.py tests/test_agent_comparator_runtime.py tests/test_prompt_highlight_policy.py
git commit -m "refactor: remove stale comparator input fields"
```

---

### Task 2: 引入分章节 comparator 输出合同与兼容归一化

**Files:**
- Modify: `review_pipeline/agent_contracts/comparator.py`
- Modify: `review_pipeline/agents/comparator.py`
- Modify: `review_pipeline/contracts.py`
- Modify: `tests/test_agent_contracts_comparator.py`
- Modify: `tests/test_agent_comparator_runtime.py`
- Modify: `tests/test_pipeline_contracts.py`
- Modify: `tests/test_run_pipeline_mock.py`
- Modify: `tests/test_agent_contract_schema_export.py`

**Step 1: 写失败测试，固定 section-scoped output 结构**

新增或扩展测试，要求：

1. `ComparatorOutput` 改为顶层 `section_matrices + evidence_bank`
2. 每个 `section_matrix` 包含 `section_id / dimensions / items / claim_bank`
3. `item` 不再要求重复携带 `section_id`
4. runtime 能把旧扁平输出兼容归一化到新结构

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_comparator tests.test_agent_comparator_runtime tests.test_pipeline_contracts tests.test_run_pipeline_mock tests.test_agent_contract_schema_export -v
```

Expected: FAIL，因为当前合同与 runtime 仍使用扁平 `dimensions / items / claim_bank / evidence_bank`。

**Step 3: 最小实现 section-scoped output**

实现内容：

1. 在 comparator 合同层新增章节比较包模型
2. 将 `ComparatorOutput` 改为顶层 `section_matrices + evidence_bank`
3. 在 comparator runtime 中增加旧扁平输出到新结构的兼容归一化
4. 保持 persisted output 仍带完整 `highlight_strategy / version / generated_at_utc`

**Step 4: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_comparator tests.test_agent_comparator_runtime tests.test_pipeline_contracts tests.test_run_pipeline_mock tests.test_agent_contract_schema_export -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/agent_contracts/comparator.py review_pipeline/agents/comparator.py review_pipeline/contracts.py tests/test_agent_contracts_comparator.py tests/test_agent_comparator_runtime.py tests/test_pipeline_contracts.py tests/test_run_pipeline_mock.py tests/test_agent_contract_schema_export.py
git commit -m "feat: add section-scoped comparator output"
```

---

### Task 3: 迁移 section_writer 的 comparator 消费方式

**Files:**
- Modify: `review_pipeline/agents/section_writer.py`
- Modify: `prompts/section_writer.md`
- Modify: `tests/test_agent_section_writer_runtime.py`
- Modify: `tests/test_agent_contracts_section_writer.py`
- Modify: `tests/test_run_pipeline_mock.py`

**Step 1: 写失败测试，固定 section_writer 新消费语义**

新增或扩展测试，要求：

1. `section_writer` 不再从扁平 `items / claim_bank` 里按 `section_id` 过滤
2. `section_writer` 直接选择目标章节对应的 `section_matrix`
3. `evidence_bank` 仍按章节相关论文子集裁剪
4. 传给 section_writer 的 `comparison_matrix` 视图在单章作用域下仍然只包含当前章节相关内容

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_section_writer tests.test_agent_section_writer_runtime tests.test_run_pipeline_mock -v
```

Expected: FAIL，因为当前 `section_writer` 仍假设 comparator 输出是扁平结构。

**Step 3: 最小实现 section_writer 迁移**

实现内容：

1. 修改 `section_writer` 的章节论文收集逻辑，改为读取目标 `section_matrix`
2. 修改 `comparison_matrix` 作用域裁剪逻辑，使其围绕 `section_matrices` 工作
3. 更新 `prompts/section_writer.md`，让其描述新的章节比较包语义

**Step 4: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_section_writer tests.test_agent_section_writer_runtime tests.test_run_pipeline_mock -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/agents/section_writer.py prompts/section_writer.md tests/test_agent_contracts_section_writer.py tests/test_agent_section_writer_runtime.py tests/test_run_pipeline_mock.py
git commit -m "refactor: consume section-scoped comparison matrices"
```

---

### Task 4: 收口导出文档、schema 快照与目标规范

**Files:**
- Modify: `review_pipeline/agent_contracts/doc_export.py`
- Modify: `review_pipeline/agent_contracts/schema_export.py`
- Modify: `docs/architecture/current-system-architecture.md`
- Modify: `docs/architecture/agent-io-contracts.md`
- Modify: `docs/plans/07-target-multi-agent-implementation-spec.md`
- Modify: `README.md`
- Modify: `tests/test_agent_contract_doc_export.py`
- Modify: `tests/test_agent_contract_schema_export.py`
- Modify: `tests/test_agent_contract_format_instructions.py`

**Step 1: 写失败测试，固定导出快照与格式说明真值**

新增或扩展测试，要求：

1. `agent-io-contracts.md` 与 comparator 新合同结构一致
2. `comparison_matrix.schema.json` 导出为新的 section-scoped 结构
3. format instructions 能正确描述新的 comparator 输出字段

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contract_doc_export tests.test_agent_contract_schema_export tests.test_agent_contract_format_instructions -v
```

Expected: FAIL，因为当前导出文档与 schema 快照仍描述旧扁平结构。

**Step 3: 最小实现导出与文档收口**

实现内容：

1. 调整合同导出与 schema 导出逻辑，使其反映新的 comparator 结构
2. 重新导出 `docs/architecture/agent-io-contracts.md`
3. 重新导出 `schemas/comparison_matrix.schema.json`
4. 更新 `docs/architecture/current-system-architecture.md`
5. 评估并更新 `docs/plans/07-target-multi-agent-implementation-spec.md`
6. 评估并更新 `README.md`

**Step 4: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contract_doc_export tests.test_agent_contract_schema_export tests.test_agent_contract_format_instructions -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/agent_contracts/doc_export.py review_pipeline/agent_contracts/schema_export.py docs/architecture/current-system-architecture.md docs/architecture/agent-io-contracts.md docs/plans/07-target-multi-agent-implementation-spec.md README.md tests/test_agent_contract_doc_export.py tests/test_agent_contract_schema_export.py tests/test_agent_contract_format_instructions.py schemas/comparison_matrix.schema.json
git commit -m "docs: align comparator contracts and specs"
```

---

### Task 5: 完整回归与真实运行核对

**Files:**
- Verify only: `review_pipeline/agents/comparator.py`
- Verify only: `review_pipeline/agents/section_writer.py`
- Verify only: `review_pipeline/orchestrator.py`
- Verify only: `docs/architecture/current-system-architecture.md`

**Step 1: 跑完整回归**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_comparator tests.test_agent_comparator_runtime tests.test_agent_section_writer_runtime tests.test_agent_contract_doc_export tests.test_agent_contract_schema_export tests.test_agent_contract_format_instructions tests.test_run_pipeline_mock tests.test_pipeline_orchestrator -v
```

Expected: PASS

**Step 2: 视情况跑一次真实 run**

Run:

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/run.yaml
```

重点检查：

1. comparator request 中不再出现 `claim_bank_seed`
2. comparator response 落盘为 `section_matrices + evidence_bank`
3. section_writer 仍能正确逐章消费 comparator 结果
4. 最终 `claim_citation` 与正文输出未因 comparator 结构调整而断链

**Step 3: 最终 Commit**

```powershell
git add review_pipeline/agent_contracts/comparator.py review_pipeline/agents/comparator.py review_pipeline/agents/section_writer.py prompts/comparator.md prompts/section_writer.md docs/architecture/current-system-architecture.md docs/architecture/agent-io-contracts.md docs/plans/07-target-multi-agent-implementation-spec.md README.md schemas/comparison_matrix.schema.json tests/test_agent_contracts_comparator.py tests/test_agent_comparator_runtime.py tests/test_agent_contracts_section_writer.py tests/test_agent_section_writer_runtime.py tests/test_agent_contract_doc_export.py tests/test_agent_contract_schema_export.py tests/test_agent_contract_format_instructions.py tests/test_prompt_highlight_policy.py tests/test_pipeline_contracts.py tests/test_run_pipeline_mock.py tests/test_pipeline_orchestrator.py
git commit -m "refactor: scope comparator outputs by section"
```

---

Plan complete and saved to `docs/plans/2026-04-16-comparator-section-scoped-boundary-implementation-plan.md`. Two execution options:

**1. Subagent-Driven (this session)** - I dispatch fresh subagent per task, review between tasks, fast iteration

**2. Parallel Session (separate)** - Open new session with executing-plans, batch execution with checkpoints

**Which approach?**
