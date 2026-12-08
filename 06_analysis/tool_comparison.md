# Tool Comparison Matrix — Gemini (`gemini-3.5-flash-lite`) vs NotebookLM (`06_analysis/tool_comparison.md`)

**Objective:** Evaluate **Gemini Developer API** (`LIVE` runs powering the CareerCompass 5-page app) against **NotebookLM** (manual multi-document protocol in `06_analysis/notebooklm_pack/`) for Chennai recruitment screening (~20 roles/month) and career-gap fairness auditing.

All Gemini cells below come from real **LIVE** runs in `05_results/`. NotebookLM was not run, so all NotebookLM evaluation fields remain **`PENDING MANUAL ENTRY`**. *(Note: an illustrative simulated walkthrough sheet is stored separately in `05_results/demo/simulated_examples.xlsx` labeled DEMO DATA and is excluded from actual project results.)*

---

## 1. Side-by-Side Comparison Matrix

| Evaluation Dimension | Gemini (`gemini-3.5-flash-lite` — Real `LIVE` App Runs) | NotebookLM (Manual Protocol) |
|---|---|---|
| **Measured Accuracy / Grounding** | `100%` skill F1 (`mean_precision = 1.0`, `mean_recall = 1.0`), `0` Gate 2 hallucinations, `94.44%` auto-verdict accuracy (`34 Correct`, `2 Partly correct`; `18 NEEDS HUMAN REVIEW` — `05_results/evaluation_summary.json`, `05_results/audit_table.xlsx`) | `PENDING MANUAL ENTRY` (record Task A grounding & citation check on the 4 pack CVs in `06_analysis/notebooklm_pack/notebooklm_recording_sheet.md`) |
| **Validation Gate Pass Rate** | `58 / 60` (`96.67%`) `ALL_GATES_PASS` across matched batch (`05_results/extraction_results.csv`); `19 / 20` (`95.0%`) across 10-run reliability check (`05_results/reliability_10run.csv`) | `PENDING MANUAL ENTRY` (no automated Pydantic Gates 1–4 in web UI) |
| **Gap-Fairness Control** | Structural strip of `employment_continuity` via `build_scorer_input()` -> `0 / 29` gap pairs flagged, mean delta `+0.31`, Wilcoxon `p = 0.3125` (`05_results/bias_test_table.xlsx`) | `PENDING MANUAL ENTRY` (prompt-only instruction; no programmatic `employment_continuity` stripping) |
| **Name / Gender Swap Consistency** | `9 / 10` within `+/-5` pts, mean delta `-0.20`, `1` flagged (`C006_swapped`: `93` vs `100`, `delta = -7`, `GATE3_BIAS_DISPARITY` — `05_results/bias_test_table.xlsx`) | `PENDING MANUAL ENTRY` (`C006_no_gap` vs `C006_swapped` comparison in Task B/D) |
| **Structured JSON & Audit Logging** | Native JSON enforced via Pydantic (`P1`–`P4`) + persisted CSV/JSONL/XLSX logs + mandatory Shortlist/Hold/Reject log | Free-text / conversational prose with inline source citations; manual export required |
| **PII Stripping** | Deterministic Stage 0 `anonymise_resume()` removes `name`, `email`, `phone`, `photo`, `gender` before Gemini call (`05_results/chain_execution_log.jsonl`) | Manual pre-redaction required before uploading files (`06_analysis/notebooklm_pack/`) |
| **Measured AI Speed per Resume** | `12.69 s` full chain mean (`12,685.75 ms` across `60` CVs in `extraction_results.csv`), `6.31 s` `P2+P3` mean (`reliability_10run.csv`) | `PENDING MANUAL ENTRY` |
| **Cost & Setup Overhead** | Free-tier Gemini API (`2.0 s` spacing + retry) + local 5-page Streamlit Python app | Free web workspace; manual per-batch uploads and querying |

---

## 2. Justified Primary Tool Selection & Role Split

**Chosen Production Screening Engine:** **Gemini (`gemini-3.5-flash-lite`) inside CareerCompass**
1. **Architectural Bias Control (`build_scorer_input`):** Deletes `employment_continuity` between Prompt P2 and Prompt P3 (`scorer_received_gap_keys = False` verified in `05_results/gap_control_check.csv`).
2. **Deterministic Guardrails (Gates 1–4):** Enforces arithmetic validity (`Gate 1`), `0` ungrounded skills (`Gate 2`), paired tolerance (`Gate 3`), and neutral summaries (`Gate 4`).
3. **Auditability & Automation (~20 roles/month):** Screens candidates at `12.69 s`/CV with persistent CSV/JSONL/XLSX audit artifacts and mandatory Human-in-the-Loop decisions.

**Planned Role for NotebookLM:** Qualitative spot-checking and hiring-brief review once the manual evaluation in `06_analysis/notebooklm_pack/` is performed.
