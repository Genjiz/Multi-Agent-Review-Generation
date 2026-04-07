# Run YAML v2 Migration Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Replace the current `run.yaml` v1-style runtime configuration with the confirmed `run.yaml v2` target design, and make the package entrypoint plus orchestrator consume that new configuration directly.

**Architecture:** The migration should be single-track, not dual-track. `configs/run.yaml` becomes the canonical `v2` config immediately, `review_pipeline/__main__.py` becomes the formal CLI entrypoint, and the orchestrator must stop depending on `agents.order` and the current ad hoc config shape. The implementation should introduce a dedicated config loading/normalization layer so the graph-oriented config semantics are parsed once and consumed consistently.

**Tech Stack:** Python 3, `unittest`, JSON/JSONL, YAML-like config loading, local markdown/json artifacts

---

### Task 1: Add characterization tests for `run.yaml v2` loading and package CLI entrypoint

**Files:**
- Create: `tests/test_pipeline_run_config.py`
- Modify: `tests/test_run_pipeline_mock.py`

**Step 1: Write the failing tests**

Add tests for:

1. loading `configs/run.yaml` as `v2` config
2. resolving `runtime.orchestrator.backend`, `graph_profile`, `execution.seeds`
3. resolving agent prompt/schema bindings from `agents.*`
4. verifying the package CLI entrypoint exists and forwards to the orchestrator
5. verifying the old `agents.order` assumption is no longer required

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_run_config tests.test_run_pipeline_mock
```

Expected:

1. import failures because the config loader or package CLI entrypoint does not exist yet
2. or assertion failures because the current orchestrator still expects the old config shape

**Step 3: Write minimal implementation**

Create only the smallest new config-loading surface and package CLI surface needed for the failing tests.

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_run_config tests.test_run_pipeline_mock
```

Expected: PASS

**Step 5: Commit**

```powershell
git add tests/test_pipeline_run_config.py tests/test_run_pipeline_mock.py review_pipeline
git commit -m "test: characterize run yaml v2 loading and package cli"
```

### Task 2: Implement a dedicated `run.yaml v2` config loading and normalization layer

**Files:**
- Create: `review_pipeline/config.py`
- Modify: `review_pipeline/orchestrator.py`
- Modify: `scripts/freeze_config.py`
- Test: `tests/test_pipeline_run_config.py`

**Step 1: Write the failing test**

Extend `tests/test_pipeline_run_config.py` to cover:

1. loading the raw file into a parsed config object
2. normalizing `runtime`, `execution`, `input`, `experiment`, `graph`, `agents`, `validation`, `outputs`
3. rejecting missing required `v2` fields such as `runtime.orchestrator.backend` or `graph_profile`
4. providing a stable normalized object the orchestrator can consume directly

**Step 2: Run test to verify it fails**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_run_config
```

Expected: FAIL because the config loader cannot yet normalize the new shape

**Step 3: Write minimal implementation**

Implement a dedicated loader/normalizer that:

1. reads `configs/run.yaml`
2. validates the file is `version: 2`
3. exposes the graph-oriented config sections explicitly
4. removes the orchestrator’s direct dependence on the current `config.get(...)` scatter pattern

**Step 4: Run test to verify it passes**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_run_config
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/config.py review_pipeline/orchestrator.py scripts/freeze_config.py tests/test_pipeline_run_config.py
git commit -m "feat: add run yaml v2 config loader"
```

### Task 3: Rewrite `configs/run.yaml` to the confirmed `v2` structure and update the orchestrator to consume it

**Files:**
- Modify: `configs/run.yaml`
- Modify: `review_pipeline/orchestrator.py`
- Modify: `review_pipeline/contracts.py`
- Test: `tests/test_run_pipeline_mock.py`
- Test: `tests/test_pipeline_run_config.py`

**Step 1: Write the failing test**

Extend the mock pipeline tests to verify:

1. the orchestrator reads the new `runtime.orchestrator.*` object
2. `execution.seeds` is read from `execution`, not `runtime`
3. prompt/schema paths come from `agents.*`
4. the pipeline no longer requires `agents.order`

**Step 2: Run test to verify it fails**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_run_config tests.test_run_pipeline_mock
```

Expected: FAIL because the mock pipeline still expects the old `v1` layout

**Step 3: Write minimal implementation**

1. replace the current `configs/run.yaml` contents with the confirmed `v2` structure
2. update the orchestrator to consume the normalized `v2` config object
3. remove reads of `agents.order`
4. keep current runtime behavior as close as possible where the new graph layer is not implemented yet

**Step 4: Run test to verify it passes**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_run_config tests.test_run_pipeline_mock
```

Expected: PASS

**Step 5: Commit**

```powershell
git add configs/run.yaml review_pipeline/orchestrator.py review_pipeline/contracts.py tests/test_pipeline_run_config.py tests/test_run_pipeline_mock.py
git commit -m "feat: migrate run yaml to v2 structure"
```

### Task 4: Promote `review_pipeline/__main__.py` to the formal entrypoint and retire the wrapper command path

**Files:**
- Create: `review_pipeline/__main__.py`
- Modify: `README.md`
- Modify: `docs/architecture/current-system-architecture.md`
- Modify: `tests/test_run_pipeline_mock.py`
- Delete: `scripts/run_pipeline.py`

**Step 1: Write the failing test**

Add tests that:

1. import `review_pipeline.__main__`
2. verify the package CLI path is the formal entrypoint
3. stop depending on `scripts.run_pipeline`

**Step 2: Run test to verify it fails**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_run_pipeline_mock
```

Expected: FAIL because the package CLI entrypoint and tests are not yet aligned

**Step 3: Write minimal implementation**

1. add `review_pipeline/__main__.py`
2. move CLI responsibility there
3. remove `scripts/run_pipeline.py`
4. update docs so the user-facing command reflects the new package entrypoint

**Step 4: Run test to verify it passes**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_run_pipeline_mock
```

Expected: PASS

**Step 5: Commit**

```powershell
git add review_pipeline/__main__.py README.md docs/architecture/current-system-architecture.md tests/test_run_pipeline_mock.py
git rm scripts/run_pipeline.py
git commit -m "refactor: promote package cli entrypoint"
```

### Task 5: Full regression verification for the new config and entrypoint

**Files:**
- Verify only

**Step 1: Run the full test suite**

```powershell
conda run -n mac_auto_review python -m unittest discover -s tests -p "test_*.py"
```

Expected: PASS

**Step 2: Run the mock pipeline with the new formal entrypoint**

```powershell
conda run -n mac_auto_review python -m review_pipeline --run-config configs/run.yaml --mock
```

Expected:

1. mock run completes successfully
2. artifacts are still written
3. `configs/run.yaml` is consumed in `v2` form

**Step 3: Commit**

```powershell
git add -A
git commit -m "refactor: complete run yaml v2 migration"
```

---

## Non-Goals For This Round

1. Do not implement the full `LangGraph` graph builder yet
2. Do not implement actual loop routing logic yet
3. Do not redesign prompt contents in this round
4. Do not redesign schema payloads beyond what is required by the config migration
5. Do not introduce batch experiment orchestration yet

## Success Criteria

1. `configs/run.yaml` is the canonical `v2` config
2. `review_pipeline/__main__.py` is the formal entrypoint
3. the orchestrator consumes normalized `v2` config semantics directly
4. the code no longer depends on `agents.order`
5. documentation reflects the new target and current state accurately
