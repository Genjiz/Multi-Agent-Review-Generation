# Pipeline Structure Refactor Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Extract the current pipeline logic into a reusable package layer while keeping existing CLI entrypoints and runtime behavior stable.

**Architecture:** The refactor will not jump directly to LangGraph, loops, or experiment runners. Instead, it will first split the current `scripts/` god-file structure into a package-oriented layout, keep `scripts/` as thin wrappers, preserve current outputs and prompt/schema contracts, and use characterization tests plus TDD for every new package boundary.

**Tech Stack:** Python 3, `unittest`, JSON/JSONL, local markdown/json artifacts, optional `jsonschema`

---

### Task 1: Create phase-1 characterization tests for the new package API

**Files:**
- Create: `tests/test_pipeline_contracts.py`
- Create: `tests/test_pipeline_artifacts.py`
- Modify: `tests/test_run_pipeline_mock.py`

**Step 1: Write the failing tests**

Add tests for:

1. `review_pipeline.contracts.dedupe_string_list`
2. `review_pipeline.contracts.normalize_outline_payload`
3. `review_pipeline.contracts.normalize_comparison_matrix_payload`
4. `review_pipeline.contracts.normalize_section_writer_payload`
5. `review_pipeline.contracts.extract_strategy`
6. `review_pipeline.contracts.assert_strategy_equal`
7. `review_pipeline.artifacts.resolve_run_output`
8. `review_pipeline.artifacts.save_json`
9. `review_pipeline.artifacts.save_markdown`

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_contracts tests.test_pipeline_artifacts
```

Expected:

1. Import failures because `review_pipeline` package modules do not exist yet
2. Or attribute errors because the extracted API is not implemented yet

**Step 3: Write minimal implementation**

Create the package skeleton and implement only the functions required by these tests.

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_contracts tests.test_pipeline_artifacts
```

Expected: PASS

**Step 5: Commit**

```powershell
git add tests/test_pipeline_contracts.py tests/test_pipeline_artifacts.py review_pipeline
git commit -m "refactor: extract pipeline contracts and artifact helpers"
```

### Task 2: Extract the orchestrator into a package while keeping the CLI stable

**Files:**
- Create: `review_pipeline/__init__.py`
- Create: `review_pipeline/orchestrator.py`
- Modify: `scripts/run_pipeline.py`
- Modify: `tests/test_run_pipeline_mock.py`

**Step 1: Write the failing test**

Add tests for:

1. `review_pipeline.orchestrator.run_pipeline` mock execution path
2. wrapper compatibility from `scripts.run_pipeline`
3. output artifact shape remaining unchanged

**Step 2: Run test to verify it fails**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_run_pipeline_mock
```

Expected: FAIL because the new package entrypoint does not exist yet

**Step 3: Write minimal implementation**

Move orchestration logic from `scripts/run_pipeline.py` into `review_pipeline/orchestrator.py`, then reduce `scripts/run_pipeline.py` to:

1. CLI argument parsing
2. backward-compatible re-exports needed by tests or scripts
3. a thin `main()` entrypoint

**Step 4: Run test to verify it passes**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_run_pipeline_mock
```

Expected: PASS

**Step 5: Commit**

```powershell
git add scripts/run_pipeline.py review_pipeline/orchestrator.py tests/test_run_pipeline_mock.py
git commit -m "refactor: extract pipeline orchestrator package"
```

### Task 3: Extract reusable runtime modules and keep `scripts/` as wrappers

**Files:**
- Create: `review_pipeline/llm/__init__.py`
- Create: `review_pipeline/llm/adapter.py`
- Create: `review_pipeline/validation/__init__.py`
- Create: `review_pipeline/validation/schema_runtime.py`
- Create: `review_pipeline/validation/claim_citation.py`
- Create: `review_pipeline/validation/reference_consistency.py`
- Create: `review_pipeline/data/__init__.py`
- Create: `review_pipeline/data/reference_registry.py`
- Modify: `scripts/llm_adapter.py`
- Modify: `scripts/schema_runtime_validator.py`
- Modify: `scripts/validate_claim_citation.py`
- Modify: `scripts/validate_reference_consistency.py`
- Modify: `scripts/build_reference_registry.py`

**Step 1: Write the failing tests**

Add or update tests so they import the new package modules and verify wrapper compatibility.

**Step 2: Run tests to verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest discover -s tests -p "test_*.py"
```

Expected: FAIL due to missing package modules or broken wrapper imports

**Step 3: Write minimal implementation**

Move logic into package modules and keep each `scripts/*.py` file as a thin wrapper or compatibility shim.

**Step 4: Run tests to verify they pass**

Run:

```powershell
conda run -n mac_auto_review python -m unittest discover -s tests -p "test_*.py"
```

Expected: PASS

**Step 5: Commit**

```powershell
git add scripts review_pipeline tests
git commit -m "refactor: split runtime helpers into package modules"
```

### Task 4: Update architecture docs after the structural change

**Files:**
- Modify: `docs/architecture/current-system-architecture.md`
- Modify: `README.md`

**Step 1: Write the failing doc checklist**

Checklist:

1. Does `README.md` still describe the real entrypoints?
2. Does `current-system-architecture.md` still describe the real module layout?
3. Does the architecture doc explain the new `review_pipeline/` package and thin `scripts/` wrappers?

**Step 2: Run checklist and verify it fails**

Expected:

1. Current docs still describe the old flat `scripts/`-centric structure
2. They do not mention the new package layer

**Step 3: Write minimal documentation update**

Update the docs to reflect:

1. the new package layout
2. the wrapper role of `scripts/`
3. unchanged user-facing commands

**Step 4: Verify doc consistency**

Run:

```powershell
rg -n "review_pipeline|scripts/run_pipeline.py|current-system-architecture" README.md docs
```

Expected: paths and descriptions are coherent

**Step 5: Commit**

```powershell
git add README.md docs/architecture/current-system-architecture.md
git commit -m "docs: update architecture after package extraction"
```

### Task 5: Full regression verification

**Files:**
- Verify only

**Step 1: Run the full test suite**

```powershell
conda run -n mac_auto_review python -m unittest discover -s tests -p "test_*.py"
```

**Step 2: Run the mock pipeline smoke test**

```powershell
conda run -n mac_auto_review python scripts/run_pipeline.py --run-config configs/run.yaml --mock
```

Expected:

1. All tests pass
2. Mock run completes
3. Existing artifact file names remain stable

**Step 3: Commit**

```powershell
git add -A
git commit -m "refactor: complete phase-1 pipeline structure extraction"
```

---

## Non-Goals For This Round

1. Do not introduce LangGraph execution
2. Do not implement planner/section/intro loops
3. Do not redesign prompt contracts
4. Do not redesign schema structures
5. Do not add experiment batch runners or statistical analysis code

## Success Criteria

1. `scripts/` remains runnable from the existing commands
2. `review_pipeline/` becomes the reusable package layer
3. `run_pipeline.py` is no longer the primary location of helper logic
4. Existing tests pass and new characterization tests cover the extracted package API
5. `README.md` and `docs/architecture/current-system-architecture.md` reflect the new structure
