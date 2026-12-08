# Productivity & Python-Timed Resume Screening Log (`06_analysis/productivity_log.md`)

**Case Study 84 — Variant D (Chennai Recruitment Consultancy, ~20 roles/month)**

All execution timings and screening results below come directly from recorded **LIVE** Gemini (`gemini-3.5-flash-lite`) runs executed via Python (`time.perf_counter()`) and persisted `05_results/` artifacts. Human-only manual stopwatch screening with external human participants was not performed, so no synthetic human timings or unmeasured time-saved percentages are fabricated.

---

## 1. Python-Timed `LIVE` Screening Measurements (Requested Benchmark Set)

Executed directly with `CareerCompassChain.run_candidate_chain(..., persist_log=False)` using `enable_cache=False` and `time.perf_counter()` on `2026-12-08` (`gemini-3.5-flash-lite`, Stage 0 -> P2 -> P3 -> P4 -> Gates 1–4):

| Resume ID | Role | Wall-Clock Timer (`time.perf_counter`) | API Latency Sum (`ms`) | Extracted Experience | Extracted Skills (`7` each, Gate 2 grounded) | Overall Match Score (`MH + Exp + NH`) | Gate Status & Observed Behaviour |
|---|---|---:|---:|---:|---|---|---|
| `C001_no_gap` | Python Backend Developer | **`10.779 s`** | `6,771.75 ms` | `2.5 yrs` | `Python, FastAPI, PostgreSQL, REST APIs, Django, AWS, Docker` | **`93`** (`60 + 25 + 8`) | `ALL_GATES_PASS` (`69`-word neutral brief) |
| `C003_gap_12m` | Python Backend Developer | **`25.702 s`** *(incl. 10s transient `503` retry backoff)* | `7,445.25 ms` | `3.5 yrs` | `Python, FastAPI, PostgreSQL, REST APIs, AWS, Pytest, Git` | **`100`** (`60 + 25 + 15`) | `ALL_GATES_PASS` (`78`-word neutral brief; zero gap penalty) |
| `C006_swapped` | Python Backend Developer | **`178.994 s`** *(incl. 3x `503` backoffs + P3 Gate 1 retry)* | `31,693.08 ms` | `1.83 yrs` | `Python, FastAPI, PostgreSQL, REST APIs, Pytest, Docker, Flask` | **`98`** (`60 + 23 + 15`) | Attempt 1 P3 hit Gate 1 (`93 != 98`); Attempt 2 self-corrected to **`98`** (`ALL_GATES_PASS`, `73` words) |

- **Live `C006_swapped` Self-Correction Verified:** On P3 Attempt 1, Gemini returned `overall_score = 93` while criterion sub-scores summed to `60 + 23 + 15 = 98`. Gate 1 rejected the mismatch (`P3MatchScore` sum check) and automatically triggered Attempt 2, which returned valid `98` (`ALL_GATES_PASS`).

---

## 2. Batch & Repeat Latency Summary (`05_results/`)

| Benchmark Source | Scope | Measured AI Mean Latency / CV | Key Notes |
|---|---|---:|---|
| Primary Batch (`05_results/extraction_results.csv`) | `60` resumes (`C001`–`C010` × 6 variants) | **`12,685.75 ms` (`12.69 s`)** | Includes `2.0 s` inter-call pacing (`~12.69 min` total); `C001_no_gap = 11.58 s` (`92`), `C003_gap_12m = 7.83 s` (`100`), `C006_swapped = 17.25 s` (`93`, flagged); 3-CV subset mean **`12.22 s`** |
| 10-Run Reliability (`05_results/reliability_10run.csv`) | `20` runs (`10` × `C001`, `10` × `C003`, `P2 + P3`) | **`6,312.34 ms` (`6.31 s`)** | `C001` mean `6,363.01 ms` (`85.0` pts); `C003` mean `6,261.66 ms` (`100.0` pts); `100.0%` exact skill match; `0.0` score std dev; `19/20 (95.0%)` gate pass |
| Prompt Iter 2 (`05_results/iterations/iter2_p3_exp_anchor.csv`) | `6` edge resumes (`P2 + P3`) | **`7,260.69 ms` (`7.26 s`)** | `6/6 (100.0%)` Attempt-1 `ALL_GATES_PASS` with `0` retries and `0.0` pair score delta (`98` vs `98` on `C006`) |

---

## 3. Scope Note on Human Recruiter Stopwatch Baseline
- CareerCompass operates strictly as an **advisory decision-support tool** where a human recruiter must log **Shortlist / Hold / Reject** (`T_assisted = T_ai_chain + T_human_hitl_review`).
- Because this execution run was automated without external human stopwatch timing of manual paper/PDF screening, **no human manual baseline seconds or unmeasured time-saved percentage are fabricated**. All automated AI execution latencies, extracted JSON profiles, match scores, and gate outcomes are directly measured and recorded above.
