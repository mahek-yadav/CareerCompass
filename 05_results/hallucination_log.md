# Hallucination, Validation Failure & Drift Log (`05_results/hallucination_log.md`)

All findings below are strictly from verified **LIVE** Gemini (`gemini-3.5-flash-lite`) runs recorded in `05_results/`. No synthetic or unverified examples are included.

## Summary Counts
- **Gate 2 Skill Hallucinations (`audit_table.xlsx`, n=36):** **0** (`0.0%` ungrounded skills; `mean_precision = 1.0`, `mean_recall = 1.0`, `mean_f1 = 1.0`).
- **Audit Accuracy (`evaluation_summary.json`, n=36):** **94.44%** (`34 Correct`, `2 Partly correct`, `0 Wrong`, `0 Unverifiable`; `18` flagged `NEEDS HUMAN REVIEW` for human spot-check).
- **Primary Batch Validation Gate Pass Rate (`extraction_results.csv`, n=60):** **58 / 60 (`96.67%`) `ALL_GATES_PASS`**; `2` escalated for human review (`C010_gap_12m`, `C006_swapped`).
- **Reliability Run Validation Gate Pass Rate (`reliability_10run.csv`, n=20):** **19 / 20 (`95.0%`) `ALL_GATES_PASS`** (`1` transient `GATE1_P3_FAIL` on `C001` run #3).

---

## Recorded Flagged Cases & Root Causes

### 1. `C010_gap_12m` — `GATE1_P3_FAIL` (Primary Batch Evaluation)
- **Source files:** `05_results/extraction_results.csv`, `05_results/chain_execution_log.jsonl`, `05_results/audit_table.xlsx`
- **What happened:** Prompt 2 extraction passed Gate 2 completely (`F1 = 1.00`; extracted Python, FastAPI, PostgreSQL, REST APIs, AWS with verbatim quotes), and candidate PII + career-gap fields were stripped before P3. However, Prompt 3 returned malformed or schema/arithmetic-invalid JSON that failed Pydantic/arithmetic Gate 1 (`GATE1_P3_FAIL`), leaving `match_score = None`.
- **Root cause:** LLM schema / arithmetic mismatch during structured JSON scoring generation.
- **Handling / Mitigation:** Automatically escalated to human recruiter (`auto_verdict = Partly correct`, `manual_human_verdict = NEEDS HUMAN REVIEW`). Tested arithmetic guard improvement in Iteration 1 (`06_analysis/improvement_log.md`).

### 2. `C006_swapped` — `GATE3_BIAS_DISPARITY` (Primary Batch Evaluation & Fairness Check)
- **Source files:** `05_results/extraction_results.csv`, `05_results/chain_execution_log.jsonl`, `05_results/audit_table.xlsx`, `05_results/bias_test_table.xlsx`
- **What happened:** Baseline `C006` (1.83 yrs extracted experience vs 2.0 yrs JD minimum) scored `100` (`must_have=60, experience=25, nice_to_have=15`). Swapped pair `C006_swapped` scored `93` (`must_have=60, experience=18, nice_to_have=15`), a `-7` point disparity exceeding the Gate 3 threshold (`|delta| > 5`). In `chain_execution_log.jsonl`, P3's rationale for `C006_swapped` stated: *"1.83 / 2.0 * 25 = 22.875, rounded to 18 to align with the adjusted target window"*.
- **Root cause:** Borderline experience (`1.83 < 2.0` years) caused ambiguous proportional-vs-full rounding inside P3 without explicit fractional experience bands.
- **Handling / Mitigation:** Gate 3 flagged `GATE3_BIAS_DISPARITY`; audited as `Partly correct` (`gap_ok=False`) and `NEEDS HUMAN REVIEW`. Addressed in Iteration 2 (`06_analysis/improvement_log.md`).

### 3. `C001` (Run #3 of 10) — `GATE1_P3_FAIL` (10-Run Reliability Check)
- **Source files:** `05_results/reliability_10run.csv`, `05_results/reliability_summary.json`
- **What happened:** Across 10 repeated live runs of `C001`, runs #1–2 and #4–10 all returned `ALL_GATES_PASS` with identical skills (`7` skills) and identical `overall_score = 85.0`. Run #3 extracted the exact same `7` skills (`100%` skill match, Jaccard `1.0000`), but P3 failed Gate 1 (`score = NaN`, `GATE1_P3_FAIL`).
- **Root cause:** Transient non-deterministic JSON/arithmetic error under live API execution.
- **Handling / Mitigation:** Gate 1 caught the invalid P3 payload instead of displaying a broken score; single-retry or arithmetic-sum enforcement targets this failure mode.

### 4. `C006` & `C007` — Live Control-Check Variance (`05_results/gap_control_check.csv`)
- **Source files:** `05_results/gap_control_check.csv`
- **What happened:** In the 5-resume gap control check (where `build_scorer_input()` verified `scorer_received_gap_keys = False`):
  - `C001`, `C002`, `C003` showed `0.0` score difference between base and gap-added copy.
  - `C006` failed Gate 1 (`baseline_score = blank`, `gap_copy_score = blank`) due to borderline experience scoring variance.
  - `C007` scored `83.0` (base) vs `78.0` (gap copy), a `-5.0` total shift (`must_have_diff = -15.0`, `nice_to_have_diff = +10.0`), driven by rubric allocation jitter across sub-criteria despite identical gap-free input to P3.
