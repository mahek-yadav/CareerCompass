"""
Module 10: Responsible AI Review (Calm Light Minimal Design)
=============================================================
Reviews Bias, Privacy (DPDP Act 2023), Copyright & IP, Transparency, and
Human Oversight (justifying Human-in-the-Loop) with an interactive persisted
checklist and a dynamically computed GO / CONDITIONAL GO / NO-GO verdict.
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
    load_rai_checklist,
    save_rai_checklist,
)

page_header("Responsible AI review", subtitle=None, badge_text="DPDP 2023 & HITL", badge_kind="info")

rai_df = load_rai_checklist()
show_tech = bool(st.session_state.get("show_tech_details", False))

# Compute recommendation cleanly from current checklist state
crit_df = rai_df[rai_df["critical"] == True]  # noqa: E712
opt_df = rai_df[rai_df["critical"] == False]  # noqa: E712

crit_passed = int(crit_df["checked"].sum())
crit_total = len(crit_df)
opt_passed = int(opt_df["checked"].sum())
opt_total = len(opt_df)
total_passed = int(rai_df["checked"].sum())
total_items = len(rai_df)

if crit_passed < crit_total:
    verdict_text = "NO-GO"
    verdict_kind = "danger"
    verdict_note = (
        f"{crit_total - crit_passed} critical safeguard(s) unchecked. "
        "Resolve all mandatory Bias, DPDP Privacy, Grounding, and HITL controls before pilot deployment."
    )
elif opt_passed < opt_total:
    verdict_text = "GO WITH CONDITIONS (CONDITIONAL GO)"
    verdict_kind = "warn"
    verdict_note = (
        f"All {crit_total}/{crit_total} technical safeguards pass; {opt_total - opt_passed} operational/governance "
        "condition(s) remain pending before real-applicant production rollout."
    )
else:
    verdict_text = "GO (APPROVED FOR SUPERVISED PILOT)"
    verdict_kind = "success"
    verdict_note = f"All {total_items}/{total_items} technical, legal, and governance controls verified."

# 4 Equal KPI Cards
render_kpi_grid(
    [
        {"label": "Gap bias (>5 pts)", "value": "0 / 29", "sublabel": "Controlled & verified"},
        {"label": "Pre-LLM PII stripping", "value": "100%", "sublabel": "DPDP data minimisation"},
        {"label": "Human decision control", "value": "100% HITL", "sublabel": "Zero autonomous rejections"},
        {"label": "Checklist verified", "value": f"{total_passed} / {total_items}", "sublabel": f"{crit_passed}/{crit_total} critical passed"},
    ]
)

# Computed Recommendation Card
with section_card("Computed deployment recommendation", key="rai_verdict_card"):
    st.markdown(status_badge(verdict_text, verdict_kind), unsafe_allow_html=True)
    st.write(verdict_note)
    unchecked = rai_df[rai_df["checked"] == False]  # noqa: E712
    if not unchecked.empty:
        st.markdown("**Active conditions required before production roll-out:**")
        for _, urow in unchecked.iterrows():
            st.markdown(f"- **{urow['item_id']} ({urow['pillar']}):** {urow['control']}")

# Interactive 5-Pillar Checklist Card
with section_card("Interactive 5-pillar checklist", key="rai_checklist_card"):
    st.caption("Toggle controls below and save to update the computed GO / CONDITIONAL GO / NO-GO verdict.")
    from typing import Any
    updated_states: list[tuple[Any, bool]] = []
    for pillar, grp in rai_df.groupby("pillar", sort=False):
        st.markdown(f"**{pillar}**")
        for idx, row in grp.iterrows():
            tag = "Critical" if bool(row["critical"]) else "Condition"
            checked_val = st.checkbox(
                f"{row['item_id']} · {row['control']} ({tag})",
                value=bool(row["checked"]),
                key=f"rai_chk_{row['item_id']}",
                help=str(row["evidence"]),
            )
            updated_states.append((idx, checked_val))

    # Map back in row order
    state_map = dict(updated_states)
    with st.container(horizontal=True, vertical_alignment="center"):
        if st.button("Save checklist state", type="primary", icon=":material/save:", key="rai_save_btn"):
            new_df = rai_df.copy()
            for r_idx, val in state_map.items():
                new_df.loc[r_idx, "checked"] = bool(val)
            save_rai_checklist(new_df)
            st.success("Saved checklist state to 05_results/responsible_ai_checklist.csv.")
            st.rerun()

# Human Oversight & DPDP Justification Card
with section_card("Human oversight choice & DPDP Act 2023 alignment", key="rai_hitl_card"):
    oversight_rows = [
        {
            "Oversight model": "Human-out-of-the-loop",
            "Mechanism": "AI screens and auto-rejects candidates silently",
            "CareerCompass decision": "Rejected — High bias & DPDP transparency risk",
        },
        {
            "Oversight model": "Human-on-the-loop",
            "Mechanism": "AI decides; human only samples occasional audits",
            "CareerCompass decision": "Insufficient — Automation bias risk on career gaps",
        },
        {
            "Oversight model": "Human-in-the-Loop (HITL)",
            "Mechanism": "AI emits advisory score + verbatim evidence + <=120w neutral brief; human signs off",
            "CareerCompass decision": "Selected — Enforced in workflow, Gate 4, & decision logs",
        },
    ]
    st.dataframe(
        pd.DataFrame(oversight_rows),
        hide_index=True,
        alt="Comparison of human oversight models justifying Human-in-the-Loop.",
    )
    st.markdown(
        "- **India DPDP Act 2023 readiness:** Synthetic-only prototyping verified (`116` synthetic CVs); pre-LLM "
        "`anonymise_resume()` enforces data minimisation (Sec. 6); real applicant deployment requires explicit candidate "
        "notice/consent (Sec. 5–6), zero-retention enterprise inference (`asia-south1`), and erasure support (Sec. 12)."
    )

if show_tech:
    with st.expander("Technical details · Full Responsible AI checklist table", expanded=True):
        st.dataframe(
            rai_df,
            hide_index=True,
            alt="Full Responsible AI checklist table with evidence notes.",
        )
