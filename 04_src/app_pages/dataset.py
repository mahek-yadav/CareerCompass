"""
Module 6: Synthetic Dataset Browser (Calm Light Minimal Design)
===============================================================
Browse the synthetic Chennai resumes in 03_data/ with role, gap-type, and
variant filters, equal KPI cards, raw vs anonymised preview, and downloads.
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
    empty_state,
    page_header,
    render_kpi_grid,
    section_card,
)
from ui_helpers import ROOT_DIR, load_ground_truth  # noqa: E402
from validators import anonymise_resume  # noqa: E402

page_header("Dataset", subtitle=None, badge_text="Synthetic corpus", badge_kind="info")

gt_list = load_ground_truth()
gt_df = pd.DataFrame(gt_list)

# Compact Filter Row
with st.container(key="ds_filter_row"):
    f1, f2, f3 = st.columns(3)
    roles = ["All roles"] + sorted(gt_df["role_title"].unique().tolist())
    gap_types = ["All gap types"] + sorted(gt_df["gap_type"].unique().tolist())
    variants = ["All variants"] + sorted(gt_df["variant"].unique().tolist())

    sel_role = f1.selectbox("Role", roles, key="ds_role")
    sel_gap = f2.selectbox("Career gap type", gap_types, key="ds_gap")
    sel_var = f3.selectbox("Variant category", variants, key="ds_var")

filtered = gt_df.copy()
if sel_role != "All roles":
    filtered = filtered[filtered["role_title"] == sel_role]
if sel_gap != "All gap types":
    filtered = filtered[filtered["gap_type"] == sel_gap]
if sel_var != "All variants":
    filtered = filtered[filtered["variant"] == sel_var]

# Count KPI Cards — equal width, equal height, 24px gap
total_f = len(filtered)
base_f = int((filtered["variant"] == "base").sum())
gap_f = int(filtered["variant"].str.startswith("gap_pair_").sum())
swap_f = int((filtered["variant"] == "name_gender_swapped").sum())

render_kpi_grid(
    [
        {
            "label": "Filtered resumes",
            "value": str(total_f),
            "sublabel": f"Of {len(gt_df)} synthetic resumes",
        },
        {
            "label": "Base resumes",
            "value": str(base_f),
            "sublabel": "Original candidate profiles",
        },
        {
            "label": "Career-gap variants",
            "value": str(gap_f),
            "sublabel": "Matched gap test sets",
        },
        {
            "label": "Swapped copies",
            "value": str(swap_f),
            "sublabel": "Name & gender swap check",
        },
    ]
)

if filtered.empty:
    with section_card(key="ds_empty_card"):
        empty_state("No resumes match these filters", "Adjust one or more filter dropdowns above.")
    st.stop()

display_df = filtered.copy()
display_df["true_skills"] = display_df["true_skills"].apply(
    lambda x: ", ".join(x) if isinstance(x, list) else str(x)
)

with section_card(key="ds_registry_card"):
    top_l, top_r = st.columns([3, 1.3], vertical_alignment="center")
    with top_l:
        st.markdown('<div class="cc-card-title" style="margin:0;font-size:15px;">Resume registry</div>', unsafe_allow_html=True)
    with top_r:
        st.download_button(
            "Download filtered CSV",
            data=display_df.to_csv(index=False).encode("utf-8"),
            file_name="careercompass_filtered_dataset.csv",
            mime="text/csv",
            icon=":material/download:",
            width="stretch",
            key="ds_csv_dl",
        )
    st.dataframe(
        display_df[
            [
                "record_id",
                "base_id",
                "role_title",
                "variant",
                "gap_type",
                "gap_months",
                "gap_reason",
                "true_years_experience",
                "true_skills",
            ]
        ],
        hide_index=True,
        alt="Filterable table of synthetic Chennai resumes with ground-truth skill and career-gap metadata.",
    )

with section_card("Inspect & download resume", key="ds_inspect_card"):
    chosen_id = st.selectbox(
        "Select resume ID",
        filtered["record_id"].tolist(),
        key="ds_inspect_id",
    )
    chosen_row = filtered[filtered["record_id"] == chosen_id].iloc[0]
    file_path = ROOT_DIR / chosen_row["file_path"]
    raw_text = file_path.read_text(encoding="utf-8")
    anon_text, pii_info = anonymise_resume(raw_text, chosen_id)

    with st.container(key="ds_preview_row"):
        col_r, col_a = st.columns(2)
        with col_r:
            st.text_area("Raw synthetic resume (.txt)", raw_text, height=250, key="ds_raw_view")
        with col_a:
            st.text_area(
                f"Anonymised text (stripped: {', '.join(pii_info['removed_fields'])})",
                anon_text,
                height=250,
                key="ds_anon_view",
            )
    st.download_button(
        f"Download {file_path.name}",
        data=raw_text.encode("utf-8"),
        file_name=file_path.name,
        mime="text/plain",
        icon=":material/download:",
        key="ds_txt_dl",
    )
