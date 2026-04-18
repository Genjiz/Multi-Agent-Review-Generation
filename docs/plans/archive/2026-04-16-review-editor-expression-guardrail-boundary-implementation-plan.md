# Review Editor Expression Guardrail Boundary Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 收口 `review_editor` 的输入边界，让它只消费完整综述草稿与最小编辑护栏对象，并删除不属于其职责域的高亮与阶段级上游对象。

**Architecture:** 先通过测试固定新的编辑护栏合同，再把 runtime 从“直接透传 `planner_outline / section_drafts / claim_citation / reference_registry`”迁移到“构造 `review_structure + claim_guardrails + allowed_citation_ids` 的最小模型视图”。过程中保留 runtime 的引用校验能力，并扩展到结构护栏与 claim 护栏越界检查。

**Tech Stack:** Python 3 in `mac_auto_review`, `unittest`, `review_pipeline/agent_contracts/*`, `review_pipeline/agents/review_editor.py`, `review_pipeline/contracts.py`, prompts in `prompts/`, dated docs in `docs/plans/`, exported docs in `docs/architecture/`.

---

### Task 1: 固定 `review_editor` 的最小合同真值

**Files:**
- Modify: `review_pipeline/agent_contracts/review_editor.py`
- Create: `tests/test_agent_contracts_review_editor.py`
- Modify: `tests/test_highlight_representation_contracts.py`
- Modify: `tests/test_agent_contract_schema_export.py`

**Step 1: 写失败测试，固定输入边界收口规则**

新增或扩展测试，要求：

1. `ReviewEditorInput` 不再包含 `highlight_payload`
2. `ReviewEditorInput` 不再包含 `highlight_payload_meta`
3. 输入不再直接要求 `planner_outline / section_drafts / claim_citation / reference_registry`
4. 输入改为显式 `review_structure / claim_guardrails / allowed_citation_ids`
5. `ReviewEditorOutput` 继续只包含 `edited_review_markdown + edit_notes`

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_review_editor tests.test_highlight_representation_contracts tests.test_agent_contract_schema_export -v
```

Expected: FAIL，因为当前合同仍暴露高亮字段和阶段级上游对象。

**Step 3: 最小实现新合同**

实现内容：

1. 在 `review_pipeline/agent_contracts/review_editor.py` 中新增 `ReviewStructure`、`ClaimGuardrail` 等模型
2. 删除 `highlight_payload / highlight_payload_meta`
3. 将 `ReviewEditorInput` 改为消费 `review_markdown / review_structure / claim_guardrails / allowed_citation_ids`

**Step 4: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_review_editor tests.test_highlight_representation_contracts tests.test_agent_contract_schema_export -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/agent_contracts/review_editor.py tests/test_agent_contracts_review_editor.py tests/test_highlight_representation_contracts.py tests/test_agent_contract_schema_export.py
git commit -m "refactor: add minimal review editor contracts"
```

---

### Task 2: 新增 `review_structure`、`claim_guardrails` 与 `allowed_citation_ids` builder

**Files:**
- Modify: `review_pipeline/contracts.py`
- Modify: `review_pipeline/agents/review_editor.py`
- Modify: `tests/test_agent_review_editor_runtime.py`
- Modify: `tests/test_pipeline_contracts.py`

**Step 1: 写失败测试，固定 runtime 视图语义**

新增或扩展测试，要求：

1. runtime 能从结构化装配稿构造 `review_structure`
2. runtime 能从 `claim_citation + intro_conclusion_claim_links` 构造 `claim_guardrails`
3. runtime 能从 `reference_registry` 派生 `allowed_citation_ids`
4. 模型可见 payload 不再出现 `planner_outline / section_drafts / claim_citation / reference_registry`

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_review_editor_runtime tests.test_pipeline_contracts -v
```

Expected: FAIL，因为当前 runtime 仍直接透传阶段级对象。

**Step 3: 最小实现护栏视图 builder**

实现内容：

1. 在 `review_pipeline/contracts.py` 中新增 `build_review_editor_structure` helper
2. 在 `review_pipeline/contracts.py` 中新增 `build_review_editor_claim_guardrails` helper
3. 在 `review_pipeline/contracts.py` 中新增 `build_allowed_citation_ids` helper
4. 在 `run_review_editor_agent` 中改为传递这些最小视图

**Step 4: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_review_editor_runtime tests.test_pipeline_contracts -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/contracts.py review_pipeline/agents/review_editor.py tests/test_agent_review_editor_runtime.py tests/test_pipeline_contracts.py
git commit -m "refactor: build review editor guardrail payloads"
```

---

### Task 3: 迁移 prompt 与 runtime 越界校验

**Files:**
- Modify: `prompts/review_editor.md`
- Modify: `review_pipeline/agents/review_editor.py`
- Modify: `tests/test_agent_review_editor_runtime.py`
- Modify: `tests/test_prompt_highlight_policy.py`

**Step 1: 写失败测试，固定 prompt 与校验真值**

新增或扩展测试，要求：

1. prompt 不再描述 `planner_outline / section_drafts / claim_citation / reference_registry` 为直接输入
2. prompt 明确输入是 `review_markdown / review_structure / claim_guardrails / allowed_citation_ids`
3. prompt 不再提及高亮工件
4. runtime 除了禁止新增 citation 外，还能检测 heading 结构越界或关键 claim 护栏越界

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_review_editor_runtime tests.test_prompt_highlight_policy -v
```

Expected: FAIL，因为当前 prompt 和 runtime 校验仍按旧边界工作。

**Step 3: 最小实现 prompt 与校验迁移**

实现内容：

1. 更新 `prompts/review_editor.md`
2. 在 `review_pipeline/agents/review_editor.py` 中增加结构护栏与 claim 护栏校验 helper
3. 保留现有“不能新增 citation id”的硬校验

**Step 4: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_review_editor_runtime tests.test_prompt_highlight_policy -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add prompts/review_editor.md review_pipeline/agents/review_editor.py tests/test_agent_review_editor_runtime.py tests/test_prompt_highlight_policy.py
git commit -m "refactor: constrain review editor to expression guardrails"
```

---

### Task 4: 收口导出文档、架构文档与目标规范

**Files:**
- Modify: `review_pipeline/agent_contracts/doc_export.py`
- Modify: `review_pipeline/agent_contracts/schema_export.py`
- Modify: `docs/architecture/current-system-architecture.md`
- Modify: `docs/architecture/agent-io-contracts.md`
- Modify: `docs/plans/07-target-multi-agent-implementation-spec.md`
- Modify: `README.md`
- Modify: `tests/test_agent_contract_doc_export.py`
- Modify: `tests/test_agent_contract_schema_export.py`

**Step 1: 写失败测试，固定导出真值**

新增或扩展测试，要求：

1. `agent-io-contracts.md` 与 `review_editor` 新合同一致
2. 导出文档不再把高亮字段写成 `review_editor` 输入真值
3. 导出文档能正确描述 `review_structure / claim_guardrails / allowed_citation_ids`

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contract_doc_export tests.test_agent_contract_schema_export -v
```

Expected: FAIL，因为当前导出文档仍描述旧字段。

**Step 3: 最小实现文档与导出收口**

实现内容：

1. 调整合同导出逻辑
2. 重新导出 `docs/architecture/agent-io-contracts.md`
3. 更新 `docs/architecture/current-system-architecture.md`
4. 更新 `docs/plans/07-target-multi-agent-implementation-spec.md`
5. 评估并更新 `README.md`

**Step 4: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contract_doc_export tests.test_agent_contract_schema_export -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/agent_contracts/doc_export.py review_pipeline/agent_contracts/schema_export.py docs/architecture/current-system-architecture.md docs/architecture/agent-io-contracts.md docs/plans/07-target-multi-agent-implementation-spec.md README.md tests/test_agent_contract_doc_export.py tests/test_agent_contract_schema_export.py
git commit -m "docs: align review editor contracts and specs"
```
