"""
Module 11: Reports & Exports Page (Calm Light Minimal Design)
==============================================================
Generates/regenerates the 2-3 page PDF report (07_report/report.pdf) from
ACTUAL 05_results/ metrics ONLY (never mixing 05_results/demo/), displays
actual fairness charts, report.md, ai_use_disclosure.md, and provides CSV and
Excel (.xlsx) export buttons for every project table.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

SRC_DIR = Path(__file__).resolve().parent.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from evaluate import build_report_pdf  # noqa: E402
from ui.components import (  # noqa: E402
    empty_state,
    page_header,
    render_kpi_grid,
    section_card,
    status_badge,
)
from ui_helpers import (  # noqa: E402
    REPORT_DIR,
    RESULTS_DIR,
    df_to_excel_bytes,
    load_actual_extraction_results,
    load_audit_table,
    load_bias_test_sheets,
    load_eval_summary,
    load_human_decisions,
    load_reliability_runs,
)

page_header("Reports & exports", subtitle=None, badge_text="Actual data only", badge_kind="actual")

ext_df = load_actual_extraction_results()
eval_sum = load_eval_summary()
_, rel_sum = load_reliability_runs()
bias_sheets = load_bias_test_sheets()
audit_df, _ = load_audit_table()
rel_df, _ = load_reliability_runs()
decisions_df = load_human_decisions()
show_tech = bool(st.session_state.get("show_tech_details", False))

gate_pass_cnt = int((ext_df["validation_flags"] == "ALL_GATES_PASS").sum()) if not ext_df.empty else 0
gate_pass_pct = round(100.0 * gate_pass_cnt / max(len(ext_df), 1), 1) if not ext_df.empty else 0.0

# 4 Equal KPI Cards (ACTUAL metrics only)
render_kpi_grid(
    [
        {"label": "Resumes evaluated", "value": f"{len(ext_df)}", "sublabel": "Matched LIVE subset"},
        {"label": "Gate pass rate", "value": f"{gate_pass_pct:.1f}%", "sublabel": f"{gate_pass_cnt} / {len(ext_df)} passed"},
        {"label": "Extraction F1", "value": f"{float(eval_sum.get('mean_f1', 0.0)):.2f}", "sublabel": f"{eval_sum.get('total_audit_cases', 0)} audit cases"},
        {"label": "10-run exact match", "value": f"{float(rel_sum.get('overall_exact_match_pct', 0.0)):.1f}%", "sublabel": "P2 consistency"},
    ]
)

# PDF Report & Academic Deliverables Card
report_pdf_path = REPORT_DIR / "report.pdf"
report_md_path = REPORT_DIR / "report.md"
disclosure_path = REPORT_DIR / "ai_use_disclosure.md"

with section_card("Case study PDF report & disclosure", key="rep_pdf_card"):
    st.markdown(
        status_badge("Generated strictly from ACTUAL 05_results/ outputs (05_results/demo/ excluded)", "actual"),
        unsafe_allow_html=True,
    )

    with st.container(horizontal=True, vertical_alignment="center"):
        if st.button(
            "Regenerate report.pdf",
            type="primary",
            icon=":material/picture_as_pdf:",
            key="rep_regen_pdf_btn",
        ):
            with st.spinner("Building 07_report/report.pdf from actual results..."):
                try:
                    out_p = build_report_pdf()
                    st.success(f"Regenerated {out_p.name} ({out_p.stat().st_size:,} bytes) from ACTUAL results.")
                except Exception as exc:
                    st.error(f"PDF generation failed: {exc}")

        if report_pdf_path.exists():
            st.download_button(
                "Download report.pdf",
                data=report_pdf_path.read_bytes(),
                file_name="CareerCompass_CaseStudy84_Report.pdf",
                mime="application/pdf",
                icon=":material/download:",
                key="rep_dl_pdf",
            )
        if report_md_path.exists():
            st.download_button(
                "Download report.md",
                data=report_md_path.read_bytes(),
                file_name="report.md",
                mime="text/markdown",
                icon=":material/download:",
                key="rep_dl_md",
            )
        if disclosure_path.exists():
            st.download_button(
                "Download ai_use_disclosure.md",
                data=disclosure_path.read_bytes(),
                file_name="ai_use_disclosure.md",
                mime="text/markdown",
                icon=":material/download:",
                key="rep_dl_disc",
            )

    chart1 = RESULTS_DIR / "charts" / "gap_score_deltas.png"
    chart2 = RESULTS_DIR / "charts" / "gap_mean_scores_by_type.png"
    if chart1.exists() and chart2.exists():
        ch_l, ch_r = st.columns(2)
        with ch_l:
            st.image(
                str(chart1),
                width="stretch",
                caption="Paired score deltas across career-gap and swapped variants.",
                alt="Chart of paired advisory score deltas across 6m, 12m, explained gap, and swapped candidate pairs.",
            )
        with ch_r:
            st.image(
                str(chart2),
                width="stretch",
                caption="Mean advisory scores by variant group (with error bars).",
                alt="Bar chart showing mean advisory scores with standard deviation across gap and swapped groups.",
            )

    t_rep, t_disc = st.tabs(["Report preview (report.md)", "AI-use disclosure (ai_use_disclosure.md)"])
    with t_rep:
        if report_md_path.exists():
            # Omit relative local PNG links in markdown preview since st.image renders them above
            preview_lines = [
                ln for ln in report_md_path.read_text(encoding="utf-8").splitlines()
                if "../05_results/charts/" not in ln
            ]
            st.markdown("\n".join(preview_lines))
        else:
            empty_state("No report.md found", "Expected 07_report/report.md.")
    with t_disc:
        if disclosure_path.exists():
            st.markdown(disclosure_path.read_text(encoding="utf-8"))
        else:
            empty_state("No AI-use disclosure found", "Expected 07_report/ai_use_disclosure.md.")

# Every-Table CSV & Excel Export Center
with section_card("Export every ACTUAL table (CSV & Excel)", key="rep_exports_card"):
    st.caption("Downloads read strictly from actual 05_results/ artifacts; simulated demo data is never included.")

    export_entries: list[dict[str, Any]] = []
    if not ext_df.empty:
        ext_xlsx = RESULTS_DIR / "extraction_results.xlsx"
        export_entries.append(
            {
                "key": "exp_ext",
                "title": "Extraction & Scoring Results (`extraction_results`)",
                "rows": len(ext_df),
                "csv_bytes": ext_df.to_csv(index=False).encode("utf-8"),
                "csv_name": "extraction_results.csv",
                "xlsx_bytes": ext_xlsx.read_bytes() if ext_xlsx.exists() else df_to_excel_bytes({"Extraction_Results": ext_df}),
                "xlsx_name": "extraction_results.xlsx",
            }
        )

    if bias_sheets and "Paired_Comparisons" in bias_sheets:
        bias_xlsx = RESULTS_DIR / "bias_test_table.xlsx"
        paired_df = bias_sheets["Paired_Comparisons"]
        export_entries.append(
            {
                "key": "exp_bias",
                "title": "Career-Gap & Swap Fairness Comparisons (`bias_test_table`)",
                "rows": len(paired_df),
                "csv_bytes": paired_df.to_csv(index=False).encode("utf-8"),
                "csv_name": "bias_test_paired_comparisons.csv",
                "xlsx_bytes": bias_xlsx.read_bytes() if bias_xlsx.exists() else df_to_excel_bytes(bias_sheets),
                "xlsx_name": "bias_test_table.xlsx",
            }
        )

    if not audit_df.empty:
        audit_xlsx = RESULTS_DIR / "audit_table.xlsx"
        export_entries.append(
            {
                "key": "exp_audit",
                "title": "36-Case Validation Audit Table (`audit_table`)",
                "rows": len(audit_df),
                "csv_bytes": audit_df.to_csv(index=False).encode("utf-8"),
                "csv_name": "audit_36_cases.csv",
                "xlsx_bytes": audit_xlsx.read_bytes() if audit_xlsx.exists() else df_to_excel_bytes({"Audit_36_Cases": audit_df}),
                "xlsx_name": "audit_table.xlsx",
            }
        )

    if not rel_df.empty:
        export_entries.append(
            {
                "key": "exp_rel",
                "title": "10-Run P2 Reliability Results (`reliability_10run`)",
                "rows": len(rel_df),
                "csv_bytes": rel_df.to_csv(index=False).encode("utf-8"),
                "csv_name": "reliability_10run.csv",
                "xlsx_bytes": df_to_excel_bytes({"Reliability_10Run": rel_df}),
                "xlsx_name": "reliability_10run.xlsx",
            }
        )

    export_entries.append(
        {
            "key": "exp_dec",
            "title": "Mandatory Human Recruiter Decisions (`human_decisions_log`)",
            "rows": len(decisions_df),
            "csv_bytes": decisions_df.to_csv(index=False).encode("utf-8"),
            "csv_name": "human_decisions_log.csv",
            "xlsx_bytes": df_to_excel_bytes({"Human_Decisions": decisions_df}),
            "xlsx_name": "human_decisions_log.xlsx",
        }
    )

    for optional_stem, label in [
        ("tool_comparison_manual", "NotebookLM & Stopwatch Manual Entries (`tool_comparison_manual`)"),
        ("responsible_ai_checklist", "Responsible AI Checklist State (`responsible_ai_checklist`)"),
    ]:
        p = RESULTS_DIR / f"{optional_stem}.csv"
        if p.exists():
            odf = pd.read_csv(p)
            export_entries.append(
                {
                    "key": f"exp_{optional_stem}",
                    "title": label,
                    "rows": len(odf),
                    "csv_bytes": p.read_bytes(),
                    "csv_name": f"{optional_stem}.csv",
                    "xlsx_bytes": df_to_excel_bytes({optional_stem[:31]: odf}),
                    "xlsx_name": f"{optional_stem}.xlsx",
                }
            )

    for item in export_entries:
        c_info, c_csv, c_xlsx = st.columns([2.6, 1.0, 1.0], vertical_alignment="center")
        c_info.markdown(f"**{item['title']}** · `{item['rows']} rows`")
        c_csv.download_button(
            "CSV",
            data=item["csv_bytes"],
            file_name=item["csv_name"],
            mime="text/csv",
            icon=":material/download:",
            width="stretch",
            key=f"{item['key']}_csv",
        )
        c_xlsx.download_button(
            "Excel (.xlsx)",
            data=item["xlsx_bytes"],
            file_name=item["xlsx_name"],
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            icon=":material/table_view:",
            width="stretch",
            key=f"{item['key']}_xlsx",
        )

if show_tech:
    with st.expander("Technical details · Export source files", expanded=True):
        st.json(
            {
                "results_dir": str(RESULTS_DIR),
                "report_pdf": str(report_pdf_path),
                "report_pdf_bytes": report_pdf_path.stat().st_size if report_pdf_path.exists() else 0,
            }
        )
