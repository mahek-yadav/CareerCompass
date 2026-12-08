"""
Page 2: Job Description Generator (Clean Recruiter SaaS Interface)
==================================================================
Preserves Prompt P1 generation, inclusive JD structuring, inline editing,
copying, downloading, versioned saving/loading into custom_jds.json, and
hidden technical JSON/rubric details behind the sidebar technical toggle.
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from typing import Any

import streamlit as st

SRC_DIR = Path(__file__).resolve().parent.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from chain import CareerCompassChain  # noqa: E402
from ui.components import (  # noqa: E402
    empty_state,
    page_header,
    render_skill_status_pill,
    section_card,
    status_badge,
)
from ui.theme import PALETTE  # noqa: E402
from ui_helpers import (  # noqa: E402
    get_llm_client,
    load_custom_jd_versions,
    load_jds,
    save_custom_jd,
)
from validators import P1JobDescription, gate1_validate_schema  # noqa: E402

ROLE_CATEGORIES = {
    "Python Backend": "python_dev",
    "Data Analytics": "data_analyst",
    "HR Operations": "hr_exec",
    "Customer Support": "customer_support",
    "QA Engineering": "qa_engineer",
}
INV_ROLE_CATEGORIES = {v: k for k, v in ROLE_CATEGORIES.items()}


def _split_location_and_mode(loc_str: str) -> tuple[str, str]:
    txt = str(loc_str or "Chennai (OMR)").strip()
    for mode in ("Hybrid", "On-site", "Remote"):
        if mode.lower() in txt.lower():
            clean = re.sub(rf"\s*[(\-·,]?\s*{re.escape(mode)}\s*[)]?", "", txt, flags=re.IGNORECASE).strip(" -·,()")
            return clean or "Chennai", mode
    return txt, "Hybrid"


def _format_jd_document(jd_payload: dict[str, Any]) -> str:
    title = jd_payload.get("role_title", "Role")
    loc = jd_payload.get("location", "Chennai")
    exp = jd_payload.get("min_years_experience", 2.0)
    overview = jd_payload.get("overview") or (
        f"We are seeking a {title} based in {loc} with at least {exp} years of relevant experience "
        "to build, collaborate, and deliver core client outcomes."
    )
    req = ", ".join(jd_payload.get("must_have_skills", []))
    pref = ", ".join(jd_payload.get("nice_to_have_skills", []))
    resps = "\n".join(f"- {r}" for r in jd_payload.get("responsibilities", []))
    qual = jd_payload.get("qualifications") or (
        f"Bachelor's degree in a relevant discipline or equivalent practical experience ({exp}+ years)."
    )
    return (
        f"{title}\n"
        f"{loc} · {exp}+ years experience\n\n"
        f"Role Overview\n{overview}\n\n"
        f"Key Responsibilities\n{resps}\n\n"
        f"Required Skills\n{req}\n\n"
        f"Preferred Skills\n{pref or 'None specified'}\n\n"
        f"Qualifications\n{qual}"
    ).strip()


def _slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")
    return slug or "custom_role"


# ---------------------------------------------------------------------------
# Load Data & Initial Buffer
# ---------------------------------------------------------------------------
base_jds = load_jds()
versions = load_custom_jd_versions()
show_tech = bool(st.session_state.get("show_tech_details", False))

mode_choice = st.session_state.get("jd_gen_mode", "auto")
client = get_llm_client(mode_choice)
mode_badge_text = "Live AI Mode" if client.mode == "LIVE" else "Demo Mode"
mode_badge_kind = "actual" if client.mode == "LIVE" else "demo"

if "jd_editor_json" not in st.session_state:
    default_jd = dict(base_jds["python_dev"])
    default_jd["base_role_key"] = "python_dev"
    st.session_state["jd_editor_json"] = json.dumps(default_jd, indent=2)
    st.session_state["jd_editor_text"] = _format_jd_document(default_jd)

# ---------------------------------------------------------------------------
# 1. Header
# ---------------------------------------------------------------------------
page_header(
    "Job Description Generator",
    "Create clear and inclusive job descriptions.",
    badge_text=mode_badge_text,
    badge_kind=mode_badge_kind,
)

# ---------------------------------------------------------------------------
# 2. Compact Role Requirements Form (Left) & Document Preview (Right)
# ---------------------------------------------------------------------------
col_form, col_preview = st.columns([1.05, 1.35], gap="medium")

with col_form:
    with section_card("Role Requirements", key="jd_form_card", stretch=True):
        role_title = st.text_input(
            "Job Title",
            value=st.session_state.get("jd_form_title", "Python Backend Developer"),
            key="jd_input_title",
        )

        f_loc, f_mode = st.columns([1.3, 1.0], gap="small")
        location_city = f_loc.text_input(
            "Location",
            value=st.session_state.get("jd_form_loc", "Chennai (OMR)"),
            key="jd_input_loc",
        )
        work_mode = f_mode.selectbox(
            "Work Mode",
            ["Hybrid", "On-site", "Remote"],
            index=["Hybrid", "On-site", "Remote"].index(st.session_state.get("jd_form_mode", "Hybrid")),
            key="jd_input_workmode",
        )

        f_exp, f_cat = st.columns([1.0, 1.3], gap="small", vertical_alignment="bottom")
        exp_required = f_exp.number_input(
            "Experience (yrs)",
            min_value=0.0,
            max_value=20.0,
            step=0.5,
            value=float(st.session_state.get("jd_form_exp", 2.0)),
            key="jd_input_exp",
        )
        cat_label = f_cat.selectbox(
            "Job Category",
            list(ROLE_CATEGORIES.keys()),
            index=list(ROLE_CATEGORIES.keys()).index(st.session_state.get("jd_form_cat", "Python Backend")),
            key="jd_input_cat",
        )
        base_role_key = ROLE_CATEGORIES[cat_label]

        req_skills_str = st.text_input(
            "Required Skills",
            value=st.session_state.get("jd_form_req", "Python, FastAPI, PostgreSQL, REST APIs"),
            help="Comma-separated core technical or domain skills.",
            key="jd_input_req",
        )
        opt_skills_str = st.text_input(
            "Optional Skills",
            value=st.session_state.get("jd_form_opt", "Docker, Pytest"),
            help="Comma-separated preferred skills.",
            key="jd_input_opt",
        )
        extra_reqs = st.text_area(
            "Additional Requirements",
            value=st.session_state.get(
                "jd_form_notes",
                "Design scalable APIs, manage relational schemas, and collaborate with Chennai engineering teams.",
            ),
            height=82,
            key="jd_input_notes",
        )

        gen_clicked = st.button(
            "Generate Job Description",
            type="primary",
            icon=":material/auto_awesome:",
            width="stretch",
            key="jd_generate_btn",
        )

        if gen_clicked:
            role_title_clean = (role_title or "").strip()
            location_city_clean = (location_city or "").strip()
            req_skills_clean = (req_skills_str or "").strip()
            opt_skills_clean = (opt_skills_str or "").strip()
            extra_reqs_clean = (extra_reqs or "").strip()
            loc_combined = f"{location_city_clean} ({work_mode})"
            brief_prompt = (
                f"Seeking a {role_title_clean} in {loc_combined} with {exp_required}+ years experience. "
                f"Must-have skills: {req_skills_clean}. "
                f"Nice-to-have skills: {opt_skills_clean or 'None'}. "
                f"Additional requirements: {extra_reqs_clean}"
            )
            with st.spinner("Generating job description..."):
                try:
                    chain = CareerCompassChain(client=client)
                    jd_model, step_logs = chain.draft_jd(role_title_clean, loc_combined, brief_prompt)
                    if jd_model is not None:
                        jd_payload = jd_model.model_dump()
                        jd_payload["base_role_key"] = base_role_key
                        st.session_state["jd_editor_json"] = json.dumps(jd_payload, indent=2)
                        st.session_state["jd_editor_text"] = _format_jd_document(jd_payload)
                        st.session_state["jd_last_step_logs"] = [s.__dict__ for s in step_logs]
                        st.session_state["jd_inline_edit"] = False
                        st.session_state["jd_show_copy"] = False
                        st.success("Job description ready.")
                    else:
                        st.error("Could not validate generated draft. Please refine requirements and try again.")
                except Exception as exc:
                    st.error(f"Could not generate job description: {exc}")

with col_preview:
    with section_card(key="jd_preview_card", stretch=True):
        try:
            cur_jd = json.loads(st.session_state["jd_editor_json"])
        except Exception:
            cur_jd = dict(base_jds["python_dev"])

        cur_title = str(cur_jd.get("role_title") or role_title)
        cur_loc = str(cur_jd.get("location") or f"{location_city} ({work_mode})")
        cur_exp = cur_jd.get("min_years_experience", exp_required)
        cur_overview = str(
            cur_jd.get("overview")
            or f"We are looking for a {cur_title} in {cur_loc} with {cur_exp}+ years of relevant experience to deliver high-impact work with cross-functional teams."
        )
        cur_quals = str(
            cur_jd.get("qualifications")
            or f"Bachelor's degree in Computer Science or a related field, or equivalent practical experience ({cur_exp}+ years)."
        )
        cur_req = [str(s) for s in cur_jd.get("must_have_skills", []) if str(s).strip()]
        cur_opt = [str(s) for s in cur_jd.get("nice_to_have_skills", []) if str(s).strip()]
        cur_resp = [str(r) for r in cur_jd.get("responsibilities", []) if str(r).strip()]
        doc_text = st.session_state.get("jd_editor_text") or _format_jd_document(cur_jd)

        # Compact Document Action Bar (Edit · Copy · Download · Save)
        ab1, ab2, ab3, ab4 = st.columns([0.85, 0.9, 1.25, 0.9], gap="small")
        is_editing = bool(st.session_state.get("jd_inline_edit", False))
        if ab1.button(
            "Done" if is_editing else "Edit",
            icon=":material/check:" if is_editing else ":material/edit:",
            width="stretch",
            key="jd_toggle_edit_btn",
        ):
            st.session_state["jd_inline_edit"] = not is_editing
            st.rerun()

        if ab2.button(
            "Hide" if st.session_state.get("jd_show_copy") else "Copy",
            icon=":material/content_copy:",
            width="stretch",
            key="jd_toggle_copy_btn",
        ):
            st.session_state["jd_show_copy"] = not st.session_state.get("jd_show_copy", False)
            st.rerun()

        ab3.download_button(
            "Download",
            data=doc_text.encode("utf-8"),
            file_name=f"{_slugify(cur_title)}.txt",
            mime="text/plain",
            icon=":material/download:",
            width="stretch",
            key="jd_download_btn",
        )
        save_trigger = ab4.button(
            "Save",
            type="primary",
            icon=":material/save:",
            width="stretch",
            key="jd_quick_save_btn",
        )

        # Inline Save handler (auto-slugifies clean title seamlessly)
        if save_trigger:
            ok, model_obj, msg = gate1_validate_schema(st.session_state["jd_editor_json"], P1JobDescription)
            if not ok or model_obj is None:
                st.error(f"Cannot save: {msg}")
            else:
                raw_dict = json.loads(st.session_state["jd_editor_json"])
                raw_dict["base_role_key"] = raw_dict.get("base_role_key", base_role_key)
                raw_dict["human_notes"] = doc_text
                saved_key, ver_label = save_custom_jd(raw_dict, _slugify(cur_title))
                st.session_state["jd_saved_notice"] = f"Saved {cur_title} ({ver_label}). Available in Resume Screening."
                st.rerun()

        if st.session_state.get("jd_saved_notice"):
            st.success(st.session_state.pop("jd_saved_notice"))

        if st.session_state.get("jd_show_copy"):
            st.code(doc_text, language="text")

        st.divider()

        if st.session_state.get("jd_inline_edit", False):
            # Clean Inline Document Editor
            ed_title = st.text_input("Job Title", value=cur_title, key="jd_ed_title")
            e1, e2 = st.columns(2, gap="small")
            ed_loc = e1.text_input("Location & Work Mode", value=cur_loc, key="jd_ed_loc")
            ed_exp = e2.number_input("Experience (yrs)", min_value=0.0, max_value=20.0, step=0.5, value=float(cur_exp), key="jd_ed_exp")
            ed_overview = st.text_area("Role Overview", value=cur_overview, height=70, key="jd_ed_overview")
            ed_resp = st.text_area("Key Responsibilities (one per line)", value="\n".join(cur_resp), height=110, key="jd_ed_resp")
            e3, e4 = st.columns(2, gap="small")
            ed_req = e3.text_input("Required Skills", value=", ".join(cur_req), key="jd_ed_req")
            ed_opt = e4.text_input("Preferred Skills", value=", ".join(cur_opt), key="jd_ed_opt")
            ed_quals = st.text_input("Qualifications", value=cur_quals, key="jd_ed_quals")

            if st.button("Apply Changes", type="primary", icon=":material/check_circle:", key="jd_apply_edit_btn"):
                cur_jd["role_title"] = ed_title.strip() or cur_title
                cur_jd["location"] = ed_loc.strip() or cur_loc
                cur_jd["min_years_experience"] = float(ed_exp)
                cur_jd["overview"] = ed_overview.strip()
                cur_jd["responsibilities"] = [ln.lstrip("-• ").strip() for ln in ed_resp.splitlines() if ln.strip()]
                cur_jd["must_have_skills"] = [s.strip() for s in ed_req.split(",") if s.strip()]
                cur_jd["nice_to_have_skills"] = [s.strip() for s in ed_opt.split(",") if s.strip()]
                cur_jd["qualifications"] = ed_quals.strip()
                st.session_state["jd_editor_json"] = json.dumps(cur_jd, indent=2)
                st.session_state["jd_editor_text"] = _format_jd_document(cur_jd)
                st.session_state["jd_inline_edit"] = False
                st.rerun()
        else:
            # Clean Document-Style Preview
            st.markdown(
                f"<div style='display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:8px;margin-bottom:10px;'>"
                f"<div><div style='font-size:20px;font-weight:600;color:{PALETTE['text_primary']};line-height:1.25;'>{html.escape(cur_title)}</div>"
                f"<div style='font-size:13.5px;color:{PALETTE['text_secondary']};margin-top:3px;'>{html.escape(cur_loc)} · {cur_exp}+ years experience</div></div>"
                f"<div>{status_badge('Inclusive Draft', 'success')}</div></div>",
                unsafe_allow_html=True,
            )

            st.markdown(f"<div style='font-size:13px;font-weight:600;color:{PALETTE['text_primary']};margin-top:6px;'>Role Overview</div>", unsafe_allow_html=True)
            st.markdown(f"<p style='font-size:14px;color:{PALETTE['text_secondary']};line-height:1.55;margin:4px 0 12px 0;'>{html.escape(cur_overview)}</p>", unsafe_allow_html=True)

            if cur_resp:
                st.markdown(f"<div style='font-size:13px;font-weight:600;color:{PALETTE['text_primary']};margin-bottom:4px;'>Key Responsibilities</div>", unsafe_allow_html=True)
                for resp in cur_resp:
                    st.markdown(f"- {resp}")

            req_chips = "".join(render_skill_status_pill(s, "matched") for s in cur_req)
            opt_chips = "".join(f"<span class='cc-chip cc-chip-partial'>{html.escape(s)}</span>" for s in cur_opt)
            st.markdown(
                f"<div style='font-size:13px;font-weight:600;color:{PALETTE['text_primary']};margin-top:10px;'>Required Skills</div>"
                f"<div style='margin:4px 0 10px 0;'>{req_chips or '—'}</div>"
                f"<div style='font-size:13px;font-weight:600;color:{PALETTE['text_primary']};'>Preferred Skills</div>"
                f"<div style='margin:4px 0 12px 0;'>{opt_chips or '—'}</div>",
                unsafe_allow_html=True,
            )

            st.markdown(f"<div style='font-size:13px;font-weight:600;color:{PALETTE['text_primary']};margin-bottom:2px;'>Qualifications</div>", unsafe_allow_html=True)
            st.markdown(f"<p style='font-size:13.5px;color:{PALETTE['text_secondary']};margin:0;'>{html.escape(cur_quals)}</p>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# 3. Compact Saved Job Descriptions Section
# ---------------------------------------------------------------------------
def _load_saved_jd(ver_entry: dict[str, Any]) -> None:
    loaded_jd = dict(ver_entry["jd"])
    st.session_state["jd_editor_json"] = json.dumps(loaded_jd, indent=2)
    st.session_state["jd_editor_text"] = loaded_jd.get("human_notes") or _format_jd_document(loaded_jd)
    loc_city, w_mode = _split_location_and_mode(loaded_jd.get("location", "Chennai (OMR)"))
    st.session_state["jd_form_title"] = loaded_jd.get("role_title", "")
    st.session_state["jd_form_loc"] = loc_city
    st.session_state["jd_form_mode"] = w_mode
    st.session_state["jd_form_exp"] = float(loaded_jd.get("min_years_experience", 2.0))
    st.session_state["jd_form_cat"] = INV_ROLE_CATEGORIES.get(loaded_jd.get("base_role_key", "python_dev"), "Python Backend")
    st.session_state["jd_form_req"] = ", ".join(loaded_jd.get("must_have_skills", []))
    st.session_state["jd_form_opt"] = ", ".join(loaded_jd.get("nice_to_have_skills", []))
    st.session_state["jd_loaded_notice"] = f"{loaded_jd.get('role_title', 'Role')} ({ver_entry.get('version', 'v1')})"
    st.session_state["jd_inline_edit"] = False


with section_card(key="jd_saved_card"):
    s_hdr_l, s_hdr_r = st.columns([2.6, 1.0], vertical_alignment="center")
    s_hdr_l.markdown('<div class="cc-card-title" style="margin:0;">Saved Job Descriptions</div>', unsafe_allow_html=True)
    if len(versions) > 3:
        show_all = st.session_state.get("jd_show_all_saved", False)
        if s_hdr_r.button("Show Less" if show_all else f"View All ({len(versions)})", key="jd_view_all_saved"):
            st.session_state["jd_show_all_saved"] = not show_all
            st.rerun()

    if st.session_state.get("jd_loaded_notice"):
        st.success(f"Loaded {st.session_state.pop('jd_loaded_notice')} into editor.")

    if not versions:
        empty_state("No saved job descriptions yet", "Generate or edit a job description above and click Save to keep it ready for screening.")
    else:
        shown_versions = versions if st.session_state.get("jd_show_all_saved", False) else versions[:3]
        h1, h2, h3, h4, h5 = st.columns([1.8, 1.4, 0.7, 0.9, 1.0], vertical_alignment="center")
        h1.caption("Job Title")
        h2.caption("Location")
        h3.caption("Version")
        h4.caption("Date Saved")
        h5.caption("")

        for ver in shown_versions:
            jd_item = ver.get("jd", {})
            v_title = str(jd_item.get("role_title") or "Untitled Role")
            v_loc = str(jd_item.get("location") or "—")
            v_ver = str(ver.get("version") or "v1")
            v_date = str(ver.get("saved_at_utc") or "")[:10] or "—"

            c_t, c_l, c_v, c_d, c_act = st.columns([1.8, 1.4, 0.7, 0.9, 1.0], vertical_alignment="center")
            c_t.markdown(f"**{html.escape(v_title)}**")
            c_l.markdown(f"<span style='font-size:13px;color:{PALETTE['text_secondary']};'>{html.escape(v_loc)}</span>", unsafe_allow_html=True)
            c_v.markdown(status_badge(v_ver, "neutral"), unsafe_allow_html=True)
            c_d.markdown(f"<span style='font-size:13px;color:{PALETTE['text_secondary']};'>{html.escape(v_date)}</span>", unsafe_allow_html=True)
            c_act.button(
                "Load / Edit",
                key=f"jd_load_{ver['jd_key']}",
                width="stretch",
                on_click=_load_saved_jd,
                args=(ver,),
            )

# ---------------------------------------------------------------------------
# 4. Technical Details (Hidden Unless Sidebar Toggle is ON)
# ---------------------------------------------------------------------------
if show_tech:
    with st.expander("Technical Details & Structured JSON", expanded=True):
        t_left, t_right = st.columns([1.2, 2.0], vertical_alignment="center")
        mode_pick = t_left.selectbox("Run mode", ["auto", "live", "mock"], index=0, key="jd_gen_mode")
        cur_client = get_llm_client(mode_pick)
        t_right.markdown(
            status_badge(f"{cur_client.mode} · {cur_client.model}", "actual" if cur_client.mode == "LIVE" else "demo"),
            unsafe_allow_html=True,
        )
        rub = cur_jd.get("scoring_rubric", {})
        st.caption(
            f"Scoring rubric weights: Must-have {rub.get('must_have_skills_weight', 60)}% · "
            f"Experience {rub.get('experience_weight', 25)}% · "
            f"Nice-to-have {rub.get('nice_to_have_weight', 15)}% · "
            f"Gate 1 schema validated"
        )
        edited_json_str = st.text_area("Structured JSON (Prompt P1 Output)", height=220, key="jd_editor_json")
        if st.session_state.get("jd_last_step_logs"):
            st.dataframe(st.session_state["jd_last_step_logs"], hide_index=True, alt="Prompt P1 validation log.")
