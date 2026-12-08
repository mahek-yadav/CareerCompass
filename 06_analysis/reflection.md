# Project Reflection (`06_analysis/reflection.md`)

## 1. What Worked Well
- **Prompt Chaining with Typed Pydantic Contracts (`P1 -> P2 -> P3 -> P4`):** Separating extraction (`P2`) from scoring (`P3`) and summary writing (`P4`) made failure isolation deterministic. Execution logs identified whether an error happened in extraction grounding (Gate 2), JSON arithmetic (Gate 1), pair delta tolerance (Gate 3), or tone checks (Gate 4).
- **Structural Gap Isolation (`build_scorer_input`):** Separating `employment_continuity` in `P2` and deleting it in Python before calling `P3` delivered `0/29` flagged career-gap disparities (`05_results/bias_test_table.xlsx`, `scorer_received_gap_keys = False` in `05_results/gap_control_check.csv`).
- **Gate 2 Verbatim Evidence Check:** Requiring an exact substring `evidence_quote` for every extracted skill yielded `0` ungrounded/hallucinated skills across all `36` audited live cases (`05_results/audit_table.xlsx`).
- **Targeted Single-Variable Prompt Iteration:** Adding an arithmetic self-check and one borderline fractional-experience example (`1.83 / 2.0 yrs`) lifted the 6-resume edge subset from `4/6` to `6/6` zero-retry `ALL_GATES_PASS` (`06_analysis/improvement_log.md`).

## 2. What Failed or Exposed Gaps
- **Live Scoring Variance on Borderline & Edge Cases:** Live `gemini-3.5-flash-lite` produced a `GATE1_P3_FAIL` on `C010_gap_12m` (primary batch) and `C001` run #3 (`05_results/reliability_10run.csv`), plus a `-7`-point shift on `C006_swapped` (`GATE3_BIAS_DISPARITY` due to rounding `22.875` down to `18`). Automated gates caught every instance and escalated it to human review.
- **Sub-Criterion Allocation Jitter:** Even when `build_scorer_input()` sent gap-blind payloads (`05_results/gap_control_check.csv`), `C007` shifted `-5.0` points between `must_have` (`-15`) and `nice_to_have` (`+10`) across runs. Automated audit log checks also spotted occasional `nice_to_have > 15` over-allocation on swapped variants (`audit_table.xlsx`), motivating strict Pydantic sub-weight upper bounds.
- **Free-Tier Pacing & Pending Human Benchmarks:** Live API pacing (`2.0 s` guard) keeps free-tier runs stable, while manual tasks (NotebookLM comparison, human stopwatch timings, 18 `NEEDS HUMAN REVIEW` spot-checks) were **not performed** and remain `PENDING MANUAL ENTRY`.

## 3. What I Would Change Next Time
1. **Deterministic Arithmetic & Upper-Bound Enforcement in Code:** Clamp `must_have_score <= 60`, `experience_score <= 25`, and `nice_to_have_score <= 15` inside `CriterionScores` Pydantic validation alongside `overall_score == sum`.
2. **Promote Iteration 2 Guardrails After Full Regression:** Re-run all `60` matched resumes using the `iter2_p3_exp_anchor` P3 prompt improvement once approved.
3. **Structured PDF Layout Testing:** Expand unit tests across real multi-column PDFs and scanned resumes processed via `pypdf` / `python-docx`.
4. **Complete Human Benchmarking End-to-End:** Record observed manual stopwatch timings (`06_analysis/productivity_log.md`), NotebookLM outputs (`06_analysis/notebooklm_pack/`), and the 18 flagged spot-checks (`05_results/audit_table.xlsx`).
