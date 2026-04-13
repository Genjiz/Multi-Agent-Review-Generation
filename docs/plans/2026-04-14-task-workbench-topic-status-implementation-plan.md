# Task Workbench Topic Status Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Make the task workbench use managed `topic` inputs instead of free-form file paths, and show topic-scoped task completion state.

**Architecture:** Keep file ownership in `data/topics/<topic_id>/`, derive task input/output paths on the backend, and expose a dedicated status API for the task workbench. The frontend will switch topics through the existing topic activation API, render constrained task parameters, and display status badges plus task summaries from the new backend payload.

**Tech Stack:** FastAPI, Python unittest, React, TypeScript, Vitest, Testing Library

---

### Task 1: Backend TDD For Topic-Derived Tasks

**Files:**
- Modify: `tests/test_workbench_task_catalog.py`
- Modify: `tests/test_workbench_api_app.py`
- Modify: `tests/test_workbench_topics_api.py`
- Modify: `review_pipeline/workbench_api/task_catalog.py`
- Modify: `review_pipeline/workbench_api/routers/tasks.py`
- Create: `review_pipeline/workbench_api/task_status.py`

**Step 1: Write the failing test**

Add tests that assert:
- `xlsx_to_papers` no longer exposes free-form file path parameters.
- `highlight_build` and `highlight_response_generate` only expose constrained parameters.
- `GET /api/tasks/status?topic_id=<id>` returns topic-scoped status for the main workbench tasks.

**Step 2: Run test to verify it fails**

Run: `conda run -n mac_auto_review python -m unittest tests.test_workbench_task_catalog tests.test_workbench_api_app tests.test_workbench_topics_api -v`
Expected: FAIL because the catalog still exposes free-form file parameters and there is no status endpoint yet.

**Step 3: Write minimal implementation**

Implement topic-derived command builders, add topic/task status resolution, and expose the status API.

**Step 4: Run test to verify it passes**

Run: `conda run -n mac_auto_review python -m unittest tests.test_workbench_task_catalog tests.test_workbench_api_app tests.test_workbench_topics_api -v`
Expected: PASS

### Task 2: Frontend TDD For Topic Selector And Status Display

**Files:**
- Modify: `workbench_ui/src/pages/TaskWorkbenchPage.test.tsx`
- Modify: `workbench_ui/src/components/tasks/TaskFormPanel.tsx`
- Modify: `workbench_ui/src/components/tasks/TaskCatalogNav.tsx`
- Modify: `workbench_ui/src/pages/TaskWorkbenchPage.tsx`
- Modify: `workbench_ui/src/styles/globals.css`

**Step 1: Write the failing test**

Add tests that assert:
- The task page loads topics and renders a topic selector.
- Changing topic calls the topic activation API.
- Strong-entry tasks show topic-scoped status badges.
- The selected task shows status summary content and constrained form controls.

**Step 2: Run test to verify it fails**

Run: `npm --prefix workbench_ui test -- --run TaskWorkbenchPage`
Expected: FAIL because the page does not load topic status or render the new controls yet.

**Step 3: Write minimal implementation**

Implement topic loading/activation, task status rendering, and select controls for constrained parameters.

**Step 4: Run test to verify it passes**

Run: `npm --prefix workbench_ui test -- --run TaskWorkbenchPage`
Expected: PASS

### Task 3: Verification And Docs

**Files:**
- Modify: `README.md` if task workbench usage or task behavior changed
- Modify: `docs/architecture/current-system-architecture.md` if workbench task flow or API responsibilities changed

**Step 1: Run verification commands**

Run:
- `conda run -n mac_auto_review python -m unittest tests.test_workbench_task_catalog tests.test_workbench_api_app tests.test_workbench_topics_api tests.test_workbench_task_runner -v`
- `npm --prefix workbench_ui test -- --run TaskWorkbenchPage App`

Expected: PASS

**Step 2: Update docs**

Document the topic-driven task behavior and task status API/UI if the implementation changes user-facing workflow or architecture.
