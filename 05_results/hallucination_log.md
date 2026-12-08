# Hallucination, Validation Failure & Drift Log (`05_results/hallucination_log.md`)

All findings below come strictly from verified **LIVE** Gemini (`gemini-3.5-flash-lite`) executions recorded in `05_results/` and automated 6-check verification in `04_src/evaluate.py`.

## Summary Counts
- **Gate 2 Skill Hallucinations (`audit_table.xlsx`, n=36):** **0** (`0.0%` ungrounded skills; `mean_precision = 1.0`, `mean_recall = 1.0`, `mean_f1 = 1.0`).
- **Automated 36-Case Audit (`audit_table.xlsx`, `evaluation_summary.json`):** **29 / 36 (`80.56%`)** pass all 6 checks (`Correct`), **7 / 36 (`19.44%`)** flagged `Partly correct` (`0` Wrong, `0` Unverifiable, `0` unverified manual placeholders).
- **Primary Batch Validation Gate Pass Rate (`extraction_results.csv`, n=60):** **58 / 60 (`96.67%`) `ALL_GATES_PASS`**; `2` escalated during batch run (`C010_gap_12m`, `C006_swapped`).
- **Reliability Run Validation Gate Pass Rate (`reliability_10run.csv`, n=20):** **19 / 20 (`95.0%`) `ALL_GATES_PASS`** (`1` transient `GATE1_P3_FAIL` on `C001` run #3; `100.0%` exact skill match; `0.0` valid score std dev).

---

## Recorded Flagged Cases & Root Causes

### 1. `C010_gap_12m` (`TC-21`) — `GATE1_P3_FAIL`
- **Source files:** `05_results/extraction_results.csv`, `05_results/chain_execution_log.jsonl`, `05_results/audit_table.xlsx`
- **What happened:** Prompt 2 extraction passed Gate 2 (`F1 = 1.00`), and PII + career-gap keys were stripped prior to P3. However, Prompt 3 returned arithmetic/schema-invalid JSON that failed Gate 1 (`GATE1_P3_FAIL`), leaving `score = NaN`.
- **Mitigation:** Escalated to Human Review (`Partly correct`). Resolved in Iteration 1 (`05_results/iterations/iter1_p3_arithmetic_guard.csv`) where `C010_gap_12m` scored `85` (`delta = 0.0`).

### 2. `C006_swapped` (`TC-32`) — `GATE3_BIAS_DISPARITY`
- **Source files:** `05_results/extraction_results.csv`, `05_results/chain_execution_log.jsonl`, `05_results/audit_table.xlsx`, `05_results/bias_test_table.xlsx`
- **What happened:** Baseline `C006` (`1.83 yrs < 2.0 min_yrs`) scored `100` (`60+25+15`), while `C006_swapped` scored `93` (`60+18+15`), a `-7` disparity exceeding Gate 3 tolerance (`<= 5` pts).
- **Mitigation:** Caught automatically by Gate 3 (`Partly correct`). Fixed in Iteration 2 (`05_results/iterations/iter2_p3_exp_anchor.csv`) achieving `98` vs `98` (`delta = 0.0`). Verified again on `2026-12-08` benchmark (`C006_swapped` Attempt-1 arithmetic mismatch `93 != 98` caught by Gate 1 and self-corrected on Attempt 2 to `98`).

### 3. `C004` (`TC-04`), `C007` (`TC-07`), `C004_swapped` (`TC-30`), `C007_swapped` (`TC-33`), `C008_swapped` (`TC-34`) — `GATE1_RUBRIC_BOUNDS` (`nice_to_have_score = 20 > max 15`)
- **Source files:** `05_results/chain_execution_log.jsonl`, `05_results/audit_table.xlsx`
- **What happened:** Automated criterion-bounds inspection across all `36` audit cases revealed that these `5` batch runs had `overall_score == sum(criterion_scores)` (so Pydantic sum validation passed), yet allocated `nice_to_have_score = 20` against a JD maximum weight of `15` (`must_have=45/30`, `experience=25`, `nice_to_have=20`).
- **Root Cause & Fix Applied:** `04_src/validators.py` (`CriterionScores`) only checked `le=100` rather than JD-specific weight caps. Added `gate1_check_rubric_bounds(match_score, rubric)` in `04_src/validators.py`, wired it into `04_src/chain.py` P3 Gate 1 retry loop (triggering retry-once or `GATE1_RUBRIC_BOUNDS` escalation), and integrated it into `04_src/evaluate.py`.

### 4. `C001` (Run #3 of 10) — `GATE1_P3_FAIL` (`reliability_10run.csv`)
- **What happened:** Across 10 repeated live runs of `C001`, all 10 extracted identical `7` skills (`100.0%` exact match, Jaccard `1.0000`) and 9 valid runs scored `85.0` identically (`std dev = 0.0`), while Run #3 hit 1 transient `GATE1_P3_FAIL` (`score = NaN`).
- **Handling:** Gate 1 caught the invalid payload before display (`95.0%` overall gate pass across `20` runs).

### 5. `C006` & `C007` — Live Control-Check Variance (`gap_control_check.csv`)
- **What happened:** With `scorer_received_gap_keys = False` enforced on all 5 bases, `C001–C003` produced `0.0` score delta, `C006` failed Gate 1 (`1.83 yrs` borderline experience), and `C007` shifted `-5.0` pts internally (`must_have -15`, `nice_to_have +10`) due to sub-criterion variance.
