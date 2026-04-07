# Highlight Representation And Injection Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 将 `R1/R3/R5 × 3×4` 的表征方式与注入方式从 prompt 内部策略分支改造为“预计算表征工件 + runtime 硬门控”的真实执行机制，并补齐 `.gitignore` 与相关文档。

**Architecture:** 在五个主 agent 之外新增独立的 highlights 表征构建层，将 `author_highlights` 冻结为 `R1/R3/R5` 三类工件；shared runtime 统一加载工件、构造不含 highlights 的基础 `papers`，并按 `planner_only / section_writer_only / planner_and_section_writer / all_highlight_consumers` 注入矩阵为各 agent 传递可选 `highlight_payload`。prompt 去策略化，只保留职责与输出约束。

**Tech Stack:** Python, Pydantic, unittest, markdown prompt files, JSON artifacts

---

### Task 1: 更新设计与目标规范文档

**Files:**
- Create: `docs/plans/archive/2026-04-02-highlight-representation-and-injection-design.md`
- Modify: `docs/plans/07-target-multi-agent-implementation-spec.md`

**Step 1: Write the documentation changes**

将已确认的设计信息写入 design doc，并把目标规范中的核心目标态同步为：

1. `R1/R3/R5`
2. `planner_only / section_writer_only / planner_and_section_writer / all_highlight_consumers`
3. 预计算表征工件
4. runtime 硬门控

**Step 2: Verify the docs read cleanly**

Run:

```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; Get-Content -Raw -Encoding UTF8 'docs/plans/archive/2026-04-02-highlight-representation-and-injection-design.md'
```

Expected: 文档结构完整，包含 Section 1-4。

**Step 3: Commit**

如果仓库已初始化 Git，则执行：

```powershell
git add docs/plans/archive/2026-04-02-highlight-representation-and-injection-design.md docs/plans/07-target-multi-agent-implementation-spec.md
git commit -m "docs: define highlight representation and injection design"
```

### Task 2: 先补共享合同模型与纯代码测试骨架

**Files:**
- Modify: `review_pipeline/agent_contracts/common.py`
- Modify: `review_pipeline/agent_contracts/planner.py`
- Modify: `review_pipeline/agent_contracts/comparator.py`
- Modify: `review_pipeline/agent_contracts/section_writer.py`
- Modify: `review_pipeline/agent_contracts/intro_conclusion_writer.py`
- Modify: `review_pipeline/agent_contracts/auditor.py`
- Create: `tests/test_highlight_representation_contracts.py`
- Modify: `tests/test_pipeline_orchestrator.py`

**Step 1: Write the failing tests**

新增测试覆盖：

1. `HighlightStrategy` 新枚举值能通过校验。
2. `AgentPaperContext` 不含原始 highlights 字段。
3. `HighlightPayload`、`HighlightEvidenceRef`、`R5ClaimCard` 可被正确实例化。
4. 五个 agent 输入都接受 `highlight_payload` 与 `highlight_payload_meta` 可选字段。

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_highlight_representation_contracts tests.test_pipeline_orchestrator
```

Expected: FAIL，提示缺少共享模型或枚举不匹配。

**Step 3: Write minimal implementation**

在 `review_pipeline/agent_contracts/common.py` 中新增最小实现：

```python
class HighlightEvidenceRef(BaseModel):
    source: Literal["author_highlights", "abstract"]
    ref: str
    text: str


class AgentPaperContext(BaseModel):
    paper_id: str
    title: str
    abstract: str
    metadata: dict[str, Any] | None = None
    reference_entry: str | None = None
```

并在各 agent 输入合同中新增：

```python
highlight_payload: HighlightPayload | None = None
highlight_payload_meta: HighlightPayloadMeta | None = None
```

**Step 4: Run targeted tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_highlight_representation_contracts tests.test_pipeline_orchestrator
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/agent_contracts/common.py review_pipeline/agent_contracts/planner.py review_pipeline/agent_contracts/comparator.py review_pipeline/agent_contracts/section_writer.py review_pipeline/agent_contracts/intro_conclusion_writer.py review_pipeline/agent_contracts/auditor.py tests/test_highlight_representation_contracts.py tests/test_pipeline_orchestrator.py
git commit -m "feat: add highlight payload contract models"
```

### Task 3: 实现注入策略编译与基础 papers 视图

**Files:**
- Create: `review_pipeline/highlight_representation/policy.py`
- Modify: `review_pipeline/agents/runtime.py`
- Create: `tests/test_highlight_injection_policy.py`

**Step 1: Write the failing tests**

新增测试覆盖：

1. `planner_only` 只向 `planner` 注入 `highlight_payload`
2. `section_writer_only` 只向 `section_writer` 注入
3. `planner_and_section_writer` 只向两者注入
4. `all_highlight_consumers` 向五个 agent 注入
5. runtime 产出的 `papers` 视图不再包含 `author_highlights`

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_highlight_injection_policy
```

Expected: FAIL

**Step 3: Write minimal implementation**

在 `review_pipeline/highlight_representation/policy.py` 中实现：

```python
def build_agent_visibility(injection_mode: str) -> dict[str, bool]:
    ...
```

在 `review_pipeline/agents/runtime.py` 中实现：

1. 将原始 `papers` 转为 `AgentPaperContext`
2. 根据可见性矩阵附加 `highlight_payload`

**Step 4: Run targeted tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_highlight_injection_policy
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/highlight_representation/policy.py review_pipeline/agents/runtime.py tests/test_highlight_injection_policy.py
git commit -m "feat: add runtime highlight injection gating"
```

### Task 4: 先实现 `R1` 表征构建器

**Files:**
- Create: `review_pipeline/highlight_representation/models.py`
- Create: `review_pipeline/highlight_representation/builder.py`
- Create: `scripts/build_highlight_representation.py`
- Create: `tests/test_highlight_representation_builder_r1.py`

**Step 1: Write the failing tests**

新增测试覆盖：

1. `R1` 能从 `papers.jsonl` 中抽取 `author_highlights`
2. 每条 highlight 被分配稳定 `highlight_id`
3. `manifest.json` 与 `r1_author_highlights.json` 被正确落盘

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_highlight_representation_builder_r1
```

Expected: FAIL

**Step 3: Write minimal implementation**

在 `builder.py` 中先实现最小可用的 `R1`：

```python
def build_r1_payload(papers: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "representation": "r1",
        "source": "author_highlights",
        "papers": [...],
    }
```

**Step 4: Run targeted tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_highlight_representation_builder_r1
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/highlight_representation/models.py review_pipeline/highlight_representation/builder.py scripts/build_highlight_representation.py tests/test_highlight_representation_builder_r1.py
git commit -m "feat: build r1 highlight representation artifacts"
```

### Task 5: 实现 `R3/R5` 的 LLM 构建链路与离线回放测试

**Files:**
- Modify: `review_pipeline/highlight_representation/builder.py`
- Create: `review_pipeline/highlight_representation/loader.py`
- Create: `tests/test_highlight_representation_builder_r3_r5.py`
- Create: `tests/fixtures/highlight_representation/`

**Step 1: Write the failing tests**

新增测试覆盖：

1. `R3` 响应解析后能产出 `facet-tagged` 结构
2. `R5` 响应解析后能产出 `claim_cards + evidence_refs`
3. `claim_text` 不为空，且 `evidence_refs` 至少包含来源、锚点和文本
4. loader 能读取指定 representation 文件

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_highlight_representation_builder_r3_r5
```

Expected: FAIL

**Step 3: Write minimal implementation**

在 `builder.py` 中将 LLM 相关逻辑拆成：

```python
def build_r3_prompt(...): ...
def parse_r3_response(...): ...
def build_r5_prompt(...): ...
def parse_r5_response(...): ...
```

并使用 fixture/golden file 做离线回放测试。

**Step 4: Run targeted tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_highlight_representation_builder_r3_r5
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/highlight_representation/builder.py review_pipeline/highlight_representation/loader.py tests/test_highlight_representation_builder_r3_r5.py tests/fixtures/highlight_representation
git commit -m "feat: add r3 and r5 highlight builders"
```

### Task 6: 将 highlights 真正接入五个 agent 请求构造

**Files:**
- Modify: `review_pipeline/agents/planner.py`
- Modify: `review_pipeline/agents/comparator.py`
- Modify: `review_pipeline/agents/section_writer.py`
- Modify: `review_pipeline/agents/intro_conclusion_writer.py`
- Modify: `review_pipeline/agents/auditor.py`
- Modify: `tests/test_agent_planner_runtime.py`
- Modify: `tests/test_agent_comparator_runtime.py`
- Modify: `tests/test_agent_section_writer_runtime.py`
- Modify: `tests/test_agent_intro_conclusion_writer_runtime.py`
- Modify: `tests/test_agent_auditor_runtime.py`

**Step 1: Write the failing tests**

为五个 agent 分别新增断言：

1. 在可见条件下，payload 中包含 `highlight_payload`
2. 在不可见条件下，payload 中不存在 `highlight_payload`
3. `papers` 中不再泄漏原始 highlights

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_planner_runtime tests.test_agent_comparator_runtime tests.test_agent_section_writer_runtime tests.test_agent_intro_conclusion_writer_runtime tests.test_agent_auditor_runtime
```

Expected: FAIL

**Step 3: Write minimal implementation**

逐个 agent 输入构造改为读取 runtime 统一提供的：

```python
papers=request.agent_papers
highlight_payload=request.highlight_payloads.get("planner")
```

或等价结构。

**Step 4: Run targeted tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_agent_planner_runtime tests.test_agent_comparator_runtime tests.test_agent_section_writer_runtime tests.test_agent_intro_conclusion_writer_runtime tests.test_agent_auditor_runtime
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/agents/planner.py review_pipeline/agents/comparator.py review_pipeline/agents/section_writer.py review_pipeline/agents/intro_conclusion_writer.py review_pipeline/agents/auditor.py tests/test_agent_planner_runtime.py tests/test_agent_comparator_runtime.py tests/test_agent_section_writer_runtime.py tests/test_agent_intro_conclusion_writer_runtime.py tests/test_agent_auditor_runtime.py
git commit -m "feat: pass highlight payloads through agent runtimes"
```

### Task 7: 去策略化 prompt，并补 prompt 回归测试

**Files:**
- Modify: `prompts/planner.md`
- Modify: `prompts/comparator.md`
- Modify: `prompts/section_writer.md`
- Modify: `prompts/intro_conclusion_writer.md`
- Modify: `prompts/auditor.md`
- Modify: `tests/test_prompt_language_policy.py`

**Step 1: Write the failing tests**

新增断言：

1. prompt 中不再出现基于 `representation` 的分支说明
2. prompt 中不再出现基于 `injection_mode` 的分支说明
3. prompt 中只保留“若输入含 `highlight_payload` 则将其作为辅助信号”的弱说明

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_prompt_language_policy
```

Expected: FAIL

**Step 3: Write minimal prompt updates**

逐个 prompt 删除旧策略分支，并保留统一弱说明。

**Step 4: Run targeted tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_prompt_language_policy
```

Expected: PASS

**Step 5: Commit**

```powershell
git add prompts/planner.md prompts/comparator.md prompts/section_writer.md prompts/intro_conclusion_writer.md prompts/auditor.md tests/test_prompt_language_policy.py
git commit -m "refactor: de-strategize highlight prompts"
```

### Task 8: 补 `.gitignore` 与文档同步

**Files:**
- Create: `.gitignore`
- Modify: `README.md`
- Modify: `docs/architecture/current-system-architecture.md`
- Modify: `docs/plans/07-target-multi-agent-implementation-spec.md`
- Modify: `docs/architecture/agent-io-contracts.md`

**Step 1: Update ignore rules**

`.gitignore` 至少覆盖：

1. `.env`
2. `runs/`
3. `__pycache__/`
4. `.pytest_cache/`
5. `.coverage`
6. `*.pyc`

如表征构建过程中出现本地临时文件，也一并加入。

**Step 2: Update docs**

同步文档反映：

1. 预计算表征目录
2. `3×4` 注入方式
3. 新的运行步骤
4. 新的合同输入字段

**Step 3: Verify exported contract docs**

Run:

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline.agent_contracts.doc_export --output docs/architecture/agent-io-contracts.md
```

Expected: 文档成功导出，且字段与合同一致。

**Step 4: Commit**

```powershell
git add .gitignore README.md docs/architecture/current-system-architecture.md docs/plans/07-target-multi-agent-implementation-spec.md docs/architecture/agent-io-contracts.md
git commit -m "docs: sync highlight representation workflow"
```

### Task 9: 全量验证与试跑

**Files:**
- No code changes expected

**Step 1: Run full test suite**

Run:

```powershell
conda run -n mac_auto_review python -m unittest discover -s tests -p "test_*.py"
```

Expected: PASS

**Step 2: Run representative mock conditions**

Run:

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/run.yaml --mock
```

Expected:

1. 至少一个 `R1` 条件 mock 成功
2. 至少一个 `R5` 条件 mock 成功
3. `logs/` 中能看出不同 agent 的 `highlight_payload` 可见性差异

**Step 3: Run one real small-sample condition**

Run:

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/run.yaml
```

Expected:

1. 真实链路跑通
2. 中间产物中能追溯当前 `representation` 与 `injection_mode`
3. 未被注入的 agent request 中不存在 `highlight_payload`

**Step 4: Commit**

```powershell
git add .
git commit -m "test: verify highlight representation and injection pipeline"
```
