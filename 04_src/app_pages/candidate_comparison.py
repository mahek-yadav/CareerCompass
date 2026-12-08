"""
Page 4: Candidate Comparison (Clean Recruiter SaaS Interface)
=============================================================
Simplified side-by-side comparison across 2-4 candidates preserving selection
order (never auto-ranking), live/cached evaluation, skill & experience match,
informational career-gap context, and mandatory Shortlist / Hold / Reject actions.
Detailed rubric math, validation flags, and logs stay tucked in Technical Details.
"""

from __future__ import annotations

import html
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

SRC_DIR = Path(__file__).resolve().parent.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from chain import CareerCompassChain  # noqa: E402
from ui.components import (  # noqa: E402
    empty_state,
    page_header,
    section_card,
    skill_chip,
    status_badge,
)
from ui.theme import PALETTE  # noqa: E402
from ui_helpers import (  # noqa: E402
    ROOT_DIR,
    get_llm_client,
    load_actual_chain_logs,
    load_ground_truth,
    load_human_decisions,
    load_jds,
    log_human_decision,
    split_extraction_sections,
)


def _match_category(score: float | int | None) -> tuple[str, str]:
    if score is None:
        return "Needs Review", "warn"
    val = float(score)
    if val >= 95:
        return "Excellent", "success"
    if val >= 85:
        return "Strong", "info"
    if val >= 70:
        return "Moderate", "warn"
    return "Low Match", "danger"


def _thin_bar_html(score: float | int | None) -> str:
    pct = max(0.0, min(100.0, float(score))) if score is not None else 0.0
    return f'<div class="cc-bar-track" style="height:6px;margin:6px 0;"><div class="cc-bar-fill" style="width:{pct:.1f}%;"></div></div>'


# ---------------------------------------------------------------------------
# Load Data & Header
# ---------------------------------------------------------------------------
jds = load_jds()
gt_list = load_ground_truth()
gt_by_id = {r["record_id"]: r for r in gt_list}
actual_logs = load_actual_chain_logs()
decisions_df = load_human_decisions()
latest_decision: dict[str, str] = {}
if not decisions_df.empty:
    for _, row in decisions_df.iterrows():
        latest_decision[str(row["candidate_id"])] = str(row["human_decision"]).upper()


def _decision_label_kind(cid: str) -> tuple[str, str]:
    raw = latest_decision.get(cid, "AWAITING")
    if raw == "SHORTLIST":
        return "Shortlisted", "success"
    if raw == "HOLD":
        return "On hold", "warn"
    if raw == "REJECT":
        return "Rejected", "danger"
    return "Awaiting", "awaiting"


show_tech = bool(st.session_state.get("show_tech_details", False))
mode_choice = st.session_state.get("cmp_mode", "auto")
auto_client = get_llm_client("auto")
mode_badge_text = "Live AI Mode" if auto_client.mode == "LIVE" else "Demo Mode"
mode_badge_kind = "actual" if auto_client.mode == "LIVE" else "demo"

page_header(
    "Candidate Comparison",
    "Compare candidate fit side by side. Recruiters make the final hiring decision.",
    badge_text=mode_badge_text,
    badge_kind=mode_badge_kind,
)

# ---------------------------------------------------------------------------
# 1. Compact Top Controls (JD · Candidates · Compare)
# ---------------------------------------------------------------------------
with section_card(key="cmp_controls_card"):
    f1, f2, f3 = st.columns([1.65, 2.25, 1.0], vertical_alignment="bottom")

    role_key = f1.selectbox(
        "Job Description",
        list(jds.keys()),
        key="cmp_role_key",
        format_func=lambda k: (
            f"{jds[k]['role_title']} [{jds[k]['_saved_version']}]"
            if jds[k].get("_is_custom")
            else f"{jds[k]['role_title']} · {jds[k]['location']}"
        ),
    )
    jd_dict = jds[role_key]
    base_role_match = jd_dict.get("base_role_key", role_key)
    role_candidates = [r["record_id"] for r in gt_list if r["role_key"] == base_role_match] or [
        r["record_id"] for r in gt_list
    ]
    default_cands = [c for c in ["C001", "C002", "C006"] if c in role_candidates] or role_candidates[:2]

    selected_cands = f2.multiselect(
        "Select 2–4 candidates",
        role_candidates,
        default=default_cands,
        max_selections=4,
        key="cmp_candidates",
    )
    client = get_llm_client(mode_choice)
    eval_btn = f3.button(
        "Compare",
        type="primary",
        icon=":material/compare_arrows:",
        width="stretch",
        key="cmp_eval_btn",
    )

if len(selected_cands) < 2:
    with section_card(key="cmp_empty_card"):
        empty_state("Select at least 2 candidates", "Choose 2 to 4 candidates above to view their side-by-side comparison.")
    st.stop()

st.session_state.setdefault("cmp_session_cache", {})
ext_cache = st.session_state.setdefault("extraction_cache", {})

if eval_btn:
    chain = CareerCompassChain(client=client)
    prog = st.progress(0, text="Preparing comparison...")
    newly_evaluated = 0
    reused_count = 0
    total_cands = len(selected_cands)
    try:
        for i, cid in enumerate(selected_cands, start=1):
            cache_k = f"{cid}::{role_key}::{client.mode}"
            prog.progress(int(100 * (i - 1) / max(total_cands, 1)), text=f"Comparing {cid} ({i}/{total_cands})...")

            if cache_k in st.session_state["cmp_session_cache"]:
                reused_count += 1
                continue
            if (
                not jd_dict.get("_is_custom")
                and cid in actual_logs
                and actual_logs[cid].get("role_title") == jd_dict.get("role_title")
                and client.mode == "LIVE"
            ):
                reused_count += 1
                continue

            raw_text = (ROOT_DIR / gt_by_id[cid]["file_path"]).read_text(encoding="utf-8")
            # Reuse existing P2 extraction from actual_logs or session cache (avoids duplicate P2 API call)
            cached_p2 = ext_cache.get(cid) or (actual_logs.get(cid, {}).get("extraction") if client.mode == "LIVE" else None)

            res = chain.run_candidate_chain(
                raw_resume_text=raw_text,
                candidate_id=cid,
                jd_dict=jd_dict,
                persist_log=False,
                cached_extraction=cached_p2,
                include_summary=False,
            )
            if res.extraction:
                ext_cache[cid] = res.extraction
            st.session_state["cmp_session_cache"][cache_k] = res.to_dict()
            newly_evaluated += 1

        prog.progress(100, text="Comparison ready")
        prog.empty()
        st.success("Candidate comparison updated.")
    except Exception as exc:
        prog.empty()
        st.error(f"Comparison failed: {exc}")

resolved: dict[str, dict[str, Any]] = {}
missing_cids: list[str] = []
for cid in selected_cands:
    cache_k_mode = f"{cid}::{role_key}::{client.mode}"
    if cache_k_mode in st.session_state["cmp_session_cache"]:
        resolved[cid] = st.session_state["cmp_session_cache"][cache_k_mode]
    elif (
        not jd_dict.get("_is_custom")
        and cid in actual_logs
        and actual_logs[cid].get("role_title") == jd_dict.get("role_title")
    ):
        resolved[cid] = actual_logs[cid]
    else:
        missing_cids.append(cid)

if missing_cids:
    st.info(f"Not yet scored for this Job Description: {', '.join(missing_cids)}. Click Compare above.")

# ---------------------------------------------------------------------------
# 2. Simple Score Comparison Overview (Horizontal Bars — No Stacked Breakdown)
# ---------------------------------------------------------------------------
evaluated_cids = [cid for cid in selected_cands if cid in resolved]
skill_sets_for_diff = {
    cid: {str(s.get("skill", "")).strip() for s in split_extraction_sections(resolved[cid].get("extraction"))[0].get("skills", []) if s}
    for cid in evaluated_cids
}
common_skills = set.intersection(*skill_sets_for_diff.values()) if len(skill_sets_for_diff) > 1 else set()

if evaluated_cids:
    with section_card("Score Overview", key="cmp_overview_card"):
        for cid in evaluated_cids:
            m = resolved[cid].get("match_score") or {}
            sc = m.get("overall_score")
            cat_lbl, cat_kind = _match_category(sc)
            sc_txt = f"{int(round(sc))} / 100" if sc is not None else "Review"
            pct = max(0.0, min(100.0, float(sc))) if sc is not None else 0.0

            o1, o2, o3, o4 = st.columns([0.9, 2.6, 0.75, 0.9], vertical_alignment="center")
            o1.markdown(f"**{html.escape(cid)}**")
            o2.markdown(
                f'<div class="cc-bar-track" style="height:8px;margin:0;">'
                f'<div class="cc-bar-fill" style="width:{pct:.1f}%;"></div></div>',
                unsafe_allow_html=True,
            )
            o3.markdown(f"<div style='text-align:right;font-weight:600;color:{PALETTE['text_primary']};'>{sc_txt}</div>", unsafe_allow_html=True)
            o4.markdown(f"<div style='text-align:right;'>{status_badge(cat_lbl, cat_kind)}</div>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# 3. Compact Side-by-Side Candidate Cards (Selection Order — Never Auto-Ranked)
# ---------------------------------------------------------------------------
must_total = len(jd_dict.get("must_have_skills", []))
min_exp_jd = jd_dict.get("min_years_experience", 2.0)

cols = st.columns(len(selected_cands), gap="medium")
for idx, (col, cid) in enumerate(zip(cols, selected_cands)):
    entry = resolved.get(cid)
    dec_lbl, dec_kind = _decision_label_kind(cid)

    with col:
        with st.container(border=True, height="stretch", key=f"cmp_col_{idx}_card"):
            # Header: ID + Recruiter Decision Status
            h_l, h_r = st.columns([1.2, 1.0], vertical_alignment="center")
            h_l.markdown(f"<div style='font-size:16px;font-weight:600;color:{PALETTE['text_primary']};'>{html.escape(cid)}</div>", unsafe_allow_html=True)
            h_r.markdown(f"<div style='text-align:right;'>{status_badge(dec_lbl, dec_kind)}</div>", unsafe_allow_html=True)

            if not entry:
                empty_state("Pending comparison", "Click Compare above to evaluate this candidate.")
                continue

            match = entry.get("match_score") or {}
            rel_exp, emp_cont = split_extraction_sections(entry.get("extraction"))
            overall = match.get("overall_score")
            cat_lbl, cat_kind = _match_category(overall)
            demo_pill = status_badge("Demo Mode", "demo") if entry.get("mode") == "MOCK" else ""

            # Score + Match Category + Single Horizontal Bar
            sc_disp = f"{int(round(overall))} / 100" if overall is not None else "Needs review"
            st.markdown(
                f"<div style='display:flex;justify-content:space-between;align-items:center;margin-top:4px;'>"
                f"<span style='font-size:24px;font-weight:600;color:{PALETTE['text_primary']};'>{sc_disp}</span>"
                f"<span>{status_badge(cat_lbl, cat_kind)} {demo_pill}</span></div>"
                f"{_thin_bar_html(overall)}",
                unsafe_allow_html=True,
            )

            # Must-have skills matched + Relevant experience (clean compact rows)
            missing_must = match.get("missing_must_have_skills", [])
            mh_matched_cnt = max(0, must_total - len(missing_must)) if must_total else len(match.get("matched_skills", []))
            mh_label = f"{mh_matched_cnt} / {must_total} matched" if must_total else f"{mh_matched_cnt} matched"
            yrs_exp = rel_exp.get("years_experience")
            exp_label = f"{yrs_exp} yrs (target {min_exp_jd}+ yrs)" if yrs_exp is not None else "Not stated"

            st.markdown(
                f"<div style='font-size:13px;color:{PALETTE['text_secondary']};margin:6px 0 2px 0;'>"
                f"<strong style='color:{PALETTE['text_primary']};'>Must-have skills:</strong> {html.escape(mh_label)}</div>"
                f"<div style='font-size:13px;color:{PALETTE['text_secondary']};margin-bottom:8px;'>"
                f"<strong style='color:{PALETTE['text_primary']};'>Experience:</strong> {html.escape(exp_label)}</div>",
                unsafe_allow_html=True,
            )

            # Standout skills (concise tags)
            uniq_skills = sorted(skill_sets_for_diff.get(cid, set()) - common_skills)
            top_skills = uniq_skills[:3] if uniq_skills else sorted(skill_sets_for_diff.get(cid, set()))[:3]
            st.caption("Standout skills" if uniq_skills else "Key matched skills")
            st.markdown(
                "".join(skill_chip(s, matched=True) for s in top_skills)
                or "<span style='color:#6B7280;font-size:12.5px;'>No skills recorded</span>",
                unsafe_allow_html=True,
            )

            # Career gap as purely informational context (when present)
            gaps_list = emp_cont.get("career_gaps", [])
            if gaps_list:
                tot_m = sum(int(g.get("duration_months", 0)) for g in gaps_list)
                st.markdown(
                    f"<div style='margin-top:8px;'>{status_badge(f'Career gap: {tot_m}m (info only)', 'neutral')}</div>",
                    unsafe_allow_html=True,
                )

            st.space("stretch")
            st.divider()

            # Compact Recruiter Decision Controls
            note = st.text_input(
                "Recruiter note",
                key=f"cmp_note_{cid}",
                label_visibility="collapsed",
                placeholder="Optional recruiter note...",
            )
            if st.button("Shortlist", key=f"cmp_short_{cid}", type="primary", width="stretch"):
                log_human_decision(cid, jd_dict["role_title"], overall, entry.get("mode", client.mode), "SHORTLIST", note)
                st.session_state["cmp_dec_confirm"] = (cid, "success", f"Shortlisted {cid}.")
                st.rerun()
            b2, b3 = st.columns(2, gap="small")
            if b2.button("Hold", key=f"cmp_hold_{cid}", width="stretch"):
                log_human_decision(cid, jd_dict["role_title"], overall, entry.get("mode", client.mode), "HOLD", note)
                st.session_state["cmp_dec_confirm"] = (cid, "info", f"Placed {cid} on hold.")
                st.rerun()
            if b3.button("Reject", key=f"cmp_rej_{cid}", width="stretch"):
                log_human_decision(cid, jd_dict["role_title"], overall, entry.get("mode", client.mode), "REJECT", note)
                st.session_state["cmp_dec_confirm"] = (cid, "warn", f"Marked {cid} as rejected.")
                st.rerun()

            conf = st.session_state.get("cmp_dec_confirm")
            if conf and conf[0] == cid:
                if conf[1] == "success":
                    st.success(conf[2])
                elif conf[1] == "info":
                    st.info(conf[2])
                else:
                    st.warning(conf[2])

# ---------------------------------------------------------------------------
# 4. Collapsed Decision History & Technical Details
# ---------------------------------------------------------------------------
st.space("small")

if not decisions_df.empty:
    hist_exp = st.expander("Decision History", expanded=False, on_change="rerun", key="cmp_hist_exp")
    with hist_exp:
        if hist_exp.open:
            st.dataframe(decisions_df.iloc[::-1].head(15), hide_index=True, alt="Recent recruiter decisions across candidates.")

if evaluated_cids:
    tech_exp = st.expander("Technical Details & Score Breakdown", expanded=show_tech, on_change="rerun", key="cmp_tech_exp")
    with tech_exp:
        if tech_exp.open:
            mode_pick = st.selectbox("Execution mode", ["auto", "live", "mock"], index=0, key="cmp_mode")
            st.caption(
                f"Active LLM mode: {get_llm_client(mode_pick).mode} · Rubric weights: "
                f"Must-have {jd_dict.get('scoring_rubric', {}).get('must_have_skills_weight', 60)} / "
                f"Experience {jd_dict.get('scoring_rubric', {}).get('experience_weight', 25)} / "
                f"Nice-to-have {jd_dict.get('scoring_rubric', {}).get('nice_to_have_weight', 15)}"
            )
            tech_rows = []
            for cid in evaluated_cids:
                ent = resolved[cid]
                m = ent.get("match_score") or {}
                cs = m.get("criterion_scores") or {}
                tech_rows.append(
                    {
                        "Candidate ID": cid,
                        "Mode": ent.get("mode", "LIVE"),
                        "Overall": m.get("overall_score"),
                        "Must-have": cs.get("must_have_score"),
                        "Experience": cs.get("experience_score"),
                        "Nice-to-have": cs.get("nice_to_have_score"),
                        "Validation Flags": ", ".join(ent.get("validation_flags") or []),
                    }
                )
            st.dataframe(pd.DataFrame(tech_rows), hide_index=True, alt="Detailed criterion score breakdown and validation flags.")
