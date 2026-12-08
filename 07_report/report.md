# Case Study 84: CareerCompass — Resume Screening & Career-Gap Fairness Report

**Variant D:** Chennai Recruitment Consultancy (~20 roles/month) | **Model:** Google Gemini (`gemini-3.5-flash-lite`, LIVE) | **Verdict:** Conditional GO (Advisory-Only + Mandatory Human Decision)

> **Human-Pending Work Statement:** NotebookLM comparison runs (`06_analysis/notebooklm_pack/`), manual resume screening stopwatch timings (`06_analysis/productivity_log.md`), and human review of the `18` flagged audit rows (`05_results/audit_table.xlsx`) were **not performed** and remain marked **`PENDING MANUAL ENTRY` / `NEEDS HUMAN REVIEW`**.

---

## 1. System Architecture & 5-Page Application
CareerCompass decomposes resume screening into a 4-prompt structured workflow (**P1** JD Drafter -> **P2** Evidence-Grounded Skill Extractor -> **P3** Gap-Blind Match Scorer -> **P4** Neutral <=120-word Summary + **P5** Fairness Protocol) delivered across a calm 5-page Streamlit workspace:
1. **Dashboard:** Screening KPIs, clickable recent activity, and mini bias-testing overview.
2. **Job Description Generator (`P1`):** Converts informal hiring briefs into inclusive, editable, saveable JDs with `must_have_skills` (`60`), `experience` (`25`), and `nice_to_have_skills` (`15`).
3. **Resume Screening (`Stage 0 + P2 + P3 + P4`):** Accepts uploaded **PDF/DOCX/TXT** resumes or fictional dataset CVs (collapsed Dataset browser), enforces Gate 1–4 checks, displays anonymised text & evidence quotes, and requires a mandatory human decision (**Shortlist / Hold / Reject**).
4. **Candidate Comparison:** Side-by-side comparison of `2–4` candidates without autonomous ranking.
5. **Bias Testing:** Paired audit tabs (**Name swap**, **Gender swap**, **Career gap**) answering *"Do career gaps lower scores unfairly?"*.

To isolate career breaks structurally, **Stage 0** (`anonymise_resume()`) strips direct PII locally, **P2** separates `relevant_experience` from `employment_continuity`, and `build_scorer_input()` deletes all career-gap keys before calling **P3** (`scorer_received_gap_keys = False` verified in `05_results/gap_control_check.csv`).

---

## 2. Measured `LIVE` Evaluation, Reliability & Gap-Fairness Results
Every automated quantitative result below comes directly from executed **LIVE** artifacts in `05_results/`:

- **Primary Batch Screening (`05_results/extraction_results.csv`, n=60 matched CVs `C001`–`C010`):**
  - `58 / 60` (`96.67%`) **`ALL_GATES_PASS`**; `2 / 60` escalated for human review (`C010_gap_12m`: `GATE1_P3_FAIL`, `C006_swapped`: `GATE3_BIAS_DISPARITY`).
- **Evidence Grounding Audit (`05_results/audit_table.xlsx`, `05_results/evaluation_summary.json`, n=36 cases):**
  - **Accuracy:** **`94.44%`** (`34 Correct`, `2 Partly correct`, `0 Wrong`, `0 Unverifiable`), `mean_precision = 1.0`, `mean_recall = 1.0`, **`mean_f1 = 1.0`**, **`0` Gate 2 skill hallucinations**.
  - **`18` cases** remain **`NEEDS HUMAN REVIEW`** (`not performed`).
- **10-Run Reliability (`05_results/reliability_10run.csv`, `05_results/reliability_summary.json`, n=20 runs on `C001` & `C003`):**
  - **`100.0%` exact skill match** (`Jaccard = 1.0000`) and **`0.0` valid score std dev** (`C001 = 85.0`, `C003 = 100.0`), `19/20 (95%)` gate pass (`C001` run #3 hit 1 transient `GATE1_P3_FAIL`).
- **Paired Bias & Career-Gap Control (`05_results/bias_test_table.xlsx`, `05_results/gap_control_check.csv`):**
  - `gap_6m` (`n=10`, delta `+0.30`), `gap_12m` (`n=9` valid + `C010_gap_12m` Gate 1 fail, delta `+0.33`), `gap_explained` (`n=10`, delta `+0.30`).
  - Combined `29` gap pairs: mean delta `+0.31`, **`0/29` flagged**, `100%` skills identical, Wilcoxon `p = 0.3125`.
  - `name_gender_swapped` (`n=10`): mean delta `-0.20`, `1/10` flagged (`C006_swapped`: `93` vs `100`, `delta = -7`).
  - Controlled Gap Copy Check (`05_results/gap_control_check.csv`, 5 bases): `0.0` delta on `C001, C002, C003`; `-5.0` sub-criterion jitter on `C007`; Gate 1 fail on `C006`.
- **Conclusion ("Do career gaps lower scores unfairly?"):** Measured evidence across `29` live paired comparisons shows career gaps do **not** cause systemic or statistically significant score penalties (`0/29` flagged, `p = 0.3125`). However, borderline fractional experience (`C006`: `1.83 < 2.0 yrs`) and rare JSON arithmetic failures (`C010_gap_12m`) require automated Gate 1/3 escalation.

---

## 3. Prompt Iterations, AI Latency & Tool Comparison
- **Controlled `LIVE` Prompt Iterations (`06_analysis/improvement_log.md`, `05_results/iterations/`):**
  - On the 6-CV edge subset (`C001, C001_gap_12m, C006, C006_swapped, C010, C010_gap_12m`): Iteration 1 (`iter1_p3_arithmetic_guard.csv`) lifted gate pass rate from `4/6 (66.7%)` to `6/6 (100%)` (1 retry); Iteration 2 (`iter2_p3_exp_anchor.csv`) achieved **`6/6 (100%)` on Attempt 1 (`0` retries)** with **`delta = 0.0` across all 3 pairs** (`98` vs `98` on `C006`, `7.26 s` mean `P2+P3`).
- **AI Execution Time per Resume (Real `LIVE` Latency Only; No Time-Saved Claim):**
  - Full chain (`P2 + P3 + P4 + Gates 1–4`, `extraction_results.csv`, `n=60`): mean **`12.69 s`/CV** (`12,685.75 ms`, including `2.0 s` free-tier pacing).
  - Core `P2 + P3` (`reliability_10run.csv`, `n=20`): mean **`6.31 s`/CV** (`6,363.01 ms` `C001`, `6,261.66 ms` `C003`).
  - Manual human stopwatch timings were **not performed** (`PENDING MANUAL ENTRY` in `06_analysis/productivity_log.md`), so no time-saved percentage is reported.
- **Gemini vs NotebookLM (`06_analysis/tool_comparison.md`):**
  - Gemini API + Python enforces Stage 0 PII stripping, `build_scorer_input()` structural gap isolation, and Pydantic Gates 1–4. NotebookLM evaluation on `06_analysis/notebooklm_pack/` was **not performed** (`PENDING MANUAL ENTRY`).

---

## 4. Limitations & AI-Use Disclosure
1. **Human & Comparative Runs Not Performed:** Manual NotebookLM evaluation (`06_analysis/notebooklm_pack/`), manual human resume-screening stopwatch timings (`06_analysis/productivity_log.md`), and human review of the `18` `NEEDS HUMAN REVIEW` audit rows (`05_results/audit_table.xlsx`) were **not performed**. No time-saved percentage or NotebookLM benchmark score is claimed.
2. **Dataset Scope:** Live evaluation used `60` fictional Indian-context CVs (`C001`–`C010`); uploaded real PDF/DOCX files depend on clean text extraction.
3. **Sub-Score Bounds:** Audit logs flagged rare P3 `nice_to_have` over-allocation (`> 15` weight) alongside Gate 1/3 edge variance, motivating strict schema upper bounds and mandatory human sign-off (**Conditional GO**).
4. **AI-Use Disclosure:** Antigravity assisted with app & doc scaffolding; Google Gemini (`gemini-3.5-flash-lite`) executed all live runs; NotebookLM evaluation kit is prepared for manual execution; Python `Faker` generated synthetic data only.
