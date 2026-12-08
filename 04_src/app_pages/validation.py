"""
Module 7: Validation & Audit Page (Calm Light Minimal Design)
=============================================================
Displays the >=30-case (36-case) audit table from 05_results/audit_table.xlsx
scored Correct / Partly correct / Wrong / Unverifiable, supports editable manual
human verification that saves back to the Excel workbook, shows precision/recall/F1
summary, and renders 05_results/hallucination_log.md.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

SRC_DIR = Path(__file__).resolve().parent.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from ui.components import (  # noqa: E402
    empty_state,
    page_header,
    render_kpi_grid,
    section_card,
)
from ui.theme import PALETTE, plotly_base_layout  # noqa: E402
from ui_helpers import (  # noqa: E402
    load_audit_table,
    load_hallucination_log,
    save_audit_manual_edits,
)

page_header("Validation", subtitle=None, badge_text="36 audit cases", badge_kind="actual")

audit_df, summary_df = load_audit_table()
hallucination_md = load_hallucination_log()
show_tech = bool(st.session_state.get("show_tech_details", False))

if audit_df.empty:
    empty_state(
        "No audit cases found",
        "Run 04_src/evaluate.py to generate 05_results/audit_table.xlsx.",
    )
    st.stop()

total_cases = len(audit_df)
mean_prec = round(float(audit_df["skill_precision"].mean()), 4)
mean_rec = round(float(audit_df["skill_recall"].mean()), 4)
mean_f1 = round(float(audit_df["skill_f1"].mean()), 4)

verdict_counts = audit_df["auto_verdict"].value_counts().to_dict()
correct_cnt = int(verdict_counts.get("Correct", 0))
manual_col = audit_df["manual_human_verdict"].astype(str)
pending_cnt = int(manual_col.str.startswith("TO FILL MANUALLY").sum())
completed_cnt = int(manual_col.isin({"Correct", "Partly correct", "Wrong", "Unverifiable"}).sum())

# 4 Equal KPI Cards
render_kpi_grid(
    [
        {
            "label": "Audit cases",
            "value": f"{total_cases}",
            "sublabel": "C001–C010 evaluation set",
        },
        {
            "label": "Skill extraction F1",
            "value": f"{mean_f1:.2f}",
            "sublabel": f"Precision {mean_prec:.2f} · Recall {mean_rec:.2f}",
        },
        {
            "label": "Auto-scored Correct",
            "value": f"{correct_cnt} / {total_cases}",
            "sublabel": f"{verdict_counts.get('Partly correct', 0)} partly correct",
        },
        {
            "label": "Manual spot-checks",
            "value": f"{completed_cnt} done",
            "sublabel": f"{pending_cnt} pending review",
        },
    ]
)

# Verdict Summary Chart + Accuracy Breakdown Side-by-Side
with st.container(key="val_charts_row"):
    v_col1, v_col2 = st.columns([1.3, 1.0])
    with v_col1:
        with section_card("Verdict breakdown (auto-scored)", key="val_chart_card", stretch=True):
            ordered_verdicts = ["Correct", "Partly correct", "Wrong", "Unverifiable"]
            counts_vals = [int(verdict_counts.get(v, 0)) for v in ordered_verdicts]
            bar_colors = [PALETTE["success"], PALETTE["warning"], PALETTE["danger"], PALETTE["awaiting"]]
            fig_v = go.Figure(
                data=[
                    go.Bar(
                        x=ordered_verdicts,
                        y=counts_vals,
                        marker={"color": bar_colors, "cornerradius": 6},
                        text=counts_vals,
                        textposition="outside",
                        hovertemplate="%{x}: %{y} cases<extra></extra>",
                    )
                ]
            )
            v_layout = plotly_base_layout(height=250, title=None)
            v_layout["yaxis"]["range"] = [0, max(max(counts_vals) + 6, 10)]
            fig_v.update_layout(**v_layout)
            st.plotly_chart(
                fig_v,
                config={"displayModeBar": False},
                key="val_verdict_chart",
                alt="Bar chart showing counts of Correct, Partly correct, Wrong, and Unverifiable audit verdicts.",
            )

    with v_col2:
        with section_card("Accuracy metrics summary", key="val_metrics_card", stretch=True):
            summary_rows = [
                {"Metric": "Skill precision (macro)", "Value": f"{mean_prec:.4f}"},
                {"Metric": "Skill recall (macro)", "Value": f"{mean_rec:.4f}"},
                {"Metric": "Skill F1 (macro)", "Value": f"{mean_f1:.4f}"},
                {"Metric": "Cases scored Correct", "Value": f"{correct_cnt} / {total_cases}"},
                {"Metric": "Cases scored Partly correct", "Value": f"{verdict_counts.get('Partly correct', 0)}"},
                {"Metric": "Cases Wrong / Unverifiable", "Value": f"{verdict_counts.get('Wrong', 0)} / {verdict_counts.get('Unverifiable', 0)}"},
                {"Metric": "Manual spot-checks pending", "Value": f"{pending_cnt}"},
            ]
            st.dataframe(
                pd.DataFrame(summary_rows),
                hide_index=True,
                alt="Precision, recall, F1, and verdict counts across 36 audit test cases.",
            )

# Editable Audit Table Card
with section_card("Audit table & manual scoring", key="val_audit_card"):
    f1, f2, f3 = st.columns(3)
    sel_verdict = f1.selectbox(
        "Auto verdict",
        ["All verdicts", "Correct", "Partly correct", "Wrong", "Unverifiable"],
        key="val_filter_verdict",
    )
    sel_gap = f2.selectbox(
        "Gap type",
        ["All gap types"] + sorted(audit_df["gap_type"].dropna().unique().tolist()),
        key="val_filter_gap",
    )
    only_pending = f3.toggle(
        "Pending manual checks only",
        value=False,
        key="val_only_pending",
    )

    view_df = audit_df.copy()
    if sel_verdict != "All verdicts":
        view_df = view_df[view_df["auto_verdict"] == sel_verdict]
    if sel_gap != "All gap types":
        view_df = view_df[view_df["gap_type"] == sel_gap]
    if only_pending:
        view_df = view_df[view_df["manual_human_verdict"].astype(str).str.startswith("TO FILL MANUALLY")]

    manual_options = [
        "Correct",
        "Partly correct",
        "Wrong",
        "Unverifiable",
        "TO FILL MANUALLY (Verify summary neutrality & gap framing)",
        "AUTO-SCORED (Spot-check optional)",
    ]
    # Ensure any custom existing string stays selectable
    for val in view_df["manual_human_verdict"].dropna().astype(str).unique():
        if val not in manual_options:
            manual_options.append(val)

    display_cols = [
        "test_case_id",
        "resume_id",
        "gap_type",
        "skill_f1",
        "score",
        "auto_verdict",
        "manual_human_verdict",
        "notes",
        "validation_flags",
    ]
    disabled_cols = [c for c in display_cols if c not in ("manual_human_verdict", "notes")]

    edited_view = st.data_editor(
        view_df[display_cols],
        hide_index=True,
        disabled=disabled_cols,
        column_config={
            "test_case_id": st.column_config.TextColumn("Case ID", width="small"),
            "resume_id": st.column_config.TextColumn("Resume", width="small"),
            "gap_type": st.column_config.TextColumn("Gap type", width="small"),
            "skill_f1": st.column_config.NumberColumn("F1", format="%.2f", width="small"),
            "score": st.column_config.NumberColumn("Score", format="%.0f", width="small"),
            "auto_verdict": st.column_config.TextColumn("Auto verdict", width="small"),
            "manual_human_verdict": st.column_config.SelectboxColumn(
                "Manual verdict",
                options=manual_options,
                required=True,
                width="medium",
            ),
            "notes": st.column_config.TextColumn("Audit notes", width="large"),
            "validation_flags": st.column_config.TextColumn("Flags", width="medium"),
        },
        key="val_audit_editor",
    )

    with st.container(horizontal=True, vertical_alignment="center"):
        if st.button(
            "Save manual audit verdicts",
            type="primary",
            icon=":material/save:",
            key="val_save_btn",
        ):
            merged = audit_df.copy().set_index("test_case_id")
            edits_indexed = edited_view.set_index("test_case_id")
            for tc_id, erow in edits_indexed.iterrows():
                if tc_id in merged.index:
                    row_mask = merged.index == tc_id
                    merged.loc[row_mask, "manual_human_verdict"] = str(erow["manual_human_verdict"])
                    merged.loc[row_mask, "notes"] = str(erow["notes"])
            updated_df = merged.reset_index()
            save_audit_manual_edits(updated_df)
            st.success("Saved manual audit verdicts to 05_results/audit_table.xlsx.")
            st.rerun()

        st.download_button(
            "Download audit CSV",
            data=audit_df.to_csv(index=False).encode("utf-8"),
            file_name="careercompass_audit_36_cases.csv",
            mime="text/csv",
            icon=":material/download:",
            key="val_dl_csv",
        )

# Hallucination & Gate Resolution Log Card
with section_card("Hallucination & gate resolution log", key="val_hallucination_card"):
    if hallucination_md:
        h_rows: list[dict[str, str]] = []
        headers: list[str] = []
        for ln in hallucination_md.splitlines():
            s = ln.strip()
            if s.startswith("|") and s.endswith("|"):
                cells = [c.strip().replace("**", "").replace("`", "") for c in s.strip("|").split("|")]
                if not headers:
                    headers = cells
                elif all(set(c) <= {"-", ":"} for c in cells):
                    continue
                elif len(cells) == len(headers):
                    h_rows.append(dict(zip(headers, cells)))
        if h_rows:
            st.caption(
                "Observed extraction errors, schema failures, and fairness disparities across v1 → v3 and the 60-resume LIVE run."
            )
            st.dataframe(
                pd.DataFrame(h_rows),
                hide_index=True,
                alt="Hallucination and validation gate log showing observed cases, root causes, and applied fixes.",
            )
        else:
            st.markdown(hallucination_md)
    else:
        empty_state("No hallucination log found", "Expected 05_results/hallucination_log.md.")

if show_tech:
    with st.expander("Technical details · Audit summary sheet", expanded=True):
        st.dataframe(
            summary_df,
            hide_index=True,
            alt="Summary metrics sheet stored in 05_results/audit_table.xlsx.",
        )
