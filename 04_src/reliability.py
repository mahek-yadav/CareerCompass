"""
CareerCompass 10-Run Reliability Test for Main Prompt P2 (Phase 6)
==================================================================
Runs the main prompt (P2: Skill & Experience Extractor) + P3 scorer
10 consecutive times on 2 representative synthetic Chennai resumes
from the 60-resume subset (C001 no gap, C003 14m gap -> 20 total runs)
and measures:
  - Exact skill-set match % (compared to Run 1)
  - Mean pairwise Jaccard similarity of extracted skill sets
  - Score standard deviation (0-100) across the 10 runs
  - Mean latency (ms)

Outputs:
  - 05_results/reliability_10run.csv
  - 05_results/reliability_summary.json
"""

from __future__ import annotations

import itertools
import json
import statistics
from pathlib import Path
from typing import Any

import pandas as pd

from chain import CareerCompassChain, render_template
from llm_client import CareerCompassLLMClient
from validators import (
    P2Extraction,
    P3MatchScore,
    anonymise_resume,
    gate1_validate_schema,
    gate2_check_evidence_grounding,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "03_data"
RESULTS_DIR = ROOT_DIR / "05_results"


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def run_reliability_test(n_runs: int = 10, force_mode: str | None = None) -> dict[str, Any]:
    jds = json.loads((DATA_DIR / "job_descriptions" / "jds.json").read_text(encoding="utf-8"))
    gt_list = json.loads((DATA_DIR / "ground_truth.json").read_text(encoding="utf-8"))
    gt_by_id = {r["record_id"]: r for r in gt_list}

    # 2 representative resumes from the 60-resume subset (C001 no_gap, C003 gap_12m)
    target_ids = ["C001", "C003"]
    client = CareerCompassLLMClient(force_mode=force_mode, enable_cache=False)
    chain = CareerCompassChain(client=client)

    rows: list[dict[str, Any]] = []
    per_resume_stats: list[dict[str, Any]] = []

    for cid in target_ids:
        rec = gt_by_id[cid]
        raw_text = (ROOT_DIR / rec["file_path"]).read_text(encoding="utf-8")
        anonymised_text, _ = anonymise_resume(raw_text, cid)
        jd_dict = jds[rec["role_key"]]
        rubric = jd_dict.get("scoring_rubric", {})

        skill_sets: list[set[str]] = []
        scores: list[int] = []
        latencies: list[float] = []

        for run_idx in range(1, n_runs + 1):
            # Run P2 (main prompt) + Gate 1 & Gate 2
            rendered_p2 = render_template(
                chain.t_p2,
                {
                    "CANDIDATE_ID": cid,
                    "ROLE_TITLE": jd_dict["role_title"],
                    "ANONYMISED_RESUME_TEXT": anonymised_text,
                },
            )
            resp_p2 = client.generate_json(
                "P2",
                rendered_p2,
                context={"candidate_id": cid, "resume_text": anonymised_text, "prompt_version": "v3", "attempt": 1},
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

                # Run P3 for score std dev tracking
                rendered_p3 = render_template(
                    chain.t_p3,
                    {
                        "CANDIDATE_ID": cid,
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
                    context={"candidate_id": cid, "jd_dict": jd_dict, "profile_dict": p2_model.model_dump(), "prompt_version": "v3", "attempt": 1},
                )
                total_lat += resp_p3.latency_ms
                g1_p3, p3_model, _ = gate1_validate_schema(resp_p3.text, P3MatchScore)
                if g1_p3 and p3_model is not None:
                    score_val = p3_model.overall_score
                else:
                    flags.append("GATE1_P3_FAIL")
            else:
                flags.append("GATE1_P2_FAIL")

            skill_set = {s.lower() for s in skills_list}
            skill_sets.append(skill_set)
            if score_val is not None:
                scores.append(score_val)
            latencies.append(round(total_lat, 2))

            rows.append(
                {
                    "resume_id": cid,
                    "role_title": rec["role_title"],
                    "gap_type": rec["gap_type"],
                    "run_number": run_idx,
                    "extracted_skills": "; ".join(skills_list),
                    "skill_count": len(skills_list),
                    "score": score_val,
                    "latency_ms": round(total_lat, 2),
                    "validation_flags": "; ".join(flags) if flags else "ALL_GATES_PASS",
                    "mode": resp_p2.mode,
                }
            )

        ref_set = skill_sets[0]
        exact_matches = sum(1 for s in skill_sets if s == ref_set)
        exact_match_pct = round(100.0 * exact_matches / n_runs, 2)
        pair_jaccards = [_jaccard(a, b) for a, b in itertools.combinations(skill_sets, 2)]
        mean_jaccard = round(sum(pair_jaccards) / len(pair_jaccards), 4) if pair_jaccards else 1.0
        score_std = round(statistics.stdev(scores), 4) if len(scores) > 1 else 0.0

        per_resume_stats.append(
            {
                "resume_id": cid,
                "n_runs": n_runs,
                "exact_match_pct": exact_match_pct,
                "mean_jaccard_similarity": mean_jaccard,
                "mean_score": round(statistics.mean(scores), 2) if scores else None,
                "score_std_dev": score_std,
                "mean_latency_ms": round(statistics.mean(latencies), 2),
                "mode": client.mode,
            }
        )

    df = pd.DataFrame(rows)
    csv_path = RESULTS_DIR / "reliability_10run.csv"
    df.to_csv(csv_path, index=False)

    summary = {
        "mode": client.mode,
        "runs_per_resume": n_runs,
        "total_runs": len(rows),
        "overall_exact_match_pct": round(
            statistics.mean(s["exact_match_pct"] for s in per_resume_stats), 2
        ),
        "overall_mean_jaccard": round(
            statistics.mean(s["mean_jaccard_similarity"] for s in per_resume_stats), 4
        ),
        "overall_mean_score_std_dev": round(
            statistics.mean(s["score_std_dev"] for s in per_resume_stats), 4
        ),
        "per_resume": per_resume_stats,
    }
    (RESULTS_DIR / "reliability_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(f"Reliability test complete ({client.mode} mode): {json.dumps(summary)}")
    return summary


if __name__ == "__main__":
    run_reliability_test()
