"""
CareerCompass Shared UI Components (`04_src/ui/components.py`)
==============================================================
Canonical light-minimal SaaS components used across all pages:
  - kpi_card, section_card, status_badge, skill_chip, score_bar,
    empty_state, page_header, render_sidebar_nav, render_pipeline_card
Includes compatibility wrappers for the remaining Phase 1 pages until
they are updated following Dashboard approval.
"""

from __future__ import annotations

import html
from contextlib import contextmanager
from typing import Any, Iterator

import streamlit as st

from ui.theme import PALETTE

# Focused 5-page navigation (other deliverable pages hidden from sidebar only)
NAV_ITEMS = [
    ("dashboard", "Dashboard", ":material/dashboard:"),
    ("jd_generator", "Job Descriptions", ":material/description:"),
    ("screening", "Resume Screening", ":material/fact_check:"),
    ("compare", "Compare", ":material/compare_arrows:"),
    ("bias_testing", "Bias Testing", ":material/balance:"),
]


def render_sidebar_nav(active_key: str) -> str:
    """Render narrow white sidebar with CareerCompass wordmark, existing pages, and tech toggle."""
    with st.sidebar:
        # Combine active-item CSS + wordmark in one block so no phantom gap appears below wordmark
        st.markdown(
            f"""
            <style>
            section[data-testid="stSidebar"] div.st-key-nav_{active_key} button,
            section[data-testid="stSidebar"] div.st-key-nav_{active_key} button:hover,
            section[data-testid="stSidebar"] div.st-key-nav_{active_key} button:active,
            section[data-testid="stSidebar"] div.st-key-nav_{active_key} button:focus {{
                background-color: #E8F0EF !important;
                color: {PALETTE['primary']} !important;
                font-weight: 600 !important;
                border: none !important;
                outline: none !important;
                box-shadow: none !important;
            }}
            section[data-testid="stSidebar"] div.st-key-nav_{active_key} button p {{
                font-weight: 600 !important;
                color: {PALETTE['primary']} !important;
            }}
            </style>
            <div class="cc-wordmark">CareerCompass</div>
            """,
            unsafe_allow_html=True,
        )

        with st.container(key="cc_sidebar_nav"):
            for key, label, icon in NAV_ITEMS:
                if st.button(label, icon=icon, key=f"nav_{key}", width="stretch"):
                    st.session_state["active_page"] = key
                    st.rerun()

        st.space("medium")
        st.divider()
        st.toggle(
            "Show technical details",
            value=False,
            key="show_tech_details",
            help="Show model name, gate pass/fail chart, latency, and validation logs.",
        )
        if st.session_state.get("storage_ephemeral_notice"):
            st.caption("Cloud session mode: edits last for this session only.")

    return st.session_state.get("active_page", active_key)


def page_header(
    title: str,
    subtitle: str | None = None,
    badge_text: str = "Actual data",
    badge_kind: str = "actual",
) -> None:
    """Render calm top bar with 26px semi-bold title, optional subtitle, and muted right pill."""
    cls_map = {
        "actual": "cc-badge-actual",
        "demo": "cc-badge-demo",
        "success": "cc-badge-success",
        "warn": "cc-badge-warn",
        "danger": "cc-badge-danger",
        "info": "cc-badge-info",
    }
    badge_cls = cls_map.get(badge_kind, "cc-badge-neutral")
    sub_html = (
        f'<p class="cc-page-sub">{html.escape(subtitle)}</p>' if subtitle else ""
    )
    st.markdown(
        f"""
        <div class="cc-topbar">
          <div>
            <h1 class="cc-page-title">{html.escape(title)}</h1>
            {sub_html}
          </div>
          <span class="cc-badge {badge_cls}">{html.escape(badge_text)}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def status_badge(text: str, kind: str = "neutral") -> str:
    """Return HTML for a muted, soft-tinted status badge."""
    cls_map = {
        "neutral": "cc-badge-neutral",
        "actual": "cc-badge-actual",
        "awaiting": "cc-badge-awaiting",
        "success": "cc-badge-success",
        "warn": "cc-badge-warn",
        "demo": "cc-badge-demo",
        "danger": "cc-badge-danger",
        "info": "cc-badge-info",
    }
    cls = cls_map.get(kind, "cc-badge-neutral")
    return f'<span class="cc-badge {cls}">{html.escape(text)}</span>'


def _kpi_card_html(
    label: str,
    value: str,
    sublabel: str = "",
    help_text: str | None = None,
    badge: str | None = None,
    badge_kind: str = "neutral",
) -> str:
    tip_html = (
        f' <span title="{html.escape(help_text)}" style="cursor:help;color:{PALETTE["text_muted"]};">&#9432;</span>'
        if help_text
        else ""
    )
    pill_html = status_badge(badge, kind=badge_kind) if badge else ""
    return (
        f'<div class="cc-kpi-card">'
        f'<div><div class="cc-kpi-label">{html.escape(label)}{tip_html}</div>'
        f'<div class="cc-kpi-val-row"><div class="cc-kpi-value">{html.escape(value)}</div>{pill_html}</div></div>'
        f'<div class="cc-kpi-sub">{html.escape(sublabel)}</div>'
        f'</div>'
    )


def kpi_card(
    label: str,
    value: str,
    sublabel: str = "",
    help_text: str | None = None,
    badge: str | None = None,
    badge_kind: str = "neutral",
) -> None:
    """Render a calm KPI card: label, big tabular number, optional inline pill, and sublabel."""
    st.markdown(_kpi_card_html(label, value, sublabel, help_text, badge, badge_kind), unsafe_allow_html=True)


def render_kpi_grid(items: list[dict[str, Any]]) -> None:
    """Render equal-width, equal-height KPI cards with consistent 24px gaps."""
    cards_html = "".join(
        _kpi_card_html(
            str(item["label"]),
            str(item["value"]),
            str(item.get("sublabel") or ""),
            item.get("help_text"),
            item.get("badge"),
            str(item.get("badge_kind") or "neutral"),
        )
        for item in items
    )
    st.markdown(f'<div class="cc-kpi-grid">{cards_html}</div>', unsafe_allow_html=True)


def render_card_callout(text: str) -> None:
    """Render a concise 1-line left-accent takeaway strip inside a card."""
    st.markdown(f'<div class="cc-callout">{html.escape(text)}</div>', unsafe_allow_html=True)


def render_semi_gauge_svg(
    score: float | None,
    subtitle: str = "Advisory match",
    size: int = 210,
) -> str:
    """Render a clean 180-degree SaaS semi-arc gauge for prominent matching/fairness scores."""
    r = 74
    cx, cy = 100, 96
    arc_len = 3.14159265 * r
    numeric = max(0.0, min(100.0, float(score))) if score is not None else 0.0
    fill_len = arc_len * (numeric / 100.0)
    if score is None:
        stroke_col = PALETTE["warning"]
        val_txt = "Review"
    elif numeric >= 85:
        stroke_col = PALETTE["primary"]
        val_txt = f"{int(round(numeric))}"
    elif numeric >= 70:
        stroke_col = PALETTE["success"]
        val_txt = f"{int(round(numeric))}"
    else:
        stroke_col = PALETTE["warning"]
        val_txt = f"{int(round(numeric))}"
    h = int(size * 0.58)
    arc_path = f"M {cx - r} {cy} A {r} {r} 0 0 1 {cx + r} {cy}"
    return (
        f'<svg width="{size}" height="{h}" viewBox="0 0 200 116" role="img" aria-label="{html.escape(subtitle)} {val_txt}">'
        f'<path d="{arc_path}" fill="none" stroke="#ECEAE4" stroke-width="14" stroke-linecap="round"/>'
        f'<path d="{arc_path}" fill="none" stroke="{stroke_col}" stroke-width="14" stroke-linecap="round" '
        f'stroke-dasharray="{fill_len:.1f} {arc_len:.1f}"/>'
        f'<text x="100" y="72" text-anchor="middle" fill="{PALETTE["text_secondary"]}" font-size="11.5" font-weight="500">{html.escape(subtitle)}</text>'
        f'<text x="100" y="102" text-anchor="middle" fill="{PALETTE["text_primary"]}" font-size="30" font-weight="700">{val_txt}'
        f'{"<tspan font-size=14 fill=" + PALETTE["text_muted"] + ">/100</tspan>" if score is not None else ""}</text>'
        f'</svg>'
    )


_SKILL_CATEGORIES: dict[str, tuple[str, ...]] = {
    "Languages & Frameworks": ("python", "fastapi", "django", "flask", "rest", "api", "sql", "javascript", "java"),
    "Data & Analytics": ("power bi", "tableau", "excel", "pandas", "numpy", "analytics", "statistics", "reporting", "dashboard"),
    "Databases & Cloud": ("postgres", "postgresql", "mysql", "mongodb", "aws", "docker", "kubernetes", "git", "linux", "ci/cd"),
    "QA, HR & Support": ("pytest", "selenium", "testing", "qa", "recruitment", "sourcing", "hris", "onboarding", "crm", "zendesk", "communication"),
}


def categorize_skill(skill: str) -> str:
    """Group a candidate skill into a clear recruiter-friendly category."""
    low = skill.strip().lower()
    for cat, kws in _SKILL_CATEGORIES.items():
        if any(k in low for k in kws):
            return cat
    return "Other Skills"


def render_skill_status_pill(label: str, state: str = "matched", tooltip: str = "") -> str:
    """Render a Matched / Partial / Missing visual skill pill."""
    cfg = {
        "matched": ("cc-chip cc-chip-match", "&#10003;"),
        "partial": ("cc-chip cc-chip-partial", "&#8776;"),
        "missing": ("cc-chip cc-chip-missing", "&#10005;"),
    }
    cls, icon = cfg.get(state, ("cc-chip", ""))
    tip = f' title="{html.escape(tooltip)}"' if tooltip else ""
    prefix = f"{icon} " if icon else ""
    return f'<span class="{cls}"{tip}>{prefix}{html.escape(label)}</span>'


@contextmanager
def section_card(title: str | None = None, key: str | None = None, stretch: bool = False) -> Iterator[None]:
    """Bordered white section card with unified 20px padding."""
    with st.container(
        border=True,
        key=key,
        height="stretch" if stretch else "content",
    ):
        if title:
            st.markdown(f'<div class="cc-card-title">{html.escape(title)}</div>', unsafe_allow_html=True)
        yield


def skill_chip(label: str, matched: bool = False, tooltip: str = "") -> str:
    """Return HTML for a single muted rounded skill chip."""
    cls = "cc-chip cc-chip-match" if matched else "cc-chip"
    tip = f' title="{html.escape(tooltip)}"' if tooltip else ""
    return f'<span class="{cls}"{tip}>{html.escape(label)}</span>'


def score_bar(score: float | None, label: str = "Advisory") -> str:
    """Return HTML for a thin single-colour slate-teal score bar."""
    pct = max(0.0, min(100.0, float(score))) if score is not None else 0.0
    txt = f"{label}: {int(round(pct))}/100" if score is not None else f"{label}: Needs review"
    return (
        f'<div class="cc-bar-track"><div class="cc-bar-fill" style="width:{pct:.1f}%;"></div></div>'
        f'<div style="font-size:12px;color:{PALETTE["text_secondary"]};font-weight:500;">{html.escape(txt)}</div>'
    )


def empty_state(
    title: str,
    message: str,
    button_label: str | None = None,
    button_key: str | None = None,
) -> bool:
    """Render a friendly empty-state card with an optional action button."""
    st.markdown(
        f"""
        <div class="cc-empty">
          <div style="font-size:15px;font-weight:600;color:{PALETTE['text_primary']};margin-bottom:4px;">
            {html.escape(title)}
          </div>
          <div style="font-size:13.5px;color:{PALETTE['text_secondary']};">{html.escape(message)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if button_label and button_key:
        return st.button(button_label, key=button_key, width="stretch")
    return False


_STATUS_KIND_MAP = {
    "Awaiting": "awaiting",
    "Shortlisted": "success",
    "On hold": "warn",
    "Rejected": "danger",
}


def _candidate_card_html(
    cid: str,
    role: str,
    score: float | None,
    skills: list[str],
    human_status: str,
    needs_review: bool,
) -> str:
    badge_kind = _STATUS_KIND_MAP.get(human_status, "awaiting")
    badge_html = status_badge(human_status, kind=badge_kind)
    chips = [skill_chip(s) for s in skills[:2] if s]
    if needs_review:
        chips.append(
            f'<span class="cc-chip" style="color:{PALETTE["text_secondary"]};border-style:dashed;" '
            f'title="Flagged for human check">Review check</span>'
        )
    chips_html = "".join(chips)
    bar_html = score_bar(score, label="Advisory")

    return (
        f'<div class="cc-pipe-card">'
        f'<div>'
        f'<div class="cc-pipe-header">'
        f'<strong style="color:{PALETTE["text_primary"]};font-size:14px;">{html.escape(cid)}</strong>'
        f'{badge_html}'
        f'</div>'
        f'<div style="font-size:12.5px;color:{PALETTE["text_secondary"]};">{html.escape(role)}</div>'
        f'{bar_html}'
        f'</div>'
        f'<div style="margin-top:8px;">{chips_html}</div>'
        f'</div>'
    )


def render_candidate_grid(candidates: list[dict[str, Any]]) -> None:
    """Render candidate cards in an equal-height 3-per-row grid with 24px gaps."""
    cards_html = "".join(
        _candidate_card_html(
            cid=str(c["cid"]),
            role=str(c["role"]),
            score=c.get("score"),
            skills=list(c.get("skills", [])),
            human_status=str(c.get("human_status", "Awaiting")),
            needs_review=bool(c.get("needs_review", False)),
        )
        for c in candidates
    )
    st.markdown(f'<div class="cc-cand-grid">{cards_html}</div>', unsafe_allow_html=True)


def render_pipeline_card(
    cid: str,
    role: str,
    score: float | None,
    skills: list[str],
    needs_review: bool,
    human_status: str = "Awaiting",
) -> None:
    """Render a single candidate card (backwards-compatible wrapper)."""
    st.markdown(
        _candidate_card_html(cid, role, score, skills, human_status, needs_review),
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Compatibility helpers for existing pages until Phase 1b restyle
# ---------------------------------------------------------------------------

def render_page_header(
    title: str,
    subtitle: str,
    badge_text: str = "Actual data",
    badge_kind: str = "actual",
) -> None:
    page_header(title, subtitle, badge_text=badge_text, badge_kind=badge_kind)


def render_kpi_card(
    label: str,
    value: str,
    sublabel: str = "",
    progress_pct: float | None = None,
    sparkline: list[float] | None = None,
    accent_gold: bool = False,
    ring_color: str = PALETTE["primary"],
) -> None:
    kpi_card(label, value, sublabel)


def render_empty_state(title: str, message: str) -> None:
    empty_state(title, message)


def render_score_ring_svg(score: float | None, size: int = 120, label: str = "Advisory") -> str:
    r = 44
    c = 2 * 3.14159265 * r
    numeric = max(0.0, min(100.0, float(score))) if score is not None else 0.0
    dash = c * (numeric / 100.0)
    center_txt = f"{int(round(numeric))}" if score is not None else "—"
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 112 112" role="img" aria-label="Advisory score {center_txt}">'
        f'<circle cx="56" cy="56" r="{r}" fill="none" stroke="#ECEAE4" stroke-width="8"/>'
        f'<circle cx="56" cy="56" r="{r}" fill="none" stroke="{PALETTE["primary"]}" stroke-width="8" '
        f'stroke-dasharray="{dash:.1f} {c:.1f}" stroke-linecap="round" transform="rotate(-90 56 56)"/>'
        f'<text x="56" y="56" text-anchor="middle" fill="{PALETTE["text_primary"]}" font-size="24" font-weight="600">{center_txt}</text>'
        f'<text x="56" y="72" text-anchor="middle" fill="{PALETTE["text_secondary"]}" font-size="11">{label}</text></svg>'
    )


def render_criterion_bars(
    criterion_scores: dict[str, Any],
    rubric: dict[str, Any],
    years_exp: float | None = None,
) -> None:
    items = [
        ("Must-have skills", criterion_scores.get("must_have_score", 0), rubric.get("must_have_skills_weight", 60)),
        (
            f"Relevant experience ({years_exp}y)" if years_exp is not None else "Relevant experience",
            criterion_scores.get("experience_score", 0),
            rubric.get("experience_weight", 25),
        ),
        ("Nice-to-have skills", criterion_scores.get("nice_to_have_score", 0), rubric.get("nice_to_have_weight", 15)),
    ]
    rows_html = []
    for title, val, max_val in items:
        v = float(val or 0)
        m = max(float(max_val or 1), 1.0)
        pct = max(0.0, min(100.0, (v / m) * 100.0))
        rows_html.append(
            f'<div style="margin-bottom:8px;">'
            f'<div style="display:flex;justify-content:space-between;font-size:13px;margin-bottom:3px;">'
            f'<span style="color:{PALETTE["text_secondary"]};">{html.escape(title)}</span>'
            f'<span style="color:{PALETTE["text_primary"]};font-weight:600;">{int(round(v))} / {int(round(m))}</span></div>'
            f'<div class="cc-bar-track" style="margin:0;"><div class="cc-bar-fill" style="width:{pct:.1f}%;"></div></div></div>'
        )
    st.markdown("".join(rows_html), unsafe_allow_html=True)


def render_continuity_badge(career_gaps: list[dict[str, Any]], compact: bool = False) -> None:
    if career_gaps:
        total_m = sum(int(g.get("duration_months", 0)) for g in career_gaps)
        reasons = ", ".join(str(g.get("stated_reason", "Not stated")) for g in career_gaps)
        text = (
            f"Continuity: Gap {total_m}m ({reasons}) · info only"
            if compact
            else f"Employment continuity: Gap {total_m}m ({reasons}) · informational only"
        )
        st.markdown(status_badge(text, "neutral"), unsafe_allow_html=True)
    else:
        text = (
            "Continuity: No breaks · info only"
            if compact
            else "Employment continuity: No breaks reported · informational only"
        )
        st.markdown(status_badge(text, "neutral"), unsafe_allow_html=True)


def render_skill_chips(
    skills: list[dict[str, Any]],
    highlight_set: set[str] | None = None,
    max_chips: int | None = None,
) -> None:
    if not skills:
        st.caption("No skills extracted.")
        return
    subset = skills[:max_chips] if max_chips else skills
    hl = {s.lower() for s in (highlight_set or set())}
    chips = []
    for s in subset:
        name = str(s.get("skill", s)) if isinstance(s, dict) else str(s)
        quote = str(s.get("evidence_quote", "")) if isinstance(s, dict) else ""
        chips.append(skill_chip(name, matched=name.lower() in hl, tooltip=quote))
    st.markdown("<div>" + "".join(chips) + "</div>", unsafe_allow_html=True)


def render_requirements_checklist(
    jd_dict: dict[str, Any],
    evidenced_skills: list[str],
    missing_must: list[str],
    wrapped: bool = False,
) -> None:
    ev_lower = {s.lower() for s in evidenced_skills}
    miss_lower = {s.lower() for s in missing_must}
    rows = []
    must_skills = jd_dict.get("must_have_skills", [])
    for idx, req in enumerate(must_skills):
        is_last = idx == len(must_skills) - 1
        border_css = "" if is_last else f"border-bottom:1px solid {PALETTE['border']};"
        if req.lower() in ev_lower and req.lower() not in miss_lower:
            icon = f'<span style="color:{PALETTE["success"]};font-weight:700;">&#10003;</span>'
            tag = status_badge("Matched", "success")
        else:
            icon = f'<span style="color:{PALETTE["text_muted"]};font-weight:700;">&#9675;</span>'
            tag = status_badge("Missing", "danger")
        rows.append(
            f'<div style="display:flex;justify-content:space-between;align-items:center;'
            f'padding:8px 0;{border_css}"><span>{icon} {html.escape(req)}</span>{tag}</div>'
        )
    content = "".join(rows)
    if wrapped:
        st.markdown(f'<div class="cc-card">{content}</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div>{content}</div>', unsafe_allow_html=True)


def render_gate_stepper(
    step_logs: list[dict[str, Any]],
    flags: list[str],
    human_review_required: bool,
) -> None:
    flag_str = " ".join(flags)
    g1_ok = "GATE1_" not in flag_str
    g2_ok = "GATE2_HALLUCINATION" not in flag_str
    g3_ok = "GATE3_BIAS_DISPARITY" not in flag_str
    g4_ok = ("GATE4_POLICY_FAIL" not in flag_str) and ("GATE1_P4_FAIL" not in flag_str)
    cols = st.columns(4)
    for col, (name, ok) in zip(cols, [("Gate 1", g1_ok), ("Gate 2", g2_ok), ("Gate 3", g3_ok), ("Gate 4", g4_ok and g1_ok)]):
        col.markdown(status_badge(f"{name}: {'Pass' if ok else 'Review'}", "success" if ok else "warn"), unsafe_allow_html=True)
