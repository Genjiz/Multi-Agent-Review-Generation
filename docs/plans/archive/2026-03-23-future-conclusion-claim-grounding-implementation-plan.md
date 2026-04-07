# Future / Conclusion Claim Grounding Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 为 `section_writer` 增加 `future` / `conclusion` 章节的 claim grounding 约束与单次局部修复闭环，减少 `evidence_spans` 缺失导致的 unsupported claims。

**Architecture:** 在 `section_writer` 输入合同中加入可选修复上下文，运行时对 `future` / `conclusion` 做局部 grounding 校验；若首次输出不合格，则带着修复请求再调用一次同一个 agent。prompt 同步补充首次写作与修复回合规则。

**Tech Stack:** Python, Pydantic, unittest, markdown prompt files

---

### Task 1: 为 grounding 修复回合补测试与合同骨架

**Files:**
- Modify: `tests/test_agent_section_writer_runtime.py`
- Modify: `tests/test_agent_contracts_section_writer.py`
- Modify: `tests/test_agent_contract_doc_export.py`
- Modify: `review_pipeline/agent_contracts/section_writer.py`

**Step 1: Write the failing tests**

补三类测试：

1. `future` 或 `conclusion` 章节首次输出缺少 `evidence_spans`，运行时会发起第二次 `section_writer` 调用。
2. `SectionWriterInput` 接受 `revision_request` 与 `previous_output` 两个可选字段。
3. 合同导出相关测试仍通过。

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_section_writer_runtime tests.test_agent_contracts_section_writer tests.test_agent_contract_doc_export
```

Expected:

1. 新增的运行时测试失败，提示没有触发修复回合。
2. 新增的合同测试失败，提示缺少可选输入字段。

**Step 3: Write minimal implementation**

在 `review_pipeline/agent_contracts/section_writer.py` 中新增：

1. `SectionWriterRevisionRequest`
2. `revision_request: SectionWriterRevisionRequest | None`
3. `previous_output: SectionWriterOutput | None`

**Step 4: Run targeted tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_section_writer tests.test_agent_contract_doc_export
```

Expected: PASS

### Task 2: 实现 `future` / `conclusion` grounding 校验与单次修复

**Files:**
- Modify: `review_pipeline/agents/section_writer.py`
- Test: `tests/test_agent_section_writer_runtime.py`

**Step 1: Write the failing runtime test**

在运行时测试中构造如下场景：

1. 首次 `section_writer` 调用返回 `future` section，`status="supported"` 但 `evidence_spans=[]`
2. 第二次调用返回补齐证据后的结果
3. 断言最终只保留修复后的输出，且调用次数为 2

**Step 2: Run test to verify it fails**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_section_writer_runtime.TestSectionWriterRuntime.test_run_section_writer_agent_repairs_future_or_conclusion_claim_grounding
```

Expected: FAIL

**Step 3: Write minimal implementation**

在 `review_pipeline/agents/section_writer.py` 中新增：

1. `FUTURE_CONCLUSION_SECTION_IDS`
2. `_collect_grounding_issues_for_section(...)`
3. `_needs_grounding_repair(...)`
4. `_build_revision_request(...)`
5. `_invoke_section_writer_with_optional_repair(...)`

并把主循环中的单次 `request.invoke_stage(...)` 改成上述封装。

**Step 4: Run targeted tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_section_writer_runtime
```

Expected: PASS

### Task 3: 收紧 `section_writer` prompt

**Files:**
- Modify: `prompts/section_writer.md`
- Modify: `tests/test_prompt_language_policy.py`

**Step 1: Write the failing test**

新增断言，要求 prompt 中出现：

1. `future` 与 `conclusion` 的 supported claim 必须绑定证据片段
2. 修复回合优先局部修改，不重写无关内容

**Step 2: Run test to verify it fails**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_prompt_language_policy
```

Expected: FAIL

**Step 3: Write minimal prompt update**

在 `prompts/section_writer.md` 中加入：

1. `future` / `conclusion` 的 grounding 规则
2. `revision_request` / `previous_output` 的处理规则

**Step 4: Run targeted tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_prompt_language_policy
```

Expected: PASS

### Task 4: 更新合同快照与当前架构文档

**Files:**
- Modify: `docs/architecture/agent-io-contracts.md`
- Modify: `docs/architecture/current-system-architecture.md`
- Modify: `README.md`

**Step 1: Export or update docs**

确保文档反映：

1. `SectionWriterInput` 新增可选修复上下文
2. `section_writer` 当前对 `future` / `conclusion` 会执行一次局部 grounding 修复

**Step 2: Run doc-related tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contract_doc_export
```

Expected: PASS

### Task 5: 全量验证与真实链路复跑

**Files:**
- No code changes expected

**Step 1: Run full test suite**

Run:

```powershell
conda run -n mac_auto_review python -m unittest discover -s tests -p "test_*.py"
```

Expected: PASS

**Step 2: Re-run real agents**

Run:

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline.agents.section_writer --run-config configs/run.yaml --run-dir runs/dev_topic001
conda run --no-capture-output -n mac_auto_review python -m review_pipeline.agents.intro_conclusion_writer --run-config configs/run.yaml --run-dir runs/dev_topic001
conda run --no-capture-output -n mac_auto_review python -m review_pipeline.agents.auditor --run-config configs/run.yaml --run-dir runs/dev_topic001
```

Expected:

1. `section_writer` 真实调用成功
2. `review_final.md` 保持中文正文
3. `audit_summary.json` 中 unsupported claims 明显下降，或至少 future/conclusion 的 evidence 缺失问题有收敛
