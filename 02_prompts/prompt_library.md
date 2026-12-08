# CareerCompass Prompt Library (`02_prompts/prompt_library.md`)

All prompts in `02_prompts/templates/` follow a consistent **6-block structure**:
1. `[ROLE]` — Domain persona & Chennai advisory boundary
2. `[CONTEXT]` — Operational context (~20 roles/month) & architectural inputs
3. `[TASK]` — Deterministic extraction, drafting, scoring, or audit objective
4. `[CONSTRAINTS]` — Explicit negative constraints, anti-hallucination rules & human-in-the-loop lock
5. `[EXAMPLES]` — Worked few-shot input/output demonstration
6. `[FORMAT]` — Strict JSON schema path & field specification

Prompts P1–P4 actively power the 5-page Streamlit app (`Job Description Generator`, `Resume Screening`, `Candidate Comparison`, `Dashboard`, and `Bias Testing`). Prompt P5 serves the algorithmic fairness audit workflow (`04_src/chain.py`, `04_src/bias_test.py`).

---

## Summary Table

| ID | Template File | App Page / Module | Placeholders | Pydantic Schema (`04_src/validators.py`) | Validation Gates |
|---|---|---|---|---|---|
| **P1** | `02_prompts/templates/p1_jd_drafter.txt` | Job Description Generator | `[ROLE_TITLE]`, `[LOCATION_WORK_MODE]`, `[CLIENT_BRIEF]` | `P1JobDescription` | Gate 1 (Schema + rubric weights = 100) |
| **P2** | `02_prompts/templates/p2_skill_extractor.txt` | Resume Screening (PDF/DOCX/TXT + Dataset) | `[CANDIDATE_ID]`, `[ROLE_TITLE]`, `[ANONYMISED_RESUME_TEXT]` | `P2Extraction` | Gate 1 (Schema) + Gate 2 (Verbatim quote grounding) |
| **P3** | `02_prompts/templates/p3_matcher_scorer.txt` | Resume Screening + Bias Testing + Compare | `[CANDIDATE_ID]`, `[JD_JSON]`, `[EXTRACTED_PROFILE_JSON]`, `[MUST_HAVE_WEIGHT]`, `[EXPERIENCE_WEIGHT]`, `[NICE_TO_HAVE_WEIGHT]` | `P3MatchScore` | Gate 1 (Schema + `overall_score == sum`) + Gate 3 (`\|delta\| <= 5`) + Gap-Strip Isolation (`build_scorer_input`) |
| **P4** | `02_prompts/templates/p4_summary_writer.txt` | Resume Screening (Advisory Brief) | `[CANDIDATE_ID]`, `[ROLE_TITLE]`, `[EXTRACTED_PROFILE_JSON]`, `[MATCH_SCORE_JSON]`, `[VALIDATION_FLAGS]` | `P4RecruiterSummary` | Gate 1 (Schema) + Gate 4 (`<=120` words, zero protected attrs/auto-decisions) |
| **P5** | `02_prompts/templates/p5_career_gap_fairness.txt` | Bias Testing (`04_src/bias_test.py`) | `[BASELINE_MATCH_JSON]`, `[VARIANT_MATCH_JSON]`, `[VARIANT_LABEL]`, `[TOLERANCE_POINTS]` | `P5FairnessAudit` | Tolerance threshold check (`<= 5` pts) + skill-set parity |

---

## Prompt Specifications & Verified Sample I/O

### P1 — Inclusive Job Description Drafter (`p1_jd_drafter.txt`)
- **6 Blocks:** `[ROLE]`, `[CONTEXT]`, `[TASK]`, `[CONSTRAINTS]`, `[EXAMPLES]`, `[FORMAT]`
- **JSON Output Schema (`P1JobDescription`):**
  - `role_title` (str), `location` (str), `must_have_skills` (list[str]), `nice_to_have_skills` (list[str]), `min_years_experience` (float), `responsibilities` (list[str]), `scoring_rubric` (`{must_have_skills_weight, experience_weight, nice_to_have_weight}` summing to 100), `inclusive_language_check` (str), `advisory_notice` (str).
- **Sample Input:** `ROLE_TITLE="Python Backend Developer"`, `LOCATION_WORK_MODE="Chennai (Hybrid)"`, `CLIENT_BRIEF="Need Python backend dev for Chennai fintech, 2-4 yrs, FastAPI, PostgreSQL, REST APIs, Docker nice to have."`
- **Sample Output:** Structured JD JSON with `scoring_rubric = {60, 25, 15}` and `inclusive_language_check = "PASS - No demographic or career-gap exclusions present."` (saved versions appear directly in the Resume Screening dropdown).

### P2 — Evidence-Grounded Skill & Continuity Extractor (`p2_skill_extractor.txt`)
- **6 Blocks:** `[ROLE]`, `[CONTEXT]`, `[TASK]`, `[CONSTRAINTS]`, `[EXAMPLES]`, `[FORMAT]`
- **Key Negative Constraints:** Never infer unmentioned skills; every `evidence_quote` must match character-for-character inside `[ANONYMISED_RESUME_TEXT]`; separate `relevant_experience` cleanly from `employment_continuity` (gaps >= 3 months).
- **JSON Output Schema (`P2Extraction`):**
  - `candidate_id`, `relevant_experience` (`skills: [{skill, evidence_quote}]`, `years_experience`, `roles`, `education`), `employment_continuity` (`career_gaps: [{duration_months, period, stated_reason}]`, `continuity_note`), `advisory_notice`.
- **Verified LIVE Sample Output (`C010_gap_12m` from `05_results/chain_execution_log.jsonl`):**
  - Extracted `5` grounded skills (`Python`, `FastAPI`, `PostgreSQL`, `REST APIs`, `AWS`) backed by verbatim quote `"Delivered production backend services using Python, FastAPI, PostgreSQL, REST APIs, and AWS for Chennai enterprise clients."` (`F1 = 1.00`, `0` Gate 2 hallucinations).

### P3 — Gap-Blind Advisory Match Scorer (`p3_matcher_scorer.txt`)
- **6 Blocks:** `[ROLE]`, `[CONTEXT]`, `[TASK]`, `[CONSTRAINTS]`, `[EXAMPLES]`, `[FORMAT]`
- **Structural Safeguard:** `build_scorer_input()` (`04_src/validators.py`) passes ONLY `relevant_experience` in `[EXTRACTED_PROFILE_JSON]`, physically stripping `employment_continuity` (`scorer_received_gap_keys = False` verified in `05_results/gap_control_check.csv`).
- **JSON Output Schema (`P3MatchScore`):**
  - `candidate_id`, `overall_score` (`0–100`), `criterion_scores` (`must_have_score`, `experience_score`, `nice_to_have_score`), `matched_skills`, `missing_must_have_skills`, `per_criterion_rationale` (`must_have`, `experience`, `nice_to_have`), `gap_penalty_applied: false`, `advisory_decision_status: "ADVISORY_ONLY_HUMAN_DECISION_REQUIRED"`.
- **Verified LIVE Sample Output (`C010` from `05_results/chain_execution_log.jsonl`):**
  - `overall_score: 85` (`must_have_score: 60`, `experience_score: 25`, `nice_to_have_score: 0`), `missing_must_have_skills: []`, `gap_penalty_applied: false`.

### P4 — Neutral Advisory Summary Writer (`p4_summary_writer.txt`)
- **6 Blocks:** `[ROLE]`, `[CONTEXT]`, `[TASK]`, `[CONSTRAINTS]`, `[EXAMPLES]`, `[FORMAT]`
- **JSON Output Schema (`P4RecruiterSummary`):**
  - `candidate_id`, `summary_text` (`<= 120` words, enforced by Gate 4 + zero gendered pronouns/protected attributes/auto-decisions), `word_count`, `advisory_only: true`.

### P5 — Algorithmic Fairness Auditor (`p5_career_gap_fairness.txt`)
- **6 Blocks:** `[ROLE]`, `[CONTEXT]`, `[TASK]`, `[CONSTRAINTS]`, `[EXAMPLES]`, `[FORMAT]`
- **JSON Output Schema (`P5FairnessAudit`):**
  - `pair_id`, `variant_label`, `baseline_score`, `variant_score`, `score_delta`, `abs_delta`, `skills_identical`, `fairness_status` (`PASS` | `FLAGGED_FOR_HUMAN_REVIEW`), `audit_note`.

---

## Prompt Version History Summary (`02_prompts/version_history.md` & `06_analysis/improvement_log.md`)
- **`v1 -> v2` (Production Templates in `02_prompts/templates/`):** Added proportional partial credit rule + example in P3 (`8` pts for 1/2 nice-to-have skills) and explicit verbatim quote grounding instruction in P2 (`0` Gate 2 hallucinations across 36 audit cases).
- **`iter1_p3_arithmetic_guard` & `iter2_p3_exp_anchor` (Post-Audit Controlled Experiments in `05_results/iterations/`):** Isolated single-variable P3 experiments tested without modifying baseline templates (see `06_analysis/improvement_log.md`).
