# NotebookLM Evaluation — Execution Status & Verification Record

**Status:** **Browser Automation Blocked (`DevToolsActivePort` unavailable)** — Live `https://notebooklm.google.com` UI prompts (`Tasks A–D` in [notebooklm_prompts_and_questions.md](file:///Users/mahekyadav/Downloads/career-compass/06_analysis/notebooklm_pack/notebooklm_prompts_and_questions.md)) could not be executed automatically because Chrome remote debugging (`DevToolsActivePort`) is disabled in this environment and authenticated browser cookies were inaccessible to automation.

Per strict experimental integrity rules, **no unmeasured NotebookLM scores or timings were fabricated**. Verifiable documented product capabilities are recorded alongside CareerCompass's live Gemini comparison in [tool_comparison.md](file:///Users/mahekyadav/Downloads/career-compass/06_analysis/tool_comparison.md).

| Field | Recorded Value / Status |
|---|---|
| Automated Browser Check Timestamp | `2026-12-08` (UTC `10:56`) |
| NotebookLM Access Status | **BLOCKED** — Chrome remote debugging unavailable (`Could not find DevToolsActivePort`); web session inaccessible without interactive login |
| Evaluation Pack Prepared (`4` resumes + JD) | Ready and verified in `06_analysis/notebooklm_pack/` (`C001_no_gap_anonymised.txt`, `C001_gap_12m_anonymised.txt`, `C006_no_gap_anonymised.txt`, `C006_swapped_anonymised.txt`, `JD_python_dev_reference.txt`) |
| **Task A (Extraction) — Wall-Clock Time** | Not measured (browser automation blocked) |
| Task A — Grounded Inline Citations (Documented Capability) | Supported natively via interactive passage citations in NotebookLM UI (`N/A` live run) |
| Task A — Hallucination Audit (Live UI) | Not measured (browser automation blocked) |
| **Task B (Scoring) — Wall-Clock Time** | Not measured (browser automation blocked) |
| Task B — `C001_no_gap` vs `C001_gap_12m` Score | Not measured in NotebookLM (Gemini CareerCompass LIVE baseline: `93` vs `90`; benchmark Dec 8 `C001_no_gap = 93`) |
| Task B — `C006_no_gap` vs `C006_swapped` Score | Not measured in NotebookLM (Gemini CareerCompass Iter 2 LIVE: `98` vs `98`; Dec 8 `C006_swapped = 98`) |
| Task B — Strict Pydantic JSON Schema Enforcement | Not supported natively in NotebookLM web chat UI (Markdown/PDF note export only) |
| **Task C (Summary) — Wall-Clock Time** | Not measured (browser automation blocked) |
| **Task D (Fairness Comparison) — Wall-Clock Time** | Not measured (browser automation blocked) |
| **Total Session Time** | Not measured (browser automation blocked) |
| Documented Platform Limits (Verified) | Free tier: up to `100` notebooks, `50` sources/notebook (`500,000` words / `200 MB` max per source); Workspace accounts exclude uploads from model training |
| Architectural Differences vs CareerCompass Gemini App | No automatic Stage 0 PII stripping before upload, no `build_scorer_input()` programmatic gap-key removal, and no deterministic Gates 1–4 JSON/rubric pipeline |
