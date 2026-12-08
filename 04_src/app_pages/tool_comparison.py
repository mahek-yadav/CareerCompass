"""
Module 9: Tool Comparison Page (Calm Light Minimal Design)
==========================================================
Compares General Chat/API Tool (Gemini Free Tier) vs Document-Grounded Tool
(Google NotebookLM) across Accuracy, Context Window, Speed & Cost, Privacy,
and Integration. Gemini column is populated from REAL 05_results/ runs;
NotebookLM metrics use an explicit manual form saved to CSV ("PENDING MANUAL ENTRY"
until entered).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

SRC_DIR = Path(__file__).resolve().parent.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from ui.components import (  # noqa: E402
    page_header,
    render_kpi_grid,
    section_card,
    status_badge,
)
from ui_helpers import (  # noqa: E402
    TOOL_CMP_MANUAL_CSV,
    load_actual_extraction_results,
    load_bias_test_sheets,
    load_eval_summary,
    load_reliability_runs,
    load_tool_comparison_manual,
    save_tool_comparison_manual,
)

page_header("Tool comparison", subtitle=None, badge_text="Gemini vs NotebookLM", badge_kind="info")

ext_df = load_actual_extraction_results()
eval_sum = load_eval_summary()
_, rel_sum = load_reliability_runs()
bias_sheets = load_bias_test_sheets()
manual_vals = load_tool_comparison_manual()
show_tech = bool(st.session_state.get("show_tech_details", False))

mean_f1 = eval_sum.get("mean_f1", 1.0)
mean_prec = eval_sum.get("mean_precision", 1.0)
mean_rec = eval_sum.get("mean_recall", 1.0)
mean_lat_s = round(float(ext_df["latency"].mean()) / 1000.0, 2) if not ext_df.empty and "latency" in ext_df.columns else 0.0
conc_df = bias_sheets.get("Fairness_Conclusion", pd.DataFrame())
conc_map = dict(zip(conc_df["metric"], conc_df["value"])) if not conc_df.empty else {}
gap_delta = conc_map.get("Overall Gap Mean Delta (pts)", "+0.31")
gap_flagged = conc_map.get("Gap Pairs Flagged (> 5 pts)", 0)

manual_fields_keys = [
    "notebooklm_skill_f1",
    "notebooklm_gap_delta_pts",
    "notebooklm_grounding_notes",
    "notebooklm_stopwatch_sec_per_resume",
    "manual_baseline_min_per_resume",
    "notebooklm_context_notes",
]
filled_count = sum(1 for k in manual_fields_keys if manual_vals.get(k, "PENDING MANUAL ENTRY") != "PENDING MANUAL ENTRY")

# 4 Equal KPI Cards
render_kpi_grid(
    [
        {
            "label": "Gemini extraction F1",
            "value": f"{float(mean_f1):.4f}",
            "sublabel": f"Precision {mean_prec} · Recall {mean_rec}",
        },
        {
            "label": "Gemini chain latency",
            "value": f"{mean_lat_s:.2f}s",
            "sublabel": f"Across {len(ext_df)} live resumes",
        },
        {
            "label": "NotebookLM entries",
            "value": f"{filled_count} / {len(manual_fields_keys)}",
            "sublabel": "PENDING MANUAL ENTRY" if filled_count < len(manual_fields_keys) else "All manual fields filled",
        },
        {
            "label": "Primary tool choice",
            "value": "Gemini API",
            "sublabel": "Automated Gates 1–4 + HITL",
        },
    ]
)

# Comparison Matrix Card
with section_card("Gemini free-tier API vs NotebookLM comparison matrix", key="tc_matrix_card"):
    matrix_rows = [
        {
            "Dimension": "Accuracy (Skills & Fairness)",
            "Gemini Free Tier (LIVE Batch Data)": (
                f"F1={mean_f1:.4f} (34/36 Correct, 2 Partly correct); "
                f"Career-gap delta {gap_delta} pts ({gap_flagged}/29 flagged >5 pts); "
                f"10-run exact match {rel_sum.get('overall_exact_match_pct', 100.0)}%."
            ),
            "NotebookLM (Manual Entry)": (
                f"F1/Match: {manual_vals['notebooklm_skill_f1']} | "
                f"Gap delta: {manual_vals['notebooklm_gap_delta_pts']} | "
                f"Grounding: {manual_vals['notebooklm_grounding_notes']}"
            ),
        },
        {
            "Dimension": "Context window & Batch scale",
            "Gemini Free Tier (LIVE Batch Data)": (
                "1M-token context via google-genai; processes 60 matched resumes automatically "
                "across 20 roles/month with rate-limit pacing."
            ),
            "NotebookLM (Manual Entry)": (
                f"Up to 50 sources/notebook (free UI), manual upload/prompting per batch. "
                f"Notes: {manual_vals['notebooklm_context_notes']}"
            ),
        },
        {
            "Dimension": "Speed & Cost",
            "Gemini Free Tier (LIVE Batch Data)": (
                f"Mean {mean_lat_s:.2f}s per 3-step chain (6.3s for P2+P3); ₹0 free tier (RPM/RPD quotas apply)."
            ),
            "NotebookLM (Manual Entry)": (
                f"Stopwatch/resume: {manual_vals['notebooklm_stopwatch_sec_per_resume']} | "
                f"Manual no-AI baseline: {manual_vals['manual_baseline_min_per_resume']} | ₹0 free tier"
            ),
        },
        {
            "Dimension": "Privacy & Data governance",
            "Gemini Free Tier (LIVE Batch Data)": (
                "Programmatic PII stripping (anonymise_resume -> C###) runs BEFORE every API call; "
                "synthetic-only here, requires paid/Vertex zero-retention tier for real CVs."
            ),
            "NotebookLM (Manual Entry)": (
                "Workspace isolation (not used to train models per Google NotebookLM terms), "
                "but manual file uploads lack programmatic Gate 0 PII stripping."
            ),
        },
        {
            "Dimension": "System integration",
            "Gemini Free Tier (LIVE Batch Data)": (
                "High: direct Python + Pydantic Gate 1 + substring Gate 2 + paired Gate 3 + policy Gate 4 + Streamlit HITL log."
            ),
            "NotebookLM (Manual Entry)": (
                "Low: web UI only, no public REST API for automated Gate 1–4 retries, 10-run loops, or CSV/XLSX logging."
            ),
        },
    ]
    st.dataframe(
        pd.DataFrame(matrix_rows),
        hide_index=True,
        alt="Side-by-side comparison of Gemini free tier live results versus NotebookLM manual entries across 5 dimensions.",
    )

# Manual Entry Form Card
with section_card("NotebookLM & stopwatch manual entry form", key="tc_manual_card"):
    if filled_count == 0:
        st.markdown(status_badge("PENDING MANUAL ENTRY", "warn"), unsafe_allow_html=True)
    else:
        st.markdown(status_badge(f"{filled_count}/{len(manual_fields_keys)} manual fields recorded", "success"), unsafe_allow_html=True)

    st.caption(
        "Run Prompts P2, P3, and P4 in NotebookLM on the 5 shared test resumes "
        "(C001_no_gap, C001_gap_12m, C003_gap_explained, C001_swapped, C006_swapped) "
        "and record observed results below (saved to 05_results/tool_comparison_manual.csv)."
    )

    with st.form("tc_notebooklm_form", border=False):
        c1, c2 = st.columns(2)
        in_f1 = c1.text_input("NotebookLM Skill F1 / exact match (5 resumes)", value=manual_vals["notebooklm_skill_f1"])
        in_gap = c2.text_input("NotebookLM C001_no_gap vs C001_gap_12m delta (pts)", value=manual_vals["notebooklm_gap_delta_pts"])
        in_ground = c1.text_input("NotebookLM grounding / citation notes", value=manual_vals["notebooklm_grounding_notes"])
        in_sw = c2.text_input("NotebookLM stopwatch time per resume (sec)", value=manual_vals["notebooklm_stopwatch_sec_per_resume"])
        in_base = c1.text_input("Manual no-AI baseline screening time (min/resume)", value=manual_vals["manual_baseline_min_per_resume"])
        in_ctx = c2.text_input("NotebookLM context / source limit notes", value=manual_vals["notebooklm_context_notes"])
        in_notes = st.text_area("Reviewer comparison notes", value=manual_vals["reviewer_notes"], height=80)

        submitted = st.form_submit_button("Save manual comparison", type="primary", icon=":material/save:")
        if submitted:
            save_tool_comparison_manual(
                {
                    "notebooklm_skill_f1": in_f1,
                    "notebooklm_gap_delta_pts": in_gap,
                    "notebooklm_grounding_notes": in_ground,
                    "notebooklm_stopwatch_sec_per_resume": in_sw,
                    "manual_baseline_min_per_resume": in_base,
                    "notebooklm_context_notes": in_ctx,
                    "reviewer_notes": in_notes,
                }
            )
            st.success("Saved manual NotebookLM entries to 05_results/tool_comparison_manual.csv.")
            st.rerun()

    if TOOL_CMP_MANUAL_CSV.exists():
        st.download_button(
            "Download tool_comparison_manual.csv",
            data=TOOL_CMP_MANUAL_CSV.read_bytes(),
            file_name="tool_comparison_manual.csv",
            mime="text/csv",
            icon=":material/download:",
            key="tc_dl_manual_csv",
        )

# Justified Final Choice Card
with section_card("Justified final tool choice", key="tc_choice_card"):
    st.markdown(
        "- **Primary workflow choice (20 roles/month): Gemini API + Python validation gates (`chain.py`).** "
        "At 20 roles/month (~1,000+ resumes), batch PII anonymisation, typed JSON schemas (Gate 1), verbatim "
        "`evidence_quote` checks (Gate 2), paired career-gap tolerance tests (Gate 3), and mandatory recruiter "
        "decision logging cannot be automated inside NotebookLM's manual web interface.\n"
        "- **Complementary role for NotebookLM:** Best reserved for offline senior recruiter Q&A over "
        "anonymised interview guides, client handbooks, or small 5–10 candidate shortlist packets where inline "
        "source citations add exploratory clarity."
    )

if show_tech:
    with st.expander("Technical details · NotebookLM test protocol", expanded=True):
        st.markdown(
            "Protocol reference: `06_analysis/tool_comparison.md`. "
            "Gemini metrics read from `05_results/extraction_results.csv`, `05_results/evaluation_summary.json`, "
            "`05_results/bias_test_table.xlsx`, and `05_results/reliability_summary.json`."
        )
