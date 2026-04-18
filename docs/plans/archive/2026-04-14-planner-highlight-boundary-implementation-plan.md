# Planner Highlight Boundary Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 收口 planner / highlight 的实验变量、模型可见输入与章节职责边界，让 planner 只负责正文结构，并把无 highlight 基线纳入正式运行配置。

**Architecture:** 先通过测试固定新合同，再分三层落地：配置与运行时变量收口、prompt 与 agent request 去策略化、planner/section_writer/intro_conclusion_writer 的正文边界收口。过程中保留 persisted artifact 与 manifest 的实验追踪能力，但把模型可见输入裁成最小语义视图。

**Tech Stack:** Python 3 in `mac_auto_review`, `unittest`, `review_pipeline/agents/*`, `review_pipeline/agent_contracts/*`, `review_pipeline/highlight_representation/*`, dated docs in `docs/plans/`, target spec in `docs/plans/07-target-multi-agent-implementation-spec.md`.

---

### Task 1: 固定新的实验变量与配置合同

**Files:**
- Modify: `review_pipeline/agent_contracts/common.py`
- Modify: `review_pipeline/highlight_representation/policy.py`
- Modify: `review_pipeline/agents/runtime.py`
- Modify: `review_pipeline/workbench_api/highlight_strategy.py`
- Modify: `tests/test_agent_contracts_common.py`
- Modify: `tests/test_highlight_injection_policy.py`
- Modify: `tests/test_pipeline_orchestrator.py`

**Step 1: 写失败测试，固定无 highlight 基线**

新增或扩展测试，要求：

1. `representation` 支持 `none`
2. `injection_mode` 支持 `none`
3. `representation = none` 时 runtime 不要求加载 highlight artifact

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_common tests.test_highlight_injection_policy tests.test_pipeline_orchestrator -v
```

Expected: FAIL，因为当前合同和可见性策略还不支持 `none` 基线。

**Step 3: 最小实现配置与 runtime 支持**

实现内容：

1. 扩展 `HighlightRepresentation` 与 `HighlightInjectionMode`
2. 调整 runtime，在 `representation = none` 或 `injection_mode = none` 时跳过 payload 加载/注入
3. 让 `strategy_id` 派生逻辑支持无 highlight 基线

**Step 4: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_common tests.test_highlight_injection_policy tests.test_pipeline_orchestrator -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/agent_contracts/common.py review_pipeline/highlight_representation/policy.py review_pipeline/agents/runtime.py review_pipeline/workbench_api/highlight_strategy.py tests/test_agent_contracts_common.py tests/test_highlight_injection_policy.py tests/test_pipeline_orchestrator.py
git commit -m "feat: add explicit no-highlight baseline"
```

---

### Task 2: 去掉 prompt 中的策略分支与 `planner_view` 残留

**Files:**
- Modify: `prompts/planner.md`
- Modify: `prompts/comparator.md`
- Modify: `prompts/section_writer.md`
- Modify: `prompts/intro_conclusion_writer.md`
- Modify: `review_pipeline/run_manifest.py`
- Modify: `review_pipeline/validation/claim_citation.py`
- Modify: `review_pipeline/validation/reference_consistency.py`
- Create: `tests/test_prompt_highlight_policy.py`

**Step 1: 写失败测试，固定 prompt 去策略化规则**

新增测试要求：

1. prompt 不再包含按 `representation` 的分支说明
2. prompt 不再包含按 `injection_mode` 的分支说明
3. `planner.md` 中不再出现 `planner_view` / `highlights_only` / `abstract_plus_highlights`
4. prompt 最多只保留“若输入含 `highlight_payload`，可将其作为辅助信号”的弱说明

**Step 2: 写失败测试，固定 manifest / validator 不再依赖 `planner_view`**

要求：

1. manifest 不再记录 `planner_view`
2. validator CLI 不再接受 `--highlight-planner-view`

**Step 3: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_prompt_highlight_policy tests.test_run_manifest tests.test_pipeline_validate_claim_citation -v
```

Expected: FAIL，因为当前 prompt 和工具链仍保留旧字段与旧分支。

**Step 4: 最小实现 prompt 与工具链收口**

实现内容：

1. 删除四个 prompt 中按策略分支的强说明
2. 删除 `run_manifest.py` 的 `planner_view` 输出
3. 删除两个 validator 的 `planner_view` CLI 参数与比较逻辑

**Step 5: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_prompt_highlight_policy tests.test_run_manifest tests.test_pipeline_validate_claim_citation -v
```

Expected: PASS

**Step 6: Commit**

```powershell
git add prompts/planner.md prompts/comparator.md prompts/section_writer.md prompts/intro_conclusion_writer.md review_pipeline/run_manifest.py review_pipeline/validation/claim_citation.py review_pipeline/validation/reference_consistency.py tests/test_prompt_highlight_policy.py
git commit -m "refactor: remove prompt-level highlight strategy branches"
```

---

### Task 3: 引入模型可见输入视图，剥离 runtime 元数据

**Files:**
- Modify: `review_pipeline/agent_contracts/planner.py`
- Modify: `review_pipeline/agent_contracts/comparator.py`
- Modify: `review_pipeline/agent_contracts/section_writer.py`
- Modify: `review_pipeline/agent_contracts/intro_conclusion_writer.py`
- Modify: `review_pipeline/agents/planner.py`
- Modify: `review_pipeline/agents/comparator.py`
- Modify: `review_pipeline/agents/section_writer.py`
- Modify: `review_pipeline/agents/intro_conclusion_writer.py`
- Modify: `review_pipeline/contracts.py`
- Create: `tests/test_agent_request_views.py`

**Step 1: 写失败测试，固定“不再把 notes/meta 传给 agent”**

测试要求：

1. planner request 中不存在 `highlight_payload_meta`
2. agent request 中不存在 `highlight_strategy.notes`
3. 需要时只向模型暴露最小 `highlight_context` 或最小顶层策略字段
4. 下游 agent 不会从嵌套的上游 artifact 中重新看到完整实验追踪元数据

**Step 2: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_request_views tests.test_agent_planner_runtime tests.test_agent_comparator_runtime tests.test_agent_intro_conclusion_writer_runtime -v
```

Expected: FAIL，因为当前 runtime 仍把完整策略与 payload meta 直接传给模型。

**Step 3: 实现 request view builder**

最小实现建议：

1. 在 runtime 或 contracts 辅助层新增“模型视图裁剪” helper
2. agent 调用前统一裁掉 `notes / schema_version / artifact_path / strategy_id / highlight_payload_meta`
3. 对 nested artifact 也应用同样裁剪，而不是只裁顶层 request

**Step 4: 保留 persisted artifact 的追踪能力**

runtime 在落盘时继续补：

1. `version`
2. `generated_at_utc`
3. 实验追踪元数据

但这些字段不再要求模型回显。

**Step 5: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_request_views tests.test_agent_planner_runtime tests.test_agent_comparator_runtime tests.test_agent_section_writer_runtime tests.test_agent_intro_conclusion_writer_runtime -v
```

Expected: PASS

**Step 6: Commit**

```powershell
git add review_pipeline/agent_contracts/planner.py review_pipeline/agent_contracts/comparator.py review_pipeline/agent_contracts/section_writer.py review_pipeline/agent_contracts/intro_conclusion_writer.py review_pipeline/agents/planner.py review_pipeline/agents/comparator.py review_pipeline/agents/section_writer.py review_pipeline/agents/intro_conclusion_writer.py review_pipeline/contracts.py tests/test_agent_request_views.py tests/test_agent_planner_runtime.py tests/test_agent_comparator_runtime.py tests/test_agent_section_writer_runtime.py tests/test_agent_intro_conclusion_writer_runtime.py
git commit -m "refactor: separate model-visible request views from runtime metadata"
```

---

### Task 4: 让 planner 只负责正文，移除引言/结论双重职责

**Files:**
- Modify: `review_pipeline/agent_contracts/planner.py`
- Modify: `review_pipeline/agents/runtime.py`
- Modify: `review_pipeline/agents/section_writer.py`
- Modify: `review_pipeline/agents/intro_conclusion_writer.py`
- Modify: `prompts/planner.md`
- Modify: `prompts/section_writer.md`
- Modify: `tests/test_agent_contracts_planner.py`
- Modify: `tests/test_agent_planner_runtime.py`
- Modify: `tests/test_agent_section_writer_runtime.py`
- Modify: `tests/test_run_pipeline_mock.py`

**Step 1: 写失败测试，固定正文约束默认值**

测试要求：

1. 默认约束不再包含 `引言`
2. 默认约束不再包含 `结论`
3. planner 输出的 canonical body sections 只面向正文

**Step 2: 写失败测试，固定 section writer 不再处理结论**

测试要求：

1. section writer 不再把 `conclusion` 当作允许的正文 section
2. `compose_final_review(...)` 最终仍只出现一份引言、一份结论

**Step 3: 跑测试确认失败**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_planner tests.test_agent_planner_runtime tests.test_agent_section_writer_runtime tests.test_run_pipeline_mock -v
```

Expected: FAIL，因为当前默认章节与 section writer repair 逻辑仍保留旧职责。

**Step 4: 最小实现正文边界**

实现内容：

1. 把 planner 约束语义切换到 `required_body_sections`
2. 增加旧字段兼容读取
3. 默认正文集合改为 `比较分析 / 研究空白 / 未来方向`
4. 移除 section writer 对 `conclusion` 的特殊 repair 路径

**Step 5: 回归测试**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contracts_planner tests.test_agent_planner_runtime tests.test_agent_section_writer_runtime tests.test_agent_intro_conclusion_writer_runtime tests.test_run_pipeline_mock -v
```

Expected: PASS

**Step 6: Commit**

```powershell
git add review_pipeline/agent_contracts/planner.py review_pipeline/agents/runtime.py review_pipeline/agents/section_writer.py review_pipeline/agents/intro_conclusion_writer.py prompts/planner.md prompts/section_writer.md tests/test_agent_contracts_planner.py tests/test_agent_planner_runtime.py tests/test_agent_section_writer_runtime.py tests/test_agent_intro_conclusion_writer_runtime.py tests/test_run_pipeline_mock.py
git commit -m "refactor: scope planner to body sections only"
```

---

### Task 5: 收口 validator、文档与最终回归

**Files:**
- Modify: `docs/architecture/current-system-architecture.md`
- Modify: `docs/architecture/agent-io-contracts.md`
- Modify: `docs/plans/07-target-multi-agent-implementation-spec.md`
- Modify: `README.md`
- Modify: `tests/test_agent_contract_format_instructions.py`
- Modify: `tests/test_highlight_representation_contracts.py`

**Step 1: 评估并更新文档真值**

按仓库规则同步评估：

1. `README.md`
2. `docs/architecture/current-system-architecture.md`
3. `docs/architecture/agent-io-contracts.md`
4. `docs/plans/07-target-multi-agent-implementation-spec.md`

至少需要把字段职责、planner 正文边界、无 highlight 基线、prompt 去策略化原则写清楚。

**Step 2: 若合同字段变更，重新导出 I/O 文档快照**

如果 `review_pipeline/agent_contracts/*.py` 已变更字段语义，补齐或重跑仓库现有文档导出路径，并让 `agent-io-contracts.md` 与代码一致。

**Step 3: 跑完整回归**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_contract_format_instructions tests.test_highlight_representation_contracts tests.test_agent_planner_runtime tests.test_agent_comparator_runtime tests.test_agent_section_writer_runtime tests.test_agent_intro_conclusion_writer_runtime tests.test_agent_auditor_runtime tests.test_run_pipeline_mock tests.test_pipeline_orchestrator -v
```

Expected: PASS

**Step 4: 视情况跑一次真实 run**

Run:

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/run.yaml
```

重点检查：

1. planner request 不再带策略元数据噪声
2. request log 中不再出现 `planner_view`
3. 最终 review 只出现一份 `引言` 和一份 `结论`

**Step 5: Commit**

```powershell
git add docs/architecture/current-system-architecture.md docs/architecture/agent-io-contracts.md docs/plans/07-target-multi-agent-implementation-spec.md README.md tests/test_agent_contract_format_instructions.py tests/test_highlight_representation_contracts.py
git commit -m "docs: align contracts and specs with planner highlight boundary"
```

---

Plan complete and saved to `docs/plans/2026-04-14-planner-highlight-boundary-implementation-plan.md`. Two execution options:

**1. Subagent-Driven (this session)** - I dispatch fresh subagent per task, review between tasks, fast iteration

**2. Parallel Session (separate)** - Open new session with executing-plans, batch execution with checkpoints

**Which approach?**
