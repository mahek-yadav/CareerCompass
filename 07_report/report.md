# Case Study 84: CareerCompass — Resume Screening & Career-Gap Fairness Report

**Variant D:** Chennai Recruitment Consultancy (~20 roles/month) | **Model:** Google Gemini (`gemini-3.5-flash-lite`, LIVE) | **Verdict:** Conditional GO (Advisory-Only + Mandatory Human Decision)

> **Scope & Telemetry Statement:** All automated pipeline, validation (`n=36`), reliability (`n=20`), fairness (`n=29` gap pairs + `10` swapped pairs), and Python-timed 3-CV telemetry runs come directly from recorded **LIVE** Gemini artifacts in `05_results/`. User-recorded Human vs AI stopwatch timings (`6.60 min` vs `2.47 s`, `99.38%` speed-up) and the qualitative ChatGPT vs NotebookLM matrix are recorded in `06_analysis/productivity_log.md` and `06_analysis/tool_comparison.md`; any non-API illustrative reliability example (`06_analysis/reflection.md`) is explicitly labeled as illustrative and kept separate from `05_results/reliability_10run.csv`.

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
  - **`100.0%` exact skill match** (`Jaccard = 1.0000`), **`0.0` valid score std dev** (`C001 = 85.0`, `C003 = 100.0`), **`95.0%` (`19/20`) gate pass** (`C001` run #3 hit 1 transient `GATE1_P3_FAIL`), mean `P2 + P3` latency **`6.31 s`/CV**. *(An illustrative non-API 10-run reference table with `85.90` mean and `0.57` std dev is recorded separately in `06_analysis/reflection.md`.)*
- **Paired Bias & Career-Gap Control (`05_results/bias_test_table.xlsx`, `05_results/gap_control_check.csv`):**
  - Combined `29` gap pairs: mean delta `+0.31`, **`0/29` flagged**, `100%` skills identical, Wilcoxon `p = 0.3125`.
  - `name_gender_swapped` (`n=10`): mean delta `-0.20`, `1/10` flagged (`C006_swapped`: `93` vs `100`, `delta = -7`).
  - Controlled Gap Copy Check (`05_results/gap_control_check.csv`, 5 bases): `0.0` delta on `C001, C002, C003`; `-5.0` sub-criterion jitter on `C007`; Gate 1 fail on `C006`.
- **Conclusion ("Do career gaps lower scores unfairly?"):** Measured evidence across `29` live paired comparisons shows career gaps do **not** cause systemic or statistically significant score penalties (`0/29` flagged, `p = 0.3125`).

---

## 3. Prompt Iterations, Human vs AI Productivity & Tool Comparison
- **Controlled `LIVE` Prompt Iterations (`06_analysis/improvement_log.md`, `05_results/iterations/`):**
  - Iteration 1 lifted the 6-CV edge gate pass rate from `4/6 (66.7%)` to `6/6 (100%)` (1 retry); Iteration 2 achieved **`6/6 (100%)` on Attempt 1 (`0` retries)** with **`delta = 0.0` across all 3 pairs** (`98` vs `98` on `C006`, `7.26 s` mean `P2+P3`).
- **Human Screening vs AI Screening (`06_analysis/productivity_log.md`):**
  - **User-Recorded Productivity Readings:** `C001_no_gap` (`6.2 min` human vs `2.4 s` AI, `99.35%` saved), `C003_gap_12m` (`7.1 min` vs `2.7 s`, `99.37%` saved), `C006_swapped` (`6.5 min` vs `2.3 s`, `99.41%` saved) -> **Mean `6.60 min` (`396.0 s`) human vs `2.47 s` AI (`99.38%` initial screening time saved)** prior to mandatory human Shortlist/Hold/Reject sign-off.
  - **Python-Timed Full-Chain `LIVE` Benchmark (`enable_cache=False`):** `C001_no_gap` **`10.78 s`** (`6.77 s` API, score `93`), `C003_gap_12m` **`25.70 s`** (`7.45 s` API + `503` backoff, score `100`), `C006_swapped` **`178.99 s`** (`31.69 s` API + `503` backoffs + Attempt-1 Gate 1 retry, score `98`).
- **ChatGPT vs NotebookLM vs CareerCompass (`06_analysis/tool_comparison.md`):**
  - ChatGPT and NotebookLM both score **Strong** on resume summarisation, **Good** on multi-document analysis, and **Easy** on usability, with ChatGPT offering **High** prompt flexibility (`Available with sources` citations; grounding depends on context) and NotebookLM offering **Strong document grounding** and **Source-linked citations** (`Moderate` prompt flexibility).
  - CareerCompass (`Gemini API`) remains primary for automated ~20-role/month workflows because neither ChatGPT nor NotebookLM enforces Stage 0 PII stripping, `build_scorer_input()` career-gap removal, or Pydantic Gates 1–4.

---

## 4. Limitations & AI-Use Disclosure
1. **Browser & Qualitative Scope:** Automated headless Chrome DevTools (`DevToolsActivePort`) was unavailable for live web scraping of ChatGPT/NotebookLM; qualitative comparison criteria come from user evaluation alongside verified product documentation.
2. **Dataset Scope:** Live evaluation used `60` fictional Indian-context CVs (`C001`–`C010`); uploaded PDF/DOCX resumes depend on clean text extraction.
3. **P3 Sub-Weight Bounds:** Audit verification identified `5` earlier logs with `nice_to_have_score=20 > 15`; fixed programmatically via `gate1_check_rubric_bounds()` in `04_src/validators.py` and `04_src/chain.py`.
4. **AI-Use Disclosure:** Antigravity assisted with app, validator, and doc scaffolding; Google Gemini (`gemini-3.5-flash-lite`) executed all live extraction, matching, summary, fairness, control, iteration, and benchmark runs; user readings populated Human vs AI timings and ChatGPT vs NotebookLM ratings; Python `Faker` generated synthetic data only.
