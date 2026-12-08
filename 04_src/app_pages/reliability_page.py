"""
Module 8: Reliability Page (Calm Light Minimal Design)
======================================================
Loads the previous real 10-run P2 consistency results from
05_results/reliability_10run.csv + reliability_summary.json, charts run-to-run
stability, and provides an interactive button to run P2 10 times on a chosen
resume (with rate-limit pacing & retry) and save live runs cleanly.
"""

from __future__ import annotations

import itertools
import json
import statistics
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

SRC_DIR = Path(__file__).resolve().parent.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from chain import CareerCompassChain, render_template  # noqa: E402
from ui.components import (  # noqa: E402
    empty_state,
    page_header,
    render_kpi_grid,
    section_card,
    status_badge,
)
from ui.theme import PALETTE, plotly_base_layout  # noqa: E402
from ui_helpers import (  # noqa: E402
    DEMO_RESULTS_DIR,
    RESULTS_DIR,
    ROOT_DIR,
    get_llm_client,
    load_ground_truth,
    load_jds,
    load_reliability_runs,
)
from validators import (  # noqa: E402
    P2Extraction,
    P3MatchScore,
    anonymise_resume,
    gate1_validate_schema,
    gate2_check_evidence_grounding,
)

page_header("Reliability", subtitle=None, badge_text="10-run P2 check", badge_kind="actual")

rel_df, rel_summary = load_reliability_runs()
show_tech = bool(st.session_state.get("show_tech_details", False))
gt_list = load_ground_truth()
gt_by_id = {r["record_id"]: r for r in gt_list}
jds = load_jds()


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


if rel_df.empty:
    empty_state(
        "No saved reliability runs yet",
        "Run the 10-repeat P2 check below to generate 05_results/reliability_10run.csv.",
    )
else:
    exact_pct = float(rel_summary.get("overall_exact_match_pct", 100.0))
    mean_jacc = float(rel_summary.get("overall_mean_jaccard", 1.0))
    mean_std = float(rel_summary.get("overall_mean_score_std_dev", 0.0))
    total_runs = int(rel_summary.get("total_runs", len(rel_df)))

    # 4 Equal KPI Cards
    render_kpi_grid(
        [
            {
                "label": "Saved runs",
                "value": f"{total_runs}",
                "sublabel": f"{rel_summary.get('runs_per_resume', 10)} repeats per resume",
            },
            {
                "label": "Exact skill match",
                "value": f"{exact_pct:.1f}%",
                "sublabel": "Compared to Run 1",
            },
            {
                "label": "Jaccard similarity",
                "value": f"{mean_jacc:.4f}",
                "sublabel": "Pairwise skill overlap",
            },
            {
                "label": "Score std dev",
                "value": f"{mean_std:.2f}",
                "sublabel": "0–100 advisory stability",
            },
        ]
    )

    per_resume = rel_summary.get("per_resume", [])
    with section_card("Saved batch summary (05_results/reliability_10run.csv)", key="rel_summary_card"):
        if per_resume:
            st.dataframe(
                pd.DataFrame(per_resume),
                hide_index=True,
                alt="Per-resume exact skill match, Jaccard similarity, score standard deviation, and mean latency.",
            )

        resumes_in_csv = sorted(rel_df["resume_id"].astype(str).unique().tolist())
        fig_lat = go.Figure()
        palette_seq = PALETTE["chart"]
        for i, cid in enumerate(resumes_in_csv):
            sub_raw = rel_df[rel_df["resume_id"] == cid]
            assert isinstance(sub_raw, pd.DataFrame)
            sub = sub_raw.sort_values("run_number")
            fig_lat.add_trace(
                go.Scatter(
                    x=sub["run_number"].tolist(),
                    y=(sub["latency_ms"] / 1000.0).round(2).tolist(),
                    mode="lines+markers",
                    name=f"{cid} latency (s)",
                    line={"color": palette_seq[i % len(palette_seq)], "width": 2.5},
                    marker={"size": 7},
                )
            )
        lat_layout = plotly_base_layout(height=270, title="Per-run execution latency (seconds)")
        lat_layout["xaxis"]["dtick"] = 1
        fig_lat.update_layout(**lat_layout)
        st.plotly_chart(
            fig_lat,
            config={"displayModeBar": False},
            key="rel_latency_chart",
            alt="Line chart showing latency per run across the 10-repeat reliability checks.",
        )

        with st.expander("View all saved run rows"):
            st.dataframe(
                rel_df,
                hide_index=True,
                alt="Row-level 10-run P2 reliability execution log.",
            )

        st.download_button(
            "Download reliability_10run.csv",
            data=rel_df.to_csv(index=False).encode("utf-8"),
            file_name="reliability_10run.csv",
            mime="text/csv",
            icon=":material/download:",
            key="rel_dl_csv",
        )

# Interactive On-Demand 10-Run P2 Consistency Runner
with section_card("Run main prompt (P2) 10 times on same input", key="rel_runner_card"):
    st.caption(
        "Runs P2 (+ Gate 1 & Gate 2 + P3 score tracking) repeatedly on one resume ONLY when clicked, "
        "using rate-limit pacing and automatic backoff."
    )
    subset_ids = [r["record_id"] for r in gt_list if r["base_id"] in [f"C{i:03d}" for i in range(1, 11)]]
    r1, r2, r3, r4 = st.columns([1.6, 0.8, 0.9, 1.3], vertical_alignment="bottom")
    target_cid = r1.selectbox("Candidate resume", subset_ids, index=0, key="rel_run_cid")
    n_repeats = int(r2.number_input("Repeats", min_value=2, max_value=10, value=10, step=1, key="rel_run_n"))
    run_mode = r3.selectbox("Mode", ["auto", "live", "mock"], index=0, key="rel_run_mode")
    run_btn = r4.button(
        f"Run P2 {n_repeats} times",
        type="primary",
        icon=":material/repeat:",
        width="stretch",
        key="rel_run_btn",
    )
    save_live = st.checkbox(
        "Overwrite 05_results/reliability_10run.csv if LIVE run completes (MOCK runs save only to 05_results/demo/)",
        value=True,
        key="rel_save_live",
    )

    if run_btn:
        rec = gt_by_id[target_cid]
        raw_text = (ROOT_DIR / rec["file_path"]).read_text(encoding="utf-8")
        anonymised_text, _ = anonymise_resume(raw_text, target_cid)
        jd_dict = jds[rec["role_key"]]
        rubric = jd_dict.get("scoring_rubric", {})

        client = get_llm_client(run_mode)
        chain = CareerCompassChain(client=client)

        prog = st.progress(0, text=f"Starting 0/{n_repeats} runs on {target_cid}...")
        rows: list[dict[str, Any]] = []
        skill_sets: list[set[str]] = []
        scores: list[int] = []
        latencies: list[float] = []

        for idx in range(1, n_repeats + 1):
            rendered_p2 = render_template(
                chain.t_p2,
                {
                    "CANDIDATE_ID": target_cid,
                    "ROLE_TITLE": jd_dict["role_title"],
                    "ANONYMISED_RESUME_TEXT": anonymised_text,
                },
            )
            resp_p2 = client.generate_json(
                "P2",
                rendered_p2,
                context={"candidate_id": target_cid, "resume_text": anonymised_text, "prompt_version": "v3", "attempt": 1},
            )
            total_lat = resp_p2.latency_ms
            g1_p2, p2_model, _ = gate1_validate_schema(resp_p2.text, P2Extraction)
            flags: list[str] = []
            skills_list: list[str] = []
            score_val: int | None = None

            if g1_p2 and p2_model is not None:
                g2_ok, _, _ = gate2_check_evidence_grounding(p2_model, anonymised_text)
                if not g2_ok:
                    flags.append("GATE2_FAIL")
                skills_list = [s.skill for s in p2_model.skills]

                rendered_p3 = render_template(
                    chain.t_p3,
                    {
                        "CANDIDATE_ID": target_cid,
                        "JD_JSON": json.dumps(jd_dict, indent=2),
                        "EXTRACTED_PROFILE_JSON": p2_model.model_dump_json(indent=2),
                        "MUST_HAVE_WEIGHT": rubric.get("must_have_skills_weight", 60),
                        "EXPERIENCE_WEIGHT": rubric.get("experience_weight", 25),
                        "NICE_TO_HAVE_WEIGHT": rubric.get("nice_to_have_weight", 15),
                    },
                )
                resp_p3 = client.generate_json(
                    "P3",
                    rendered_p3,
                    context={"candidate_id": target_cid, "jd_dict": jd_dict, "profile_dict": p2_model.model_dump(), "prompt_version": "v3", "attempt": 1},
                )
                total_lat += resp_p3.latency_ms
                g1_p3, p3_model, _ = gate1_validate_schema(resp_p3.text, P3MatchScore)
                if g1_p3 and p3_model is not None:
                    score_val = p3_model.overall_score
                else:
                    flags.append("GATE1_P3_FAIL")
            else:
                flags.append("GATE1_P2_FAIL")

            skill_sets.append({s.lower() for s in skills_list})
            if score_val is not None:
                scores.append(score_val)
            latencies.append(round(total_lat, 2))
            rows.append(
                {
                    "resume_id": target_cid,
                    "role_title": rec["role_title"],
                    "gap_type": rec["gap_type"],
                    "run_number": idx,
                    "extracted_skills": "; ".join(skills_list),
                    "skill_count": len(skills_list),
                    "score": score_val,
                    "latency_ms": round(total_lat, 2),
                    "validation_flags": "; ".join(flags) if flags else "ALL_GATES_PASS",
                    "mode": resp_p2.mode,
                }
            )
            prog.progress(int(100 * idx / n_repeats), text=f"Completed {idx}/{n_repeats} runs ({resp_p2.mode} mode)")

        ref_set = skill_sets[0]
        exact_pct_new = round(100.0 * sum(1 for s in skill_sets if s == ref_set) / n_repeats, 2)
        pair_j = [_jaccard(a, b) for a, b in itertools.combinations(skill_sets, 2)]
        mean_j_new = round(sum(pair_j) / len(pair_j), 4) if pair_j else 1.0
        std_new = round(statistics.stdev(scores), 4) if len(scores) > 1 else 0.0

        new_df = pd.DataFrame(rows)
        actual_mode = rows[0]["mode"] if rows else client.mode
        st.markdown(
            status_badge("DEMO DATA (MOCK)" if actual_mode == "MOCK" else "LIVE RUN", "demo" if actual_mode == "MOCK" else "actual"),
            unsafe_allow_html=True,
        )
        render_kpi_grid(
            [
                {"label": "Candidate tested", "value": target_cid, "sublabel": f"{n_repeats} runs ({actual_mode})"},
                {"label": "Exact skill match", "value": f"{exact_pct_new:.1f}%", "sublabel": "Compared to Run 1"},
                {"label": "Jaccard similarity", "value": f"{mean_j_new:.4f}", "sublabel": "Pairwise overlap"},
                {"label": "Score std dev", "value": f"{std_new:.2f}", "sublabel": f"Mean latency {statistics.mean(latencies)/1000.0:.2f}s"},
            ]
        )
        st.dataframe(new_df, hide_index=True, alt="Results from the on-demand repeat P2 consistency run.")

        if actual_mode == "MOCK":
            DEMO_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
            new_df.to_csv(DEMO_RESULTS_DIR / "reliability_10run_demo.csv", index=False)
            st.info("Saved simulated run strictly to 05_results/demo/reliability_10run_demo.csv (DEMO DATA).")
        elif save_live:
            new_df.to_csv(RESULTS_DIR / "reliability_10run.csv", index=False)
            new_summary = {
                "mode": "LIVE",
                "runs_per_resume": n_repeats,
                "total_runs": len(new_df),
                "overall_exact_match_pct": exact_pct_new,
                "overall_mean_jaccard": mean_j_new,
                "overall_mean_score_std_dev": std_new,
                "per_resume": [
                    {
                        "resume_id": target_cid,
                        "n_runs": n_repeats,
                        "exact_match_pct": exact_pct_new,
                        "mean_jaccard_similarity": mean_j_new,
                        "mean_score": round(statistics.mean(scores), 2) if scores else None,
                        "score_std_dev": std_new,
                        "mean_latency_ms": round(statistics.mean(latencies), 2),
                        "mode": "LIVE",
                    }
                ],
            }
            (RESULTS_DIR / "reliability_summary.json").write_text(json.dumps(new_summary, indent=2), encoding="utf-8")
            load_reliability_runs.clear()
            st.success("Saved LIVE run to 05_results/reliability_10run.csv and reliability_summary.json.")

if show_tech:
    with st.expander("Technical details · Reliability JSON summary", expanded=True):
        st.json(rel_summary)
