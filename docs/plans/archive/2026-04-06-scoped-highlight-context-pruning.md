# Scoped Highlight Context Pruning Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 为 `section_writer` 与 `intro_conclusion_writer` 增加按论文子集裁减的 `highlight_payload` / `reference_registry` 注入能力，降低长上下文压力，并为后续 `all_highlight_consumers` 实验保留一致的 runtime 入口。

**Architecture:** 采用“共享裁减 helper + agent 层按自身已知 paper_id 子集调用”的实现方式。`planner` 保持全量注入；`section_writer` 按当前 section 的 `section_paper_ids` 裁减；`intro_conclusion_writer` 按 `section_drafts.used_paper_ids ∪ claim_citation.claims[].cited_paper_ids` 裁减。`injection_mode` 仍只控制哪些 agent 看得到 `highlight_payload`，不改变主流程执行顺序。

**Tech Stack:** Python 3、`unittest`、Pydantic 合同模型、现有 `review_pipeline.agents.*` 运行时装配。

---

## 实施约束

1. 所有 Python 命令统一使用 `conda run -n mac_auto_review ...`。
2. 非真实大模型逻辑必须严格走 TDD。
3. 新增注释统一使用中文。
4. 当前不处理 `comparator` 的裁减。
5. 当前不改变 `planner` 全量注入策略。
6. 当前不改变 `injection_mode` 的语义与主流程顺序；只改变 agent 可见时 payload 的大小。

### Task 1: 设计并落地共享裁减 helper

**Files:**
- Create: `review_pipeline/agents/context_pruning.py`
- Test: `tests/test_agent_section_writer_runtime.py`
- Test: `tests/test_agent_intro_conclusion_writer_runtime.py`

**Step 1: 写失败测试，固定需要的裁减行为**

在以下测试中先补红测：
- `tests/test_agent_section_writer_runtime.py`
- `tests/test_agent_intro_conclusion_writer_runtime.py`

覆盖点：
- `section_writer` 收到的 `highlight_payload.papers` 只包含当前 section 的 `paper_id`
- `section_writer` 收到的 `reference_registry.entries` 只包含当前 section 的 `paper_id`
- `intro_conclusion_writer` 在 `all_highlight_consumers` 下收到的 `highlight_payload.papers` 只包含正文实际使用到的 `paper_id`
- `intro_conclusion_writer` 收到的 `reference_registry.entries` 只包含正文实际使用到的 `paper_id`

**Step 2: 运行红测，确认当前实现失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_section_writer_runtime tests.test_agent_intro_conclusion_writer_runtime
```

Expected:
- 至少出现与 `highlight_payload` 或 `reference_registry` 未裁减相关的失败断言

**Step 3: 写最小实现**

在 `review_pipeline/agents/context_pruning.py` 中提供共享 helper，至少包括：
- 按 `allowed_paper_ids` 裁减 `HighlightPayload`
- 按 `allowed_paper_ids` 裁减 `reference_registry`
- 允许空集合直接报错，避免静默把 agent 输入裁成空上下文

要求：
- 保持返回结构与原合同兼容
- 不改动 `HighlightPayload` / `reference_registry` 的字段语义
- 注释使用中文

**Step 4: 运行测试，确认转绿**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_section_writer_runtime tests.test_agent_intro_conclusion_writer_runtime
```

Expected:
- 相关测试全部通过

### Task 2: 为 `section_writer` 接入 scoped `highlight_payload` 与 scoped `reference_registry`

**Files:**
- Modify: `review_pipeline/agents/section_writer.py`
- Test: `tests/test_agent_section_writer_runtime.py`

**Step 1: 写失败测试，固定 `section_writer` 的 scoped 输入**

在 `tests/test_agent_section_writer_runtime.py` 增加用例，验证：
- 每次 section 调用前，会基于 `section_paper_ids` 裁减 `highlight_payload`
- 每次 section 调用前，会基于 `section_paper_ids` 裁减 `reference_registry`
- `papers`、`highlight_payload`、`reference_registry` 三者的 `paper_id` 子集保持一致

**Step 2: 运行红测**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_section_writer_runtime
```

Expected:
- 新用例失败，且失败点指向 `section_writer` 仍传入全量 payload / registry

**Step 3: 写最小实现**

在 `review_pipeline/agents/section_writer.py` 中：
- 继续复用当前 `section_paper_ids`
- 在构造 `SectionWriterInput` 之前，调用共享 helper 生成 scoped `highlight_payload`
- 在构造 `SectionWriterInput` 之前，调用共享 helper 生成 scoped `reference_registry`
- `highlight_payload_meta` 暂保留原结构，但要评估是否需要增加 scoped 说明字段；如果本轮不加，明确保持现状

**Step 4: 运行测试，确认转绿**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_section_writer_runtime tests.test_agent_contracts_section_writer
```

Expected:
- `section_writer` runtime 测试全部通过
- 合同测试不回归

### Task 3: 为 `intro_conclusion_writer` 接入 scoped `highlight_payload` 与 scoped `reference_registry`

**Files:**
- Modify: `review_pipeline/agents/intro_conclusion_writer.py`
- Modify: `tests/highlight_runtime_test_helper.py`
- Test: `tests/test_agent_intro_conclusion_writer_runtime.py`
- Test: `tests/test_highlight_injection_policy.py`

**Step 1: 写失败测试，固定 `intro_conclusion_writer` 的 paper 集合来源**

在 `tests/test_agent_intro_conclusion_writer_runtime.py` 增加用例，验证：
- 当 `injection_mode=all_highlight_consumers` 时，`intro_conclusion_writer` 可见 `highlight_payload`
- 可见时，payload 只包含 `section_drafts.used_paper_ids ∪ claim_citation.claims[].cited_paper_ids`
- 同时 `reference_registry` 也只包含这一并集

为了便于构造场景，必要时扩展 `tests/highlight_runtime_test_helper.py`，支持：
- 覆盖 `injection_mode`
- 构造多 section、多 `used_paper_ids`、多 `cited_paper_ids` 的夹具

**Step 2: 运行红测**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_intro_conclusion_writer_runtime tests.test_highlight_injection_policy
```

Expected:
- 新增 scoped 注入相关断言失败

**Step 3: 写最小实现**

在 `review_pipeline/agents/intro_conclusion_writer.py` 中：
- 提取“正文实际使用论文集合”
- 基于该集合裁减 `highlight_payload`
- 基于该集合裁减 `reference_registry`
- 仅当 runtime 可见 `highlight_payload` 时才注入；不可见时维持 `None`

**Step 4: 运行测试，确认转绿**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_intro_conclusion_writer_runtime tests.test_highlight_injection_policy tests.test_agent_contracts_intro_conclusion_writer
```

Expected:
- `intro_conclusion_writer` runtime / policy / 合同测试全部通过

### Task 4: 跑回归，确认默认 `planner_and_section_writer` 与未来 `all_highlight_consumers` 都不回归

**Files:**
- Modify: 无
- Test: `tests/test_agent_planner_runtime.py`
- Test: `tests/test_agent_section_writer_runtime.py`
- Test: `tests/test_agent_intro_conclusion_writer_runtime.py`
- Test: `tests/test_agent_auditor_runtime.py`
- Test: `tests/test_highlight_injection_policy.py`

**Step 1: 跑针对性回归**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_planner_runtime tests.test_agent_section_writer_runtime tests.test_agent_intro_conclusion_writer_runtime tests.test_agent_auditor_runtime tests.test_highlight_injection_policy
```

Expected:
- 全部通过

**Step 2: 跑这轮核心相关集合**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_highlight_representation_contracts tests.test_agent_contracts_section_writer tests.test_agent_contracts_intro_conclusion_writer tests.test_agent_section_writer_runtime tests.test_agent_intro_conclusion_writer_runtime tests.test_highlight_injection_policy
```

Expected:
- 全部通过

### Task 5: 更新文档

**Files:**
- Modify: `README.md`
- Modify: `docs/architecture/current-system-architecture.md`
- Modify: `docs/plans/08-尚未明确事项记录.md`

**Step 1: 更新当前实现文档**

在 `docs/architecture/current-system-architecture.md` 中补充：
- `planner` 仍为全量 highlight 注入
- `section_writer` 现已按 section 论文子集裁减 `papers / highlight_payload / reference_registry`
- `intro_conclusion_writer` 在可见 highlight 的模式下，按正文实际使用论文子集裁减 `highlight_payload / reference_registry`

**Step 2: 评估 README 是否需要补充**

若 README 已无需解释内部裁减细节，可只补一句：
- `all_highlight_consumers` 已支持 agent-scoped highlight 注入，不会对所有 agent 无差别传整份工件

如果这一句不属于 README 的入口职责，可以不改 README，但必须在实施说明里写明“已评估，无需更新”的理由。

**Step 3: 更新开放决策清单**

在 `docs/plans/08-尚未明确事项记录.md` 中：
- 下调“长上下文压力”的开放问题范围
- 明确 `section_writer` 与 `intro_conclusion_writer` 的 scoped 注入已落地
- 保留尚未拍板的 `comparator` 裁减策略与更大规模 topic 的上限问题

**Step 4: 跑最后一轮验证**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_highlight_representation_contracts tests.test_agent_section_writer_runtime tests.test_agent_intro_conclusion_writer_runtime tests.test_highlight_injection_policy
```

Expected:
- 全部通过

---

## 本轮明确不做

1. 不裁 `planner` 的 `papers` 或 `highlight_payload`
2. 不裁 `comparator`
3. 不改变 `auditor` 的执行时机
4. 不把 `injection_mode` 从“入参可见性”升级为“不同执行图”
5. 不修改 `docs/architecture/agent-io-contracts.md`，除非合同字段本身发生变化
