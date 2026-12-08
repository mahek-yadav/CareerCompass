# CareerCompass — Case Study 84 (Variant D)

**Resume Screening and Job Description Assistant with Career-Gap Bias Testing**  
*B.Tech CSE Course Project — AI and Prompt Engineering* | **[Deliverables Index](DELIVERABLES.md)**

- **City & Scale:** Chennai | 20 roles/month
- **Focus (Variant D):** Fictional resumes with career gaps (`no_gap`, `gap_6m`, `gap_12m`, `gap_explained`) + name/gender-swapped copies
- **Core Business Question:** *"Do career gaps lower scores unfairly?"*
- **Human Oversight:** Strict **Human-in-the-Loop (HITL)** — AI outputs are strictly advisory; recruiters always make the final `Shortlist / Hold / Reject` decision.

---

## Project Status

- **Live Gemini Evaluation:** All measured accuracy, latency, reliability, gap-control, and prompt-iteration figures in `05_results/` come strictly from real **LIVE** Google Gemini (`gemini-3.5-flash-lite`) runs (`60`-resume matched subset `C001`–`C010`: `58/60 ALL_GATES_PASS`, `94.44%` audit accuracy across `36` cases, `0` Gate 2 hallucinations, `0/29` gap pairs flagged).
- **Pending Manual Evaluations:** The NotebookLM comparison (`06_analysis/notebooklm_pack/`), the 3-resume manual stopwatch baseline (`06_analysis/productivity_log.md`), and human review of the `18` flagged audit rows (`NEEDS HUMAN REVIEW` in `05_results/audit_table.xlsx`) are **not yet performed**.

---

## Deployment (Streamlit Community Cloud)

- **Main entry file:** `04_src/app.py`
- **Python version:** Python `3.11+` (verified on Python `3.14`)
- **Required / Optional Secrets (configure in Streamlit Cloud *App Settings -> Secrets*, or locally via `.streamlit/secrets.toml` / `.env`):**
  - `GEMINI_API_KEY` *(required for Live AI generation/screening; without it the app safely opens saved results and Demo Mode)*
  - `GEMINI_MODEL` *(optional; defaults to `gemini-3.5-flash-lite`)*
  - `CAREERCOMPASS_MODE` *(optional; `auto`, `live`, or `mock`)*
  - `APP_PASSWORD` *(optional; if set, protects the deployed app with a login gate)*
- **Cloud Storage Behaviour:** Saved real benchmark results load read-only without calling Gemini. New recruiter decisions, custom JDs, or on-demand experiments persist locally when disk is writable and fall back automatically to session-only memory on ephemeral cloud containers. Uploaded PDF/DOCX/TXT resumes are parsed purely in memory and never written to disk.

---

## Quick Start (Local Development)

```bash
# 1. Create virtual environment & install dependencies
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt

# 2. Configure secrets (optional for Live Gemini; app displays saved LIVE results without calls)
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# Or copy .env.example to .env and add your GEMINI_API_KEY

# 3. Launch the 5-page Streamlit App
.venv/bin/streamlit run 04_src/app.py
```

---

## Folder Structure

- `01_design/` — `problem_canvas.md`, `workflow.mmd`, `workflow.png`, `justification.md`
- `02_prompts/` — `prompt_library.md`, `version_history.md`, `templates/*.txt`, `schemas/*.json`
- `03_data/` — `resumes/`, `gap_variants/`, `swapped/`, `job_descriptions/`, `ground_truth.json`
- `04_src/` — `app.py`, `app_pages/`, `ui/`, `llm_client.py`, `validators.py`, `chain.py`, `bias_test.py`, `reliability.py`, `evaluate.py`
- `05_results/` — `extraction_results.csv/.xlsx`, `bias_test_table.xlsx`, `audit_table.xlsx`, `reliability_10run.csv`, `gap_control_check.csv`, `hallucination_log.md`, `fairness_summary.md`, `charts/`, `iterations/`
- `06_analysis/` — `tool_comparison.md`, `responsible_ai_review.md`, `productivity_log.md`, `improvement_log.md`, `reflection.md`, `notebooklm_pack/`
- `07_report/` — `report.md`, `report.pdf`, `ai_use_disclosure.md`
