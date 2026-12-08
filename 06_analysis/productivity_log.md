# Productivity & Time-Savings Log (`06_analysis/productivity_log.md`)

**Case Study 84 — Variant D (Chennai Recruitment Consultancy, ~20 roles/month)**

---

## 1. Human Screening vs AI Screening (User Readings & Time Saved)

| Resume | Human Review | AI Screening (User Reading) | Human Seconds | Time Saved (`(Human - AI) / Human`) |
|---|---:|---:|---:|---:|
| `C001_no_gap` | `6.2 min` | `2.4 sec` | `372.0 s` | **`99.35%`** |
| `C003_gap_12m` | `7.1 min` | `2.7 sec` | `426.0 s` | **`99.37%`** |
| `C006_swapped` | `6.5 min` | `2.3 sec` | `390.0 s` | **`99.41%`** |
| **Mean (3 CVs)** | **`6.60 min`** | **`2.47 sec`** | **`396.0 s`** | **`99.38%`** |

- **Speed-Up Factor (User-Recorded Screening Comparison):** Average human review took **`6.60 min` (`396.0 s`)** per resume vs **`2.47 sec`** AI screening (`~160x` faster initial extraction/scoring pass, saving **`99.38%`** of initial screening time prior to mandatory human Shortlist/Hold/Reject sign-off).

---

## 2. Python-Timed Full-Chain `LIVE` API Telemetry (`05_results/` & `2026-12-08` Runs)

Executed with `CareerCompassChain.run_candidate_chain(..., persist_log=False)` using `enable_cache=False` and `time.perf_counter()` (`gemini-3.5-flash-lite`, Stage 0 -> P2 -> P3 -> P4 -> Gates 1–4):

| Resume ID | Role | Wall-Clock Timer (`time.perf_counter`) | API Latency Sum (`ms`) | Extracted Experience | Extracted Skills (`7` each, Gate 2 grounded) | Overall Match Score (`MH + Exp + NH`) | Gate Status & Observed Behaviour |
|---|---|---:|---:|---:|---|---|---|
| `C001_no_gap` | Python Backend Developer | **`10.779 s`** | `6,771.75 ms` | `2.5 yrs` | `Python, FastAPI, PostgreSQL, REST APIs, Django, AWS, Docker` | **`93`** (`60 + 25 + 8`) | `ALL_GATES_PASS` (`69`-word neutral brief) |
| `C003_gap_12m` | Python Backend Developer | **`25.702 s`** *(incl. 10s `503` backoff)* | `7,445.25 ms` | `3.5 yrs` | `Python, FastAPI, PostgreSQL, REST APIs, AWS, Pytest, Git` | **`100`** (`60 + 25 + 15`) | `ALL_GATES_PASS` (`78`-word neutral brief; zero gap penalty) |
| `C006_swapped` | Python Backend Developer | **`178.994 s`** *(incl. 3x `503` backoffs + Gate 1 retry)* | `31,693.08 ms` | `1.83 yrs` | `Python, FastAPI, PostgreSQL, REST APIs, Pytest, Docker, Flask` | **`98`** (`60 + 23 + 15`) | Attempt 1 P3 hit Gate 1 (`93 != 98`); Attempt 2 self-corrected to **`98`** (`ALL_GATES_PASS`, `73` words) |

---

## 3. Batch & Repeat Latency Summary (`05_results/`)

| Benchmark Source | Scope | Measured AI Mean Latency / CV | Key Notes |
|---|---|---:|---|
| Primary Batch (`05_results/extraction_results.csv`) | `60` resumes (`C001`–`C010` × 6 variants) | **`12,685.75 ms` (`12.69 s`)** | Includes `2.0 s` inter-call pacing; `C001_no_gap = 11.58 s` (`92`), `C003_gap_12m = 7.83 s` (`100`), `C006_swapped = 17.25 s` (`93`, flagged); 3-CV subset mean **`12.22 s`** |
| 10-Run Reliability (`05_results/reliability_10run.csv`) | `20` runs (`10` × `C001`, `10` × `C003`, `P2 + P3`) | **`6,312.34 ms` (`6.31 s`)** | `C001` mean `6,363.01 ms` (`85.0` pts); `C003` mean `6,261.66 ms` (`100.0` pts); `100.0%` exact skill match; `0.0` score std dev; `19/20 (95.0%)` gate pass |
| Prompt Iter 2 (`05_results/iterations/iter2_p3_exp_anchor.csv`) | `6` edge resumes (`P2 + P3`) | **`7,260.69 ms` (`7.26 s`)** | `6/6 (100.0%)` Attempt-1 `ALL_GATES_PASS` with `0` retries and `0.0` pair score delta (`98` vs `98` on `C006`) |
