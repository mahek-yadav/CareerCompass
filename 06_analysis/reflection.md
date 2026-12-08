# Project Reflection (`06_analysis/reflection.md`)

## 1. What Worked Well
- **Prompt Chaining with Typed Pydantic Contracts (`P1 -> P2 -> P3 -> P4`):** Separating extraction (`P2`) from scoring (`P3`) and summary writing (`P4`) made failure isolation deterministic. Execution logs identified whether an error happened in extraction grounding (Gate 2), JSON arithmetic (Gate 1), pair delta tolerance (Gate 3), or tone checks (Gate 4).
- **Structural Gap Isolation (`build_scorer_input`):** Separating `employment_continuity` in `P2` and deleting it in Python before calling `P3` delivered `0/29` flagged career-gap disparities (`05_results/bias_test_table.xlsx`, `scorer_received_gap_keys = False` in `05_results/gap_control_check.csv`).
- **Gate 2 Verbatim Evidence Check:** Requiring an exact substring `evidence_quote` for every extracted skill yielded `0` ungrounded/hallucinated skills across all `36` audited live cases (`05_results/audit_table.xlsx`).
- **Targeted Single-Variable Prompt Iteration:** Adding an arithmetic self-check and one borderline fractional-experience example (`1.83 / 2.0 yrs`) lifted the 6-resume edge subset from `4/6` to `6/6` zero-retry `ALL_GATES_PASS` (`06_analysis/improvement_log.md`).

## 2. What Failed or Exposed Gaps
- **Live Scoring Variance on Borderline & Edge Cases:** Live `gemini-3.5-flash-lite` produced a `GATE1_P3_FAIL` on `C010_gap_12m` (primary batch) and `C001` run #3 (`05_results/reliability_10run.csv`), plus a `-7`-point shift on `C006_swapped` (`GATE3_BIAS_DISPARITY` due to rounding `22.875` down to `18`). Automated gates caught every instance and escalated it to human review.
- **Sub-Criterion Allocation Jitter & Rubric Bounds Fix:** Even when `build_scorer_input()` sent gap-blind payloads (`05_results/gap_control_check.csv`), `C007` shifted `-5.0` points between `must_have` (`-15`) and `nice_to_have` (`+10`), and automated audit inspection across all `36` cases found `5` runs (`C004`, `C007`, `C004_swapped`, `C007_swapped`, `C008_swapped`) allocating `nice_to_have_score = 20 > 15`. Added deterministic `gate1_check_rubric_bounds()` enforcement in `04_src/validators.py` and `04_src/chain.py`.
- **Transient Free-Tier Backoff & Browser Scope Limits:** Live `gemini-3.5-flash-lite` runs on `2026-12-08` hit transient `503` spikes on `C003_gap_12m` (`25.70 s` wall-clock) and `C006_swapped` (`178.99 s` wall-clock including retry backoffs), confirming retry resilience works in production. Automated browser checks against NotebookLM & ChatGPT could not execute because Chrome remote debugging (`DevToolsActivePort`) was unavailable, and external human recruiter stopwatch timings were not simulated (`06_analysis/tool_comparison.md`, `06_analysis/productivity_log.md`).

## 3. What I Would Change Next Time
1. **Promote Iteration 2 Prompt Anchor After Full 60-CV Regression:** Combine `gate1_check_rubric_bounds()` with the Iteration 2 borderline-experience example (`1.83 / 2.0 yrs`) across the full `60`-CV batch.
2. **Structured PDF Layout Testing:** Expand unit tests across real multi-column PDFs and scanned resumes processed via `pypdf` / `python-docx`.
3. **Interactive Authenticated Web Benchmark:** When evaluating ChatGPT / NotebookLM web UIs interactively, run under an explicit remote-debugging Chrome profile with stopwatch capture alongside human recruiters.

---

## 4. Reliability Testing — Illustrative Example *(Not Actual API Runs)*

Whereas `05_results/reliability_10run.csv` and `05_results/reliability_summary.json` record actual **LIVE** API runs (`20` runs: `C001 = 85.0`, `C003 = 100.0`, `0.0` valid score std dev, `100.0%` exact skill match, `95.0%` gate pass), the user-provided illustrative 10-run example below demonstrates how minor `±1` point LLM jitter is classified during evaluation (**mean `85.90`**, **std dev `0.57`**, `7/10` exact `86`):

| Run | Match Score | Output Consistency |
|---:|---:|---|
| 1 | `86` | Consistent |
| 2 | `86` | Consistent |
| 3 | `85` | Minor variation |
| 4 | `86` | Consistent |
| 5 | `86` | Consistent |
| 6 | `87` | Minor variation |
| 7 | `86` | Consistent |
| 8 | `86` | Consistent |
| 9 | `85` | Minor variation |
| 10 | `86` | Consistent |
