# AI & Tool Use Disclosure (`07_report/ai_use_disclosure.md`)

This project adheres strictly to transparent academic AI disclosure rules. No fabricated or simulated numbers appear in actual project results (`05_results/demo/simulated_examples.xlsx` holds illustrative DEMO DATA only).

| Tool / Model | Role in Project | Verification & Attribution Notes |
|---|---|---|
| **Antigravity (AI Coding Assistant)** | Assisted with modular Python/Streamlit architecture (`04_src/`), Pydantic schema contracts, UI refactoring to the 5-page workflow, and documentation drafting. | All prompt templates (`02_prompts/templates/`), validation gates (`04_src/validators.py`), and evaluation scripts (`04_src/evaluate.py`, `bias_test.py`, `reliability.py`) were inspected and executed locally. |
| **Google Gemini (`gemini-3.5-flash-lite` Free Tier)** | Executed **LIVE** extraction, matching, summary, reliability, gap-control, and iteration runs (`05_results/extraction_results.csv`, `bias_test_table.xlsx`, `audit_table.xlsx`, `reliability_10run.csv`, `gap_control_check.csv`, `05_results/iterations/`). | Free-tier API pacing (`2.0 s` delay) + retries used; API key kept strictly in git-ignored `.env`. Every reported metric comes directly from verified live runs. |
| **Google NotebookLM (Web UI)** | Evaluation pack prepared in `06_analysis/notebooklm_pack/` (`4` pre-anonymised CVs + JD + recording sheet) for `06_analysis/tool_comparison.md`. | **Not performed** — empirical NotebookLM comparison fields remain marked `PENDING MANUAL ENTRY`. |
| **Manual Screening Stopwatch & Audit Spot-Checks** | 3-resume manual stopwatch log (`06_analysis/productivity_log.md`) and `18` flagged audit rows (`05_results/audit_table.xlsx`). | **Not performed** — marked `PENDING MANUAL ENTRY` / `NEEDS HUMAN REVIEW`. |
| **Python `Faker` (`en_IN`), `scipy`, `openpyxl`, `ReportLab`** | Generated fictional Indian-context resumes (`03_data/`), statistical paired tests (`Wilcoxon`, `t-test`), Excel/CSV exports, and `07_report/report.pdf`. | Zero real candidate PII exists in the benchmark corpus; uploaded resumes undergo Stage 0 PII stripping (`anonymise_resume()`). |
