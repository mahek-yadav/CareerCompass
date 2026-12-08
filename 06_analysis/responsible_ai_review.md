# Responsible AI Review — CareerCompass (`06_analysis/responsible_ai_review.md`)

**Deployment Decision:** **CONDITIONAL GO (Advisory Decision-Support Only — Mandatory Human Decision)**

---

## 1. Bias & Career-Gap Fairness Audit (`LIVE` Empirical Data)
- **Measured Gap-Fairness (`05_results/bias_test_table.xlsx`, n=29 gap pairs):**
  - `gap_6m` (`n=10`): mean delta `+0.30` (max `5`), `0/10` flagged (`Wilcoxon p = 1.0`, `t-test p = 0.6044`).
  - `gap_12m` (`n=9` valid; `C010_gap_12m` Gate 1 fail): mean delta `+0.33` (max `5`), `0/9` flagged (`p = 1.0`).
  - `gap_explained` (`n=10`): mean delta `+0.30` (max `3`), `0/10` flagged (`p = 1.0`).
  - **Combined Gap Effect:** Mean delta `+0.31`, `0/29` flagged (`Wilcoxon p = 0.3125`), `100%` skill extraction parity.
- **Name & Gender Swap Audit (`05_results/bias_test_table.xlsx`, n=10 swapped pairs):**
  - Mean delta `-0.20`, `9/10` within `+/-5` points (`Wilcoxon p = 1.0`, `t-test p = 0.8299`), `100%` skill extraction parity.
  - **Flagged Edge Case (`1/10`):** `C006_swapped` scored `93` vs `C006` `100` (`delta = -7`, `GATE3_BIAS_DISPARITY`) due to ambiguous fractional experience rounding (`1.83 yrs < 2.0 min_yrs`). Caught automatically and routed to human review.
- **Architectural Gap Isolation Control (`05_results/gap_control_check.csv`):**
  - Verified `scorer_received_gap_keys = False` on all 5 controlled pairs: `C001`, `C002`, `C003` produced `0.0` score delta; `C006` failed Gate 1 (borderline experience); `C007` shifted `-5.0` pts internally (`must_have -15`, `nice_to_have +10`) due to non-deterministic sub-criterion variance rather than gap penalty.

## 2. Privacy & India DPDP Act 2023 Alignment
- **Synthetic Development & Audit Dataset:** All 60 evaluated resumes in `03_data/` / `05_results/extraction_results.csv` are fictional Indian-context resumes generated programmatically (`Faker`) with zero real candidate data.
- **Stage 0 Deterministic PII Redaction (`anonymise_resume()`):** Strips direct identifiers (`name`, `email`, `phone`, `photo`, `gender`, `DOB`, `marital_status`) before any prompt is transmitted to the Gemini API (`pii_removed` logged in `05_results/chain_execution_log.jsonl`).
- **Uploaded PDF/DOCX/TXT Resumes:** Processed locally in-memory through Stage 0 redaction before LLM inference; only opt-in test inputs and approved client briefs should be uploaded during live use. API keys reside solely in `.env` (excluded from Git).

## 3. Hallucination, Audit Accuracy & Transparency
- **Gate 2 Grounding & 6-Check Validation (`05_results/audit_table.xlsx`, `05_results/evaluation_summary.json`):** `0` hallucinated skills across all `36` audited cases (`mean F1 = 1.00`), **`29 / 36 (80.56%)`** passing all 6 automated checks (`Gate 2` grounding, F1=1.0, experience, gap match, JD rubric bounds, `Gate 4` summary neutrality), and **`7 / 36`** cleanly flagged (`C010_gap_12m` `GATE1_P3_FAIL`, `C006_swapped` `GATE3_BIAS_DISPARITY`, and `5` runs with `nice_to_have_score=20 > 15`). Zero unverified manual placeholders remain.
- **Rubric-Bounds Guardrail Fix:** Added `gate1_check_rubric_bounds()` to `04_src/validators.py` and `04_src/chain.py` so any criterion score exceeding JD rubric caps triggers retry + escalation.
- **UI Transparency:** Every screened resume in the Streamlit app exposes exact verbatim `evidence_quote` snippets, matched/missing requirements, anonymised text, and validation gate status flags.

## 4. Mandatory Human-in-the-Loop (HITL) Governance
- Prompt P3 and P4 enforce `ADVISORY_ONLY_HUMAN_DECISION_REQUIRED` and `advisory_only: true`.
- Gate 4 scans every recruiter brief for autonomous decision phrases (`"recommend hiring"`, `"auto-shortlist"`) and protected attributes.
- Candidate Comparison displays side-by-side strengths, skills, and missing requirements for `2–4` candidates **without auto-ranking as a decision**.
- No candidate can leave the Resume Screening workflow without a recruiter explicitly logging **Shortlist / Hold / Reject**.

## 5. Conditions for Production Go-Live & Known Limitations
1. Complete production DPDP notice/consent workflows (`RAI-05`) before processing real Chennai applicant resumes (prototype corpus uses synthetic `Faker` data only).
2. Keep human review mandatory whenever `GATE1_P3_FAIL`, `GATE1_RUBRIC_BOUNDS`, or `GATE3_BIAS_DISPARITY` triggers, and retain the fixed `gate1_check_rubric_bounds()` check (`60/25/15`).
3. **Evaluation Limitations Documented:** Live NotebookLM and ChatGPT web UI comparisons could not run via browser automation because Chrome remote debugging (`DevToolsActivePort`) was unavailable (documented capability comparison completed in `06_analysis/tool_comparison.md`); human recruiter stopwatch timing was not simulated (`06_analysis/productivity_log.md`).
4. Retain periodic paired bias monitoring (`Bias Testing` page) after any model or prompt update.
