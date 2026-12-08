"""
CareerCompass Light Minimal Theme Tokens & Global CSS (`04_src/ui/theme.py`)
=============================================================================
Warm off-white (#F7F6F3) editorial surface with deep slate-teal (#2F5D62)
and soft sand (#C8A96A) accents. Zero gradients, zero glow, >=4.5:1 contrast.
"""

from __future__ import annotations

from typing import Any

import streamlit as st

PALETTE = {
    "bg": "#F7F6F3",
    "surface": "#FFFFFF",
    "raised": "#F2F0EC",
    "border": "#E8E6E1",
    "primary": "#2F5D62",
    "accent_start": "#2F5D62",
    "accent_end": "#2F5D62",
    "sand": "#C8A96A",
    "gold": "#C8A96A",
    "text_primary": "#1F2937",
    "text_secondary": "#5F6672",
    "text_muted": "#6B7280",
    "success": "#5E9C7E",
    "warning": "#C9A25B",
    "danger": "#C2706B",
    "awaiting": "#B8B2A7",
    "info": "#7FA6A0",
    "chart": ["#2F5D62", "#7FA6A0", "#C8A96A", "#B8B2A7", "#C98B84"],
}


def inject_theme_css() -> None:
    """Inject calm light-theme CSS variables, Inter typography, and clean card spacing."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        :root {
            --cc-bg: #F7F6F3;
            --cc-surface: #FFFFFF;
            --cc-raised: #F2F0EC;
            --cc-border: #E8E6E1;
            --cc-primary: #2F5D62;
            --cc-primary-tint: #E8F0EF;
            --cc-sand: #C8A96A;
            --cc-text: #1F2937;
            --cc-text-sec: #5F6672;
            --cc-text-muted: #6B7280;
            --cc-success: #5E9C7E;
            --cc-warning: #C9A25B;
            --cc-danger: #C2706B;
            --cc-awaiting: #B8B2A7;
            --cc-radius: 14px;
            --cc-gap: 24px;
            --cc-pad: 20px;
            --cc-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
        }

        html, body, [class*="css"], .stApp {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            font-size: 16px;
            background-color: var(--cc-bg);
            color: var(--cc-text);
            font-variant-numeric: tabular-nums;
        }

        /* Hide Deploy button, toolbar clutter & footer */
        [data-testid="stAppDeployButton"],
        [data-testid="stMainMenu"],
        footer {
            display: none !important;
        }

        .main .block-container,
        [data-testid="stMainBlockContainer"] {
            max-width: 1320px;
            padding-top: 2.25rem;
            padding-bottom: 3rem;
        }

        /* Consistent 24px gaps between major page rows and side-by-side columns */
        [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"],
        [data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] {
            gap: 24px !important;
        }

        .st-key-ov_charts_row [data-testid="stHorizontalBlock"],
        .st-key-ov_kpi_row [data-testid="stHorizontalBlock"],
        [class*="_row"] [data-testid="stHorizontalBlock"] {
            gap: 24px !important;
            align-items: stretch !important;
        }

        .st-key-ov_charts_row [data-testid="stColumn"],
        [class*="_row"] [data-testid="stColumn"] {
            display: flex;
            flex-direction: column;
        }

        /* Narrow white sidebar */
        section[data-testid="stSidebar"] {
            background-color: #FFFFFF;
            border-right: 1px solid var(--cc-border);
        }

        section[data-testid="stSidebar"] .block-container,
        section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
            padding-top: 1.1rem;
        }

        section[data-testid="stSidebar"] div[data-testid="stVerticalBlock"] {
            gap: 10px !important;
        }

        .st-key-cc_sidebar_nav div[data-testid="stVerticalBlock"] {
            gap: 8px !important;
        }

        /* Sidebar navigation buttons — soft padding, no borders/outlines */
        section[data-testid="stSidebar"] .stButton button {
            justify-content: flex-start !important;
            text-align: left !important;
            background-color: transparent;
            border: none !important;
            outline: none !important;
            border-radius: 10px !important;
            color: var(--cc-text-sec) !important;
            font-size: 0.9rem !important;
            font-weight: 500 !important;
            padding: 0.65rem 0.9rem !important;
            box-shadow: none !important;
            transition: background 140ms ease, color 140ms ease;
        }

        section[data-testid="stSidebar"] .stButton button > div {
            justify-content: flex-start !important;
            width: 100%;
        }

        section[data-testid="stSidebar"] .stButton button:hover {
            background: #F4F3EF !important;
            color: var(--cc-text) !important;
            border: none !important;
        }

        section[data-testid="stSidebar"] .stButton button:focus:not(:focus-visible),
        section[data-testid="stSidebar"] .stButton button:active {
            border: none !important;
            outline: none !important;
            box-shadow: none !important;
        }

        /* Primary CTA buttons: flat solid slate-teal, crisp white text */
        button[kind="primary"] {
            background: var(--cc-primary) !important;
            color: #FFFFFF !important;
            border: 1px solid var(--cc-primary) !important;
            font-weight: 500 !important;
            box-shadow: none !important;
        }

        button[kind="primary"]:hover {
            background: #264D51 !important;
        }

        /* Accessible focus indicator */
        button:focus-visible, input:focus-visible, select:focus-visible, textarea:focus-visible {
            outline: 2px solid var(--cc-primary) !important;
            outline-offset: 2px !important;
        }

        /* Unified white cards: 1px #E8E6E1 border, 14px radius, 20px padding */
        div[data-testid="stVerticalBlockBorderWrapper"],
        [class*="st-key-"][class*="_card"] {
            background-color: var(--cc-surface) !important;
            border: 1px solid var(--cc-border) !important;
            border-radius: var(--cc-radius) !important;
            box-shadow: var(--cc-shadow) !important;
            padding: var(--cc-pad) !important;
        }

        [class*="st-key-"][class*="_card"] div[data-testid="stVerticalBlock"] {
            gap: 14px !important;
        }

        div[data-testid="stExpander"] {
            background-color: var(--cc-surface);
            border: 1px solid var(--cc-border);
            border-radius: var(--cc-radius);
            box-shadow: var(--cc-shadow);
        }

        /* Wordmark — compact bottom gap before nav */
        .cc-wordmark {
            font-size: 1.1rem;
            font-weight: 700;
            color: var(--cc-text);
            letter-spacing: -0.02em;
            padding: 0 0.5rem 0.65rem 0.5rem;
            margin-bottom: 10px;
            border-bottom: 1px solid var(--cc-border);
        }

        /* Top bar */
        .cc-topbar {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
            padding-bottom: 0.85rem;
            margin-bottom: 0;
            border-bottom: 1px solid var(--cc-border);
        }
        .cc-topbar h1.cc-page-title,
        h1.cc-page-title {
            font-size: 26px !important;
            font-weight: 600 !important;
            color: var(--cc-text) !important;
            margin: 0 !important;
            padding: 0 !important;
            letter-spacing: -0.02em;
            line-height: 1.25 !important;
        }
        .cc-page-sub {
            font-size: 13.5px;
            color: var(--cc-text-sec);
            margin: 0.2rem 0 0 0;
        }

        /* Soft muted pills */
        .cc-badge {
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            padding: 2px 9px;
            border-radius: 999px;
            font-size: 11px;
            font-weight: 500;
            white-space: normal;
            max-width: 100%;
            line-height: 1.4;
        }
        .cc-topbar .cc-badge {
            white-space: nowrap;
        }
        .cc-badge-actual, .cc-badge-neutral {
            background: #F1EFEA;
            color: #6B7280;
            border: 1px solid var(--cc-border);
        }
        .cc-badge-awaiting {
            background: rgba(184, 178, 167, 0.18);
            color: #57534E;
            border: 1px solid rgba(184, 178, 167, 0.45);
        }
        .cc-badge-success {
            background: rgba(94, 156, 126, 0.14);
            color: #2E644A;
            border: 1px solid rgba(94, 156, 126, 0.34);
        }
        .cc-badge-warn, .cc-badge-demo {
            background: rgba(201, 162, 91, 0.16);
            color: #70531C;
            border: 1px solid rgba(201, 162, 91, 0.38);
        }
        .cc-badge-danger {
            background: rgba(194, 112, 107, 0.14);
            color: #7B3330;
            border: 1px solid rgba(194, 112, 107, 0.36);
        }
        .cc-badge-info {
            background: rgba(47, 93, 98, 0.10);
            color: #24494D;
            border: 1px solid rgba(47, 93, 98, 0.24);
        }

        /* KPI cards — equal width, 24px gap, equal height per row, 20px padding */
        .cc-kpi-grid {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 24px;
            align-items: stretch;
        }
        @media (max-width: 960px) {
            .cc-kpi-grid {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }
        }
        @media (max-width: 560px) {
            .cc-kpi-grid {
                grid-template-columns: 1fr;
            }
        }

        .cc-kpi-card {
            background: var(--cc-surface);
            border: 1px solid var(--cc-border);
            border-radius: var(--cc-radius);
            padding: var(--cc-pad);
            box-shadow: var(--cc-shadow);
            height: 100%;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            box-sizing: border-box;
        }
        .cc-kpi-label {
            font-size: 13px;
            font-weight: 500;
            color: var(--cc-text-sec);
            margin-bottom: 8px;
        }
        .cc-kpi-val-row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            margin-bottom: 6px;
        }
        .cc-kpi-value {
            font-size: 30px;
            font-weight: 600;
            color: var(--cc-text);
            line-height: 1.15;
            font-variant-numeric: tabular-nums;
        }
        .cc-kpi-sub {
            font-size: 12.5px;
            color: var(--cc-text-muted);
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        /* Insight callout strip (inspired by modern SaaS analytics cards) */
        .cc-callout {
            background: #F7F6F3;
            border-left: 3px solid var(--cc-primary);
            border-radius: 8px;
            padding: 10px 14px;
            font-size: 13px;
            color: var(--cc-text-sec);
            line-height: 1.45;
            margin-top: 8px;
        }
        .cc-callout strong {
            color: var(--cc-text);
        }

        /* Section & Candidate cards */
        .cc-card {
            background: var(--cc-surface);
            border: 1px solid var(--cc-border);
            border-radius: var(--cc-radius);
            padding: var(--cc-pad);
            box-shadow: var(--cc-shadow);
            margin-bottom: 16px;
        }
        .cc-card-title {
            font-size: 14px;
            font-weight: 600;
            color: var(--cc-text);
            margin: 0 0 8px 0;
        }

        /* 3-per-row equal-height candidate grid inside Candidates card */
        .cc-cand-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 24px;
            align-items: stretch;
        }
        @media (max-width: 1024px) {
            .cc-cand-grid {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }
        }
        @media (max-width: 640px) {
            .cc-cand-grid {
                grid-template-columns: 1fr;
            }
        }

        .cc-pipe-card {
            background: var(--cc-surface);
            border: 1px solid var(--cc-border);
            border-radius: var(--cc-radius);
            padding: var(--cc-pad);
            box-shadow: var(--cc-shadow);
            height: 100%;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            box-sizing: border-box;
        }
        .cc-pipe-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            margin-bottom: 4px;
        }
        .cc-bar-track {
            width: 100%;
            height: 5px;
            background: #ECEAE4;
            border-radius: 999px;
            overflow: hidden;
            margin: 10px 0 6px 0;
        }
        .cc-bar-fill {
            height: 100%;
            border-radius: 999px;
            background: var(--cc-primary);
        }

        .cc-chip {
            display: inline-block;
            background: #F4F2ED;
            border: 1px solid var(--cc-border);
            color: var(--cc-text);
            border-radius: 999px;
            padding: 2px 9px;
            font-size: 12px;
            font-weight: 500;
            margin: 4px 4px 0 0;
        }
        .cc-chip-match {
            background: rgba(94, 156, 126, 0.13);
            border-color: rgba(94, 156, 126, 0.34);
            color: #2E644A;
        }
        .cc-chip-partial {
            background: rgba(201, 162, 91, 0.15);
            border-color: rgba(201, 162, 91, 0.38);
            color: #70531C;
        }
        .cc-chip-missing {
            background: rgba(194, 112, 107, 0.13);
            border-color: rgba(194, 112, 107, 0.35);
            color: #7B3330;
        }

        /* Decisions empty state */
        .cc-decisions-empty {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            min-height: 210px;
            padding: 12px 8px 4px 8px;
        }
        .cc-decisions-empty-num {
            font-size: 46px;
            font-weight: 600;
            color: var(--cc-text);
            line-height: 1.1;
            margin-bottom: 6px;
        }
        .cc-decisions-empty-text {
            font-size: 14px;
            color: var(--cc-text-sec);
        }

        .cc-empty {
            background: var(--cc-surface);
            border: 1px dashed var(--cc-border);
            border-radius: var(--cc-radius);
            padding: 24px 16px;
            text-align: center;
            color: var(--cc-text-sec);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def plotly_base_layout(height: int = 280, title: str | None = None) -> dict[str, Any]:
    """Return calm light-mode Plotly layout: transparent bg, faint horizontal gridlines only."""
    layout: dict[str, Any] = {
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "font": {"family": "Inter, sans-serif", "color": PALETTE["text_primary"], "size": 12},
        "height": height,
        "margin": {"l": 24, "r": 16, "t": 36 if title else 12, "b": 24},
        "hoverlabel": {
            "bgcolor": "#FFFFFF",
            "bordercolor": PALETTE["border"],
            "font": {"color": PALETTE["text_primary"], "size": 12},
        },
        "xaxis": {
            "showgrid": False,
            "zeroline": False,
            "tickfont": {"color": PALETTE["text_secondary"], "size": 12},
        },
        "yaxis": {
            "showgrid": True,
            "gridcolor": "rgba(232, 230, 225, 0.8)",
            "zeroline": False,
            "tickfont": {"color": PALETTE["text_secondary"], "size": 12},
        },
        "legend": {
            "font": {"color": PALETTE["text_secondary"], "size": 12},
            "bgcolor": "rgba(0,0,0,0)",
        },
    }
    if title:
        layout["title"] = {
            "text": title,
            "font": {"size": 14, "color": PALETTE["text_primary"], "weight": 600},
            "x": 0.0,
        }
    return layout
