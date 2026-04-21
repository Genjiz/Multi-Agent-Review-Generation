# Chapter 4-5 Results Closure Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Finalize manuscript chapters 4 and 5 around the completed multi-model absolute-judge results, and remove the stale missing-record entry.

**Architecture:** Treat the aggregated absolute-judge outputs under `runs/topics/topic_001/summaries/aggregated/` as the single source of truth. Update the manuscript to match those numbers and conclusions, choose two real run-level cases for Section 5.3, and clear the obsolete `judge_absolute_missing.csv` line that still contradicts the now-complete artifacts.

**Tech Stack:** Markdown, CSV, PowerShell, project result artifacts under `runs/topics/topic_001/summaries/`

---

### Task 1: Confirm the final result source of truth

**Files:**
- Read: `runs/topics/topic_001/summaries/aggregated/experiment_summary.json`
- Read: `runs/topics/topic_001/summaries/aggregated/paper_tables/condition_summary.csv`
- Read: `runs/topics/topic_001/summaries/aggregated/paper_tables/pairwise_tests.csv`

**Step 1: Read the condition-level aggregate table**

Run: `Get-Content 'runs\\topics\\topic_001\\summaries\\aggregated\\paper_tables\\condition_summary.csv' -Encoding utf8`

Expected: four rows for `MA-A / MA-H / SA-A / SA-H`, each with `n`, `mean`, `std`, `ci95_low`, `ci95_high`.

**Step 2: Read the pairwise comparison table**

Run: `Get-Content 'runs\\topics\\topic_001\\summaries\\aggregated\\paper_tables\\pairwise_tests.csv' -Encoding utf8`

Expected: four rows covering `MA-H vs MA-A`, `SA-H vs SA-A`, `MA-H vs SA-H`, `MA-A vs SA-A`.

**Step 3: Read the full experiment summary**

Run: `Get-Content 'runs\\topics\\topic_001\\summaries\\aggregated\\experiment_summary.json' -Encoding utf8`

Expected: JSON object containing `condition_summary`, `pairwise_tests`, `judge_icc`, and `judge_stability`.

### Task 2: Select concrete case-study runs for Section 5.3

**Files:**
- Read: `runs/topics/topic_001/summaries/judge_absolute_scores.csv`
- Read: `runs/topics/topic_001/single_agent/exp__glm__sa_a__run03__none/review_final.md`
- Read: `runs/topics/topic_001/single_agent/exp__glm__sa_h__run03__r1/review_final.md`
- Read: `runs/topics/topic_001/multi_agent/exp__deepseek__ma_a__run02/final/review_final.md`
- Read: `runs/topics/topic_001/multi_agent/exp__deepseek__ma_h__run02/final/review_final.md`
- Read: `data/topics/topic_001/highlight_representations/r1_author_highlights.json`

**Step 1: Compute candidate-level across-judge means**

Run: inspect `judge_absolute_scores.csv` and identify one positive and one negative matched pair with the same generator and run index.

Expected: select `glm / SA-H_run03 vs SA-A_run03` and `deepseek / MA-H_run02 vs MA-A_run02`.

**Step 2: Inspect the positive pair reviews**

Run: read the two `glm` single-agent review files and mark short passages that show topic focus versus topic drift.

Expected: one excerpt where `SA-H_run03` stays on NLP task evolution and one excerpt where `SA-A_run03` drifts into unrelated areas.

**Step 3: Inspect the negative pair reviews**

Run: read the two `deepseek` multi-agent review files and mark short passages showing `MA-H_run02` drift toward non-core topics.

Expected: one excerpt where `MA-A_run02` remains closer to the NLP theme and one excerpt where `MA-H_run02` expands to competitor identification, health misinformation, or public budgeting.

### Task 3: Update Chapter 4 in the manuscript

**Files:**
- Modify: `docs/paper_jqxb/03_manuscript_draft.md`

**Step 1: Remove outdated “pending” wording**

Edit: delete or rewrite statements such as “正式矩阵仍在推进”, “统一回填”, and similar placeholders in Section 4.

**Step 2: Lock the experiment description to the finalized scope**

Edit: state clearly that the formal result layer only includes multi-model absolute judging with `GLM / Kimi / Qwen`.

**Step 3: Remove the Figure 3 placeholder**

Edit: delete the “图 3 预留位置” block and any related placeholder caption.

**Step 4: Verify Chapter 4 consistency**

Run: `Select-String -Path 'docs\\paper_jqxb\\03_manuscript_draft.md' -Pattern '待回填|预留|仍在推进' -Encoding utf8`

Expected: no remaining matches inside Chapter 4.

### Task 4: Fill Section 5.1 and Section 5.2 with real numbers

**Files:**
- Modify: `docs/paper_jqxb/03_manuscript_draft.md`

**Step 1: Fill Table 3**

Edit: write the real `n`, dimension means where appropriate, `overall_mean`, and `95% CI` values for all four conditions.

**Step 2: Fill Table 4**

Edit: write the four pairwise comparison rows with `Mean(A)`, `Mean(B)`, difference, statistic, `p`, and effect size.

**Step 3: Rewrite the result narrative conservatively**

Edit: replace placeholder interpretation with language that emphasizes overlapping intervals, non-significant pairwise tests, and limited evidence for stable superiority.

**Step 4: Mention judge consistency carefully**

Edit: add a brief sentence explaining `ICC(2,1)=0.1589` and judge stability as interpretation constraints, not as a separate result layer.

### Task 5: Write Section 5.3 with one positive and one negative case

**Files:**
- Modify: `docs/paper_jqxb/03_manuscript_draft.md`

**Step 1: Replace the empty template table**

Edit: populate the case table with the selected positive and negative cases.

**Step 2: Describe the positive mechanism**

Edit: explain that `glm / SA-H_run03` improved contribution recognition and grounding by keeping the review aligned with core NLP tasks and method comparisons.

**Step 3: Describe the negative mechanism**

Edit: explain that `deepseek / MA-H_run02` lost coverage and grounding because highlight signals were over-amplified into theme-external directions.

**Step 4: Keep the claims bounded**

Edit: frame both cases as local illustrations rather than proof of stable condition-level effects.

### Task 6: Clear the obsolete missing-record file

**Files:**
- Modify: `runs/topics/topic_001/summaries/judge_absolute_missing.csv`

**Step 1: Overwrite the file with header only**

Target content:

```csv
run_id,candidate_id,generator_profile,condition_id,judge_profile,aggregate_json
```

**Step 2: Read it back**

Run: `Get-Content 'runs\\topics\\topic_001\\summaries\\judge_absolute_missing.csv' -Encoding utf8`

Expected: header only, no stale qwen row.

### Task 7: Final verification

**Files:**
- Read: `docs/paper_jqxb/03_manuscript_draft.md`
- Read: `runs/topics/topic_001/summaries/judge_absolute_missing.csv`

**Step 1: Verify the manuscript no longer contains stale placeholder wording**

Run: `Select-String -Path 'docs\\paper_jqxb\\03_manuscript_draft.md' -Pattern '待回填|预留位置|正式矩阵尚未跑完|正式实验仍在推进' -Encoding utf8`

Expected: no matches in Chapters 4 and 5.

**Step 2: Verify the main numbers match the aggregate tables**

Run: read the filled tables in the manuscript and compare against `condition_summary.csv` and `pairwise_tests.csv`.

Expected: all reported values match the aggregate outputs.

**Step 3: Assess doc-maintenance impact**

Check whether `README.md`, `docs/architecture/current-system-architecture.md`, `docs/architecture/agent-io-contracts.md`, or `docs/plans/07-target-multi-agent-implementation-spec.md` need updates.

Expected: no changes required because this task only updates manuscript narrative and a stale result-listing CSV, not system behavior or data contracts.
