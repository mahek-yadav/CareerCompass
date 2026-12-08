"""
Module 5: Prompt Engineering Library (Calm Light Minimal Design)
=================================================================
Displays all 5 CareerCompass prompts (P1-P5) with their 6 structured blocks
(Role, Context, Task, Constraints, Examples, Format), [PLACEHOLDER] templates,
JSON schemas, version history (v1, v2, v3), sample input/output, and downloads.
"""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

import streamlit as st

SRC_DIR = Path(__file__).resolve().parent.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from ui.components import (  # noqa: E402
    page_header,
    render_kpi_grid,
    section_card,
    skill_chip,
    status_badge,
)
from ui.theme import PALETTE  # noqa: E402
from ui_helpers import ROOT_DIR, parse_prompt_blocks  # noqa: E402

PROMPTS_DIR = ROOT_DIR / "02_prompts"
TEMPLATES_DIR = PROMPTS_DIR / "templates"
SCHEMAS_DIR = PROMPTS_DIR / "schemas"

PROMPT_CATALOG = [
    {
        "id": "P1",
        "title": "Job Description Drafter",
        "template_file": "p1_jd_drafter.txt",
        "schema_file": "p1_jd_schema.json",
        "md_heading": "## Prompt 1 (`P1`)",
        "history_heading": "## P1 —",
    },
    {
        "id": "P2",
        "title": "Skill & Experience Extractor (Main)",
        "template_file": "p2_skill_extractor.txt",
        "schema_file": "p2_extraction_schema.json",
        "md_heading": "## Prompt 2 (`P2`)",
        "history_heading": "## P2 —",
    },
    {
        "id": "P3",
        "title": "Requirement Matcher & Scorer",
        "template_file": "p3_matcher_scorer.txt",
        "schema_file": "p3_match_schema.json",
        "md_heading": "## Prompt 3 (`P3`)",
        "history_heading": "## P3 —",
    },
    {
        "id": "P4",
        "title": "Recruiter Summary Writer",
        "template_file": "p4_summary_writer.txt",
        "schema_file": "p4_summary_schema.json",
        "md_heading": "## Prompt 4 (`P4`)",
        "history_heading": "## P4 —",
    },
    {
        "id": "P5",
        "title": "Career-Gap Fairness Protocol",
        "template_file": "p5_career_gap_fairness.txt",
        "schema_file": "p5_fairness_schema.json",
        "md_heading": "## Prompt 5 (`P5`)",
        "history_heading": "## P5 —",
    },
]
PROMPT_BY_ID = {p["id"]: p for p in PROMPT_CATALOG}

page_header("Prompt library", subtitle=None, badge_text="5 prompts · v3", badge_kind="info")

render_kpi_grid(
    [
        {"label": "Prompts in workflow", "value": "5", "sublabel": "P1 JD to P5 Fairness"},
        {"label": "Building blocks", "value": "6", "sublabel": "Role to Format structure"},
        {"label": "Active prompt version", "value": "v3", "sublabel": "Career-gap isolation enabled"},
        {"label": "Validation gates", "value": "4", "sublabel": "Schema, evidence, parity, policy"},
    ]
)

selected_pid = st.segmented_control(
    "Select prompt",
    options=[p["id"] for p in PROMPT_CATALOG],
    default="P2",
    required=True,
    format_func=lambda pid: f"{pid} · {PROMPT_BY_ID[pid]['title']}",
    label_visibility="collapsed",
    key="pl_selected_pid",
)
meta = PROMPT_BY_ID[selected_pid or "P2"]

template_text = (TEMPLATES_DIR / meta["template_file"]).read_text(encoding="utf-8")
schema_text = (SCHEMAS_DIR / meta["schema_file"]).read_text(encoding="utf-8")
library_md = (PROMPTS_DIR / "prompt_library.md").read_text(encoding="utf-8")
history_md = (PROMPTS_DIR / "version_history.md").read_text(encoding="utf-8")


def _extract_md_section(full_md: str, start_prefix: str) -> str:
    lines = full_md.splitlines()
    collecting = False
    out: list[str] = []
    for ln in lines:
        if ln.startswith(start_prefix):
            collecting = True
            continue
        if collecting and ln.startswith("## "):
            break
        if collecting:
            out.append(ln)
    return "\n".join(out).strip()


# 1. Six Building Blocks Card
blocks = parse_prompt_blocks(template_text)
with section_card(f"{meta['id']} · 6 Building Blocks", key="pl_blocks_card"):
    col_a, col_b = st.columns(2)
    block_order = [
        ("ROLE", "1. Role", col_a),
        ("CONTEXT", "2. Context", col_b),
        ("TASK", "3. Task", col_a),
        ("CONSTRAINTS", "4. Constraints", col_b),
        ("EXAMPLES", "5. Examples", col_a),
        ("FORMAT", "6. Format", col_b),
    ]
    for blk_key, blk_title, target_col in block_order:
        content = blocks.get(blk_key, "")
        with target_col:
            st.markdown(status_badge(blk_title, "info"), unsafe_allow_html=True)
            st.markdown(
                f"<pre style='background:#F7F6F3;border:1px solid {PALETTE['border']};"
                f"border-radius:10px;padding:12px;font-size:12.5px;line-height:1.45;"
                f"white-space:pre-wrap;color:{PALETTE['text_primary']};margin:6px 0 12px 0;'>"
                f"{html.escape(content)}</pre>",
                unsafe_allow_html=True,
            )

# 2. Full Template + [PLACEHOLDER] Variables + Copy / Download
placeholders = sorted(set(re.findall(r"\[[A-Z0-9_]+\]", template_text)))
placeholders = [p for p in placeholders if p not in ("[ROLE]", "[CONTEXT]", "[TASK]", "[CONSTRAINTS]", "[EXAMPLES]", "[FORMAT]")]

with section_card(f"Template · {meta['template_file']}", key="pl_template_card"):
    if placeholders:
        chips = "".join(skill_chip(p, matched=True) for p in placeholders)
        st.markdown(
            f"<div style='margin-bottom:8px;'><span style='font-size:12.5px;color:{PALETTE['text_secondary']};"
            f"margin-right:6px;'>Placeholders:</span>{chips}</div>",
            unsafe_allow_html=True,
        )
    st.code(template_text, language="text")
    st.download_button(
        f"Download {meta['template_file']}",
        data=template_text.encode("utf-8"),
        file_name=meta["template_file"],
        mime="text/plain",
        icon=":material/download:",
        key=f"pl_dl_txt_{meta['id']}",
    )

# 3. JSON Schema & Sample Input/Output Side-by-Side
with st.container(key="pl_schema_row"):
    s_left, s_right = st.columns(2)
    with s_left:
        with section_card(f"JSON Schema · {meta['schema_file']}", key="pl_schema_card", stretch=True):
            st.code(schema_text, language="json")
            st.download_button(
                f"Download {meta['schema_file']}",
                data=schema_text.encode("utf-8"),
                file_name=meta["schema_file"],
                mime="application/json",
                icon=":material/download:",
                key=f"pl_dl_json_{meta['id']}",
            )
    with s_right:
        with section_card("Sample input & output", key="pl_sample_card", stretch=True):
            sec_md = _extract_md_section(library_md, meta["md_heading"])
            if "### Sample Input & Output" in sec_md:
                sample_part = sec_md.split("### Sample Input & Output", 1)[1].strip()
                st.markdown(sample_part)
            else:
                st.markdown(sec_md)

# 4. Version History (v1 -> v2 -> v3)
with section_card(f"Version history · {meta['id']} (v1 → v2 → v3)", key="pl_history_card"):
    ver_sec = _extract_md_section(history_md, meta["history_heading"])
    st.markdown(ver_sec)

show_tech = bool(st.session_state.get("show_tech_details", False))
with st.expander("Full prompt changelog (v1 → v2 → v3)", expanded=show_tech):
    st.markdown(history_md)
