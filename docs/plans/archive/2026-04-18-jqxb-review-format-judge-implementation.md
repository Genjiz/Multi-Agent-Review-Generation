# JQXB Citation And Judge Integration Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add journal-style numeric citations plus reference lists to final reviews, implement DeepSeek absolute judging with workbench entry, rerun the four `topic_001` conditions, and update the manuscript with real results.

**Architecture:** Keep `paper_id` as the internal citation truth for prompts, guards, and structured artifacts. Add a deterministic final-formatting layer that renders numeric citations and reference lists for exported Markdown, and add a new `review_pipeline.evaluation` path for repeated absolute judge scoring plus aggregation. Reuse existing task catalog / task runner infrastructure so the judge feature enters the workbench with minimal UI surface expansion.

**Tech Stack:** Python, existing `review_pipeline` runtime, FastAPI workbench API, React + Vite + TypeScript UI, `unittest`, DeepSeek via existing OpenAI-compatible adapter, web research for related work.

---

### Task 1: Freeze Approved Design In Repo Docs

**Files:**
- Create: `docs/plans/2026-04-18-jqxb-review-format-judge-design.md`
- Modify: `task_plan.md`
- Modify: `findings.md`
- Modify: `progress.md`

**Step 1: Save the approved design document**

Write the approved decisions, architecture, risks, and file map into the design doc.

**Step 2: Sync planning files**

Update `task_plan.md`, `findings.md`, and `progress.md` with the confirmed decisions and current phase.

**Step 3: Verify docs exist**

Run: `Get-ChildItem docs/plans/2026-04-18-jqxb-review-format-judge-*.md`
Expected: both the design doc and implementation plan files are present.

### Task 2: Write Failing Tests For Citation Formatting

**Files:**
- Create: `tests/test_citation_formatting.py`
- Modify: `tests/test_validate_reference_consistency.py`
- Modify: `tests/test_run_pipeline_mock.py`
- Modify: `tests/test_single_agent_baseline.py`

**Step 1: Add citation formatting unit tests**

Cover:

1. `[@paper_001] -> [1]`
2. `[@paper_001][@paper_002] -> [1,2]`
3. `[@paper_001; @paper_002] -> [1,2]`
4. auto-appended reference list order
5. exported citation map content

**Step 2: Add validator regression tests**

Add tests proving the validator can read:

1. legacy `[@paper_id]`
2. numeric `[1]`
3. grouped numeric citations such as `[1,2]`

**Step 3: Add pipeline / baseline expectation tests**

Update existing tests so final exported Markdown is expected to contain numeric citations and a reference list, while structured JSON can remain `paper_id`-based.

**Step 4: Run focused tests to verify failure**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_citation_formatting tests.test_validate_reference_consistency tests.test_single_agent_baseline tests.test_run_pipeline_mock
```

Expected: FAIL because the formatter and numeric-citation-aware validator do not exist yet.

### Task 3: Implement Citation Formatting Layer

**Files:**
- Create: `review_pipeline/citation_formatting.py`
- Modify: `review_pipeline/single_agent_baseline.py`
- Modify: `review_pipeline/agents/review_editor.py`
- Modify: `review_pipeline/validation/reference_consistency.py`

**Step 1: Implement formatter helpers**

Add functions to:

1. build `paper_id <-> citation_index` maps from `reference_registry`
2. render numeric citations
3. append `## 参考文献`
4. emit `reference_citation_map.json`-ready payload

**Step 2: Integrate into multi-agent final export**

Apply formatting after review editor guardrails pass and before the final Markdown is written for downstream audit / validation.

**Step 3: Integrate into single-agent final export**

Apply the same formatting before `review_final.md` is written.

**Step 4: Upgrade reference consistency parsing**

Let the validator recover cited `paper_id`s from numeric citations using the registry’s `citation_index`.

**Step 5: Re-run focused tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_citation_formatting tests.test_validate_reference_consistency tests.test_single_agent_baseline tests.test_run_pipeline_mock
```

Expected: PASS.

### Task 4: Write Failing Tests For Absolute Judge

**Files:**
- Create: `tests/test_review_absolute_judge.py`

**Step 1: Add contract tests for absolute judge**

Cover:

1. input bundle assembly
2. JSON parsing into the 7 rubric dimensions
3. 3-run aggregation
4. output file layout under `evaluation/deepseek_absolute/`

**Step 2: Add CLI behavior expectations**

Test:

1. default repeat count
2. output directory inference
3. aggregate artifact creation

**Step 3: Run judge tests to verify failure**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_review_absolute_judge
```

Expected: FAIL because judge module and CLI do not exist yet.

### Task 5: Implement DeepSeek Absolute Judge

**Files:**
- Create: `review_pipeline/evaluation/__init__.py`
- Create: `review_pipeline/evaluation/absolute_judge.py`
- Create: `scripts/run_review_absolute_judge.py`
- Create: `prompts/review_absolute_judge.md`
- Modify: `README.md`

**Step 1: Implement judge payload builder**

Use:

1. `topic_id`
2. `candidate_id`
3. `condition_id`
4. `reference_registry`
5. candidate review text
6. fixed prompt version from `08_judge_rubric.md`

**Step 2: Reuse existing LLM adapter**

Use the current OpenAI-compatible runtime path so DeepSeek JSON-only calls stay aligned with existing model invocation behavior.

**Step 3: Implement repeated runs + aggregation**

Write:

1. per-run raw response
2. per-run parsed JSON
3. `aggregate.json`
4. `aggregate.csv`

**Step 4: Run judge tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_review_absolute_judge
```

Expected: PASS.

### Task 6: Add Judge Task To Workbench Backend

**Files:**
- Modify: `review_pipeline/workbench_api/task_catalog.py`
- Modify: `tests/test_workbench_task_catalog.py`

**Step 1: Add a new task catalog entry**

Add one strong-entry or advanced-tool task for absolute judge execution.

**Step 2: Define command builder**

Parameters should include:

1. `review_file`
2. `reference_registry`
3. `topic_id`
4. `candidate_id`
5. `condition_id`
6. `repeat_count`
7. `output_dir`

**Step 3: Add backend tests first**

Verify command preview contains `scripts/run_review_absolute_judge.py` and correct repeated-run arguments.

**Step 4: Run backend task catalog tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_workbench_task_catalog tests.test_workbench_tasks_api
```

Expected: PASS.

### Task 7: Add Judge Task To Workbench Frontend

**Files:**
- Modify: `workbench_ui/src/pages/TaskWorkbenchPage.tsx`
- Modify: `workbench_ui/src/pages/TaskWorkbenchPage.test.tsx`

**Step 1: Add front-end task handling expectations**

Ensure the page can:

1. show the judge task
2. render parameter fields
3. preview the command
4. start the task

**Step 2: Update UI tests first**

Add or update tests for:

1. task selection
2. parameter rendering
3. command preview payload

**Step 3: Implement the UI wiring**

Keep the change inside the existing task-workbench pattern.

**Step 4: Run frontend tests**

Run:

```powershell
npm --prefix workbench_ui test -- --run
```

Expected: PASS.

### Task 8: Update User-Facing Docs

**Files:**
- Modify: `README.md`
- Modify: `docs/architecture/current-system-architecture.md`

**Step 1: Update README**

Document:

1. final citation style now exports numeric references
2. judge CLI usage
3. workbench judge entry

**Step 2: Update current architecture doc**

Document:

1. internal `paper_id` vs final numeric export split
2. new evaluation module
3. workbench judge task

**Step 3: Evaluate whether agent I/O export is needed**

Expected decision: no export unless contract models changed.

### Task 9: Clean Historical Runs Safely

**Files:**
- Modify: `progress.md`

**Step 1: Enumerate target paths to delete**

Delete all current `runs/` children except:

1. `runs/_workbench`
2. newly generated formal results from this round

**Step 2: Verify absolute paths before deletion**

Check the final resolved paths stay inside the workspace.

**Step 3: Remove old directories**

Use PowerShell native deletion only.

**Step 4: Log what was removed**

Record the kept and deleted directories in `progress.md`.

### Task 10: Run Regression Tests Before Live Experiments

**Files:**
- Modify: `progress.md`

**Step 1: Run Python test suite**

Run:

```powershell
conda run -n mac_auto_review python -m unittest discover -s tests -p "test_*.py"
```

Expected: PASS.

**Step 2: Run frontend tests**

Run:

```powershell
npm --prefix workbench_ui test -- --run
```

Expected: PASS.

**Step 3: If tests fail, fix before live calls**

Do not start real runs until regression is green.

### Task 11: Execute Four Live Generation Runs

**Files:**
- Create: `configs/_tmp_topic001_ma_a_live.yaml`
- Create: `configs/_tmp_topic001_ma_h_live.yaml`
- Create: `configs/_tmp_topic001_sa_a_live.yaml` (optional only if helper script needs config copy)
- Create: `configs/_tmp_topic001_sa_h_live.yaml` (optional only if helper script needs config copy)
- Modify: `progress.md`

**Step 1: Prepare run configs or commands**

Generate formal run names that clearly encode:

1. topic
2. condition
3. live status
4. date

**Step 2: Run MA-A**

Run:

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/_tmp_topic001_ma_a_live.yaml --highlight-representation none --highlight-injection-mode none
```

**Step 3: Run MA-H**

Run:

```powershell
conda run --no-capture-output -n mac_auto_review python -m review_pipeline --run-config configs/_tmp_topic001_ma_h_live.yaml --highlight-representation r1 --highlight-injection-mode all_highlight_consumers
```

**Step 4: Run SA-A**

Run:

```powershell
conda run --no-capture-output -n mac_auto_review python scripts/run_single_agent_baseline.py --run-config configs/run.yaml --representation none --run-dir runs/single_agent/<formal_sa_a_dir>
```

**Step 5: Run SA-H**

Run:

```powershell
conda run --no-capture-output -n mac_auto_review python scripts/run_single_agent_baseline.py --run-config configs/run.yaml --representation r1 --run-dir runs/single_agent/<formal_sa_h_dir>
```

**Step 6: Record run outputs**

Write the final resolved directories and status into `progress.md`.

### Task 12: Execute DeepSeek Absolute Judge For Four Reviews

**Files:**
- Modify: `progress.md`

**Step 1: Judge MA-A**

Run 3 repeats against its final review and registry.

**Step 2: Judge MA-H**

Run 3 repeats.

**Step 3: Judge SA-A**

Run 3 repeats.

**Step 4: Judge SA-H**

Run 3 repeats.

**Step 5: Build unified summary table**

Export a machine-readable summary table collecting:

1. condition
2. per-dimension mean
3. overall notes

### Task 13: Update Manuscript Experiment Sections

**Files:**
- Modify: `docs/paper_jqxb/03_manuscript_draft.md`
- Modify: `docs/paper_jqxb/05_related_work_directions.md`

**Step 1: Fill experiment placeholders**

Replace:

1. abstract result placeholders
2. Section 5 placeholders
3. discussion references to experimental evidence

**Step 2: Add results-backed narrative**

Use actual run outputs and aggregated judge results; do not invent statistics.

**Step 3: Add related-work sources**

Use web research with real scholarly sources to replace placeholder citation slots.

**Step 4: Normalize manuscript references**

Ensure the manuscript reference list is concrete and no longer placeholder-only.

### Task 14: Final Verification And Delivery

**Files:**
- Modify: `task_plan.md`
- Modify: `progress.md`

**Step 1: Re-run any impacted tests after manuscript-facing code changes**

Run the minimum relevant regression commands again.

**Step 2: Verify final artifacts exist**

Confirm:

1. four final review files
2. four judge aggregate outputs
3. updated manuscript draft
4. updated docs

**Step 3: Update planning files**

Mark phases complete and log any residual risks.
