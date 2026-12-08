# Tool Comparison Matrix — CareerCompass (Gemini API) vs ChatGPT vs NotebookLM (`06_analysis/tool_comparison.md`)

**Objective:** Compare **ChatGPT** and **Google NotebookLM** for qualitative recruitment document workflows alongside **CareerCompass (`gemini-3.5-flash-lite` LIVE API)** for Chennai recruitment screening (~20 roles/month) and career-gap fairness auditing.

---

## 1. ChatGPT vs NotebookLM Evaluation (User Readings & Qualitative Assessment)

| Evaluation Criteria | ChatGPT | NotebookLM |
|---|---|---|
| **Resume summarisation** | Strong | Strong |
| **Source grounding** | Depends on provided context | Strong document grounding |
| **Multiple document analysis** | Good | Good |
| **Custom prompt flexibility** | High | Moderate |
| **Citation support** | Available with sources | Source-linked citations |
| **Ease of use** | Easy | Easy |

---

## 2. Production Workflow Comparison — CareerCompass (Gemini API) vs ChatGPT vs NotebookLM

| Evaluation Dimension | CareerCompass (`Gemini gemini-3.5-flash-lite` — Measured `LIVE` Runs) | ChatGPT (OpenAI Web UI) | Google NotebookLM (Web Workspace) |
|---|---|---|---|
| **Accuracy & Verifiable Grounding** | `100%` skill F1 (`mean_precision = 1.0`, `mean_recall = 1.0`), `0` Gate 2 hallucinations across `36` audited cases; `29/36 (80.56%)` strict 6-check pass rate (`05_results/audit_table.xlsx`) | Summarisation is **Strong**; source grounding **depends on provided context**; citations available when sources are attached | Summarisation is **Strong** with **strong document grounding** and interactive **source-linked citations** (`50` sources/notebook free tier) |
| **Schema & Validation Guardrails** | Enforced 4 automated Pydantic gates (`Gate 1` schema + `gate1_check_rubric_bounds()`, `Gate 2` literal quote grounding, `Gate 3` ±5 pt paired consistency, `Gate 4` <=120w policy) (`58/60 = 96.67%` pass) | **High** custom prompt flexibility, but no native cross-step Pydantic validation gates or deterministic retry loop in web chat | **Moderate** prompt flexibility within source-grounded Q&A; no native Pydantic JSON validation pipeline |
| **Career-Gap Fairness Control** | Architectural isolation: `build_scorer_input()` strips `employment_continuity` before Prompt P3 -> `0/29` gap pairs flagged, mean delta `+0.31`, Wilcoxon `p = 0.3125` (`05_results/bias_test_table.xlsx`) | Prompt-only instruction in chat thread; full resume text remains visible unless manually redacted | Prompt-only instruction across uploaded documents; gap text remains in uploaded source retrieval context |
| **Structured JSON & Audit Logging** | Native `application/json` output enforced via Pydantic (`P1`–`P4`) + persistent CSV/JSONL/XLSX audit tables + mandatory Shortlist/Hold/Reject recruiter log | Good multi-document analysis in chat; manual export required for audit logs | Good multi-document analysis (`<=50` sources free tier); exports notes/summaries to Markdown/PDF/Docs rather than batch JSON schemas |
| **PII & Data Privacy Handling** | Stage 0 `anonymise_resume()` strips `name`, `email`, `phone`, `photo`, `gender` locally before Gemini API call; uploaded CVs stay memory-only | Consumer tiers train models by default unless opted out / Temporary Chat; Enterprise excludes training | Workspace accounts exclude uploads from training; manual pre-redaction needed prior to uploading resumes |
| **Speed & Batch Automation (~20 roles/mo)** | User-recorded initial AI screening `2.47 s` avg vs `6.60 min` human (`99.38%` time saved); `12.69 s`/CV full batch mean with automated PDF/DOCX ingestion | **Easy** to use for ad-hoc single prompts and JD drafting, manual for multi-batch CSV auditing | **Easy** to use for interactive hiring-brief Q&A and citation inspection across uploaded CVs |

---

## 3. Justified Primary Tool Selection & Complementary Role Split
1. **Primary Production Screening Engine — CareerCompass (`Gemini Developer API`):** Enforces Stage 0 PII stripping, `build_scorer_input()` structural gap isolation (`scorer_received_gap_keys = False`), automated Gates 1–4 (including JD rubric-weight caps), and persistent Shortlist/Hold/Reject audit trails.
2. **Qualitative Document Review — NotebookLM & ChatGPT:** ChatGPT excels at **high prompt flexibility** for brainstorming and ad-hoc drafting (`Resume summarisation: Strong`), while NotebookLM excels at **strong document grounding** and **source-linked citations** for qualitative spot-checking of pre-redacted hiring briefs (`06_analysis/notebooklm_pack/`). *(Note: Automated Chrome remote debugging via `DevToolsActivePort` was unavailable in this environment, so live browser-automated timing/score scraping of NotebookLM and ChatGPT web sessions was not performed.)*
