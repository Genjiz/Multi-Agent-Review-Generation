# Local Visual Workbench Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build the first local visual workbench for this repository, including versioned run layout cleanup, `execution.seeds` removal, a local FastAPI backend, and a React-based browser UI for task execution, run comparison, artifact browsing, and effective-config editing.

**Architecture:** Keep the existing review pipeline and CLI entrypoints as the source of business logic. Add a Python backend inside `review_pipeline/workbench_api/` that wraps those entrypoints, indexes run artifacts, and streams task state/logs; add a separate `workbench_ui/` frontend that talks only to the local API. Before building the UI, first normalize the run directory layout and remove the dead `execution.seeds` config so the workbench reads a cleaner, stable model.

**Tech Stack:** Python 3 in `mac_auto_review`, `unittest`, FastAPI, Pydantic, Server-Sent Events, React, Vite, TypeScript, Tailwind CSS, shadcn/ui, TanStack Table, react-markdown.

---

### Task 1: Remove `execution.seeds` Everywhere

**Files:**
- Modify: `configs/run.yaml`
- Modify: `configs/_tmp_topic001_highlight_generation_20260406.yaml`
- Modify: `scripts/freeze_config.py`
- Modify: `review_pipeline/config.py`
- Modify: `tests/test_pipeline_run_config.py`
- Modify: `tests/test_generate_highlight_responses_cli.py`
- Modify: `docs/architecture/current-system-architecture.md`
- Modify: `docs/plans/08-开放决策清单.md`
- Modify: `README.md`

**Step 1: Write the failing config test**

Add assertions in `tests/test_pipeline_run_config.py` that `execution` no longer exposes `seeds`, and that `load_run_config()` still succeeds without the field.

```python
def test_execution_block_does_not_require_seeds(self) -> None:
    execution = self.loaded["execution"]
    self.assertNotIn("seeds", execution)
```

**Step 2: Run test to verify it fails**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_run_config -v
```

Expected: FAIL because the fixture/config still includes `seeds`.

**Step 3: Remove the field and dead references**

Implement the minimal code change:

- Delete `execution.seeds` from `configs/run.yaml`
- Delete the same dead field from `configs/_tmp_topic001_highlight_generation_20260406.yaml`
- Stop exporting/reading it in `scripts/freeze_config.py`
- Remove any config/test assumptions that the field exists

**Step 4: Run focused tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_run_config tests.test_generate_highlight_responses_cli -v
```

Expected: PASS

**Step 5: Update docs and commit**

Document that `execution.seeds` was removed because it had no live execution semantics, and update any active planning docs that still describe it as a current field. Then commit:

```powershell
git add configs/run.yaml configs/_tmp_topic001_highlight_generation_20260406.yaml scripts/freeze_config.py review_pipeline/config.py tests/test_pipeline_run_config.py tests/test_generate_highlight_responses_cli.py README.md docs/architecture/current-system-architecture.md docs/plans/08-开放决策清单.md
git commit -m "refactor: remove unused execution seeds config"
```

---

### Task 2: Introduce Versioned Run Layout Abstraction

**Files:**
- Create: `review_pipeline/run_layout.py`
- Modify: `review_pipeline/artifacts.py`
- Modify: `review_pipeline/agents/runtime.py`
- Modify: `review_pipeline/agents/planner.py`
- Modify: `review_pipeline/agents/comparator.py`
- Modify: `review_pipeline/agents/section_writer.py`
- Modify: `review_pipeline/agents/intro_conclusion_writer.py`
- Modify: `review_pipeline/agents/review_editor.py`
- Modify: `review_pipeline/agents/auditor.py`
- Modify: `review_pipeline/orchestrator.py`
- Test: `tests/test_pipeline_artifacts.py`
- Test: `tests/test_run_pipeline_mock.py`

**Step 1: Write the failing layout test**

Add tests that describe the new layout contract: agent-scoped folders, versioned intermediate files, stable `final/*` outputs.

```python
def test_run_layout_builds_versioned_agent_paths(self) -> None:
    layout = build_run_layout(run_dir, outputs_cfg={})
    self.assertTrue(str(layout.planner_outline).endswith("01_planner/outline_v1.json"))
    self.assertTrue(str(layout.final_review).endswith("final/review_final.md"))
```

**Step 2: Run test to verify it fails**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_artifacts -v
```

Expected: FAIL because no run layout abstraction exists yet.

**Step 3: Implement the layout abstraction**

Create `review_pipeline/run_layout.py` with a central layout model and helper constructors. Route all current path resolution through that abstraction instead of hand-built string defaults.

```python
@dataclass
class RunLayout:
    planner_outline: Path
    comparison_matrix: Path
    section_draft: Path
    intro_conclusion_draft: Path
    review_editor_draft: Path
    auditor_report: Path
    final_review: Path
    claim_citation: Path
    reference_registry: Path
    audit_summary: Path
```

**Step 4: Migrate runtime and agent writers**

Update the runtime and agent modules to use the shared layout object so all writes land in:

- `00_prepare/`
- `01_planner/`
- `02_comparator/`
- `03_sections/`
- `04_intro_conclusion/`
- `05_review_editor/`
- `06_auditor/`
- `final/`
- `logs/`

**Step 5: Run focused regression tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_artifacts tests.test_run_pipeline_mock -v
```

Expected: PASS

**Step 6: Commit**

```powershell
git add review_pipeline/run_layout.py review_pipeline/artifacts.py review_pipeline/agents/runtime.py review_pipeline/agents/planner.py review_pipeline/agents/comparator.py review_pipeline/agents/section_writer.py review_pipeline/agents/intro_conclusion_writer.py review_pipeline/agents/review_editor.py review_pipeline/agents/auditor.py review_pipeline/orchestrator.py tests/test_pipeline_artifacts.py tests/test_run_pipeline_mock.py
git commit -m "refactor: add versioned run layout abstraction"
```

---

### Task 3: Persist Run Metadata for the Workbench

**Files:**
- Create: `review_pipeline/workbench_api/__init__.py`
- Create: `review_pipeline/workbench_api/run_index.py`
- Modify: `review_pipeline/orchestrator.py`
- Modify: `review_pipeline/agents/runtime.py`
- Test: `tests/test_workbench_run_index.py`

**Step 1: Write the failing metadata test**

Add a test that expects each run to emit machine-readable metadata, including artifact paths and task history stubs.

```python
def test_run_index_file_is_written_for_mock_run(self) -> None:
    result = run_pipeline(config_path=self.config_path, use_mock=True)
    index_path = Path(result["run_dir"]) / "run_index.json"
    self.assertTrue(index_path.exists())
```

**Step 2: Run test to verify it fails**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_workbench_run_index -v
```

Expected: FAIL because `run_index.json` is not written yet.

**Step 3: Implement minimal run indexing**

Create a lightweight run index writer that stores:

- `run_id`
- `topic_id`
- effective artifact paths
- task history placeholder
- timestamps
- summary config fields needed by the compare UI

**Step 4: Run focused tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_workbench_run_index tests.test_run_pipeline_mock -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/workbench_api/__init__.py review_pipeline/workbench_api/run_index.py review_pipeline/orchestrator.py review_pipeline/agents/runtime.py tests/test_workbench_run_index.py
git commit -m "feat: persist run index metadata for workbench"
```

---

### Task 4: Scaffold the FastAPI Workbench Backend

**Files:**
- Create: `review_pipeline/workbench_api/app.py`
- Create: `review_pipeline/workbench_api/models.py`
- Create: `review_pipeline/workbench_api/routers/__init__.py`
- Create: `review_pipeline/workbench_api/routers/health.py`
- Create: `scripts/run_workbench_api.py`
- Test: `tests/test_workbench_api_app.py`

**Step 1: Write the failing API smoke test**

```python
from fastapi.testclient import TestClient
from review_pipeline.workbench_api.app import create_app

def test_health_endpoint_returns_ok():
    client = TestClient(create_app())
    assert client.get("/api/health").json() == {"ok": True}
```

**Step 2: Run test to verify it fails**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_workbench_api_app -v
```

Expected: FAIL because the package/app does not exist.

**Step 3: Implement the minimal backend shell**

Create the FastAPI app factory, root router registration, and a tiny `scripts/run_workbench_api.py` wrapper.

**Step 4: Run focused tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_workbench_api_app -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/workbench_api/app.py review_pipeline/workbench_api/models.py review_pipeline/workbench_api/routers/__init__.py review_pipeline/workbench_api/routers/health.py scripts/run_workbench_api.py tests/test_workbench_api_app.py
git commit -m "feat: scaffold workbench fastapi backend"
```

---

### Task 5: Implement Task Catalog and Single Active Task Runner

**Files:**
- Create: `review_pipeline/workbench_api/task_catalog.py`
- Create: `review_pipeline/workbench_api/task_runner.py`
- Create: `review_pipeline/workbench_api/routers/tasks.py`
- Modify: `review_pipeline/workbench_api/app.py`
- Test: `tests/test_workbench_task_catalog.py`
- Test: `tests/test_workbench_task_runner.py`

**Step 1: Write failing tests for task discovery and locking**

```python
def test_catalog_exposes_primary_task_groups(self):
    catalog = build_task_catalog()
    self.assertIn("pipeline_run", catalog.ids())
    self.assertIn("highlight_build", catalog.ids())

def test_runner_rejects_second_active_task(self):
    runner = InMemoryTaskRunner()
    runner.start(fake_task_spec("one"))
    with self.assertRaises(RuntimeError):
        runner.start(fake_task_spec("two"))
```

**Step 2: Run tests to verify failure**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_workbench_task_catalog tests.test_workbench_task_runner -v
```

Expected: FAIL because no catalog/runner exists.

**Step 3: Implement minimal task services**

Task catalog should define:

- strong-entry tasks
- advanced-tool tasks
- parameter schemas
- command preview builder

Task runner should:

- enforce only one active task
- launch subprocesses
- capture stdout/stderr
- persist task history JSON

**Step 4: Expose task APIs**

Add backend routes for:

- task catalog
- command preview
- task start
- active task status
- task history

**Step 5: Run focused tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_workbench_task_catalog tests.test_workbench_task_runner tests.test_workbench_api_app -v
```

Expected: PASS

**Step 6: Commit**

```powershell
git add review_pipeline/workbench_api/task_catalog.py review_pipeline/workbench_api/task_runner.py review_pipeline/workbench_api/routers/tasks.py review_pipeline/workbench_api/app.py tests/test_workbench_task_catalog.py tests/test_workbench_task_runner.py
git commit -m "feat: add workbench task catalog and single task runner"
```

---

### Task 6: Add SSE Log Streaming and Run/Artifact Read APIs

**Files:**
- Create: `review_pipeline/workbench_api/routers/runs.py`
- Create: `review_pipeline/workbench_api/routers/artifacts.py`
- Modify: `review_pipeline/workbench_api/task_runner.py`
- Modify: `review_pipeline/workbench_api/run_index.py`
- Modify: `review_pipeline/workbench_api/app.py`
- Test: `tests/test_workbench_runs_api.py`
- Test: `tests/test_workbench_artifacts_api.py`

**Step 1: Write failing API tests**

```python
def test_runs_endpoint_lists_run_index_records(self):
    response = client.get("/api/runs")
    self.assertEqual(response.status_code, 200)

def test_artifact_endpoint_returns_markdown_payload(self):
    response = client.get("/api/artifacts/content", params={"path": self.markdown_path})
    self.assertEqual(response.json()["kind"], "markdown")
```

**Step 2: Run tests to verify failure**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_workbench_runs_api tests.test_workbench_artifacts_api -v
```

Expected: FAIL because the routes do not exist.

**Step 3: Implement run/artifact APIs**

Expose:

- `/api/runs`
- `/api/runs/{run_id}`
- `/api/artifacts/tree`
- `/api/artifacts/content`
- `/api/tasks/stream/{task_id}` via SSE

Artifact content API should classify payloads as:

- `json`
- `markdown`
- `text`

**Step 4: Run focused tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_workbench_runs_api tests.test_workbench_artifacts_api -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/workbench_api/routers/runs.py review_pipeline/workbench_api/routers/artifacts.py review_pipeline/workbench_api/task_runner.py review_pipeline/workbench_api/run_index.py review_pipeline/workbench_api/app.py tests/test_workbench_runs_api.py tests/test_workbench_artifacts_api.py
git commit -m "feat: add run browsing and artifact content apis"
```

---

### Task 7: Add Effective Config Projection and Diagnostics APIs

**Files:**
- Create: `review_pipeline/workbench_api/config_projection.py`
- Create: `review_pipeline/workbench_api/routers/config.py`
- Modify: `review_pipeline/workbench_api/app.py`
- Test: `tests/test_workbench_config_projection.py`
- Test: `tests/test_workbench_config_api.py`

**Step 1: Write failing tests for effective-config filtering**

```python
def test_projection_splits_effective_and_diagnostic_fields(self):
    projection = project_config(self.resolved_config)
    self.assertIn("input", projection.effective)
    self.assertIn("graph.revision_loops", projection.diagnostics)
    self.assertNotIn("execution.seeds", projection.diagnostics)
```

**Step 2: Run tests to verify failure**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_workbench_config_projection tests.test_workbench_config_api -v
```

Expected: FAIL because projection APIs do not exist.

**Step 3: Implement config services**

Projection service should provide:

- effective editable config
- read-only diagnostics
- YAML write-back for effective fields only

Config API should expose:

- `GET /api/config/effective`
- `GET /api/config/diagnostics`
- `PUT /api/config/effective`

**Step 4: Run focused tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_workbench_config_projection tests.test_workbench_config_api -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/workbench_api/config_projection.py review_pipeline/workbench_api/routers/config.py review_pipeline/workbench_api/app.py tests/test_workbench_config_projection.py tests/test_workbench_config_api.py
git commit -m "feat: add effective config projection and diagnostics api"
```

---

### Task 8: Scaffold the React Frontend Workspace

**Files:**
- Create: `workbench_ui/package.json`
- Create: `workbench_ui/tsconfig.json`
- Create: `workbench_ui/vite.config.ts`
- Create: `workbench_ui/index.html`
- Create: `workbench_ui/src/main.tsx`
- Create: `workbench_ui/src/App.tsx`
- Create: `workbench_ui/src/lib/api.ts`
- Create: `workbench_ui/src/styles/globals.css`
- Create: `workbench_ui/src/test/setup.ts`
- Create: `workbench_ui/src/App.test.tsx`

**Step 1: Write the failing frontend smoke test**

```tsx
import { render, screen } from '@testing-library/react';
import App from './App';

test('renders workbench shell navigation', () => {
  render(<App />);
  expect(screen.getByText('任务操作台')).toBeInTheDocument();
});
```

**Step 2: Run test to verify it fails**

Run:

```powershell
npm --prefix workbench_ui test -- --run
```

Expected: FAIL because the workspace does not exist yet.

**Step 3: Scaffold the frontend shell**

Set up:

- Vite + React + TypeScript
- Tailwind
- shadcn/ui baseline
- test runner (`vitest`)

**Step 4: Run the smoke test**

Run:

```powershell
npm --prefix workbench_ui install
npm --prefix workbench_ui test -- --run
```

Expected: PASS

**Step 5: Commit**

```powershell
git add workbench_ui
git commit -m "feat: scaffold workbench react frontend"
```

---

### Task 9: Build the Task Workbench Page

**Files:**
- Create: `workbench_ui/src/pages/TaskWorkbenchPage.tsx`
- Create: `workbench_ui/src/components/tasks/TaskCatalogNav.tsx`
- Create: `workbench_ui/src/components/tasks/TaskFormPanel.tsx`
- Create: `workbench_ui/src/components/tasks/CommandPreviewPanel.tsx`
- Create: `workbench_ui/src/components/tasks/TaskLogPanel.tsx`
- Modify: `workbench_ui/src/App.tsx`
- Test: `workbench_ui/src/pages/TaskWorkbenchPage.test.tsx`

**Step 1: Write the failing UI test**

```tsx
test('shows command preview and start button for selected task', async () => {
  render(<TaskWorkbenchPage />);
  expect(await screen.findByText('执行命令')).toBeInTheDocument();
  expect(screen.getByRole('button', { name: '启动任务' })).toBeEnabled();
});
```

**Step 2: Run test to verify failure**

Run:

```powershell
npm --prefix workbench_ui test -- --run TaskWorkbenchPage
```

Expected: FAIL because the page/components do not exist.

**Step 3: Implement the task page**

The page should support:

- strong-entry task groups
- advanced tools section
- dynamic parameter form
- command preview
- start button
- single-active-task state
- live log panel

**Step 4: Run frontend tests**

Run:

```powershell
npm --prefix workbench_ui test -- --run
```

Expected: PASS

**Step 5: Commit**

```powershell
git add workbench_ui/src/pages/TaskWorkbenchPage.tsx workbench_ui/src/components/tasks workbench_ui/src/App.tsx workbench_ui/src/pages/TaskWorkbenchPage.test.tsx
git commit -m "feat: add task workbench page"
```

---

### Task 10: Build Run Comparison and Run Detail Pages

**Files:**
- Create: `workbench_ui/src/pages/ExperimentsPage.tsx`
- Create: `workbench_ui/src/pages/RunDetailPage.tsx`
- Create: `workbench_ui/src/components/runs/RunCompareTable.tsx`
- Create: `workbench_ui/src/components/runs/ArtifactTree.tsx`
- Create: `workbench_ui/src/components/runs/JsonViewer.tsx`
- Create: `workbench_ui/src/components/runs/MarkdownViewer.tsx`
- Modify: `workbench_ui/src/App.tsx`
- Test: `workbench_ui/src/pages/ExperimentsPage.test.tsx`
- Test: `workbench_ui/src/pages/RunDetailPage.test.tsx`

**Step 1: Write failing tests**

```tsx
test('experiments page compares selected runs', async () => {
  render(<ExperimentsPage />);
  expect(await screen.findByText('配置差异')).toBeInTheDocument();
});

test('run detail renders markdown artifact content', async () => {
  render(<RunDetailPage />);
  expect(await screen.findByRole('heading', { name: /review/i })).toBeInTheDocument();
});
```

**Step 2: Run tests to verify failure**

Run:

```powershell
npm --prefix workbench_ui test -- --run ExperimentsPage RunDetailPage
```

Expected: FAIL because the pages do not exist.

**Step 3: Implement comparison and artifact pages**

Experiments page:

- select multiple runs
- show effective config diffs
- show key metrics
- link to run details

Run detail page:

- artifact tree
- JSON viewer
- Markdown renderer
- raw log / command history tabs

**Step 4: Run frontend tests**

Run:

```powershell
npm --prefix workbench_ui test -- --run
```

Expected: PASS

**Step 5: Commit**

```powershell
git add workbench_ui/src/pages/ExperimentsPage.tsx workbench_ui/src/pages/RunDetailPage.tsx workbench_ui/src/components/runs workbench_ui/src/App.tsx workbench_ui/src/pages/ExperimentsPage.test.tsx workbench_ui/src/pages/RunDetailPage.test.tsx
git commit -m "feat: add run comparison and detail pages"
```

---

### Task 11: Build the Config Page

**Files:**
- Create: `workbench_ui/src/pages/ConfigPage.tsx`
- Create: `workbench_ui/src/components/config/EffectiveConfigForm.tsx`
- Create: `workbench_ui/src/components/config/DiagnosticsPanel.tsx`
- Modify: `workbench_ui/src/App.tsx`
- Test: `workbench_ui/src/pages/ConfigPage.test.tsx`

**Step 1: Write the failing config UI test**

```tsx
test('config page separates editable config from diagnostics', async () => {
  render(<ConfigPage />);
  expect(await screen.findByText('生效配置')).toBeInTheDocument();
  expect(screen.getByText('未启用配置')).toBeInTheDocument();
});
```

**Step 2: Run test to verify failure**

Run:

```powershell
npm --prefix workbench_ui test -- --run ConfigPage
```

Expected: FAIL because the page does not exist.

**Step 3: Implement the config UI**

Support:

- editable effective config form
- save back to `configs/run.yaml`
- read-only diagnostics accordion
- inline explanation for hidden/uneditable fields

**Step 4: Run frontend tests**

Run:

```powershell
npm --prefix workbench_ui test -- --run
```

Expected: PASS

**Step 5: Commit**

```powershell
git add workbench_ui/src/pages/ConfigPage.tsx workbench_ui/src/components/config workbench_ui/src/App.tsx workbench_ui/src/pages/ConfigPage.test.tsx
git commit -m "feat: add effective config page"
```

---

### Task 12: Final Integration, Docs, and Verification

**Files:**
- Modify: `README.md`
- Modify: `docs/architecture/current-system-architecture.md`
- Modify: `docs/plans/2026-04-12-local-visual-workbench-design.md`
- Create: `docs/architecture/workbench-api-overview.md`
- Create: `tests/test_workbench_endpoints_smoke.py`

**Step 1: Add the final backend smoke test**

```python
def test_workbench_api_exposes_core_routes(self) -> None:
    client = TestClient(create_app())
    self.assertEqual(client.get("/api/health").status_code, 200)
    self.assertEqual(client.get("/api/tasks/catalog").status_code, 200)
    self.assertEqual(client.get("/api/config/effective").status_code, 200)
```

**Step 2: Run test to verify behavior**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_workbench_endpoints_smoke -v
```

Expected: PASS

**Step 3: Update docs**

README and architecture docs must cover:

- new `workbench_ui/` directory
- new FastAPI backend entrypoint
- how to launch backend and frontend
- new run directory structure
- removal of `execution.seeds`

**Step 4: Run full verification**

Run:

```powershell
conda run -n mac_auto_review python -m unittest discover -s tests -p "test_*.py"
npm --prefix workbench_ui test -- --run
```

Expected: all tests PASS

**Step 5: Request code review and commit**

Use `@verification-before-completion` and `@requesting-code-review` before the final commit.

```powershell
git add README.md docs/architecture/current-system-architecture.md docs/architecture/workbench-api-overview.md docs/plans/2026-04-12-local-visual-workbench-design.md tests/test_workbench_endpoints_smoke.py
git commit -m "docs: finalize local visual workbench integration"
```

---

## Notes for Execution

1. Implement in order; later tasks assume the run layout and backend APIs already exist.
2. Do not merge task runner and run browsing work into one step; keep the single-active-task behavior simple.
3. Preserve backward-compatible stable final artifact paths even while moving intermediate files into agent-scoped versioned folders.
4. Do not reintroduce `execution.seeds` in docs, diagnostics, manifests, or UI forms.
5. Keep comments in code concise and in Chinese when comments are needed.

## Suggested Verification Milestones

1. After Task 2: existing pipeline still runs with the new layout.
2. After Task 6: backend APIs can list runs and stream task logs.
3. After Task 9: task workbench can execute a real CLI command end-to-end.
4. After Task 12: docs and tests reflect the new workbench and run layout.
