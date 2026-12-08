"""
CareerCompass — Case Study 84 Streamlit Dashboard Entry Point
=============================================================
Slim sidebar navigation across Phase 1 modules (with Phase 2/3 items marked
"Coming soon"), unified deep-ink-navy theme, and strictly advisory HITL design.

Run with:
  .venv/bin/streamlit run 04_src/app.py
"""

from __future__ import annotations

import hmac
import runpy
import sys
from pathlib import Path

import streamlit as st

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from llm_client import get_config_value  # noqa: E402
from ui.components import render_sidebar_nav  # noqa: E402
from ui.theme import inject_theme_css  # noqa: E402

st.set_page_config(
    page_title="CareerCompass — Recruitment Analytics",
    page_icon=":material/explore:",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_theme_css()

# Optional shared access password when APP_PASSWORD is set in st.secrets or env
_expected_pw = get_config_value("APP_PASSWORD", "")
if _expected_pw and not st.session_state.get("app_authenticated", False):
    _, mid, _ = st.columns([1.0, 1.3, 1.0])
    with mid:
        with st.container(border=True, key="app_auth_card"):
            st.markdown("### CareerCompass Access")
            st.caption("Enter the workspace password to continue.")
            entered = st.text_input("Access password", type="password", key="app_auth_input")
            if st.button("Unlock", type="primary", width="stretch", key="app_auth_btn"):
                if hmac.compare_digest(entered, _expected_pw):
                    st.session_state["app_authenticated"] = True
                    st.rerun()
                else:
                    st.error("Incorrect password.")
    st.stop()

st.session_state.setdefault("active_page", "dashboard")

PAGE_FILES = {
    "dashboard": SRC_DIR / "app_pages" / "overview.py",
    "jd_generator": SRC_DIR / "app_pages" / "jd_generator.py",
    "screening": SRC_DIR / "app_pages" / "screening.py",
    "compare": SRC_DIR / "app_pages" / "candidate_comparison.py",
    "bias_testing": SRC_DIR / "app_pages" / "bias_testing.py",
}

active = render_sidebar_nav(st.session_state["active_page"])
target_file = PAGE_FILES.get(active, PAGE_FILES["dashboard"])
runpy.run_path(str(target_file), run_name="__main__")
