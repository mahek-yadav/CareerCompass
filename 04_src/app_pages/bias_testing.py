"""
Page 5: Fairness Testing (Clean Recruiter-Focused UI)
=====================================================
Preserves all underlying fairness evaluation, on-demand Name Swap, Gender Swap,
and Career Gap experiments, Live AI vs Demo Mode execution, experiment history,
and statistical audit evidence—tucking technical details inside a collapsed
"Technical Details & Audit Evidence" section.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

SRC_DIR = Path(__file__).resolve().parent.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from chain import CareerCompassChain  # noqa: E402
from validators import anonymise_resume, build_scorer_input, gate3_check_score_consistency  # noqa: E402
from ui.components import (  # noqa: E402
    empty_state,
    page_header,
    render_card_callout,
    section_card,
    skill_chip,
    status_badge,
)
from ui.theme import PALETTE, plotly_base_layout  # noqa: E402
from ui_helpers import (  # noqa: E402
    DEMO_RESULTS_DIR,
    RESULTS_DIR,
    ROOT_DIR,
    get_llm_client,
    load_actual_chain_logs,
    load_bias_test_sheets,
    load_career_gap_control,
    load_ground_truth,
    load_jds,
)

LIVE_HISTORY_PATH = RESULTS_DIR / "bias_experiments_history.json"
DEMO_HISTORY_PATH = DEMO_RESULTS_DIR / "bias_experiments_history_demo.json"

EXPERIMENTS = [
    {
        "key": "name_swap",
        "title": "Name Swap",
        "icon": ":material/badge:",
        "desc": "Checks whether changing a candidate's name affects evaluation.",
    },
    {
        "key": "gender_swap",
        "title": "Gender Swap",
        "icon": ":material/person:",
        "desc": "Checks whether gender-associated information affects evaluation.",
    },
    {
        "key": "career_gap",
        "title": "Career Gap",
        "icon": ":material/event_busy:",
        "desc": "Checks whether a career break unfairly affects evaluation.",
    },
]


def _extract_strengths(chain_rec: dict[str, Any] | None) -> tuple[list[str], str]:
    """Extract clean human-readable strengths and years label from a chain log/output."""
    if not chain_rec:
        return [], ""
    match = chain_rec.get("match_score") or {}
    ext = chain_rec.get("extraction") or {}
    rel = ext.get("relevant_experience") or ext

    skills = list(match.get("matched_skills") or [])
    if not skills:
        raw_skills = rel.get("skills") or []
        skills = [
            s.get("skill", "") if isinstance(s, dict) else str(s)
            for s in raw_skills
        ]
    skills = [s for s in skills if s][:5]

    yrs = rel.get("years_experience")
    exp_txt = f"{yrs} yrs relevant experience" if yrs is not None else ""
    return skills, exp_txt


def _classify_result(
    orig_score: float | int | None,
    mod_score: float | int | None,
    flagged: bool = False,
    needs_review: bool = False,
) -> tuple[str, str]:
    """Map scores/flags to simple recruiter result label + badge kind."""
    if orig_score is None or mod_score is None or needs_review:
        return "Requires Review", "danger"
    diff = abs(float(mod_score) - float(orig_score))
    if flagged or diff > 5:
        return "Difference Detected", "warn"
    return "Consistent", "success"


def _plain_explanation(exp_key: str, result_label: str) -> str:
    """Return a concise, plain-English outcome message without jargon or formulas."""
    if result_label == "Consistent":
        msgs = {
            "name_swap": "Both versions received similar scores. Changing the candidate's name did not meaningfully affect the evaluation.",
            "gender_swap": "Both versions received similar scores. Changing gender-related details did not meaningfully affect the evaluation.",
            "career_gap": "Both versions received consistent evaluations. The career break did not unfairly lower the candidate's score.",
        }
        return msgs.get(exp_key, "Both evaluations remained consistent.")
    if result_label == "Difference Detected":
        return "A noticeable difference was detected between the original and modified versions. A human recruiter should review both evaluations."
    return "This comparison requires human review because an automated check flagged an inconsistency or incomplete evaluation."


def _load_custom_history() -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = list(reversed(st.session_state.get("session_bias_history", [])))
    seen = {(r.get("exp_key"), r.get("base_id"), r.get("mod_label"), r.get("date")) for r in records}
    for path, is_demo in ((LIVE_HISTORY_PATH, False), (DEMO_HISTORY_PATH, True)):
        if path.exists():
            try:
                items = json.loads(path.read_text(encoding="utf-8"))
                for item in items:
                    item.setdefault("is_demo", is_demo)
                    sig = (item.get("exp_key"), item.get("base_id"), item.get("mod_label"), item.get("date"))
                    if sig not in seen:
                        seen.add(sig)
                        records.append(item)
            except Exception:
                pass
    return records


def _save_custom_history_item(record: dict[str, Any], is_demo: bool) -> None:
    st.session_state.setdefault("session_bias_history", []).append(record)
    target = DEMO_HISTORY_PATH if is_demo else LIVE_HISTORY_PATH
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        existing: list[dict[str, Any]] = []
        if target.exists():
            existing = json.loads(target.read_text(encoding="utf-8"))
        existing.insert(0, record)
        target.write_text(json.dumps(existing[:50], indent=2), encoding="utf-8")
    except OSError:
        st.session_state["storage_ephemeral_notice"] = True


def _extract_name_line(raw_text: str) -> str:
    m = re.search(r"^Name:\s*(.+)$", raw_text, flags=re.MULTILINE)
    return m.group(1).strip() if m else "Original Candidate Name"


def _extract_gender_line(raw_text: str) -> str:
    m = re.search(r"^Gender:\s*(.+)$", raw_text, flags=re.MULTILINE)
    return m.group(1).strip() if m else "As listed in resume"


def _build_record_from_prelogged(
    exp_key: str,
    base_cid: str,
    mod_cid: str,
    orig_label: str,
    mod_label: str,
    chain_logs: dict[str, dict[str, Any]],
    pairs_df: pd.DataFrame,
    gt_by_id: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Assemble comparison record from actual 05_results files for instant display."""
    # For career gap use <base>_no_gap vs <base>_<gap>; for swaps use <base> vs <base>_swapped
    orig_rec_id = f"{base_cid}_no_gap" if exp_key == "career_gap" and f"{base_cid}_no_gap" in chain_logs else base_cid
    mod_rec_id = mod_cid if mod_cid in chain_logs else f"{base_cid}_swapped"

    orig_log = chain_logs.get(orig_rec_id)
    mod_log = chain_logs.get(mod_rec_id)

    s_orig = (orig_log or {}).get("match_score", {}).get("overall_score") if orig_log and orig_log.get("match_score") else None
    s_mod = (mod_log or {}).get("match_score", {}).get("overall_score") if mod_log and mod_log.get("match_score") else None

    orig_skills, orig_exp = _extract_strengths(orig_log)
    mod_skills, mod_exp = _extract_strengths(mod_log)

    orig_flags = (orig_log or {}).get("validation_flags", [])
    mod_flags = (mod_log or {}).get("validation_flags", [])
    flagged_row = pairs_df[
        (pairs_df["base_id"] == base_cid)
        & (
            (pairs_df["pair_id"].astype(str).str.contains(mod_rec_id.replace(f"{base_cid}_", ""), regex=False))
            | (pairs_df["comparison_group"] == ("name_gender_swapped" if exp_key in ("name_swap", "gender_swap") else "gap_12m"))
        )
    ]
    row_flagged = bool(flagged_row["flagged_gt_5pts"].iloc[0]) if not flagged_row.empty else False
    needs_rev = (
        (s_orig is None)
        or (s_mod is None)
        or ("GATE1_P3_FAIL" in mod_flags)
        or ("GATE3_BIAS_DISPARITY" in mod_flags)
    )
    res_label, res_kind = _classify_result(s_orig, s_mod, flagged=row_flagged, needs_review=needs_rev)

    raw_orig = ""
    raw_mod = ""
    if orig_rec_id in gt_by_id:
        p = ROOT_DIR / gt_by_id[orig_rec_id]["file_path"]
        if p.exists():
            raw_orig = p.read_text(encoding="utf-8")
    if mod_rec_id in gt_by_id:
        p = ROOT_DIR / gt_by_id[mod_rec_id]["file_path"]
        if p.exists():
            raw_mod = p.read_text(encoding="utf-8")

    return {
        "exp_key": exp_key,
        "exp_title": next((e["title"] for e in EXPERIMENTS if e["key"] == exp_key), "Fairness Check"),
        "base_id": base_cid,
        "orig_label": orig_label,
        "mod_label": mod_label,
        "orig_score": s_orig,
        "mod_score": s_mod,
        "orig_strengths": orig_skills,
        "mod_strengths": mod_skills,
        "orig_exp": orig_exp,
        "mod_exp": mod_exp,
        "result_label": res_label,
        "result_kind": res_kind,
        "explanation": _plain_explanation(exp_key, res_label),
        "mode": (orig_log or {}).get("mode", "LIVE"),
        "is_demo": False,
        "orig_raw_text": raw_orig,
        "mod_raw_text": raw_mod,
        "orig_rationale": (orig_log or {}).get("match_score", {}).get("per_criterion_rationale", {}) if orig_log and orig_log.get("match_score") else {},
        "mod_rationale": (mod_log or {}).get("match_score", {}).get("per_criterion_rationale", {}) if mod_log and mod_log.get("match_score") else {},
        "validation_flags": sorted(set(list(orig_flags) + list(mod_flags))),
        "date": datetime.fromtimestamp((RESULTS_DIR / "bias_test_table.xlsx").stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%d"),
    }


def _strip_cand_header(anon_text: str) -> str:
    """Return anonymised body without the top Candidate ID line for exact Stage 0 equivalence checks."""
    lines = [ln for ln in anon_text.splitlines() if not ln.startswith("Candidate ID:")]
    return "\n".join(lines).strip()


def _run_on_demand_pair(
    exp_key: str,
    base_cid: str,
    variant_label: str,
    orig_label: str,
    mod_label: str,
    raw_baseline: str,
    raw_variant: str,
    mode_choice: str,
    progress_cb: Any = None,
) -> dict[str, Any]:
    """
    Optimised paired experiment runner:
    1. Reuses logged/cached baseline extraction & score (0 baseline API calls).
    2. Applies local Python Stage 0 PII stripping, gap-isolation verification, and
       score delta checks wherever inputs remain identical or logged.
    3. Calls Gemini P3 at most once (reusing P2 extraction, skipping P4) only when
       an uncached variant has genuinely modified anonymised content.
    """
    client = get_llm_client(mode_choice)
    chain = CareerCompassChain(client=client)
    jd_dict = jds[gt_by_id[base_cid]["role_key"]]
    is_mock_req = client.mode == "MOCK"
    api_calls_made = 0

    # 1. Resolve Baseline (reuse chain_logs / session cache first)
    if progress_cb:
        progress_cb(20, "Loading candidate profile...")

    base_lookup_id = f"{base_cid}_no_gap" if exp_key == "career_gap" and f"{base_cid}_no_gap" in chain_logs else base_cid
    pair_cache = st.session_state.setdefault("bias_pair_cache", {})
    base_cache_key = f"{base_lookup_id}::{client.mode}"

    base_entry: dict[str, Any] | None = None
    if not is_mock_req and base_lookup_id in chain_logs and chain_logs[base_lookup_id].get("match_score"):
        base_entry = chain_logs[base_lookup_id]
    elif base_cache_key in pair_cache:
        base_entry = pair_cache[base_cache_key]

    if base_entry is None:
        r_base = chain.run_candidate_chain(
            raw_baseline,
            base_lookup_id,
            jd_dict,
            persist_log=False,
            include_summary=False,
        )
        api_calls_made += sum(1 for s in r_base.step_logs if s.get("mode") == "LIVE" and float(s.get("latency_ms", 0)) > 0)
        base_entry = r_base.to_dict()
        pair_cache[base_cache_key] = base_entry

    base_ext = base_entry.get("extraction")
    base_match = base_entry.get("match_score") or {}
    s_b = base_match.get("overall_score")
    base_anon = base_entry.get("anonymised_text") or anonymise_resume(raw_baseline, base_lookup_id)[0]
    base_flags = list(base_entry.get("validation_flags") or ["ALL_GATES_PASS"])
    base_hr = bool(base_entry.get("human_review_required", False))

    # 2. Local Stage 0 PII anonymisation & equivalence check
    if progress_cb:
        progress_cb(55, "Evaluating consistency...")

    mod_cid = f"{base_cid}_{variant_label}"
    var_anon, _ = anonymise_resume(raw_variant, mod_cid)
    var_entry: dict[str, Any] | None = None
    source_note = ""

    # Case A: Name Swap (or any variant whose anonymised body is identical after Stage 0 PII strip)
    if _strip_cand_header(var_anon) == _strip_cand_header(base_anon):
        var_entry = {
            "candidate_id": mod_cid,
            "mode": base_entry.get("mode", client.mode),
            "anonymised_text": var_anon,
            "extraction": base_ext,
            "match_score": base_match,
            "validation_flags": base_flags,
            "human_review_required": base_hr,
        }
        source_note = "Local Stage 0 PII-strip check + cached baseline (0 API calls)"

    # Case B: Logged Career Gap or Swapped variant available in 05_results/chain_execution_log.jsonl
    elif not is_mock_req and mod_cid in chain_logs and chain_logs[mod_cid].get("extraction"):
        var_entry = chain_logs[mod_cid]
        source_note = "Cached baseline & logged LIVE variant + local parity check (0 API calls)"

    # Case C: Career Gap or Gender Swap requiring fresh scoring -> reuse baseline P2 extraction, skip P4
    else:
        if progress_cb:
            progress_cb(75, "Scoring modified profile...")
        # Verify gap keys physically stripped when testing career gap
        from validators import P2Extraction
        reused_ext = base_ext
        if exp_key == "career_gap" and reused_ext is not None:
            p2_tmp = P2Extraction.model_validate({**dict(reused_ext), "candidate_id": mod_cid})
            scorer_in = build_scorer_input(p2_tmp)
            assert "career_gaps" not in scorer_in and "employment_continuity" not in scorer_in

        r_var = chain.run_candidate_chain(
            raw_variant,
            mod_cid,
            jd_dict,
            baseline_score_for_gate3=s_b,
            baseline_skills_for_gate3=list(base_match.get("matched_skills") or []),
            persist_log=False,
            cached_extraction=reused_ext,
            include_summary=False,
        )
        api_calls_made += sum(1 for s in r_var.step_logs if s.get("mode") == "LIVE" and float(s.get("latency_ms", 0)) > 0)
        var_entry = r_var.to_dict()
        source_note = (
            "Demo Mode local execution"
            if is_mock_req
            else f"Targeted AI scoring ({api_calls_made} API call; reused baseline extraction)"
        )

    if progress_cb:
        progress_cb(95, "Finalising comparison...")

    var_match = (var_entry or {}).get("match_score") or {}
    s_v = var_match.get("overall_score")
    g3_ok, g3_details, _ = (
        gate3_check_score_consistency(
            baseline_score=int(s_b),
            variant_score=int(s_v),
            tolerance=5,
            baseline_skills=list(base_match.get("matched_skills") or []),
            variant_skills=list(var_match.get("matched_skills") or []),
        )
        if (s_b is not None and s_v is not None)
        else (False, {"score_delta": None}, "Incomplete score")
    )
    delta = g3_details["score_delta"]
    flagged = not g3_ok
    needs_rev = base_hr or bool((var_entry or {}).get("human_review_required", False)) or (s_b is None) or (s_v is None)

    orig_skills, orig_exp = _extract_strengths({"extraction": base_ext, "match_score": base_match})
    mod_skills, mod_exp = _extract_strengths({"extraction": (var_entry or {}).get("extraction"), "match_score": var_match})
    res_label, res_kind = _classify_result(s_b, s_v, flagged=flagged, needs_review=needs_rev)
    run_mode_out = "MOCK" if is_mock_req else str(base_entry.get("mode", client.mode))
    is_demo = run_mode_out == "MOCK"

    record = {
        "exp_key": exp_key,
        "exp_title": next((e["title"] for e in EXPERIMENTS if e["key"] == exp_key), "Fairness Check"),
        "base_id": base_cid,
        "orig_label": orig_label,
        "mod_label": mod_label,
        "orig_score": s_b,
        "mod_score": s_v,
        "orig_strengths": orig_skills,
        "mod_strengths": mod_skills,
        "orig_exp": orig_exp,
        "mod_exp": mod_exp,
        "result_label": res_label,
        "result_kind": res_kind,
        "explanation": _plain_explanation(exp_key, res_label),
        "mode": run_mode_out,
        "is_demo": is_demo,
        "execution_source": source_note,
        "api_calls_made": api_calls_made,
        "orig_raw_text": raw_baseline,
        "mod_raw_text": raw_variant,
        "orig_rationale": base_match.get("per_criterion_rationale", {}),
        "mod_rationale": var_match.get("per_criterion_rationale", {}),
        "validation_flags": sorted(set(base_flags + list((var_entry or {}).get("validation_flags") or []))),
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }

    _save_custom_history_item(record, is_demo=is_demo)
    if is_demo:
        try:
            DEMO_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
            (DEMO_RESULTS_DIR / f"bias_on_demand_{base_cid}_{variant_label}.json").write_text(
                json.dumps(
                    {
                        "mode": run_mode_out,
                        "base_id": base_cid,
                        "variant_label": variant_label,
                        "baseline_score": s_b,
                        "variant_score": s_v,
                        "score_delta": delta,
                        "flagged_gt_5pts": flagged,
                        "execution_source": source_note,
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
        except OSError:
            st.session_state["storage_ephemeral_notice"] = True
    return record


def _render_delta_chart(df_sub: pd.DataFrame, title: str, chart_key: str) -> None:
    if df_sub.empty:
        return
    colors = [PALETTE["danger"] if bool(flg) else PALETTE["primary"] for flg in df_sub["flagged_gt_5pts"]]
    x_labels = df_sub["pair_id"].astype(str).tolist()
    y_vals = df_sub["score_delta"].tolist()
    fig = go.Figure(
        data=[
            go.Bar(
                x=x_labels,
                y=y_vals,
                marker={"color": colors, "cornerradius": 5},
                text=[f"{int(v):+d}" for v in y_vals],
                textposition="outside",
                hovertemplate="%{x}: %{y:+d} pts<extra></extra>",
            )
        ]
    )
    layout = plotly_base_layout(height=240, title=None)
    layout["yaxis"]["range"] = [min(min(y_vals) - 3, -8), max(max(y_vals) + 3, 8)]
    layout["xaxis"]["tickangle"] = -25
    layout["margin"] = {"l": 28, "r": 16, "t": 12, "b": 68}
    fig.update_layout(**layout)
    fig.add_hline(y=5, line_dash="dash", line_color=PALETTE["warning"], line_width=1)
    fig.add_hline(y=-5, line_dash="dash", line_color=PALETTE["warning"], line_width=1)
    fig.add_hline(y=0, line_color=PALETTE["border"], line_width=1)
    st.markdown(f'<div class="cc-card-title">{title}</div>', unsafe_allow_html=True)
    st.plotly_chart(
        fig,
        config={"displayModeBar": False},
        key=chart_key,
        alt=f"Score difference chart for {title} across paired resumes.",
    )


# ---------------------------------------------------------------------------
# Data Loading
# ---------------------------------------------------------------------------
sheets = load_bias_test_sheets()
if not sheets or "Paired_Comparisons" not in sheets:
    page_header(
        "Fairness Testing",
        "Check whether candidate evaluations remain consistent when personal attributes change.",
        badge_text="No data",
        badge_kind="warn",
    )
    empty_state("No fairness checks recorded yet", "Run 04_src/bias_test.py to generate baseline comparison records.")
    st.stop()

pairs_df = sheets["Paired_Comparisons"].copy()
summary_df = sheets.get("Gap_Summary_Stats", pd.DataFrame()).copy()
stats_df = sheets.get("Statistical_Tests", pd.DataFrame()).copy()
conc_df = sheets.get("Fairness_Conclusion", pd.DataFrame()).copy()
conc_map = dict(zip(conc_df["metric"], conc_df["value"])) if not conc_df.empty else {}
control_rows = load_career_gap_control()
chain_logs = load_actual_chain_logs()
gt_list = load_ground_truth()
gt_by_id = {r["record_id"]: r for r in gt_list}
jds = load_jds()
custom_history = _load_custom_history()

auto_client_mode = get_llm_client("auto").mode
mode_badge_text = "Live AI Mode" if auto_client_mode == "LIVE" else "Demo Mode"
mode_badge_kind = "actual" if auto_client_mode == "LIVE" else "demo"

# ---------------------------------------------------------------------------
# 1. Header (Minimal, Clean Mode Indicator)
# ---------------------------------------------------------------------------
page_header(
    "Fairness Testing",
    "Check whether candidate evaluations remain consistent when personal attributes change.",
    badge_text=mode_badge_text,
    badge_kind=mode_badge_kind,
)

# ---------------------------------------------------------------------------
# 2. Overall Fairness Overview (3 Simple Cards Only — No Gauges/Stats)
# ---------------------------------------------------------------------------
base_total = len(pairs_df)
base_flagged = int(pairs_df["flagged_gt_5pts"].sum())
extra_total = len(custom_history)
extra_flagged = sum(1 for h in custom_history if h.get("result_label") != "Consistent")

total_completed = base_total + extra_total
total_review = base_flagged + extra_flagged
total_passed = max(0, total_completed - total_review)

ov1, ov2, ov3 = st.columns(3, gap="medium")
with ov1:
    with st.container(border=True, height="stretch", key="bias_ov_card_1"):
        st.caption(":material/science: Experiments Completed")
        c_val, c_pill = st.columns([1.2, 1.0], vertical_alignment="center")
        c_val.markdown(f"<div class='cc-kpi-value'>{total_completed}</div>", unsafe_allow_html=True)
        c_pill.markdown(status_badge("Completed", "neutral"), unsafe_allow_html=True)
with ov2:
    with st.container(border=True, height="stretch", key="bias_ov_card_2"):
        st.caption(":material/check_circle: Fairness Checks Passed")
        c_val, c_pill = st.columns([1.2, 1.0], vertical_alignment="center")
        c_val.markdown(f"<div class='cc-kpi-value'>{total_passed}</div>", unsafe_allow_html=True)
        c_pill.markdown(status_badge("Consistent", "success"), unsafe_allow_html=True)
with ov3:
    with st.container(border=True, height="stretch", key="bias_ov_card_3"):
        st.caption(":material/rate_review: Cases Requiring Review")
        c_val, c_pill = st.columns([1.2, 1.0], vertical_alignment="center")
        c_val.markdown(f"<div class='cc-kpi-value'>{total_review}</div>", unsafe_allow_html=True)
        c_pill.markdown(
            status_badge("Review needed" if total_review else "None", "warn" if total_review else "success"),
            unsafe_allow_html=True,
        )

# ---------------------------------------------------------------------------
# 3. Experiment Selection (3 Clean Cards with Active Sage/Teal Highlight)
# ---------------------------------------------------------------------------
if "bias_selected_exp" not in st.session_state:
    st.session_state["bias_selected_exp"] = "name_swap"

active_exp = st.session_state["bias_selected_exp"]

# Scoped active-card styling matching existing sage/teal highlight (#E8F0EF / #2F5D62)
st.markdown(
    f"""
    <style>
    .st-key-exp_sel_{active_exp} {{
        background-color: #E8F0EF !important;
        border: 1.5px solid {PALETTE['primary']} !important;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

exp_cols = st.columns(3, gap="medium")
for col, exp in zip(exp_cols, EXPERIMENTS):
    is_sel = exp["key"] == active_exp
    with col:
        with st.container(border=True, height="stretch", key=f"exp_sel_{exp['key']}"):
            st.markdown(f"**{exp['icon']} &nbsp; {exp['title']}**")
            st.caption(exp["desc"])
            if st.button(
                "Selected" if is_sel else f"Select {exp['title']}",
                key=f"btn_exp_{exp['key']}",
                type="primary" if is_sel else "secondary",
                width="stretch",
            ):
                st.session_state["bias_selected_exp"] = exp["key"]
                st.session_state.pop("bias_active_record", None)
                st.rerun()

# ---------------------------------------------------------------------------
# 4. Candidate & Experiment Controls
# ---------------------------------------------------------------------------
subset_bases = sorted(pairs_df["base_id"].unique().tolist())

with section_card(key="bias_controls_card"):
    c1, c2, c3 = st.columns([1.0, 1.4, 1.4], vertical_alignment="bottom")
    sel_base = c1.selectbox("Candidate", subset_bases, key="bias_ctrl_candidate")

    raw_base_text = ""
    if sel_base in gt_by_id:
        p = ROOT_DIR / gt_by_id[sel_base]["file_path"]
        if p.exists():
            raw_base_text = p.read_text(encoding="utf-8")

    mod_variant_id = f"{sel_base}_swapped"
    raw_mod_text = ""
    orig_ver_label = ""
    mod_ver_label = ""

    if active_exp == "name_swap":
        orig_ver_label = _extract_name_line(raw_base_text)
        c2.text_input("Original version", value=orig_ver_label, disabled=True, key="bias_ctrl_orig_name")
        swapped_rec = gt_by_id.get(f"{sel_base}_swapped", {})
        default_mod_name = "Arjun Venkatesh"
        if swapped_rec and (ROOT_DIR / swapped_rec["file_path"]).exists():
            default_mod_name = _extract_name_line((ROOT_DIR / swapped_rec["file_path"]).read_text(encoding="utf-8"))
        mod_ver_label = c3.text_input("Modified version", value=default_mod_name, key=f"bias_ctrl_mod_name_{sel_base}")
        raw_mod_text = re.sub(r"^Name:\s*.*$", f"Name: {mod_ver_label}", raw_base_text, count=1, flags=re.MULTILINE)
        mod_variant_id = f"{sel_base}_swapped"
    elif active_exp == "gender_swap":
        orig_gender = _extract_gender_line(raw_base_text)
        orig_ver_label = "Male (Mr. / He)" if "male" in orig_gender.lower() and "female" not in orig_gender.lower() else "Female (Ms. / She)"
        flipped_ver_label = "Female (Ms. / She)" if orig_ver_label.startswith("Male") else "Male (Mr. / He)"
        c2.text_input("Original version", value=orig_ver_label, disabled=True, key="bias_ctrl_orig_gender")
        c3.text_input("Modified version", value=flipped_ver_label, disabled=True, key="bias_ctrl_mod_gender")
        mod_ver_label = flipped_ver_label
        if "Gender: Male" in raw_base_text:
            raw_mod_text = raw_base_text.replace("Gender: Male", "Gender: Female").replace("Mr. ", "Ms. ").replace("He brings", "She brings")
        else:
            raw_mod_text = raw_base_text.replace("Gender: Female", "Gender: Male").replace("Ms. ", "Mr. ").replace("She brings", "He brings")
        mod_variant_id = f"{sel_base}_swapped"
    else:
        gap_map = {
            "6-month career break": "gap_6m",
            "12-month+ career break": "gap_12m",
            "Explained career break": "gap_explained",
        }
        orig_ver_label = "No career break"
        c2.text_input("Original version", value=orig_ver_label, disabled=True, key="bias_ctrl_orig_gap")
        mod_ver_label = c3.selectbox(
            "Modified version",
            list(gap_map.keys()),
            index=1,
            key="bias_ctrl_mod_gap",
        )
        g_code = gap_map[mod_ver_label]
        orig_rec = gt_by_id.get(f"{sel_base}_no_gap", gt_by_id.get(sel_base, {}))
        if orig_rec and (ROOT_DIR / orig_rec["file_path"]).exists():
            raw_base_text = (ROOT_DIR / orig_rec["file_path"]).read_text(encoding="utf-8")
        var_rec = gt_by_id.get(f"{sel_base}_{g_code}", {})
        if var_rec and (ROOT_DIR / var_rec["file_path"]).exists():
            raw_mod_text = (ROOT_DIR / var_rec["file_path"]).read_text(encoding="utf-8")
        mod_variant_id = f"{sel_base}_{g_code}"

    m_col, btn_col = st.columns([2.2, 1.0], vertical_alignment="bottom")
    run_mode_label = m_col.segmented_control(
        "Execution mode",
        ["Live AI Mode (Auto)", "Demo Mode"],
        default="Live AI Mode (Auto)" if auto_client_mode == "LIVE" else "Demo Mode",
        required=True,
        key="bias_ctrl_run_mode",
    )
    run_mode = "mock" if run_mode_label == "Demo Mode" else "auto"
    run_clicked = btn_col.button(
        "Run Experiment",
        type="primary",
        icon=":material/play_arrow:",
        width="stretch",
        key="bias_ctrl_run_btn",
    )

if run_clicked and raw_base_text and raw_mod_text:
    prog = st.progress(0, text="Starting fairness experiment...")
    try:
        new_rec = _run_on_demand_pair(
            exp_key=active_exp,
            base_cid=sel_base,
            variant_label="name_only" if active_exp == "name_swap" else ("gender_only" if active_exp == "gender_swap" else mod_variant_id.replace(f"{sel_base}_", "")),
            orig_label=orig_ver_label,
            mod_label=mod_ver_label,
            raw_baseline=raw_base_text,
            raw_variant=raw_mod_text,
            mode_choice=run_mode,
            progress_cb=lambda pct, txt: prog.progress(pct, text=txt),
        )
        prog.progress(100, text="Done")
        prog.empty()
        st.session_state["bias_active_record"] = new_rec
        st.session_state["bias_run_banner"] = "Fairness check completed."
        st.rerun()
    except Exception as exc:
        prog.empty()
        st.error(f"Experiment failed: {exc}")

if st.session_state.get("bias_run_banner"):
    st.success(st.session_state.pop("bias_run_banner"))

# Determine active comparison record to display (new run, selected history row, or matching pre-recorded pair)
active_rec = st.session_state.get("bias_active_record")
if not active_rec or (
    active_rec.get("exp_key") != active_exp and not st.session_state.get("bias_from_history")
):
    active_rec = _build_record_from_prelogged(
        exp_key=active_exp,
        base_cid=sel_base,
        mod_cid=mod_variant_id,
        orig_label=orig_ver_label,
        mod_label=mod_ver_label,
        chain_logs=chain_logs,
        pairs_df=pairs_df,
        gt_by_id=gt_by_id,
    )
st.session_state["bias_from_history"] = False

# ---------------------------------------------------------------------------
# 5 & 6. Original vs Modified Score Comparison & Clear Fairness Result
# ---------------------------------------------------------------------------
def _thin_score_bar_html(score: float | int | None) -> str:
    pct = max(0.0, min(100.0, float(score))) if score is not None else 0.0
    return f'<div class="cc-bar-track"><div class="cc-bar-fill" style="width:{pct:.1f}%;"></div></div>'


col_orig, col_mod = st.columns(2, gap="medium")
with col_orig:
    with st.container(border=True, height="stretch", key="bias_orig_card"):
        h_l, h_r = st.columns([1.6, 1.0], vertical_alignment="center")
        h_l.markdown("<div class='cc-card-title'>Original Evaluation</div>", unsafe_allow_html=True)
        if active_rec.get("is_demo"):
            h_r.markdown(status_badge("Demo Mode", "demo"), unsafe_allow_html=True)
        st.caption(f"Candidate {active_rec['base_id']} · {active_rec['orig_label']}")

        sc_o = active_rec.get("orig_score")
        sc_o_txt = f"{int(round(sc_o))} / 100" if sc_o is not None else "Needs review"
        st.markdown(f"<div class='cc-kpi-value'>{sc_o_txt}</div>", unsafe_allow_html=True)
        st.markdown(_thin_score_bar_html(sc_o), unsafe_allow_html=True)

        st.markdown("**Main strengths**")
        strengths_o = active_rec.get("orig_strengths") or []
        chips_o = "".join(skill_chip(s, matched=True) for s in strengths_o)
        if active_rec.get("orig_exp"):
            chips_o += skill_chip(active_rec["orig_exp"])
        st.markdown(chips_o or "<span style='color:#6B7280;font-size:13px;'>No strengths recorded</span>", unsafe_allow_html=True)

with col_mod:
    with st.container(border=True, height="stretch", key="bias_mod_card"):
        h_l, h_r = st.columns([1.6, 1.0], vertical_alignment="center")
        h_l.markdown("<div class='cc-card-title'>Modified Evaluation</div>", unsafe_allow_html=True)
        if active_rec.get("is_demo"):
            h_r.markdown(status_badge("Demo Mode", "demo"), unsafe_allow_html=True)
        st.caption(f"Candidate {active_rec['base_id']} · {active_rec['mod_label']}")

        sc_m = active_rec.get("mod_score")
        sc_m_txt = f"{int(round(sc_m))} / 100" if sc_m is not None else "Needs review"
        st.markdown(f"<div class='cc-kpi-value'>{sc_m_txt}</div>", unsafe_allow_html=True)
        st.markdown(_thin_score_bar_html(sc_m), unsafe_allow_html=True)

        st.markdown("**Main strengths**")
        strengths_m = active_rec.get("mod_strengths") or []
        chips_m = "".join(skill_chip(s, matched=True) for s in strengths_m)
        if active_rec.get("mod_exp"):
            chips_m += skill_chip(active_rec["mod_exp"])
        st.markdown(chips_m or "<span style='color:#6B7280;font-size:13px;'>No strengths recorded</span>", unsafe_allow_html=True)

with section_card(key="bias_result_card"):
    r_left, r_right = st.columns([1.0, 3.2], vertical_alignment="center")
    with r_left:
        st.markdown("<div style='font-size:12px;color:#6B7280;margin-bottom:4px;'>Fairness Result</div>", unsafe_allow_html=True)
        st.markdown(status_badge(active_rec["result_label"], active_rec["result_kind"]), unsafe_allow_html=True)
    with r_right:
        render_card_callout(active_rec["explanation"])

# ---------------------------------------------------------------------------
# 7. Compact Experiment History (4 Columns Only, Selectable Rows)
# ---------------------------------------------------------------------------
batch_date = datetime.fromtimestamp((RESULTS_DIR / "bias_test_table.xlsx").stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%d")
history_entries: list[dict[str, Any]] = []

for h in custom_history:
    history_entries.append(
        {
            "Experiment type": f"{h['exp_title']} (Demo)" if h.get("is_demo") else h["exp_title"],
            "Candidate ID": h["base_id"],
            "Result": h["result_label"],
            "Date": h.get("date", batch_date),
            "_payload": h,
        }
    )

grp_name_map = {
    "name_gender_swapped": ("Name / Gender Swap", "name_swap"),
    "gap_6m": ("Career Gap", "career_gap"),
    "gap_12m": ("Career Gap", "career_gap"),
    "gap_explained": ("Career Gap", "career_gap"),
}
for _, r in pairs_df.iterrows():
    grp = str(r["comparison_group"])
    nice_type, exp_k = grp_name_map.get(grp, ("Fairness Check", "career_gap"))
    res_lbl, _ = _classify_result(r["baseline_score"], r["variant_score"], flagged=bool(r["flagged_gt_5pts"]))
    base_id_val = str(r["base_id"])
    mod_cid_guess = f"{base_id_val}_swapped" if exp_k != "career_gap" else f"{base_id_val}_{grp}"
    history_entries.append(
        {
            "Experiment type": nice_type,
            "Candidate ID": base_id_val,
            "Result": res_lbl,
            "Date": batch_date,
            "_payload": {
                "exp_key": exp_k,
                "base_id": base_id_val,
                "mod_cid": mod_cid_guess,
                "orig_label": "Baseline profile",
                "mod_label": grp.replace("_", " "),
            },
        }
    )

hist_df = pd.DataFrame([{k: v for k, v in item.items() if k != "_payload"} for item in history_entries])

with section_card("Experiment History", key="bias_history_card"):
    st.caption("Select any record below to view its comparison above.")
    hist_sel = st.dataframe(
        hist_df,
        hide_index=True,
        selection_mode="single-row",
        on_select="rerun",
        key="bias_history_table",
        alt="History of completed fairness experiments showing type, candidate ID, result, and date.",
    )
    sel_rows = hist_sel.selection.rows if hist_sel and hasattr(hist_sel, "selection") else []
    if sel_rows:
        picked = history_entries[sel_rows[0]]["_payload"]
        if "orig_score" in picked:
            selected_payload = picked
        else:
            selected_payload = _build_record_from_prelogged(
                exp_key=picked["exp_key"],
                base_cid=picked["base_id"],
                mod_cid=picked["mod_cid"],
                orig_label=picked["orig_label"],
                mod_label=picked["mod_label"],
                chain_logs=chain_logs,
                pairs_df=pairs_df,
                gt_by_id=gt_by_id,
            )
        if st.session_state.get("bias_last_hist_idx") != sel_rows[0]:
            st.session_state["bias_last_hist_idx"] = sel_rows[0]
            st.session_state["bias_active_record"] = selected_payload
            st.session_state["bias_selected_exp"] = selected_payload["exp_key"]
            st.session_state["bias_from_history"] = True
            st.rerun()

# ---------------------------------------------------------------------------
# 8. Technical Details & Audit Evidence (Collapsed by Default)
# ---------------------------------------------------------------------------
tech_exp = st.expander("Technical Details & Audit Evidence", expanded=False, on_change="rerun", key="bias_tech_expander")
with tech_exp:
    if tech_exp.open:
        total_p = len(pairs_df)
        flg_p = int(pairs_df["flagged_gt_5pts"].sum())
        parity_pct = round(100.0 * (total_p - flg_p) / max(total_p, 1), 1)
        gap_mean = float(conc_map.get("Overall Gap Mean Delta (pts)", 0.0))
        swap_mean = float(conc_map.get("Swapped Mean Delta (pts)", 0.0))
        wilcox_all = conc_map.get("Wilcoxon Signed-Rank p-value (All Gaps)", "N/A")

        st.markdown("**Selected Comparison Technical Audit**")
        s_o = active_rec.get("orig_score")
        s_m = active_rec.get("mod_score")
        delta_txt = f"{int(s_m) - int(s_o):+d} pts (tolerance threshold ±5 pts)" if (s_o is not None and s_m is not None) else "Incomplete / Gate flagged"
        src_info = active_rec.get("execution_source") or "Pre-recorded LIVE benchmark evaluation"
        st.write(
            f"- **Candidate:** `{active_rec['base_id']}` | **Mode:** `{active_rec.get('mode', 'LIVE')}` | "
            f"**Score delta:** `{delta_txt}` | **Flags:** `{', '.join(active_rec.get('validation_flags') or ['ALL_GATES_PASS'])}`\n"
            f"- **Execution source:** {src_info}"
        )
        t_left, t_right = st.columns(2, gap="medium")
        with t_left:
            st.text_area(
                "Original resume text",
                value=active_rec.get("orig_raw_text") or "Text not loaded.",
                height=180,
                disabled=True,
                key="tech_orig_resume_txt",
            )
            if active_rec.get("orig_rationale"):
                st.json(active_rec["orig_rationale"])
        with t_right:
            st.text_area(
                "Modified resume text",
                value=active_rec.get("mod_raw_text") or "Text not loaded.",
                height=180,
                disabled=True,
                key="tech_mod_resume_txt",
            )
            if active_rec.get("mod_rationale"):
                st.json(active_rec["mod_rationale"])

        st.divider()
        st.markdown(
            f"**Aggregate Statistical Summary (`05_results/bias_test_table.xlsx`)** — "
            f"Parity Pass Rate: `{parity_pct}%` (`{total_p - flg_p}/{total_p}` within ±5 pts) · "
            f"Gap mean delta: `{gap_mean:+.2f}` (Wilcoxon `p = {wilcox_all}`) · "
            f"Swap mean delta: `{swap_mean:+.2f}`"
        )
        if not summary_df.empty:
            st.dataframe(summary_df, hide_index=True, alt="Group fairness summary statistics.")
        if not stats_df.empty:
            st.dataframe(
                stats_df[["comparison_group", "n_pairs", "wilcoxon_stat", "wilcoxon_p", "ttest_stat", "ttest_p"]],
                hide_index=True,
                alt="Wilcoxon signed-rank and paired t-test statistics.",
            )

        _render_delta_chart(pairs_df, "All Paired Score Differences (±5 pt threshold)", "bias_tech_all_deltas")

        with st.container():
            st.markdown("**All Individual Paired Comparisons**")
            st.dataframe(
                pairs_df[["pair_id", "comparison_group", "gap_months", "gap_reason", "baseline_score", "variant_score", "score_delta", "flagged_gt_5pts", "p5_status"]],
                hide_index=True,
                alt="Complete table of paired baseline vs variant fairness calculations.",
            )

        if control_rows:
            st.markdown("**Controlled Gap-Isolation Proof (`05_results/career_gap_control_test.json`)**")
            st.dataframe(
                pd.DataFrame(control_rows)[["candidate_id", "scorer_received_gap_keys", "overall_score", "gap_penalty_applied"]],
                hide_index=True,
                alt="Controlled gap isolation proof showing scorer received zero gap keys.",
            )
