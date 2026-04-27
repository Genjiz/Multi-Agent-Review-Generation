# Workbench Task Surface Implementation Plan

**Goal:** Reorganize the local workbench task surface into task-specific topic/profile/strategy controls and simplify the config page into topic management plus read-only diagnostics.

**Architecture:** The backend task catalog becomes the source of truth for task groups and task parameters. Runtime commands receive topic/profile/strategy overrides explicitly through CLI arguments, so frontend selection maps directly to backend execution. The frontend renders groups from catalog metadata and removes experiment/model connection editing from the config page.

**Tech Stack:** Python FastAPI backend, Python CLI scripts, React + TypeScript + Vitest frontend, `unittest` backend tests.

---

### Task 1: Backend Catalog Contract Tests

**Files:**
- Modify: `tests/test_workbench_task_catalog.py`
- Modify: `tests/test_workbench_tasks_api.py`

**Step 1: Write failing catalog tests**

Add assertions that `/api/tasks/catalog` and `build_task_catalog().to_dict()` include four groups in order:

```python
["preprocessing", "generation", "evaluation", "maintenance"]
```

Assert that tasks map to these groups:

```python
{
    "xlsx_to_papers": "preprocessing",
    "highlight_build": "preprocessing",
    "highlight_response_generate": "preprocessing",
    "pipeline_run": "generation",
    "single_agent_baseline_run": "generation",
    "single_agent_replay": "generation",
    "review_absolute_judge": "evaluation",
    "llm_expert_simulation": "evaluation",
    "validate_claim_citation": "maintenance",
    "validate_reference_consistency": "maintenance",
    "export_runtime_schemas": "maintenance",
    "export_agent_contract_docs": "maintenance",
}
```

**Step 2: Write failing command tests**

Add tests that:

- `pipeline_run.preview_command(...)` includes `--topic-id topic_999`, `--llm-profile glm`, `--run-id ...`, `--highlight-representation r5`, `--highlight-injection-mode all_highlight_consumers`.
- `single_agent_baseline_run.preview_command(...)` includes `--topic-id topic_999`, `--llm-profile glm`, `--representation r3`.
- `highlight_response_generate.preview_command(...)` includes `--llm-profile qwen`.
- `review_absolute_judge.preview_command(...)` includes `--llm-profile kimi`.
- `llm_expert_simulation.preview_command(...)` includes `scripts/run_llm_expert_simulation.py`, `--topic-id topic_999`, `--judge-profiles deepseek`.

**Step 3: Run failing tests**

Run:

```powershell
chcp 65001 > $null
conda run --no-capture-output -n mac_auto_review python -X utf8 -m unittest tests.test_workbench_task_catalog tests.test_workbench_tasks_api
```

Expected: FAIL because the catalog has two groups, lacks the expert task, and command builders do not pass every new CLI option.

### Task 2: Runtime Override Tests

**Files:**
- Modify: `tests/test_pipeline_run_config.py`
- Modify: `tests/test_single_agent_baseline_cli.py`
- Modify: `tests/test_generate_highlight_responses_cli.py`

**Step 1: Write failing config override test**

Add a test for `apply_runtime_experiment_overrides` that passes `topic_id_override="topic_999"` and expects:

```python
resolved["input"]["topic_id"] == "topic_999"
resolved["input"]["papers_file"] == "data/topics/topic_999/papers.jsonl"
resolved["raw"]["input"]["topic_id"] == "topic_999"
```

**Step 2: Write failing CLI parser tests**

Add tests that:

- `review_pipeline.orchestrator.parse_args(["--run-config", "configs/run.yaml", "--topic-id", "topic_999", "--llm-profile", "qwen"])` accepts `topic_id` and full profile set.
- `review_pipeline.single_agent_baseline.parse_args([... "--topic-id", "topic_999", "--llm-profile", "kimi"])` accepts topic/profile.
- `scripts.generate_highlight_responses.parse_args([... "--llm-profile", "qwen"])` accepts profile.

**Step 3: Run failing tests**

Run:

```powershell
chcp 65001 > $null
conda run --no-capture-output -n mac_auto_review python -X utf8 -m unittest tests.test_pipeline_run_config tests.test_single_agent_baseline_cli tests.test_generate_highlight_responses_cli
```

Expected: FAIL until runtime override and parser support are implemented.

### Task 3: Backend Runtime Implementation

**Files:**
- Modify: `review_pipeline/config.py`
- Modify: `review_pipeline/agents/runtime.py`
- Modify: `review_pipeline/orchestrator.py`
- Modify: `review_pipeline/single_agent_baseline.py`
- Modify: `scripts/run_single_agent_baseline.py`
- Modify: `scripts/generate_highlight_responses.py`

**Step 1: Add topic override support**

Extend `apply_runtime_experiment_overrides` with:

```python
topic_id_override: str | None = None
papers_file_override: str | None = None
```

When `topic_id_override` is present, set both `next_config["input"]` and `next_config["raw"]["input"]` to:

```python
topic_id = topic_id_override
papers_file = papers_file_override or f"data/topics/{topic_id_override}/papers.jsonl"
```

Add a short Chinese comment explaining that workbench task-level topic selection must not depend on mutating stable `run.yaml`.

**Step 2: Thread topic overrides into main runtime**

Add `topic_id_override` and `papers_file_override` parameters to `build_agent_run_request`, then pass them to `apply_runtime_experiment_overrides`.

**Step 3: Extend CLI parsers**

- In `review_pipeline/orchestrator.py`, add `--topic-id` and `--papers-file`; expand `--llm-profile` choices to all keys in `PROFILE_ENV_MAP`.
- In `review_pipeline/single_agent_baseline.py`, add `--topic-id` and `--papers-file`; expand `--llm-profile` choices to all supported profiles.
- In `scripts/run_single_agent_baseline.py`, pass topic overrides through.
- In `scripts/generate_highlight_responses.py`, add `--llm-profile` and create the model using `build_llm_runtime_config(..., profile_override=args.llm_profile)`.

**Step 4: Run runtime tests**

Run the command from Task 2. Expected: PASS.

### Task 4: Backend Catalog Implementation

**Files:**
- Modify: `review_pipeline/workbench_api/task_catalog.py`
- Modify: `review_pipeline/workbench_api/task_status.py`

**Step 1: Add group metadata**

Create `TaskGroupSpec` with `id`, `title`, `description`, `order`; add `groups` to `TaskCatalog.to_dict()`.

**Step 2: Update task grouping**

Assign tasks to:

- `preprocessing`
- `generation`
- `evaluation`
- `maintenance`

Add new `llm_expert_simulation` task.

**Step 3: Add task-level parameters**

Add `llm_profile` select parameters to LLM tasks. Add `representation` and `injection_mode` where they affect behavior. Add optional `run_id` for generation tasks.

**Step 4: Update command builders**

Ensure every relevant builder consumes `topic_id` and `llm_profile`. Derive default run IDs when `run_id` is blank:

```text
workbench__ma__<representation>__<injection_token>__<llm_profile>
workbench__sa__<llm_profile>
```

Maintenance validators must also derive blank/default paths from the selected `topic_id`; they must not keep `runs/dev_topic001` as a Workbench default.

**Step 5: Add generic status fallback**

Keep existing file-aware statuses, then add pending/history-backed status entries for tasks not covered by artifact introspection.

**Step 6: Run catalog/API tests**

Run the command from Task 1. Expected: PASS.

### Task 5: Frontend Task Surface Tests

**Files:**
- Modify: `workbench_ui/src/App.test.tsx`
- Modify: `workbench_ui/src/pages/TaskWorkbenchPage.test.tsx`

**Step 1: Update mock catalog**

Change mocked catalog response to include `groups` and the new group IDs.

**Step 2: Add UI assertions**

Assert the outer app navigation renders these as top-level panels rather than as children of a single `任务操作台` panel:

- `预处理`
- `综述生成`
- `评测`
- `维护与校验`

Assert each `TaskWorkbenchPage` instance receives a group id and only renders the tasks for that group.

Assert `pipeline_run` shows task-level `llm_profile`, `representation`, and `injection_mode`. Assert command preview includes selected topic/profile/strategy.

**Step 3: Add expert task assertion**

Select `llm_expert_simulation` and assert it shows `llm_profile` and `judge_scores`.

**Step 4: Run failing frontend task test**

Run:

```powershell
npm --prefix workbench_ui test -- --run TaskWorkbenchPage
```

Expected: FAIL until frontend changes are implemented.

### Task 6: Frontend Task Surface Implementation

**Files:**
- Modify: `workbench_ui/src/App.tsx`
- Modify: `workbench_ui/src/pages/TaskWorkbenchPage.tsx`
- Modify: `workbench_ui/src/components/tasks/TaskCatalogNav.tsx`
- Modify: `workbench_ui/src/components/tasks/TaskFormPanel.tsx`
- Maybe modify: `workbench_ui/src/styles/globals.css`

**Step 1: Promote task groups to top-level panels**

Register `preprocessing / generation / evaluation / maintenance` in `App.tsx` as top-level panels, peer with `配置 / 实验对比台 / 运行结果`, and pass the matching group id into `TaskWorkbenchPage`.

**Step 2: Use backend groups**

Add catalog response type `groups`, pass groups into `TaskCatalogNav`, and remove hardcoded two-group mapping.

**Step 3: Remove local experiment selection**

Stop using `loadExperimentSelection` in `TaskWorkbenchPage`. Let catalog parameters drive `representation`, `injection_mode`, and `llm_profile`.

**Step 4: Keep topic outermost**

Keep a single topic selector inside each top-level task entry, and ensure `buildTaskParams` always adds `topic_id` to preview/start payloads.

**Step 5: Filter grouped navigation**

Render only the current top-level entry's group section with stable headings and task buttons. Keep status badges from `taskStatuses`. Reuse existing layout styles unless a concrete responsive/layout failure appears.

**Step 6: Run frontend task test**

Run the command from Task 5. Expected: PASS.

### Task 7: Config Page Tests

**Files:**
- Modify: `workbench_ui/src/pages/ConfigPage.test.tsx`

**Step 1: Update assertions**

Assert config page still renders topic library and diagnostics. Assert it does not render editable fields:

- `runtime.llm.base_url`
- `runtime.llm.api_key_env`
- `experiment.architecture`
- `experiment.representation`
- `input.use_highlights`

Assert it shows read-only runtime/config summary text instead of a save button.

**Step 2: Run failing config test**

Run:

```powershell
npm --prefix workbench_ui test -- --run ConfigPage
```

Expected: FAIL until config page is simplified.

### Task 8: Config Page Implementation

**Files:**
- Modify: `workbench_ui/src/pages/ConfigPage.tsx`
- Modify: `workbench_ui/src/components/config/EffectiveConfigForm.tsx`
- Maybe modify: `workbench_ui/src/styles/globals.css`

**Step 1: Remove experiment localStorage dependency**

Delete `loadExperimentSelection` / `saveExperimentSelection` usage from `ConfigPage`.

**Step 2: Convert form to read-only summary**

Keep the component name for minimal churn, but make it a read-only summary with no `onSave` prop and no save button.

**Step 3: Keep topic upload/activation unchanged**

Do not modify `TopicLibraryPanel` behavior.

**Step 4: Run config test**

Run the command from Task 7. Expected: PASS.

### Task 9: Documentation Updates

**Files:**
- Modify: `README.md`
- Modify: `docs/architecture/current-system-architecture.md`
- Maybe modify: `task_plan.md`
- Maybe modify: `findings.md`
- Maybe modify: `progress.md`

**Step 1: Update README**

Document four workbench task groups, task-level model profile selection, and the fact that `base_url` / key env remain in `.env`.

**Step 2: Update architecture doc**

Document backend catalog as task-surface source of truth and explicit task-level topic/profile/strategy parameters.

**Step 3: Record no agent contract export needed**

Do not regenerate `docs/architecture/agent-io-contracts.md` unless agent contract fields changed.

### Task 10: Final Verification

**Files:**
- No edits unless failures require fixes.

**Step 1: Run backend targeted tests**

```powershell
chcp 65001 > $null
conda run --no-capture-output -n mac_auto_review python -X utf8 -m unittest tests.test_workbench_task_catalog tests.test_workbench_tasks_api tests.test_pipeline_run_config tests.test_single_agent_baseline_cli tests.test_generate_highlight_responses_cli
```

Expected: PASS.

**Step 2: Run frontend targeted tests**

```powershell
npm --prefix workbench_ui test -- --run TaskWorkbenchPage ConfigPage
```

Expected: PASS.

**Step 3: Run broader workbench frontend tests**

```powershell
npm --prefix workbench_ui test -- --run App ConfigPage TaskWorkbenchPage ExperimentsPage RunDetailPage
```

Expected: PASS.

**Step 4: Run frontend build**

```powershell
npm --prefix workbench_ui run build
```

Expected: PASS. This catches TypeScript strictness and production build issues that Vitest can miss.

**Step 5: Final doc check**

Re-read `README.md` and `docs/architecture/current-system-architecture.md` touched sections to ensure they match implementation.
