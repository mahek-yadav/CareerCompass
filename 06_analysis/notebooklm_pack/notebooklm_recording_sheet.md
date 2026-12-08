# NotebookLM Evaluation — Qualitative Matrix & Pack Record

**Evaluation Pack Prepared:** `06_analysis/notebooklm_pack/` (`C001_no_gap_anonymised.txt`, `C001_gap_12m_anonymised.txt`, `C006_no_gap_anonymised.txt`, `C006_swapped_anonymised.txt`, `JD_python_dev_reference.txt`).

---

## 1. Recorded Qualitative Assessment (ChatGPT vs NotebookLM)

| Evaluation Criteria | ChatGPT | NotebookLM |
|---|---|---|
| **Resume summarisation** | Strong | Strong |
| **Source grounding** | Depends on provided context | Strong document grounding |
| **Multiple document analysis** | Good | Good |
| **Custom prompt flexibility** | High | Moderate |
| **Citation support** | Available with sources | Source-linked citations |
| **Ease of use** | Easy | Easy |

---

## 2. Automated Browser & Workspace Notes

| Field | Recorded Value / Status |
|---|---|
| Grounding & Citation Assessment | Strong document grounding with source-linked inline citations (NotebookLM), vs context-dependent citations in ChatGPT |
| Custom Prompt & JSON Automation | Moderate prompt flexibility in NotebookLM (prose/Markdown/PDF outputs); automated JSON + Gates 1–4 handled by CareerCompass (`Gemini API`) |
| Document Limits (NotebookLM Free Tier) | Up to `100` notebooks, `50` sources/notebook (`500,000` words / `200 MB` max per source) |
| Architectural Gap vs CareerCompass | Neither NotebookLM nor ChatGPT enforces automatic Stage 0 PII stripping or `build_scorer_input()` career-gap key removal prior to scoring |
| Automated Browser Scraping Status | `DevToolsActivePort` unavailable in Chrome; automated end-to-end browser timing telemetry was not captured via headless DevTools (`N/A` live web latency) |
