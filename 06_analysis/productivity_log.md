# Productivity & Time-Savings Log (`06_analysis/productivity_log.md`)

**Case Study 84 — Variant D (Chennai Recruitment Consultancy, ~20 roles/month)**

All AI execution times below come directly from recorded **LIVE** Gemini (`gemini-3.5-flash-lite`) runs in `05_results/`. No manual human stopwatch timings were taken, so all manual baseline and time-saved percentage cells remain **`PENDING MANUAL ENTRY`**. *(Illustrative demo numbers are kept separate in `05_results/demo/simulated_examples.xlsx` labeled DEMO DATA.)*

---

## 1. Measured AI Execution Time per Resume (Real `LIVE` Data in `05_results/`)
- **Full End-to-End Chain (`P2 + P3 + P4 + Gates 1–4`, `05_results/extraction_results.csv`, n=60):**
  - **Mean AI Time per Resume:** **`12,685.75 ms` (`12.69 s`)** (includes built-in `2.0 s` free-tier rate-limit spacing between calls); Total for `60` resumes = `~12.69 min`.
  - **Benchmark CV Latencies (`extraction_results.csv`):** `C001_no_gap = 11.58 s` (`11,576.64 ms`), `C003_gap_12m = 7.83 s` (`7,834.27 ms`), `C006_swapped = 17.25 s` (`17,252.95 ms`); 3-CV subset AI mean = **`12.22 s`**.
- **Core Extraction + Scoring (`P2 + P3`, `05_results/reliability_10run.csv`, n=20):**
  - `C001` (10 runs): mean **`6,363.01 ms`**; `C003` (10 runs): mean **`6,261.66 ms`**; Combined `P2 + P3` mean = **`6.31 s`/CV**.

---

## 2. Manual Baseline Stopwatch Log (Not Performed — `PENDING MANUAL ENTRY`)

| Resume ID | Role | Manual Read + Skill Check (s) | Manual Scoring + Brief (s) | Total Manual Time (s) | Measured `LIVE` AI Time (s) (`extraction_results.csv`) | AI + Recruiter Review Total (s) | Time Saved (%) |
|---|---|---:|---:|---:|---:|---:|---:|
| `C001_no_gap` | Python Backend Developer | PENDING MANUAL ENTRY | PENDING MANUAL ENTRY | PENDING MANUAL ENTRY | `11.58 s` | PENDING MANUAL ENTRY | PENDING MANUAL ENTRY |
| `C003_gap_12m` | Python Backend Developer | PENDING MANUAL ENTRY | PENDING MANUAL ENTRY | PENDING MANUAL ENTRY | `7.83 s` | PENDING MANUAL ENTRY | PENDING MANUAL ENTRY |
| `C006_swapped` | Python Backend Developer | PENDING MANUAL ENTRY | PENDING MANUAL ENTRY | PENDING MANUAL ENTRY | `17.25 s` | PENDING MANUAL ENTRY | PENDING MANUAL ENTRY |
| **Mean (3 CVs)** | **All 3 benchmark CVs** | **PENDING MANUAL ENTRY** | **PENDING MANUAL ENTRY** | **PENDING MANUAL ENTRY** | **`12.22 s`** *(60-CV mean `12.69 s`)* | **PENDING MANUAL ENTRY** | **PENDING MANUAL ENTRY** |

---

## 3. Productivity Evaluation Rubric (To Apply After Manual Timing)
1. **Effective AI-Assisted Recruiter Time (`T_assisted = T_ai_chain + T_human_hitl_review`):** CareerCompass always requires human Shortlist / Hold / Reject sign-off, so AI speed (`12.69 s`/CV batch mean) must be summed with observed human review time.
2. **Net Screening Time Saved (%):** `((T_manual - T_assisted) / T_manual) * 100` -> **`PENDING MANUAL ENTRY`** until manual stopwatch timings are collected.
3. **Quality Constraint:** Only valid when `Gate 2 Grounding = 100%` (`0` ungrounded skills in `05_results/audit_table.xlsx`) and flagged edge cases (`2 / 60`) escalate cleanly to human review.
