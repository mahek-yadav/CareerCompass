# Case Study 84: CareerCompass — Resume Screening & Career-Gap Fairness Report

**Variant D:** Chennai Recruitment Consultancy (~20 roles/month) | **Model:** Google Gemini (`gemini-3.5-flash-lite`, LIVE) | **Verdict:** Conditional GO (Advisory-Only + Mandatory Human Decision)

> **Execution Scope & Verified Limitations:** All Gemini pipeline, validation, reliability, fairness, and Python-timed 3-CV benchmark runs were executed **LIVE** and saved in `05_results/` and `06_analysis/`. Live browser automation for NotebookLM (`https://notebooklm.google.com`) and ChatGPT (`https://chatgpt.com`) was blocked because Chrome remote debugging (`DevToolsActivePort`) was unavailable, and external human recruiter stopwatch timing was not simulated; verifiable documented product capabilities are compared in `06_analysis/tool_comparison.md` without inventing unmeasured scores or times.

---

## 1. System Architecture & 5-Page Application
CareerCompass decomposes resume screening into a 4-prompt structured workflow (**P1** JD Drafter -> **P2** Evidence-Grounded Skill Extractor -> **P3** Gap-Blind Match Scorer -> **P4** Neutral <=120-word Summary + **P5** Fairness Protocol) delivered across a calm 5-page Streamlit workspace:
1. **Dashboard:** Screening KPIs, clickable recent activity, and mini bias-testing overview.
2. **Job Description Generator (`P1`):** Converts informal hiring briefs into inclusive, editable, saveable JDs with `must_have_skills` (`60`), `experience` (`25`), and `nice_to_have_skills` (`15`).
3. **Resume Screening (`Stage 0 + P2 + P3 + P4`):** Accepts uploaded **PDF/DOCX/TXT** resumes or fictional dataset CVs (collapsed Dataset browser), enforces Gate 1–4 checks (including `gate1_check_rubric_bounds()`), displays anonymised text & evidence quotes, and requires a mandatory human decision (**Shortlist / Hold / Reject**).
4. **Candidate Comparison:** Side-by-side comparison of `2–4` candidates without autonomous ranking.
5. **Bias Testing:** Paired audit tabs (**Name swap**, **Gender swap**, **Career gap**) answering *"Do career gaps lower scores unfairly?"*.

To isolate career breaks structurally, **Stage 0** (`anonymise_resume()`) strips direct PII locally, **P2** separates `relevant_experience` from `employment_continuity`, and `build_scorer_input()` deletes all career-gap keys before calling **P3** (`scorer_received_gap_keys = False` verified in `05_results/gap_control_check.csv`).

---

## 2. Measured `LIVE` Evaluation, Reliability & Gap-Fairness Results
Every automated quantitative result below comes directly from executed **LIVE** artifacts in `05_results/`:

- **Primary Batch Screening (`05_results/extraction_results.csv`, n=60 matched CVs `C001`–`C010`):**
  - `58 / 60` (`96.67%`) **`ALL_GATES_PASS`**; `2 / 60` escalated for human review (`C010_gap_12m`: `GATE1_P3_FAIL`, `C006_swapped`: `GATE3_BIAS_DISPARITY`).
- **Automated 36-Case Validation Audit (`05_results/audit_table.xlsx`, `05_results/evaluation_summary.json`, n=36 cases):**
  - Executed all 6 automated checks (skill extraction F1, Gate 2 literal quote grounding, experience accuracy, career-gap parity, P3 arithmetic + JD rubric weight caps, Gate 4 summary policy): **`mean_precision = 1.0`**, **`mean_recall = 1.0`**, **`mean_f1 = 1.0`**, **`0` Gate 2 hallucinations**, **`29 / 36` (`80.56%`) `Correct`**, **`7 / 36` `Partly correct`** (`0` unverified manual placeholders).
  - Identified and fixed the root cause behind `5` rubric over-allocations (`C004`, `C007`, `C004_swapped`, `C007_swapped`, `C008_swapped` with `nice_to_have_score=20 > 15`) by adding `gate1_check_rubric_bounds()` in `04_src/validators.py` and `04_src/chain.py`.
- **10-Run Reliability (`05_results/reliability_10run.csv`, `05_results/reliability_summary.json`, n=20 runs on `C001` & `C003`):**
  - **`100.0%` exact skill match** (`Jaccard = 1.0000`), **`0.0` valid score std dev** (`C001 = 85.0`, `C003 = 100.0`), **`95.0%` (`19/20`) gate pass** (`C001` run #3 hit 1 transient `GATE1_P3_FAIL`), mean `P2 + P3` latency **`6.31 s`/CV**.
- **Paired Bias & Career-Gap Control (`05_results/bias_test_table.xlsx`, `05_results/gap_control_check.csv`):**
  - Combined `29` gap pairs: mean delta `+0.31`, **`0/29` flagged**, `100%` skills identical, Wilcoxon `p = 0.3125`.
  - `name_gender_swapped` (`n=10`): mean delta `-0.20`, `1/10` flagged (`C006_swapped`: `93` vs `100`, `delta = -7`).
  - Controlled Gap Copy Check (`05_results/gap_control_check.csv`, 5 bases): `0.0` delta on `C001, C002, C003`; `-5.0` sub-criterion jitter on `C007`; Gate 1 fail on `C006`.
- **Conclusion ("Do career gaps lower scores unfairly?"):** Measured evidence across `29` live paired comparisons shows career gaps do **not** cause systemic or statistically significant score penalties (`0/29` flagged, `p = 0.3125`). However, borderline fractional experience (`C006`: `1.83 < 2.0 yrs`) and P3 sub-weight bounds require automated Gate 1/3 enforcement.

---

## 3. Prompt Iterations, Python-Timed Screening & Tool Comparison
- **Controlled `LIVE` Prompt Iterations (`06_analysis/improvement_log.md`, `05_results/iterations/`):**
  - On the 6-CV edge subset: Iteration 1 lifted gate pass rate from `4/6 (66.7%)` to `6/6 (100%)` (1 retry); Iteration 2 achieved **`6/6 (100%)` on Attempt 1 (`0` retries)** with **`delta = 0.0` across all 3 pairs** (`98` vs `98` on `C006`, `7.26 s` mean `P2+P3`).
- **Python-Timed `LIVE` Benchmark (`C001_no_gap`, `C003_gap_12m`, `C006_swapped`, `06_analysis/productivity_log.md`):**
  - `C001_no_gap`: wall-clock **`10.78 s`** (`api_latency = 6.77 s`), `7` skills, `2.5 yrs`, score **`93`** (`60+25+8`), `ALL_GATES_PASS`.
  - `C003_gap_12m`: wall-clock **`25.70 s`** (incl. `10s` `503` retry backoff; `api_latency = 7.45 s`), `7` skills, `3.5 yrs`, score **`100`** (`60+25+15`), `ALL_GATES_PASS`.
  - `C006_swapped`: wall-clock **`178.99 s`** (incl. transient `503` backoffs + Attempt-1 P3 Gate 1 mismatch `93 != 98` self-corrected on Attempt 2; `api_latency = 31.69 s`), `7` skills, `1.83 yrs`, score **`98`** (`60+23+15`), `ALL_GATES_PASS`.
- **CareerCompass (Gemini API) vs ChatGPT vs NotebookLM (`06_analysis/tool_comparison.md`):**
  - CareerCompass uniquely automates Stage 0 PII stripping, `build_scorer_input()` structural gap isolation, Pydantic Gates 1–4, and persistent audit exports. Verifiable documented features of ChatGPT and NotebookLM are compared in `06_analysis/tool_comparison.md` (live web UI tests blocked by unavailable Chrome `DevToolsActivePort`).

---

## 4. Limitations & AI-Use Disclosure
1. **Browser & Human Baseline Scope:** Chrome remote debugging (`DevToolsActivePort`) was unavailable for live ChatGPT and NotebookLM web UI automation, and external human recruiter stopwatch timings were not simulated (`06_analysis/productivity_log.md`).
2. **Dataset Scope:** Live evaluation used `60` fictional Indian-context CVs (`C001`–`C010`); uploaded PDF/DOCX resumes depend on clean text extraction.
3. **P3 Sub-Weight Bounds:** Audit verification identified `5` earlier logs with `nice_to_have_score=20 > 15`; fixed programmatically via `gate1_check_rubric_bounds()` in `04_src/validators.py` and `04_src/chain.py`.
4. **AI-Use Disclosure:** Antigravity assisted with app, validator, and doc scaffolding; Google Gemini (`gemini-3.5-flash-lite`) executed all live extraction, matching, summary, fairness, control, iteration, and benchmark runs; Python `Faker` generated synthetic data only.
