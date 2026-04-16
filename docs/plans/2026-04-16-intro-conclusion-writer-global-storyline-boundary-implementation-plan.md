# Intro / Conclusion Writer Global Storyline Boundary Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 收口 `intro_conclusion_writer` 的输入输出边界，让它只负责全局叙事压缩、标题/引言/结论写作与首尾 claim links 回链，并把全文装配真值彻底交给 runtime。

**Architecture:** 先通过测试固定新的章节级输入视图与输出合同，再把 runtime 从“直接透传阶段级对象”迁移到“构造 `storyline_seed + body_sections` 的模型视图”。过程中删除 `future_directions` 与 `review_markdown` 的模型输出真值，并由 runtime 明确装配 `review_structured_draft`。

**Tech Stack:** Python 3 in `mac_auto_review`, `unittest`, `review_pipeline/agent_contracts/*`, `review_pipeline/agents/intro_conclusion_writer.py`, `review_pipeline/contracts.py`, prompts in `prompts/`, dated docs in `docs/plans/`, exported docs in `docs/architecture/`.

---

### Task 1: 固定 `intro_conclusion_writer` 的新合同真值

**Files:**
- Modify: `review_pipeline/agent_contracts/intro_conclusion_writer.py`
- Modify: `tests/test_agent_contracts_intro_conclusion_writer.py`
- Modify: `tests/test_agent_contract_schema_export.py`

**Step 1: 写失败测试，固定输入输出收口规则**

新增或扩展测试，要求：

1. 输入不再直接要求 `planner_outline / section_drafts / claim_citation`
2. 输入改为显式 `storyline_seed / body_sections / reference_registry`
3. 输出不再包含 `future_directions`
4. 输出不再包含 `review_markdown`
5. 输出新增 `global_storyline`
6. 输出新增 `intro_conclusion_claim_links`

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_intro_conclusion_writer tests.test_agent_contract_schema_export -v
```

Expected: FAIL，因为当前合同仍然要求 `review_markdown / future_directions`，且没有 `global_storyline / intro_conclusion_claim_links`。

**Step 3: 最小实现新合同**

实现内容：

1. 在 `review_pipeline/agent_contracts/intro_conclusion_writer.py` 中新增 `StorylineSeed`、`BodySectionPackage`、`IntroConclusionClaimLink` 等模型
2. 将 `IntroConclusionWriterInput` 改为消费 `storyline_seed / body_sections / reference_registry / optional highlight_payload`
3. 将 `IntroConclusionWriterOutput` 改为输出 `review_title / global_storyline / intro_markdown / conclusion_markdown / intro_conclusion_claim_links / used_paper_ids`

**Step 4: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_intro_conclusion_writer tests.test_agent_contract_schema_export -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/agent_contracts/intro_conclusion_writer.py tests/test_agent_contracts_intro_conclusion_writer.py tests/test_agent_contract_schema_export.py
git commit -m "refactor: add storyline-scoped intro conclusion contracts"
```

---

### Task 2: 新增 `storyline_seed` 与 `body_sections` 视图 builder

**Files:**
- Modify: `review_pipeline/contracts.py`
- Modify: `review_pipeline/agents/intro_conclusion_writer.py`
- Modify: `tests/test_agent_intro_conclusion_writer_runtime.py`
- Modify: `tests/test_pipeline_contracts.py`

**Step 1: 写失败测试，固定 runtime 视图语义**

新增或扩展测试，要求：

1. runtime 能从 `planner_outline + section_drafts + claim_citation` 构造 `storyline_seed`
2. runtime 能构造按正文顺序组织的 `body_sections`
3. 模型可见 payload 不再直接暴露整份 `planner_outline`
4. 模型可见 payload 不再直接暴露整份 `claim_citation`
5. `reference_registry` 与 `highlight_payload` 仍按实际使用论文子集裁剪

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_intro_conclusion_writer_runtime tests.test_pipeline_contracts -v
```

Expected: FAIL，因为当前 runtime 仍然直接透传阶段级对象。

**Step 3: 最小实现视图 builder**

实现内容：

1. 在 `review_pipeline/contracts.py` 中新增 `build_intro_conclusion_storyline_seed` helper
2. 在 `review_pipeline/contracts.py` 中新增 `build_intro_conclusion_body_sections` helper
3. 在 `run_intro_conclusion_writer_agent` 中改为构造新 payload，而不是直接传 `planner_outline / section_drafts / claim_citation`

**Step 4: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_intro_conclusion_writer_runtime tests.test_pipeline_contracts -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/contracts.py review_pipeline/agents/intro_conclusion_writer.py tests/test_agent_intro_conclusion_writer_runtime.py tests/test_pipeline_contracts.py
git commit -m "refactor: build storyline-scoped intro conclusion runtime views"
```

---

### Task 3: 迁移 prompt 与首尾 claim links 语义

**Files:**
- Modify: `prompts/intro_conclusion_writer.md`
- Modify: `review_pipeline/agents/intro_conclusion_writer.py`
- Modify: `tests/test_prompt_highlight_policy.py`
- Modify: `tests/test_agent_intro_conclusion_writer_runtime.py`

**Step 1: 写失败测试，固定 prompt 真值**

新增或扩展测试，要求：

1. prompt 不再要求模型输出 `future_directions`
2. prompt 不再要求模型输出 `review_markdown`
3. prompt 明确输入是 `storyline_seed / body_sections / reference_registry`
4. prompt 明确输出是 `global_storyline + intro_conclusion_claim_links`
5. prompt 明确 `highlight_payload` 只能作为辅助强调信号，不能引入正文外新结论

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_prompt_highlight_policy tests.test_agent_intro_conclusion_writer_runtime -v
```

Expected: FAIL，因为当前 prompt 仍按旧合同描述输入输出。

**Step 3: 最小实现 prompt 与执行逻辑迁移**

实现内容：

1. 更新 `prompts/intro_conclusion_writer.md`
2. 在 `run_intro_conclusion_writer_agent` 中增加对 `global_storyline` 与 `intro_conclusion_claim_links` 的规范化
3. 删除当前对 `future_directions` 与 `review_markdown` 的输出依赖

**Step 4: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_prompt_highlight_policy tests.test_agent_intro_conclusion_writer_runtime -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add prompts/intro_conclusion_writer.md review_pipeline/agents/intro_conclusion_writer.py tests/test_prompt_highlight_policy.py tests/test_agent_intro_conclusion_writer_runtime.py
git commit -m "refactor: switch intro conclusion writer to storyline outputs"
```

---

### Task 4: 让 runtime 独占 `review_structured_draft` 装配

**Files:**
- Modify: `review_pipeline/agents/intro_conclusion_writer.py`
- Modify: `review_pipeline/agents/review_editor.py`
- Modify: `tests/test_agent_intro_conclusion_writer_runtime.py`
- Modify: `tests/test_agent_review_editor_runtime.py`
- Modify: `tests/test_run_pipeline_mock.py`

**Step 1: 写失败测试，固定装配与下游消费语义**

新增或扩展测试，要求：

1. `intro_conclusion_writer` 阶段产物不再以 `review_markdown` 为真值
2. runtime 会把 `review_title + intro_markdown + body_sections + conclusion_markdown` 装配成 `review_structured_draft`
3. `review_editor` 默认消费 `review_structured_draft`
4. 兼容层在旧路径尚未切换前，仍可读取当前 `final_review` 路径

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_intro_conclusion_writer_runtime tests.test_agent_review_editor_runtime tests.test_run_pipeline_mock -v
```

Expected: FAIL，因为当前运行链路仍默认依赖 `review_markdown` 字段或当前最终稿路径语义。

**Step 3: 最小实现 runtime 装配层**

实现内容：

1. 在 `run_intro_conclusion_writer_agent` 中把结构化字段装配为 `review_structured_draft`
2. 明确落盘结构化草稿路径与兼容读取逻辑
3. 调整 `review_editor` 的上游读取逻辑，使其优先消费结构化装配稿

**Step 4: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_intro_conclusion_writer_runtime tests.test_agent_review_editor_runtime tests.test_run_pipeline_mock -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/agents/intro_conclusion_writer.py review_pipeline/agents/review_editor.py tests/test_agent_intro_conclusion_writer_runtime.py tests/test_agent_review_editor_runtime.py tests/test_run_pipeline_mock.py
git commit -m "refactor: let runtime assemble structured review draft"
```

---

### Task 5: 收口导出文档、架构文档与目标规范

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

1. `agent-io-contracts.md` 与 intro/conclusion 新合同一致
2. 导出文档不再把 `future_directions / review_markdown` 写成该阶段真值
3. format/schema 导出能反映 `global_storyline / intro_conclusion_claim_links`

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
git commit -m "docs: align intro conclusion contracts and specs"
```
