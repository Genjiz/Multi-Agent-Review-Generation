# Chinese Review Language Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 收紧 section_writer 与 intro_conclusion_writer 的正文语言约束，使真实链路默认生成中文综述正文。

**Architecture:** 通过 prompt 行为层收紧正文语言要求，不改合同字段与 schema。用一个小型回归测试固定 prompt 中必须存在的中文输出约束与允许保留原文的例外说明，再回跑真实链路验证输出效果。

**Tech Stack:** Python、unittest、Markdown prompt 文件、现有 `review_pipeline.agents.*` 真实链路

---

### Task 1: 固定 prompt 语言约束测试

**Files:**
- Create: `tests/test_prompt_language_policy.py`

**Step 1: Write the failing test**

写一个测试文件，分别读取：

- `prompts/section_writer.md`
- `prompts/intro_conclusion_writer.md`

断言两份 prompt 都明确包含：

1. 正文默认使用中文学术写作；
2. 引用标签、`paper_id`、论文标题、模型名或术语可保留原文。

**Step 2: Run test to verify it fails**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_prompt_language_policy
```

Expected: FAIL，因为 prompt 里还没有这些明确表述。

**Step 3: Commit**

本仓库当前不是 git 工作树，跳过提交。

### Task 2: 修改两个 prompt

**Files:**
- Modify: `prompts/section_writer.md`
- Modify: `prompts/intro_conclusion_writer.md`

**Step 1: Write minimal implementation**

在两份 prompt 中新增明确规则：

1. 正文、总结性叙述、claim 文本默认使用中文；
2. 不要因为输入中存在英文摘要或英文论断就整体切换为英文；
3. 引用标签、`paper_id`、英文论文标题、模型名、缩写与必要术语可保留原文。

**Step 2: Run test to verify it passes**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_prompt_language_policy
```

Expected: PASS。

### Task 3: 更新当前实现文档

**Files:**
- Modify: `README.md`
- Modify: `docs/architecture/current-system-architecture.md`

**Step 1: Write minimal documentation**

补充当前实现说明：

1. `section_writer` 与 `intro_conclusion_writer` 默认生成中文学术正文；
2. 引用标签和必要英文术语允许保留原文。

**Step 2: Run doc-sensitive tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_prompt_language_policy tests.test_agent_contract_doc_export tests.test_pipeline_orchestrator
```

Expected: PASS。

### Task 4: 回跑真实链路

**Files:**
- Modify: `runs/dev_topic001/intermediate/section_draft.json`
- Modify: `runs/dev_topic001/final/claim_citation_final.json`
- Modify: `runs/dev_topic001/intermediate/intro_conclusion_draft.json`
- Modify: `runs/dev_topic001/final/review_final.md`

**Step 1: Re-run section writer**

Run:

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline.agents.section_writer --run-config configs/run.yaml --run-dir runs/dev_topic001
```

Expected: 生成新的 section 级草稿与 claim_citation。

**Step 2: Re-run intro/conclusion writer**

Run:

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline.agents.intro_conclusion_writer --run-config configs/run.yaml --run-dir runs/dev_topic001
```

Expected: `review_final.md` 更新为中文正文版本。

**Step 3: Optional auditor verification**

Run:

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline.agents.auditor --run-config configs/run.yaml --run-dir runs/dev_topic001
```

Expected: 审计可继续完成，不因语言策略修改而中断。

### Task 5: 完整回归

**Files:**
- None

**Step 1: Run full test suite**

Run:

```powershell
conda run -n mac_auto_review python -m unittest discover -s tests -p "test_*.py"
```

Expected: PASS。

**Step 2: Verify final artifacts**

人工检查：

1. `runs/dev_topic001/final/review_final.md`
2. `runs/dev_topic001/intermediate/section_draft.json`
3. `runs/dev_topic001/logs/001_intro_conclusion_writer_response_raw.txt`

确认正文已切回中文，且引用标签仍保持原样。
