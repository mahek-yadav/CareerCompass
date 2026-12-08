# CareerCompass

**AI-powered resume screening, job description generation and bias testing for recruitment**

Case Study 84 (Variant D) · AI and Prompt Engineering · B.Tech CSE 2025-29

🔗 **Live app:** [PASTE-YOUR-STREAMLIT-LINK-HERE](https://PASTE-YOUR-STREAMLIT-LINK-HERE)
📋 **Deliverables index:** [DELIVERABLES.md](DELIVERABLES.md)
📄 **Report:** [07_report/report.pdf](07_report/report.pdf)

> The live app is password protected to protect the free Gemini quota. The password is shared separately in the submission message.

---

## About

CareerCompass is a prompt workflow for a recruitment firm in Chennai (20 roles per month). It drafts job descriptions, extracts skills from fictional resumes, scores candidates, and tests whether scores are unfair. **The AI is advisory only. A human recruiter always makes the final Shortlist / Hold / Reject decision.**

**Research question:** Do career gaps lower scores unfairly?

## App pages

| Page | What it does |
|---|---|
| **Dashboard** | Resumes screened, average score, recent activity, bias testing overview |
| **Job Description Generator** | Generate, edit, regenerate and save job descriptions with Gemini |
| **Resume Screening** | Upload PDF/DOCX/TXT or pick a fictional resume. Extracts skills, education, experience and career gaps, with supporting evidence and a matching score |
| **Candidate Comparison** | Side-by-side scores, skills, strengths and missing requirements |
| **Bias Testing** | Name-swap, gender-swap and career-gap experiments with paired scores and the answer to the research question |

## Key design decisions

- **Career gaps are excluded from the score.** Relevant experience drives the skill score, while employment continuity is shown as a separate neutral badge.
- **Human in the loop.** Every output is advisory and every decision is logged by the recruiter.
- **Evidence-checked extraction.** Each extracted skill needs a quote that literally appears in the resume, otherwise it is flagged as a hallucination.
- **Privacy.** Only fictional resumes are used, names and contact details are removed before sending to Gemini, and uploads are never saved to disk.

## Results (real Gemini runs)

All figures come from live `gemini-3.5-flash-lite` runs. Raw files are in `05_results/`.

| Measure | Result |
|---|---|
| Resumes processed | 60 (matched sets C001-C010) |
| Passed all validation gates | 58 / 60 |
| Audit accuracy | 94.44% across 36 cases |
| Hallucinated skills (Gate 2) | 0 |
| Career-gap pairs flagged as unfair | 0 / 29 |

## Project status

**Complete:** 5-page app, Gemini integration, fictional dataset, three bias experiments, automated audit, reliability runs, prompt library, improvement log, Responsible AI review, report.

**Not yet performed** (marked pending in the files, never filled with invented values):
- NotebookLM side of the tool comparison
- Manual stopwatch baseline for the productivity comparison
- Human review of 18 flagged audit rows

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then add your own GEMINI_API_KEY
streamlit run 04_src/app.py
```

Without an API key, the app still opens and shows the saved real results. Gemini is called only when you click a generate, screen or run button.

## Deployment (Streamlit Community Cloud)

- Main file: `04_src/app.py` · Python 3.11+
- Secrets (names only): `GEMINI_API_KEY`, `GEMINI_MODEL`, `CAREERCOMPASS_MODE`, `APP_PASSWORD`
- On the cloud, saved decisions and job descriptions last for the session only.

## Repository structure

```
01_design/     Problem canvas, workflow diagram, justification
02_prompts/    Prompt library, templates, JSON schemas, version history
03_data/       Fictional resumes, gap variants, swapped copies, job descriptions
04_src/        Application and pipeline code
05_results/    Measured results, audit table, reliability runs, bias tests
06_analysis/   Tool comparison, Responsible AI review, improvement and productivity logs
07_report/     Final report (PDF) and AI-use disclosure
```

## AI tools used

Google Gemini (screening and generation), Antigravity (code development). NotebookLM was not used (comparison pending). Full details in [07_report/ai_use_disclosure.md](07_report/ai_use_disclosure.md).

---
*All data is fictional. No real personal information is used.*
