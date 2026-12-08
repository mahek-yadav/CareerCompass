"""
Page 3: Resume Screening (Clean Recruiter SaaS Interface)
=========================================================
Simplified, high-clarity screening workspace preserving all existing screening,
PDF/DOCX/TXT upload, synthetic dataset filtering, scoring, skill extraction,
validation gates, anonymisation preview, and recruiter decision logging:
  1. Compact top bar: Resume Screening + JD + Dataset/Upload + Screen Resume CTA.
  2. Compact candidate selector table (ID · Score · Status) or file uploader.
  3. Main focus hero card: circular match score ring, fit badge, skill & exp bars.
  4. Compact 3-group Skill Fit card (Matched / Partial / Missing + View all skills).
  5. Compact Recruiter Decision card (Shortlist / Hold / Reject + brief note).
  6. Dataset browser, decision history, quotes/brief, anonymised text, and gates
     tucked inside collapsed sections at the bottom.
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

from chain import ChainRunResult, CareerCompassChain  # noqa: E402
from ui.components import (  # noqa: E402
    categorize_skill,
    empty_state,
    page_header,
    render_gate_stepper,
    render_skill_status_pill,
    section_card,
    skill_chip,
    status_badge,
)
from ui.theme import PALETTE  # noqa: E402
from ui_helpers import (  # noqa: E402
    ROOT_DIR,
    anonymise_uploaded_resume,
    get_llm_client,
    load_actual_chain_logs,
    load_actual_extraction_results,
    load_ground_truth,
    load_human_decisions,
    load_jds,
    log_human_decision,
    parse_uploaded_resume_bytes,
    split_extraction_sections,
)
from validators import anonymise_resume  # noqa: E402


def _circular_score_svg(score: float | int | None, size: int = 148) -> str:
    """Render a crisp full-circle match score indicator in the existing teal/sage/gold/red palette."""
    r = 54
    cx, cy = 70, 70
    circ = 2.0 * 3.14159265 * r
    if score is None:
        stroke = PALETTE["warning"]
        dash = 0.0
        val_txt = "Review"
        sub_txt = "Needs check"
        font_sz = 20
    else:
        num = max(0.0, min(100.0, float(score)))
        dash = circ * (num / 100.0)
        if num >= 85:
            stroke = PALETTE["primary"]
        elif num >= 70:
            stroke = PALETTE["success"]
        else:
            stroke = PALETTE["warning"]
        val_txt = f"{int(round(num))}%"
        sub_txt = "Match score"
        font_sz = 30

    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 140 140" role="img" aria-label="Candidate match score {val_txt}">'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#ECEAE4" stroke-width="10"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{stroke}" stroke-width="10" '
        f'stroke-dasharray="{dash:.1f} {circ:.1f}" stroke-linecap="round" transform="rotate(-90 {cx} {cy})"/>'
        f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" fill="{PALETTE["text_primary"]}" '
        f'font-size="{font_sz}" font-weight="700">{val_txt}</text>'
        f'<text x="{cx}" y="{cy + 24}" text-anchor="middle" fill="{PALETTE["text_secondary"]}" '
        f'font-size="11.5" font-weight="500">{sub_txt}</text>'
        f'</svg>'
    )


def _progress_row_html(label: str, right_text: str, ratio: float, fill_color: str) -> str:
    pct = max(0.0, min(100.0, ratio * 100.0))
    return (
        f'<div style="margin-bottom:12px;">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;font-size:13px;margin-bottom:5px;">'
        f'<span style="color:{PALETTE["text_secondary"]};font-weight:500;">{html.escape(label)}</span>'
        f'<span style="color:{PALETTE["text_primary"]};font-weight:600;">{html.escape(right_text)}</span>'
        f'</div>'
        f'<div class="cc-bar-track" style="height:7px;margin:0;">'
        f'<div style="width:{pct:.1f}%;height:100%;border-radius:999px;background:{fill_color};"></div>'
        f'</div></div>'
    )


# ---------------------------------------------------------------------------
# Load Data & Session Defaults
# ---------------------------------------------------------------------------
jds = load_jds()
gt_list = load_ground_truth()
gt_by_id = {r["record_id"]: r for r in gt_list}
actual_logs = load_actual_chain_logs()
actual_df = load_actual_extraction_results()
score_by_id = (
    dict(zip(actual_df["resume_id"].astype(str), actual_df["score"]))
    if not actual_df.empty
    else {}
)
decisions_df = load_human_decisions()
latest_decision: dict[str, str] = {}
if not decisions_df.empty:
    for _, drow in decisions_df.iterrows():
        latest_decision[str(drow["candidate_id"])] = str(drow["human_decision"]).upper()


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
auto_mode = get_llm_client("auto").mode
mode_pill_text = "Live AI Mode" if auto_mode == "LIVE" else "Demo Mode"
mode_pill_kind = "actual" if auto_mode == "LIVE" else "demo"

# Normalize external redirects (e.g., from Dashboard buttons) cleanly without widget conflicts
src_val = st.session_state.get("screen_source", "Dataset")
if src_val in ("Built-in dataset", "Dataset"):
    st.session_state["screen_source"] = "Dataset"
elif src_val in ("Upload file", "Upload Resume"):
    st.session_state["screen_source"] = "Upload Resume"
else:
    st.session_state["screen_source"] = "Dataset"

# ---------------------------------------------------------------------------
# 1. Header & Compact Top Control Bar
# ---------------------------------------------------------------------------
page_header(
    "Resume Screening",
    "Review candidate fit and make informed hiring decisions.",
    badge_text=mode_pill_text,
    badge_kind=mode_pill_kind,
)

with section_card(key="scr_controls_card"):
    if show_tech:
        c1, c2, c3, c4 = st.columns([1.8, 1.35, 0.85, 1.1], vertical_alignment="bottom")
        mode_choice = c3.selectbox("Mode", ["auto", "live", "mock"], index=0, key="screen_mode")
    else:
        c1, c2, c4 = st.columns([1.9, 1.4, 1.1], vertical_alignment="bottom")
        mode_choice = st.session_state.get("screen_mode", "auto")

    role_key = c1.selectbox(
        "Job Description",
        list(jds.keys()),
        key="screen_role_key",
        format_func=lambda k: (
            f"{jds[k]['role_title']} [{jds[k]['_saved_version']}]"
            if jds[k].get("_is_custom")
            else f"{jds[k]['role_title']} · {jds[k]['location']}"
        ),
    )
    jd_dict = jds[role_key]

    input_source = c2.segmented_control(
        "Resume source",
        ["Dataset", "Upload Resume"],
        required=True,
        key="screen_source",
    )
    client = get_llm_client(mode_choice)
    run_btn = c4.button(
        "Screen Resume",
        type="primary",
        icon=":material/play_arrow:",
        width="stretch",
        key="screen_run_btn",
    )

# ---------------------------------------------------------------------------
# 2. Candidate Selection (Left) & Candidate Overview + Fit + Decisions (Right)
# ---------------------------------------------------------------------------
base_role_match = jd_dict.get("base_role_key", role_key)
matching_records = [r for r in gt_list if r["role_key"] == base_role_match] or gt_list

col_left, col_right = st.columns([1.22, 2.25], gap="medium")

raw_resume_text = ""
upload_error: str | None = None
is_uploaded = input_source == "Upload Resume"
candidate_id = ""

with col_left:
    with section_card("Candidates", key="scr_cand_card"):
        if not is_uploaded:
            gap_filter = st.selectbox(
                "Filter career gap",
                ["All", "no_gap", "gap_6m", "gap_12m", "gap_explained"],
                key="screen_gap_filter",
            )
            pool = [
                r for r in matching_records
                if gap_filter == "All" or r["gap_type"] == gap_filter
            ] or matching_records

            if "_pending_screen_cand_id" in st.session_state:
                st.session_state["screen_cand_id"] = st.session_state.pop("_pending_screen_cand_id")

            cur_sel = st.session_state.get("screen_cand_id")
            pool_ids = [r["record_id"] for r in pool]
            if cur_sel and cur_sel in gt_by_id and cur_sel not in pool_ids:
                pool_ids = [cur_sel] + pool_ids

            if st.session_state.get("screen_cand_id") not in pool_ids and pool_ids:
                st.session_state["screen_cand_id"] = pool_ids[0]

            selected_id = st.selectbox(
                "Select candidate",
                pool_ids,
                key="screen_cand_id",
            )
            rec = gt_by_id[selected_id]
            raw_resume_text = (ROOT_DIR / rec["file_path"]).read_text(encoding="utf-8")
            candidate_id = rec["record_id"]

            # Clean compact list showing ONLY ID · Score · Status (single-row click selects)
            queue_rows = []
            for r in pool[:25]:
                rid = r["record_id"]
                sc_val = score_by_id.get(rid)
                sc_disp = f"{int(round(sc_val))}%" if (sc_val is not None and not pd.isna(sc_val)) else "New"
                st_lbl, _ = _decision_label_kind(rid)
                queue_rows.append({"ID": rid, "Score": sc_disp, "Status": st_lbl})
            queue_df = pd.DataFrame(queue_rows)

            q_sel = st.dataframe(
                queue_df,
                hide_index=True,
                height=260,
                selection_mode="single-row",
                on_select="rerun",
                key="scr_queue_table",
                column_config={
                    "ID": st.column_config.TextColumn("ID", width=130),
                    "Score": st.column_config.TextColumn("Fit", width=52),
                    "Status": st.column_config.TextColumn("Status", width=80),
                },
                alt="Compact candidate selector showing candidate ID, match score, and status.",
            )
            q_rows = q_sel.selection.rows if q_sel and hasattr(q_sel, "selection") else []
            if q_rows:
                picked_cid = queue_rows[q_rows[0]]["ID"]
                if st.session_state.get("scr_last_table_pick") != picked_cid:
                    st.session_state["scr_last_table_pick"] = picked_cid
                    if picked_cid != selected_id:
                        st.session_state["_pending_screen_cand_id"] = picked_cid
                        st.rerun()

            if st.button("Browse Candidates", icon=":material/folder_open:", width="stretch", key="scr_browse_ds_btn"):
                st.session_state["scr_show_dataset"] = not st.session_state.get("scr_show_dataset", False)
                st.rerun()
        else:
            uploaded = st.file_uploader(
                "Upload resume (PDF, DOCX, or TXT)",
                type=["pdf", "docx", "txt"],
                key="screen_upload",
                help="Processed in memory only and anonymised prior to AI screening.",
            )
            candidate_id = st.text_input("Candidate ID", value="C_UPLOAD_01", key="screen_custom_cid")
            if uploaded is not None:
                file_sig = f"{uploaded.name}:{uploaded.size}"
                mem_cache = st.session_state.setdefault("uploaded_mem_cache", {})
                if file_sig not in mem_cache:
                    parsed_txt, parsed_err = parse_uploaded_resume_bytes(uploaded.name, uploaded.getvalue())
                    mem_cache[file_sig] = (parsed_txt, parsed_err)
                raw_resume_text, upload_error = mem_cache[file_sig]

result: ChainRunResult | None = None
rel_exp: dict[str, Any] = {}
emp_cont: dict[str, Any] = {}

with col_right:
    if upload_error:
        with section_card(key="scr_upload_err_card"):
            st.error(upload_error)
            empty_state("Could not read file", "Please upload a text-based PDF, DOCX, or TXT resume.")
    elif not raw_resume_text:
        with section_card(key="scr_empty_card"):
            empty_state(
                "No resume selected",
                "Upload a resume on the left or switch to Dataset to review candidates.",
            )
    else:
        if is_uploaded:
            llm_input_text, pii_preview = anonymise_uploaded_resume(raw_resume_text, candidate_id)
            state_key = f"{candidate_id}::{role_key}::{hash(llm_input_text)}"
        else:
            llm_input_text = raw_resume_text
            _, pii_preview = anonymise_resume(raw_resume_text, candidate_id)
            state_key = f"{candidate_id}::{role_key}"

        ext_cache = st.session_state.setdefault("extraction_cache", {})
        ext_cache_key = f"{candidate_id}::{hash(llm_input_text)}"

        def _execute_screening() -> ChainRunResult | None:
            prog = st.progress(0, text="Preparing screening...")
            try:
                cached_p2 = ext_cache.get(ext_cache_key)
                if cached_p2 is None and not is_uploaded and candidate_id in actual_logs and client.mode == "LIVE":
                    cached_p2 = actual_logs[candidate_id].get("extraction")
                prog.progress(35, text="Screening candidate profile...")
                chain = CareerCompassChain(client=client)
                res_obj = chain.run_candidate_chain(
                    raw_resume_text=llm_input_text,
                    candidate_id=candidate_id,
                    jd_dict=jd_dict,
                    persist_log=False,
                    cached_extraction=cached_p2,
                )
                if is_uploaded:
                    res_obj.pii_removed = sorted(set(res_obj.pii_removed + pii_preview["removed_fields"]))
                if res_obj.extraction:
                    ext_cache[ext_cache_key] = res_obj.extraction
                st.session_state.setdefault("screening_cache", {})[state_key] = res_obj
                prog.progress(100, text="Done")
                prog.empty()
                return res_obj
            except Exception as exc:
                prog.empty()
                st.error(f"Screening failed: {exc}")
                return None

        if run_btn:
            result = _execute_screening()
        elif "screening_cache" in st.session_state and state_key in st.session_state["screening_cache"]:
            result = st.session_state["screening_cache"][state_key]
        elif (
            not is_uploaded
            and not jd_dict.get("_is_custom")
            and candidate_id in actual_logs
            and actual_logs[candidate_id].get("role_title") == jd_dict.get("role_title")
        ):
            saved = actual_logs[candidate_id]
            result = ChainRunResult(
                candidate_id=saved["candidate_id"],
                role_title=saved["role_title"],
                mode=saved["mode"],
                anonymised_text=saved["anonymised_text"],
                pii_removed=saved.get("pii_removed", []),
                extraction=saved.get("extraction"),
                match_score=saved.get("match_score"),
                summary=saved.get("summary"),
                total_latency_ms=saved.get("total_latency_ms", 0.0),
                validation_flags=saved.get("validation_flags", []),
                human_review_required=saved.get("human_review_required", False),
                human_review_reasons=saved.get("human_review_reasons", []),
                step_logs=saved.get("step_logs", []),
            )

        if result is None and not run_btn:
            with section_card(key="scr_ready_card"):
                if empty_state(
                    f"Ready to screen {candidate_id}",
                    "Click Screen Resume above to evaluate skill match and experience fit.",
                    button_label="Screen Resume Now",
                    button_key="scr_ready_run_btn",
                ):
                    result = _execute_screening()
                    if result is not None:
                        st.rerun()

        if result is not None:
            extraction = result.extraction or {}
            rel_exp, emp_cont = split_extraction_sections(extraction)
            match_score = result.match_score or {}
            summary = result.summary or {}
            rubric = jd_dict.get("scoring_rubric", {})
            c_scores = match_score.get("criterion_scores", {})
            overall = match_score.get("overall_score")
            dec_lbl, dec_kind = _decision_label_kind(result.candidate_id)

            # ---------------------------------------------------------------
            # Candidate Overview Hero Card (Prominent Score + Fit + Progress)
            # ---------------------------------------------------------------
            with section_card(key="scr_hero_card"):
                h_left, h_right = st.columns([1.05, 1.75], vertical_alignment="center")
                with h_left:
                    if overall is None:
                        fit_label, fit_kind = "Needs Review", "warn"
                    elif overall >= 85:
                        fit_label, fit_kind = "Strong Fit", "success"
                    elif overall >= 70:
                        fit_label, fit_kind = "Good Fit", "info"
                    else:
                        fit_label, fit_kind = "Needs Review", "warn"

                    demo_tag = status_badge("Demo Mode", "demo") if result.mode == "MOCK" else ""
                    st.markdown(
                        f"<div style='text-align:center;'>"
                        f"{_circular_score_svg(overall, size=144)}"
                        f"<div style='font-size:17px;font-weight:600;color:{PALETTE['text_primary']};margin-top:4px;'>{html.escape(result.candidate_id)}</div>"
                        f"<div style='font-size:13px;color:{PALETTE['text_secondary']};margin-bottom:8px;'>{html.escape(result.role_title)}</div>"
                        f"<div style='display:flex;justify-content:center;flex-wrap:wrap;gap:6px;'>"
                        f"{status_badge(fit_label, fit_kind)}{status_badge(dec_lbl, dec_kind)}{demo_tag}</div>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )

                with h_right:
                    mh_score = float(c_scores.get("must_have_score") or 0)
                    mh_max = max(float(rubric.get("must_have_skills_weight", 60)), 1.0)
                    must_list = jd_dict.get("must_have_skills", [])
                    miss_list = match_score.get("missing_must_have_skills", [])
                    matched_cnt = max(0, len(must_list) - len(miss_list)) if must_list else len(match_score.get("matched_skills", []))
                    skill_txt = f"{matched_cnt}/{len(must_list)} required skills" if must_list else f"{int(round(mh_score))}/{int(round(mh_max))}"

                    exp_score = float(c_scores.get("experience_score") or 0)
                    exp_max = max(float(rubric.get("experience_weight", 25)), 1.0)
                    cand_yrs = rel_exp.get("years_experience")
                    min_yrs = jd_dict.get("min_years_experience", 2.0)
                    exp_txt = f"{cand_yrs} yrs (target {min_yrs}+ yrs)" if cand_yrs is not None else f"{int(round(exp_score))}/{int(round(exp_max))}"

                    st.markdown(
                        _progress_row_html("Skill Match", skill_txt, mh_score / mh_max, PALETTE["primary"])
                        + _progress_row_html("Experience Match", exp_txt, exp_score / exp_max, PALETTE["success"]),
                        unsafe_allow_html=True,
                    )

                    gaps_list = emp_cont.get("career_gaps", [])
                    gap_note = (
                        f"Career break: {sum(int(g.get('duration_months', 0)) for g in gaps_list)}m (not penalised)"
                        if gaps_list
                        else "Career continuity: No breaks"
                    )
                    st.markdown(status_badge(gap_note, "neutral"), unsafe_allow_html=True)

            # ---------------------------------------------------------------
            # Simplified Skill Matching Card (3 Groups + View All Skills)
            # ---------------------------------------------------------------
            with section_card("Skill Fit", key="scr_skills_card"):
                skills = rel_exp.get("skills", [])
                extracted_lower = {str(s.get("skill", "")).strip().lower() for s in skills}
                matched_lower = {str(s).strip().lower() for s in match_score.get("matched_skills", [])} | extracted_lower
                miss_must_lower = {str(s).strip().lower() for s in match_score.get("missing_must_have_skills", [])}

                matched_pills: list[str] = []
                partial_pills: list[str] = []
                missing_pills: list[str] = []

                for req in jd_dict.get("must_have_skills", []):
                    rl = req.lower()
                    if rl in matched_lower and rl not in miss_must_lower:
                        matched_pills.append(render_skill_status_pill(req, "matched"))
                    elif any(rl in ext or ext in rl for ext in extracted_lower if ext):
                        partial_pills.append(render_skill_status_pill(req, "partial"))
                    else:
                        missing_pills.append(render_skill_status_pill(req, "missing"))

                for bonus in jd_dict.get("nice_to_have_skills", []):
                    bl = bonus.lower()
                    if bl in matched_lower:
                        matched_pills.append(render_skill_status_pill(bonus, "matched"))
                    else:
                        partial_pills.append(render_skill_status_pill(bonus, "partial"))

                sg1, sg2, sg3 = st.columns(3, gap="medium")
                with sg1:
                    st.caption(f"Matched Skills ({len(matched_pills)})")
                    st.markdown(
                        "".join(matched_pills[:5]) or "<span style='color:#6B7280;font-size:13px;'>None</span>",
                        unsafe_allow_html=True,
                    )
                with sg2:
                    st.caption(f"Partial Matches ({len(partial_pills)})")
                    st.markdown(
                        "".join(partial_pills[:4]) or "<span style='color:#6B7280;font-size:13px;'>None</span>",
                        unsafe_allow_html=True,
                    )
                with sg3:
                    st.caption(f"Missing Skills ({len(missing_pills)})")
                    st.markdown(
                        "".join(missing_pills[:4]) or status_badge("All required met", "success"),
                        unsafe_allow_html=True,
                    )

                all_sk_exp = st.expander("View all skills", expanded=False, on_change="rerun", key="scr_all_skills_exp")
                with all_sk_exp:
                    if all_sk_exp.open:
                        if len(matched_pills) > 5 or len(partial_pills) > 4 or len(missing_pills) > 4:
                            st.markdown("".join(matched_pills + partial_pills + missing_pills), unsafe_allow_html=True)
                        grouped_skills: dict[str, list[dict]] = {}
                        for s_obj in skills:
                            grouped_skills.setdefault(categorize_skill(str(s_obj.get("skill", ""))), []).append(s_obj)
                        for cat_name, items in grouped_skills.items():
                            chips = "".join(
                                skill_chip(str(it.get("skill", "")), matched=str(it.get("skill", "")).lower() in matched_lower)
                                for it in items
                            )
                            st.markdown(f"**{html.escape(cat_name)}:** {chips}", unsafe_allow_html=True)

            # ---------------------------------------------------------------
            # Compact Recruiter Decision Card (Shortlist / Hold / Reject)
            # ---------------------------------------------------------------
            with section_card("Recruiter Decision", key="scr_decision_card"):
                recruiter_note = st.text_input(
                    "Recruiter note (optional)",
                    placeholder="Add brief note for Shortlist, Hold, or Reject...",
                    key="screen_recruiter_note",
                )
                db1, db2, db3 = st.columns(3, gap="medium")
                if db1.button("Shortlist", type="primary", icon=":material/check_circle:", width="stretch", key="btn_shortlist"):
                    log_human_decision(result.candidate_id, result.role_title, overall, result.mode, "SHORTLIST", recruiter_note)
                    st.session_state["scr_decision_confirm"] = ("success", f"Shortlisted {result.candidate_id}.")
                    st.rerun()
                if db2.button("Hold", type="secondary", icon=":material/pause_circle:", width="stretch", key="btn_hold"):
                    log_human_decision(result.candidate_id, result.role_title, overall, result.mode, "HOLD", recruiter_note)
                    st.session_state["scr_decision_confirm"] = ("info", f"Placed {result.candidate_id} on hold.")
                    st.rerun()
                if db3.button("Reject", type="secondary", icon=":material/cancel:", width="stretch", key="btn_reject"):
                    log_human_decision(result.candidate_id, result.role_title, overall, result.mode, "REJECT", recruiter_note)
                    st.session_state["scr_decision_confirm"] = ("warn", f"Marked {result.candidate_id} as rejected.")
                    st.rerun()

                conf = st.session_state.get("scr_decision_confirm")
                if conf:
                    kind, msg = conf
                    if kind == "success":
                        st.success(msg)
                    elif kind == "info":
                        st.info(msg)
                    else:
                        st.warning(msg)

# ---------------------------------------------------------------------------
# Collapsed Secondary Sections (Hidden by Default — Zero Clutter on Open)
# ---------------------------------------------------------------------------
st.space("small")

# A. Browse Candidates / View Dataset
ds_exp = st.expander(
    "View Dataset · Browse Candidates",
    expanded=bool(st.session_state.get("scr_show_dataset", False)),
    on_change="rerun",
    key="scr_dataset_exp",
)
with ds_exp:
    if ds_exp.open:
        gt_df = pd.DataFrame(gt_list)
        df1, df2, df3 = st.columns(3)
        sel_ds_role = df1.selectbox("Role", ["All roles"] + sorted(gt_df["role_title"].unique().tolist()), key="ds_in_role")
        sel_ds_gap = df2.selectbox("Gap type", ["All gap types"] + sorted(gt_df["gap_type"].unique().tolist()), key="ds_in_gap")
        sel_ds_var = df3.selectbox("Variant", ["All variants"] + sorted(gt_df["variant"].unique().tolist()), key="ds_in_var")

        f_ds = gt_df.copy()
        if sel_ds_role != "All roles":
            f_ds = f_ds[f_ds["role_title"] == sel_ds_role]
        if sel_ds_gap != "All gap types":
            f_ds = f_ds[f_ds["gap_type"] == sel_ds_gap]
        if sel_ds_var != "All variants":
            f_ds = f_ds[f_ds["variant"] == sel_ds_var]

        if f_ds.empty:
            empty_state("No matching candidates", "Clear a filter above to view synthetic candidates.")
        else:
            disp_ds = f_ds.copy()
            disp_ds["true_skills"] = disp_ds["true_skills"].apply(lambda x: ", ".join(x) if isinstance(x, list) else str(x))
            st.dataframe(
                disp_ds[["record_id", "base_id", "role_title", "variant", "gap_type", "gap_months", "true_years_experience"]],
                hide_index=True,
                alt="Filterable synthetic candidate dataset.",
            )

            def _load_ds_into_screener() -> None:
                chosen = st.session_state.get("ds_pick_id")
                if chosen:
                    st.session_state["screen_source"] = "Dataset"
                    st.session_state["screen_cand_id"] = chosen
                    st.session_state["scr_show_dataset"] = False

            with st.container(horizontal=True, vertical_alignment="bottom"):
                picked_id = st.selectbox("Select candidate", f_ds["record_id"].tolist(), key="ds_pick_id")
                st.button(
                    "Load in Screener",
                    type="primary",
                    icon=":material/upload:",
                    key="ds_load_into_screen",
                    on_click=_load_ds_into_screener,
                )
                st.download_button(
                    "Download CSV",
                    data=disp_ds.to_csv(index=False).encode("utf-8"),
                    file_name="careercompass_synthetic_dataset.csv",
                    mime="text/csv",
                    icon=":material/download:",
                    key="ds_in_csv_dl",
                )

# B. Recruiter Decision History
if not decisions_df.empty:
    hist_exp = st.expander("Decision History", expanded=False, on_change="rerun", key="scr_dec_hist_exp")
    with hist_exp:
        if hist_exp.open:
            st.dataframe(decisions_df.iloc[::-1].head(15), hide_index=True, alt="Recent recruiter hiring decisions.")

# C. Supporting Evidence, AI Brief, Anonymised Text & Validation Gates
if result is not None:
    ev_exp = st.expander("Supporting Quotes, AI Brief & Anonymised Text", expanded=False, on_change="rerun", key="scr_evidence_exp")
    with ev_exp:
        if ev_exp.open:
            summary_obj = result.summary or {}
            if summary_obj.get("summary_text"):
                st.markdown(f"**AI brief ({summary_obj.get('word_count', 'N/A')}/120 words, advisory only):** {summary_obj['summary_text']}")
            skills_list = rel_exp.get("skills", [])
            if skills_list:
                st.dataframe(skills_list, hide_index=True, alt="Extracted skills paired with verbatim resume quotes.")
            roles_list = rel_exp.get("roles", [])
            if roles_list:
                st.dataframe(roles_list, hide_index=True, alt="Candidate work history roles.")
            gaps_list = emp_cont.get("career_gaps", [])
            if gaps_list:
                st.dataframe(gaps_list, hide_index=True, alt="Informational career gap entries.")
            st.caption(f"PII stripped before AI call: {', '.join(result.pii_removed) or 'None'}")
            st.text_area("Anonymised resume text", result.anonymised_text, height=180, disabled=True, key="screen_anon_display")

    tech_exp = st.expander("Technical Validation & Logs", expanded=show_tech, on_change="rerun", key="scr_tech_exp")
    with tech_exp:
        if tech_exp.open:
            render_gate_stepper(result.step_logs, result.validation_flags, result.human_review_required)
            if result.human_review_reasons:
                st.error("Flag reason: " + " | ".join(result.human_review_reasons))
            if result.step_logs:
                st.dataframe(result.step_logs, hide_index=True, alt="Step-level validation execution log.")
            st.json({"extraction": result.extraction, "match_score": result.match_score})
