# Review Assembly And Coherence Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 为综述生成链路补齐稳定的全文标题、中文 canonical section title、结构化 final review 装配，以及新增 `review_editor` 全文一致性修订层，同时保持 `auditor` 只审不改。

**Architecture:** 保持当前多 agent 串行链路不变的总体形态，但将“标题与结构真值”收口到结构化字段。`planner` 负责中文 canonical section title，`intro_conclusion_writer` 负责 `review_title + 引言 + 结论`，runtime 负责正式装配最终综述，新加 `review_editor` 在 `auditor` 前进行全文表达层修订。

**Tech Stack:** Python 3、unittest、Pydantic 合同模型、现有 `review_pipeline.agents.*` 运行时装配、Markdown prompt files

---

### Task 1: 先冻结标题与章节结构的合同

**Files:**
- Modify: `review_pipeline/agent_contracts/intro_conclusion_writer.py`
- Modify: `review_pipeline/agent_contracts/planner.py`
- Test: `tests/test_agent_contracts_intro_conclusion_writer.py`
- Test: `tests/test_agent_contracts_planner.py`

**Step 1: Write the failing tests**

在以下测试中先补红测：

1. `IntroConclusionWriterOutput` 必须包含 `review_title`
2. planner 约束里的默认章节标题改为中文 canonical title
3. 章节标题字段不再默认对齐 `Introduction / Comparison / Research Gaps / Future Directions / Conclusion`

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_intro_conclusion_writer tests.test_agent_contracts_planner
```

Expected:
- 至少出现一个缺少 `review_title` 或章节标题仍为英文的失败断言

**Step 3: Write minimal implementation**

最小实现要求：

1. 在 `IntroConclusionWriterOutput` 中新增 `review_title`
2. 在 planner 默认约束或约束消费路径中改为中文 canonical title
3. 保持现有 `section_id` 不变，避免扩大改动范围

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_intro_conclusion_writer tests.test_agent_contracts_planner
```

Expected:
- 相关合同测试全部通过

### Task 2: 把英文 canonical section title 收口为中文

**Files:**
- Modify: `review_pipeline/agents/runtime.py`
- Modify: `review_pipeline/orchestrator.py`
- Modify: `prompts/planner.md`
- Test: `tests/test_agent_planner_runtime.py`
- Test: `tests/test_pipeline_orchestrator.py`

**Step 1: Write the failing tests**

新增测试覆盖：

1. planner 运行时默认 `required_sections` 为中文
2. planner 输出的章节标题会优先向中文 canonical title 对齐
3. downstream 不再把 `Comparison`、`Research Gaps` 等英文标题视为默认真值

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_planner_runtime tests.test_pipeline_orchestrator
```

Expected:
- FAIL，失败点指向默认标题仍为英文

**Step 3: Write minimal implementation**

最小实现要求：

1. 将 runtime/orchestrator 中的内置标题常量改为中文
2. planner prompt 明确要求输出中文 canonical section title
3. 保持 `section_id`、覆盖规划与现有调度方式兼容

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_planner_runtime tests.test_pipeline_orchestrator
```

Expected:
- 相关测试全部通过

### Task 3: 让 final review 由 runtime 结构化装配

**Files:**
- Modify: `review_pipeline/agents/intro_conclusion_writer.py`
- Modify: `review_pipeline/orchestrator.py`
- Test: `tests/test_agent_intro_conclusion_writer_runtime.py`
- Test: `tests/test_run_pipeline_mock.py`

**Step 1: Write the failing tests**

新增测试覆盖：

1. `final_review.md` 必须以 H1 总标题开头
2. `final_review.md` 必须包含 `## 引言`
3. body section heading 必须来自结构化标题，而不是直接信任自由生成的 `review_markdown`
4. 即使 `review_markdown` 缺失标题，runtime 仍能装配出完整结构

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_intro_conclusion_writer_runtime tests.test_run_pipeline_mock
```

Expected:
- FAIL，失败点指向缺少 `review_title`、缺少 `## 引言` 或仍直接信任原始 `review_markdown`

**Step 3: Write minimal implementation**

最小实现要求：

1. `intro_conclusion_writer` 输出 `review_title`
2. 新增 runtime 装配 helper，例如：

```python
def compose_final_review(review_title, intro_markdown, section_drafts, conclusion_markdown) -> str:
    ...
```

3. 正式写盘时使用结构化装配结果，而不是直接把 `review_markdown` 当成最终产物

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_intro_conclusion_writer_runtime tests.test_run_pipeline_mock
```

Expected:
- `intro_conclusion_writer` 相关 runtime 测试通过
- mock 主流程生成的 final review 具有稳定标题结构

### Task 4: 新增 `review_editor` 全文编辑层

**Files:**
- Create: `review_pipeline/agent_contracts/review_editor.py`
- Create: `review_pipeline/agents/review_editor.py`
- Create: `prompts/review_editor.md`
- Modify: `review_pipeline/agents/runtime.py`
- Modify: `review_pipeline/orchestrator.py`
- Test: `tests/test_agent_review_editor_runtime.py`
- Test: `tests/test_pipeline_orchestrator.py`

**Step 1: Write the failing tests**

新增测试覆盖：

1. `review_editor` 接收完整综述草稿、planner outline、section_drafts、claim_citation、reference_registry
2. `review_editor` 只能返回编辑后的整稿与编辑说明，不新增新的 `paper_id`
3. 主流程顺序变为 `planner -> comparator -> section_writer -> intro_conclusion_writer -> review_editor -> auditor`

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_review_editor_runtime tests.test_pipeline_orchestrator
```

Expected:
- FAIL，提示缺少 `review_editor` 合同、运行模块或编排步骤

**Step 3: Write minimal implementation**

最小实现要求：

1. 为 `review_editor` 定义输入输出合同
2. prompt 中明确它只能做表达层修订，不得新增 claim 或引用
3. runtime/orchestrator 接入该阶段

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_review_editor_runtime tests.test_pipeline_orchestrator
```

Expected:
- `review_editor` 相关测试全部通过
- 主流程顺序已更新且可运行

### Task 5: 明确 `auditor` 只审不改

**Files:**
- Modify: `prompts/auditor.md`
- Modify: `tests/test_agent_auditor_runtime.py`
- Modify: `docs/architecture/current-system-architecture.md`

**Step 1: Write the failing tests**

新增或收紧测试覆盖：

1. `auditor` 输入输出中不包含“修订后 review markdown”之类的变更字段
2. `auditor` 失败时只返回问题，不回写正文

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_auditor_runtime
```

Expected:
- FAIL，若当前测试未显式约束“只审不改”，则补出对应失败断言

**Step 3: Write minimal implementation**

最小实现要求：

1. prompt 明确写出 `auditor` 只负责审核
2. runtime 不为 `auditor` 提供任何修订回写路径

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_auditor_runtime
```

Expected:
- 审计 runtime 测试全部通过

### Task 6: 用真实结构约束补回归

**Files:**
- Modify: `tests/test_run_pipeline_mock.py`
- Modify: `tests/test_agent_intro_conclusion_writer_runtime.py`
- Modify: `tests/test_agent_planner_runtime.py`
- Modify: `tests/test_pipeline_orchestrator.py`

**Step 1: Write the failing tests**

新增回归断言：

1. mock 主流程最终产物包含中文标题体系
2. 总标题、引言标题和结论标题都稳定存在
3. `review_editor` 不会引入新的引用标识
4. `auditor` 仍只消费最终稿，不参与修稿

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_run_pipeline_mock tests.test_agent_intro_conclusion_writer_runtime tests.test_agent_planner_runtime tests.test_pipeline_orchestrator
```

Expected:
- FAIL，失败点指向结构未收口或主流程少了 editor 阶段

**Step 3: Write minimal implementation**

根据失败点补齐最小实现，避免超出本轮范围。

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_run_pipeline_mock tests.test_agent_intro_conclusion_writer_runtime tests.test_agent_planner_runtime tests.test_pipeline_orchestrator
```

Expected:
- 相关回归测试全部通过

### Task 7: 同步文档

**Files:**
- Modify: `README.md`
- Modify: `docs/architecture/current-system-architecture.md`
- Modify: `docs/plans/07-target-multi-agent-implementation-spec.md`
- Modify: `docs/plans/08-尚未明确事项记录.md`
- Modify: `docs/architecture/agent-io-contracts.md`

**Step 1: Update current-state docs**

至少补充以下事实：

1. canonical section title 已切到中文
2. 全文标题由 `intro_conclusion_writer` 负责
3. `review_editor` 已成为 `auditor` 前的全文一致性修订层
4. `auditor` 继续保持只审不改

**Step 2: Re-export contract docs if contract changed**

Run:

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline.agent_contracts.doc_export --output docs/architecture/agent-io-contracts.md
```

Expected:
- agent I/O 文档成功导出，包含 `review_title` 与 `review_editor` 合同

**Step 3: Verify docs read cleanly**

Run:

```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; Get-Content -Raw -Encoding utf8 docs/architecture/current-system-architecture.md
```

Expected:
- 文档内容与实现一致，没有残留英文 canonical title 叙述

### Task 8: 最终验证

**Files:**
- No code changes expected

**Step 1: Run focused regression suite**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_intro_conclusion_writer tests.test_agent_contracts_planner tests.test_agent_intro_conclusion_writer_runtime tests.test_agent_review_editor_runtime tests.test_agent_auditor_runtime tests.test_agent_planner_runtime tests.test_pipeline_orchestrator tests.test_run_pipeline_mock
```

Expected:
- 全部通过

**Step 2: Run one mock end-to-end pass**

Run:

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/run.yaml --mock
```

Expected:
- 最终稿包含 H1 总标题、`## 引言`、中文 body section title 和 `## 结论`
- `review_editor` 产物被成功纳入最终输出链路

**Step 3: Run one real end-to-end pass**

Run:

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/run.yaml
```

Expected:
- 真实流程可产出带稳定结构的综述
- 输出中不再出现缺失引言标题或英文 canonical section title 的问题

