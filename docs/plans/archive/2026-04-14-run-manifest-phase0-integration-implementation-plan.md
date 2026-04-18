# Run Manifest Phase-0 Integration Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Move `runs/<run_id>/manifest.json` into the shared runtime phase-0 flow so every pipeline run and single-agent replay automatically emits a run-level reproducibility manifest before the first agent executes.

**Architecture:** Extract manifest generation into a package module, wire it into `build_agent_run_request(...)`, and keep `scripts/freeze_config.py` as a thin compatibility wrapper. Preserve the current manifest schema as much as possible, but fix the prompt-hash truth source to `agents.*.prompt` and expose the manifest path through runtime artifacts.

**Tech Stack:** Python 3 in `mac_auto_review`, `unittest`, existing `review_pipeline` runtime helpers, `apply_patch`, repo docs in `README.md` and `docs/architecture/current-system-architecture.md`.

---

### Task 1: Add the failing manifest contract tests

**Files:**
- Modify: `tests/test_pipeline_artifacts.py`
- Modify: `tests/test_run_pipeline_mock.py`
- Create: `tests/test_run_manifest.py`

**Step 1: Add a failing run-layout assertion**

Extend `tests/test_pipeline_artifacts.py` so the layout contract requires a root-level run manifest path.

```python
def test_run_layout_builds_manifest_path(self) -> None:
    run_dir = Path("C:/tmp/example_run")
    layout = build_run_layout(run_dir, outputs_cfg={})
    self.assertEqual(layout.manifest, (run_dir / "manifest.json").resolve())
```

**Step 2: Add a failing pipeline regression assertion**

Extend `tests/test_run_pipeline_mock.py` so a mock run must emit and return a manifest artifact.

```python
self.assertTrue((run_dir / "manifest.json").exists())
self.assertIn("manifest", artifact_paths)
```

**Step 3: Add a failing prompt-hash truth-source test**

Create `tests/test_run_manifest.py` to require prompt hashes to come from `agents.*.prompt`, not `paths.prompts`.

```python
def test_collect_prompt_hashes_reads_agents_prompt_bindings(self) -> None:
    config = {
        "agents": {
            "planner": {"prompt": "prompts/planner.md"},
            "auditor": {"prompt": "prompts/auditor.md"},
        }
    }
```

**Step 4: Run the focused tests and verify they fail**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_artifacts tests.test_run_pipeline_mock tests.test_run_manifest -v
```

Expected: FAIL because no package manifest module or runtime manifest path exists yet.

**Step 5: Commit the failing tests**

```powershell
git add tests/test_pipeline_artifacts.py tests/test_run_pipeline_mock.py tests/test_run_manifest.py
git commit -m "test: define run manifest phase-0 contract"
```

---

### Task 2: Extract the package run-manifest module

**Files:**
- Create: `review_pipeline/run_manifest.py`
- Modify: `review_pipeline/run_layout.py`
- Modify: `scripts/freeze_config.py`
- Modify: `tests/test_run_manifest.py`

**Step 1: Implement the minimal package API**

Create `review_pipeline/run_manifest.py` with pure helpers for:

1. collecting prompt hashes from `agents.*.prompt`
2. building the manifest payload
3. writing the manifest JSON to disk

```python
def build_run_manifest(
    *,
    raw_config: dict[str, Any],
    resolved_config: dict[str, Any],
    config_path: Path,
    output_path: Path,
) -> dict[str, Any]:
    ...
```

**Step 2: Move the old script logic into the package**

Port the reusable logic out of `scripts/freeze_config.py` into the new package module. Keep the schema minimal; do not redesign the manifest format in this task.

**Step 3: Add manifest path to `RunLayout`**

Update `review_pipeline/run_layout.py` so every run has a canonical root-level manifest path.

```python
@dataclass(frozen=True)
class RunLayout:
    manifest: Path
```

**Step 4: Convert `scripts/freeze_config.py` into a wrapper**

Keep the CLI flags, but make the script call the package module instead of owning the business logic.

**Step 5: Run focused tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_artifacts tests.test_run_manifest -v
```

Expected: PASS

**Step 6: Commit**

```powershell
git add review_pipeline/run_manifest.py review_pipeline/run_layout.py scripts/freeze_config.py tests/test_pipeline_artifacts.py tests/test_run_manifest.py
git commit -m "refactor: extract package run manifest module"
```

---

### Task 3: Integrate manifest writing into shared runtime phase-0

**Files:**
- Modify: `review_pipeline/agents/runtime.py`
- Modify: `review_pipeline/orchestrator.py`
- Modify: `review_pipeline/workbench_api/run_index.py`
- Modify: `tests/test_run_pipeline_mock.py`

**Step 1: Write the failing runtime integration assertion**

Make `tests/test_run_pipeline_mock.py` require:

1. `runs/<run_id>/manifest.json` exists
2. the manifest path is exposed through `result["artifacts"]`
3. `run_index.json` can see the manifest through `artifact_paths`

```python
manifest_path = Path(artifact_paths["manifest"])
self.assertTrue(manifest_path.exists())
```

**Step 2: Run the focused test and verify it fails**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_run_pipeline_mock -v
```

Expected: FAIL because shared runtime does not write or expose a manifest yet.

**Step 3: Write the minimal runtime integration**

In `build_agent_run_request(...)`:

1. compute the run layout
2. build the run manifest after highlight inputs and `reference_registry` are locked
3. write it before the first agent invocation
4. add it to `request.artifact_paths`

Recommended placement: after prompt/schema loading, before `_create_runtime_model(...)`.

**Step 4: Expose the manifest in pipeline summaries**

Update `review_pipeline/orchestrator.py` so `run_pipeline(...)` returns the manifest artifact path alongside the existing artifact set.

**Step 5: Verify `run_index.json` includes the manifest**

Because `run_index.py` serializes `request.artifact_paths`, ensure the new manifest path is included without adding a second indexing mechanism.

**Step 6: Run focused regression tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_run_pipeline_mock tests.test_workbench_run_index -v
```

Expected: PASS

**Step 7: Commit**

```powershell
git add review_pipeline/agents/runtime.py review_pipeline/orchestrator.py review_pipeline/workbench_api/run_index.py tests/test_run_pipeline_mock.py tests/test_workbench_run_index.py
git commit -m "feat: write run manifest during shared runtime setup"
```

---

### Task 4: Remove script-level parser coupling and verify wrapper parity

**Files:**
- Modify: `tests/test_pipeline_run_config.py`
- Modify: `tests/test_run_manifest.py`
- Modify: `scripts/freeze_config.py`

**Step 1: Stop importing parser helpers from the wrapper**

Update `tests/test_pipeline_run_config.py` so it no longer imports `parse_simple_yaml` from `scripts.freeze_config`.

```python
from review_pipeline.config_parser import parse_simple_yaml
```

**Step 2: Add wrapper parity coverage**

Extend `tests/test_run_manifest.py` so the script wrapper and the package helper produce matching manifests for the same config.

```python
def test_script_wrapper_and_package_writer_emit_same_manifest(self) -> None:
    ...
```

**Step 3: Run focused tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_run_config tests.test_run_manifest -v
```

Expected: PASS

**Step 4: Commit**

```powershell
git add tests/test_pipeline_run_config.py tests/test_run_manifest.py scripts/freeze_config.py
git commit -m "test: decouple run manifest tests from script internals"
```

---

### Task 5: Update docs to reflect the new source of truth

**Files:**
- Modify: `README.md`
- Modify: `docs/architecture/current-system-architecture.md`
- Modify: `docs/plans/2026-04-14-run-manifest-phase0-integration-design.md`

**Step 1: Update README workflow wording**

Document that:

1. run manifests are written automatically during `python -m review_pipeline`
2. `scripts/freeze_config.py` remains available only as a compatibility/debug tool
3. manual freeze is no longer the recommended main-path step

**Step 2: Update the current architecture snapshot**

Revise the current-state document so it no longer says manifest freezing is outside the main path.

**Step 3: Re-read the design doc and align terminology**

Make sure the design doc still matches the implemented behavior after the code lands. Keep the design in sync if any small implementation detail changed during TDD.

**Step 4: Run doc-adjacent regression tests**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_run_pipeline_mock tests.test_pipeline_run_config tests.test_run_manifest -v
```

Expected: PASS

**Step 5: Commit**

```powershell
git add README.md docs/architecture/current-system-architecture.md docs/plans/2026-04-14-run-manifest-phase0-integration-design.md
git commit -m "docs: describe automatic run manifest freezing"
```

---

### Task 6: Run the final regression bundle

**Files:**
- No code changes required

**Step 1: Run the focused end-to-end regression bundle**

Run:

```powershell
conda run -n mac_auto_review python -m unittest tests.test_pipeline_artifacts tests.test_pipeline_run_config tests.test_run_manifest tests.test_run_pipeline_mock tests.test_workbench_run_index -v
```

Expected: PASS

**Step 2: If any test fails, fix the smallest cause and rerun only the affected subset first**

Do not widen the blast radius. Keep the implementation aligned with the approved design.

**Step 3: Create the final implementation commit**

```powershell
git add review_pipeline/run_manifest.py review_pipeline/run_layout.py review_pipeline/agents/runtime.py review_pipeline/orchestrator.py review_pipeline/workbench_api/run_index.py scripts/freeze_config.py tests/test_pipeline_artifacts.py tests/test_pipeline_run_config.py tests/test_run_manifest.py tests/test_run_pipeline_mock.py README.md docs/architecture/current-system-architecture.md docs/plans/2026-04-14-run-manifest-phase0-integration-design.md docs/plans/2026-04-14-run-manifest-phase0-integration-implementation-plan.md
git commit -m "feat: integrate run manifest into phase-0 runtime"
```
