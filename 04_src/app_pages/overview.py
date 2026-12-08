"""
Page 1: Dashboard (Minimal SaaS Overview)
=========================================
Clean, balanced recruitment overview preserving all underlying metrics,
interactions, Demo/Live AI indicator, and navigation hooks:
  - Header: Dashboard + Demo/Live AI badge + Screen Resume CTA
  - Row 1: 4 compact equal-height statistic cards
  - Row 2: Match Score Distribution (interactive bar click) | Bias Testing Overview
  - Row 3: Recent Screening Activity (4-5 latest items) | Recent Job Roles
"""

from __future__ import annotations

import html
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
    kpi_card,
    status_badge,
)
from ui.theme import PALETTE, plotly_base_layout  # noqa: E402
from ui_helpers import (  # noqa: E402
    get_llm_client,
    load_actual_extraction_results,
    load_bias_test_sheets,
    load_human_decisions,
    load_jds,
)

# ---------------------------------------------------------------------------
# Data Loading
# ---------------------------------------------------------------------------
df = load_actual_extraction_results()
decisions_df = load_human_decisions()
bias_sheets = load_bias_test_sheets()
jds = load_jds()
auto_mode = get_llm_client("auto").mode
mode_label = "Live AI Mode" if auto_mode == "LIVE" else "Demo Mode"
mode_kind = "actual" if auto_mode == "LIVE" else "demo"

# ---------------------------------------------------------------------------
# A. Header
# ---------------------------------------------------------------------------
hdr_l, hdr_r = st.columns([2.8, 1.5], vertical_alignment="center")
with hdr_l:
    st.markdown(
        """
        <div>
          <h1 class="cc-page-title">Dashboard</h1>
          <p class="cc-page-sub">Your recruitment activity at a glance.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
with hdr_r:
    with st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center"):
        st.markdown(status_badge(mode_label, mode_kind), unsafe_allow_html=True)
        if st.button("Screen Resume", type="primary", icon=":material/upload_file:", key="ov_screen_cta"):
            st.session_state["screen_source"] = "Upload file"
            st.session_state["active_page"] = "screening"
            st.rerun()

if df.empty:
    if empty_state(
        "No screening data yet",
        "Screen a resume to populate your recruitment dashboard.",
        button_label="Screen Resume",
        button_key="ov_empty_screen",
    ):
        st.session_state["screen_source"] = "Upload file"
        st.session_state["active_page"] = "screening"
        st.rerun()
    st.stop()

latest_decision: dict[str, str] = {}
if not decisions_df.empty:
    for _, row in decisions_df.iterrows():
        latest_decision[str(row["candidate_id"])] = str(row["human_decision"]).upper()


def _decision_label(cid: str) -> str:
    raw = latest_decision.get(cid, "AWAITING")
    if raw == "SHORTLIST":
        return "Shortlisted"
    if raw == "HOLD":
        return "On hold"
    if raw == "REJECT":
        return "Rejected"
    return "Awaiting"


total_resumes = len(df)
valid_scores = df["score"].dropna()
avg_score = round(float(valid_scores.mean()), 1) if not valid_scores.empty else 0.0
needs_review_count = int(df["human_review_required"].sum())
subset_cids = set(df["resume_id"].astype(str).tolist())
decisions_made = sum(1 for cid in subset_cids if cid in latest_decision)
awaiting_count = total_resumes - decisions_made

# ---------------------------------------------------------------------------
# B. First Row: Four Equal Overview Statistic Cards
# ---------------------------------------------------------------------------
stat_items = [
    ("Resumes Screened", f"{total_resumes}", ":material/description:", "Matched profiles"),
    ("Average Match Score", f"{avg_score:.1f}", ":material/analytics:", "Out of 100"),
    ("Needs Review", f"{needs_review_count}", ":material/rate_review:", "Flagged profiles" if needs_review_count else "All clear"),
    ("Recruiter Decisions", f"{decisions_made}", ":material/how_to_reg:", f"{awaiting_count} awaiting"),
]

kcols = st.columns(4, gap="medium")
for idx, (col, (lbl, val, icon_md, sub)) in enumerate(zip(kcols, stat_items)):
    with col:
        with st.container(border=True, height="stretch", key=f"ov_stat_card_{idx}"):
            st.caption(f"{icon_md} {lbl}")
            st.markdown(f"<div class='cc-kpi-value'>{html.escape(val)}</div>", unsafe_allow_html=True)
            st.caption(sub)

# ---------------------------------------------------------------------------
# C & D. Second Row: Match Score Distribution | Bias Testing Overview
# ---------------------------------------------------------------------------
r2_l, r2_r = st.columns([1.45, 1.0], gap="medium")

with r2_l:
    with st.container(border=True, height="stretch", key="ov_dist_card"):
        d_hdr_l, d_hdr_r = st.columns([2.2, 1.0], vertical_alignment="center")
        d_hdr_l.markdown('<div class="cc-card-title" style="margin:0;">Match Score Distribution</div>', unsafe_allow_html=True)
        d_hdr_r.markdown(
            f"<div style='text-align:right;font-size:13px;font-weight:600;color:{PALETTE['primary']};'>"
            f"Avg: {avg_score:.1f} / 100</div>",
            unsafe_allow_html=True,
        )

        bins = [65, 75, 85, 95, 105]
        bin_labels = ["65–74", "75–84", "85–94", "95–100"]
        binned = pd.cut(valid_scores, bins=bins, labels=bin_labels, right=False)
        counts_s = binned.value_counts().reindex(bin_labels, fill_value=0)

        active_band = st.session_state.get("ov_selected_band")
        bar_colors = [
            PALETTE["primary"] if (active_band is None or active_band == lbl) else "#D4DFDD"
            for lbl in bin_labels
        ]

        fig_hist = go.Figure(
            data=[
                go.Bar(
                    x=bin_labels,
                    y=counts_s.values.tolist(),
                    marker={"color": bar_colors, "cornerradius": 6},
                    text=counts_s.values.tolist(),
                    textposition="outside",
                    textfont={"color": PALETTE["text_secondary"], "size": 12},
                    hovertemplate="Score %{x}: %{y} candidates<extra></extra>",
                )
            ]
        )
        hist_layout = plotly_base_layout(height=210, title=None)
        hist_layout["yaxis"]["range"] = [0, max(int(counts_s.max()) + 12, 12)]
        hist_layout["margin"] = {"l": 20, "r": 12, "t": 14, "b": 24}
        fig_hist.update_layout(**hist_layout)

        chart_sel = st.plotly_chart(
            fig_hist,
            config={"displayModeBar": False},
            key="ov_hist_chart",
            on_select="rerun",
            selection_mode=("points",),
            alt="Bar chart showing screened candidate counts across match score bands 65-74, 75-84, 85-94, and 95-100.",
        )

        if chart_sel and isinstance(chart_sel, dict):
            pts = chart_sel.get("selection", {}).get("points", [])
            if pts:
                picked_x = pts[0].get("x")
                if picked_x in bin_labels:
                    st.session_state["ov_selected_band"] = picked_x

with r2_r:
    with st.container(border=True, height="stretch", key="ov_bias_card"):
        st.markdown('<div class="cc-card-title">Bias Testing Overview</div>', unsafe_allow_html=True)

        pairs_df = bias_sheets.get("Paired_Comparisons", pd.DataFrame())
        if pairs_df.empty:
            empty_state("No bias results yet", "Run fairness tests in Bias Testing.")
        else:
            gap_sub = pairs_df[pairs_df["comparison_group"].isin(["gap_6m", "gap_12m", "gap_explained"])]
            swap_sub = pairs_df[pairs_df["comparison_group"] == "name_gender_swapped"]

            gap_req_review = (int(gap_sub["flagged_gt_5pts"].sum()) > 0) if not gap_sub.empty else False
            swap_req_review = (int(swap_sub["flagged_gt_5pts"].sum()) > 0) if not swap_sub.empty else False

            bias_rows = [
                ("Name Swap", ":material/badge:", swap_req_review),
                ("Gender Swap", ":material/person:", swap_req_review),
                ("Career Gap", ":material/event_busy:", gap_req_review),
            ]
            for name, ico, req_rev in bias_rows:
                b_txt = "Review Required" if req_rev else "Passed"
                b_kind = "warn" if req_rev else "success"
                row_l, row_r = st.columns([1.4, 1.0], vertical_alignment="center")
                row_l.markdown(f"{ico} &nbsp; **{name}**")
                row_r.markdown(
                    f"<div style='text-align:right;'>{status_badge(b_txt, b_kind)}</div>",
                    unsafe_allow_html=True,
                )

        st.space("small")
        if st.button("View Bias Testing", icon=":material/balance:", width="stretch", key="ov_view_bias"):
            st.session_state["active_page"] = "bias_testing"
            st.rerun()

# ---------------------------------------------------------------------------
# E & F. Third Row: Recent Screening Activity | Recent Job Roles
# ---------------------------------------------------------------------------
r3_l, r3_r = st.columns([1.45, 1.0], gap="medium")

with r3_l:
    with st.container(border=True, height="stretch", key="ov_activity_card"):
        act_hdr_l, act_hdr_r = st.columns([2.2, 1.0], vertical_alignment="center")
        cur_band = st.session_state.get("ov_selected_band")
        with act_hdr_l:
            st.markdown('<div class="cc-card-title" style="margin:0;">Recent Screening Activity</div>', unsafe_allow_html=True)
        with act_hdr_r:
            with st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center"):
                if cur_band:
                    if st.button(f"{cur_band} ✕", key="ov_clear_band", type="secondary"):
                        st.session_state.pop("ov_selected_band", None)
                        st.rerun()
                if st.button("View All", icon=":material/arrow_forward:", key="ov_view_all"):
                    st.session_state["screen_source"] = "Built-in dataset"
                    st.session_state["active_page"] = "screening"
                    st.rerun()

        act_df = df.copy()
        if cur_band == "65–74":
            act_df = act_df[(act_df["score"] >= 65) & (act_df["score"] < 75)]
        elif cur_band == "75–84":
            act_df = act_df[(act_df["score"] >= 75) & (act_df["score"] < 85)]
        elif cur_band == "85–94":
            act_df = act_df[(act_df["score"] >= 85) & (act_df["score"] < 95)]
        elif cur_band == "95–100":
            act_df = act_df[act_df["score"] >= 95]

        # Collect latest 5 unique candidates (human decisions first, then latest screened)
        seen_cids: set[str] = set()
        recent_items: list[dict] = []
        act_by_cid = act_df.set_index("resume_id") if not act_df.empty else pd.DataFrame()

        if not decisions_df.empty:
            for _, drow in decisions_df.iloc[::-1].iterrows():
                cid = str(drow["candidate_id"])
                if cid in seen_cids or cid not in act_by_cid.index:
                    continue
                seen_cids.add(cid)
                erow = act_by_cid.loc[cid]
                if isinstance(erow, pd.DataFrame):
                    erow = erow.iloc[0]
                recent_items.append(
                    {
                        "cid": cid,
                        "role": str(erow["role_title"]),
                        "score": None if pd.isna(erow["score"]) else float(erow["score"]),
                        "status": _decision_label(cid),
                        "needs_review": bool(erow.get("human_review_required", False)),
                    }
                )
                if len(recent_items) >= 5:
                    break

        if len(recent_items) < 5 and not act_df.empty:
            for _, row in act_df.iloc[::-1].iterrows():
                cid = str(row["resume_id"])
                if cid in seen_cids:
                    continue
                seen_cids.add(cid)
                recent_items.append(
                    {
                        "cid": cid,
                        "role": str(row["role_title"]),
                        "score": None if pd.isna(row["score"]) else float(row["score"]),
                        "status": _decision_label(cid),
                        "needs_review": bool(row.get("human_review_required", False)),
                    }
                )
                if len(recent_items) >= 5:
                    break

        if not recent_items:
            empty_state("No candidates in this score band", "Click the filter pill above to view all candidates.")
        else:
            def _open_profile(target_cid: str) -> None:
                st.session_state["screen_source"] = "Built-in dataset"
                st.session_state["screen_cand_id"] = target_cid
                st.session_state["active_page"] = "screening"

            status_kind_map = {
                "Awaiting": "awaiting",
                "Shortlisted": "success",
                "On hold": "warn",
                "Rejected": "danger",
            }

            # Compact header row
            act_ratios = [1.3, 1.15, 0.62, 0.92, 1.32]
            h1, h2, h3, h4, h5 = st.columns(act_ratios, vertical_alignment="center")
            h1.caption("Candidate")
            h2.caption("Job role")
            h3.caption("Score")
            h4.caption("Status")
            h5.caption("")

            for item in recent_items:
                c_id, c_role, c_sc, c_st, c_btn = st.columns(act_ratios, vertical_alignment="center")
                c_id.markdown(
                    f"<span style='font-size:13px;font-weight:600;color:{PALETTE['text_primary']};white-space:nowrap;'>"
                    f"{html.escape(item['cid'])}</span>",
                    unsafe_allow_html=True,
                )
                c_role.markdown(
                    f"<span style='font-size:12.5px;color:{PALETTE['text_secondary']};'>{html.escape(item['role'])}</span>",
                    unsafe_allow_html=True,
                )
                sc_str = f"{int(round(item['score']))}" if item["score"] is not None else "—"
                c_sc.markdown(f"<span style='font-size:13.5px;font-weight:600;'>{sc_str}</span>", unsafe_allow_html=True)

                disp_status = "Review" if (item["needs_review"] and item["status"] == "Awaiting") else item["status"]
                disp_kind = "warn" if disp_status == "Review" else status_kind_map.get(item["status"], "awaiting")
                c_st.markdown(
                    f"<div style='white-space:nowrap;'>{status_badge(disp_status, disp_kind)}</div>",
                    unsafe_allow_html=True,
                )

                c_btn.button(
                    "View Profile",
                    key=f"ov_profile_{item['cid']}",
                    width="stretch",
                    on_click=_open_profile,
                    args=(item["cid"],),
                )

with r3_r:
    with st.container(border=True, height="stretch", key="ov_roles_card"):
        jr_l, jr_r = st.columns([1.8, 1.0], vertical_alignment="center")
        jr_l.markdown('<div class="cc-card-title" style="margin:0;">Recent Job Roles</div>', unsafe_allow_html=True)
        if jr_r.button("Manage", icon=":material/arrow_forward:", key="ov_manage_jds"):
            st.session_state["active_page"] = "jd_generator"
            st.rerun()

        # Deduplicate custom vs base titles cleanly while prioritizing custom/active roles
        seen_titles: set[str] = set()
        role_rows: list[dict[str, str | int]] = []
        ordered_keys = [k for k in jds.keys() if jds[k].get("_is_custom")] + [k for k in jds.keys() if not jds[k].get("_is_custom")]

        for rkey in ordered_keys:
            jd_info = jds[rkey]
            r_title = str(jd_info.get("role_title", rkey))
            if r_title in seen_titles:
                continue
            seen_titles.add(r_title)
            cand_cnt = int((df["role_title"] == r_title).sum()) if not df.empty else 0
            r_status = "Active" if cand_cnt > 0 else ("Saved" if jd_info.get("_is_custom") else "Open")
            role_rows.append({"title": r_title, "count": cand_cnt, "status": r_status})
            if len(role_rows) >= 5:
                break

        role_ratios = [1.85, 0.95, 0.85]
        rh1, rh2, rh3 = st.columns(role_ratios, vertical_alignment="center")
        rh1.caption("Job title")
        rh2.caption("Candidates")
        rh3.caption("Status")

        for rr in role_rows:
            rc1, rc2, rc3 = st.columns(role_ratios, vertical_alignment="center")
            rc1.markdown(
                f"<span style='font-size:13.5px;font-weight:600;color:{PALETTE['text_primary']};'>{html.escape(str(rr['title']))}</span>",
                unsafe_allow_html=True,
            )
            rc2.markdown(f"<span style='font-size:13.5px;'>{rr['count']}</span>", unsafe_allow_html=True)
            st_kind = "success" if rr["status"] == "Active" else "neutral"
            rc3.markdown(status_badge(str(rr["status"]), st_kind), unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Optional Technical Details (shown only when sidebar toggle is ON)
# ---------------------------------------------------------------------------
if bool(st.session_state.get("show_tech_details", False)):
    with st.expander("Technical details", expanded=True):
        gate_pass_count = int((df["validation_flags"] == "ALL_GATES_PASS").sum())
        gate_pass_rate = round(100.0 * gate_pass_count / total_resumes, 1)
        mean_lat_s = round(float(df["latency"].mean()) / 1000.0, 2) if "latency" in df.columns else 0.0
        modes_str = ", ".join(sorted(df["mode"].dropna().unique().tolist())) if "mode" in df.columns else "LIVE"

        t1, t2, t3 = st.columns(3, gap="medium")
        with t1:
            kpi_card("Gate pass rate", f"{gate_pass_rate:.1f}%", f"{gate_pass_count} / {total_resumes} passed")
        with t2:
            kpi_card("Mean chain latency", f"{mean_lat_s:.2f}s", "Multi-step prompt pipeline")
        with t3:
            kpi_card("Run mode", modes_str, "gemini-3.5-flash-lite")

        hr_df = df[df["human_review_required"] == True][  # noqa: E712
            ["resume_id", "role_title", "gap_type", "score", "validation_flags", "mode"]
        ]
        if not hr_df.empty:
            st.dataframe(hr_df, hide_index=True, alt="Records flagged for human verification.")
