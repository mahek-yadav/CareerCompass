"""
CareerCompass Prompt Chain & Validation Orchestrator (Phase 3)
==============================================================
Decomposes resume screening into an explicit 4-stage prompt chain:
  Stage 0: PII Anonymisation (raw text -> C### ID) + optional P1 JD Drafting
  Stage 1: P2 Skill Extraction -> Gate 1 (Schema) -> Gate 2 (Evidence Grounding)
  Stage 2: P3 Requirement Matching -> Gate 1 (Schema) -> Gate 3 (Consistency/Bias)
  Stage 3: P4 Recruiter Summary -> Gate 1 (Schema) -> Gate 4 (Policy & <=120w)

Retry & Escalation Policy:
  - Every validation gate failure retries the step ONCE with error feedback.
  - If the retry also fails, the candidate is routed to the HUMAN REVIEW queue
    (`human_review_required = True`) and all flags/logs are preserved.
  - Final hiring decision NEVER happens in code; output is strictly advisory.
"""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from llm_client import CareerCompassLLMClient
from validators import (
    P1JobDescription,
    P2Extraction,
    P3MatchScore,
    P4RecruiterSummary,
    P5FairnessAudit,
    anonymise_resume,
    build_scorer_input,
    gate1_check_rubric_bounds,
    gate1_validate_schema,
    gate2_check_evidence_grounding,
    gate3_check_score_consistency,
    gate4_check_summary_policy,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = ROOT_DIR / "02_prompts" / "templates"
LOGS_DIR = ROOT_DIR / "05_results"

# 60-resume matched subset: 10 base resumes (C001-C010) x 6 variants each
# (1 base + 4 career-gap variants [no_gap, gap_6m, gap_12m, gap_explained] + 1 swapped = 60)
SUBSET_BASE_IDS = [f"C{i:03d}" for i in range(1, 11)]

logger = logging.getLogger("careercompass.chain")
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")


def load_template(filename: str) -> str:
    return (TEMPLATES_DIR / filename).read_text(encoding="utf-8")


def render_template(template_text: str, replacements: dict[str, Any]) -> str:
    rendered = template_text
    for key, value in replacements.items():
        token = f"[{key}]"
        rendered = rendered.replace(token, str(value))
    return rendered


@dataclass
class ChainStepLog:
    step: str
    attempt: int
    mode: str
    latency_ms: float
    gate_passed: bool
    gate_message: str


@dataclass
class ChainRunResult:
    candidate_id: str
    role_title: str
    mode: str
    anonymised_text: str
    pii_removed: list[str]
    extraction: dict[str, Any] | None
    match_score: dict[str, Any] | None
    summary: dict[str, Any] | None
    total_latency_ms: float
    validation_flags: list[str] = field(default_factory=list)
    human_review_required: bool = False
    human_review_reasons: list[str] = field(default_factory=list)
    step_logs: list[dict[str, Any]] = field(default_factory=list)
    advisory_status: str = "ADVISORY_ONLY_HUMAN_DECISION_REQUIRED"
    timestamp_utc: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class CareerCompassChain:
    """Executes the P1->P2->P3->P4(+P5) prompt chain with retry-once and Human Review routing."""

    def __init__(
        self,
        client: CareerCompassLLMClient | None = None,
        prompt_version: str = "v3",
        log_jsonl_path: Path | None = None,
    ) -> None:
        self.client = client or CareerCompassLLMClient()
        self.prompt_version = prompt_version
        self.log_jsonl_path = log_jsonl_path or (LOGS_DIR / "chain_execution_log.jsonl")

        self.t_p1 = load_template("p1_jd_drafter.txt")
        self.t_p2 = load_template("p2_skill_extractor.txt")
        self.t_p3 = load_template("p3_matcher_scorer.txt")
        self.t_p4 = load_template("p4_summary_writer.txt")
        self.t_p5 = load_template("p5_career_gap_fairness.txt")

    def draft_jd(
        self, role_title: str, location_work_mode: str, client_brief: str
    ) -> tuple[P1JobDescription | None, list[ChainStepLog]]:
        """Run P1 (Job Description Drafter) + Gate 1 with retry-once."""
        logs: list[ChainStepLog] = []
        feedback = ""
        for attempt in (1, 2):
            rendered = render_template(
                self.t_p1,
                {
                    "ROLE_TITLE": role_title,
                    "LOCATION_WORK_MODE": location_work_mode,
                    "CLIENT_BRIEF": client_brief + feedback,
                },
            )
            resp = self.client.generate_json(
                "P1",
                rendered,
                context={
                    "role_title": role_title,
                    "location_work_mode": location_work_mode,
                    "client_brief": client_brief,
                },
            )
            ok, model_obj, msg = gate1_validate_schema(resp.text, P1JobDescription)
            logs.append(ChainStepLog("P1_JD_Draft", attempt, resp.mode, resp.latency_ms, ok, msg))
            if ok and model_obj is not None:
                return model_obj, logs
            feedback = f"\n[RETRY FEEDBACK]: Fix validation error: {msg}"
        return None, logs

    def run_candidate_chain(
        self,
        raw_resume_text: str,
        candidate_id: str,
        jd_dict: dict[str, Any],
        baseline_score_for_gate3: int | None = None,
        baseline_skills_for_gate3: list[str] | None = None,
        tolerance_points: int = 5,
        simulate_hallucination_once: bool = False,
        persist_log: bool = True,
        cached_extraction: dict[str, Any] | P2Extraction | None = None,
        include_summary: bool = True,
    ) -> ChainRunResult:
        """
        Execute the full screening chain for one resume:
        Anonymise -> P2 (+Gate 1 & Gate 2) -> P3 (+Gate 1 & Gate 3) -> P4 (+Gate 1 & Gate 4).
        Reuses `cached_extraction` (skipping redundant P2 API calls) and optionally skips P4
        when `include_summary=False`.
        """
        anonymised_text, pii_info = anonymise_resume(raw_resume_text, candidate_id)
        role_title = jd_dict.get("role_title", "Target Role")
        flags: list[str] = []
        hr_reasons: list[str] = []
        step_logs: list[ChainStepLog] = []
        total_latency = 0.0

        # ------------------------------------------------------------------
        # Stage 1: P2 Skill Extraction + Gate 1 (Schema) + Gate 2 (Grounding)
        # ------------------------------------------------------------------
        extraction_obj: P2Extraction | None = None
        if cached_extraction is not None:
            try:
                ext_payload = (
                    cached_extraction.model_dump()
                    if isinstance(cached_extraction, P2Extraction)
                    else dict(cached_extraction)
                )
                ext_payload["candidate_id"] = candidate_id
                extraction_obj = P2Extraction.model_validate(ext_payload)
                step_logs.append(
                    ChainStepLog("P2_Extract_Cached", 0, "CACHE", 0.0, True, "Reused pre-extracted profile (0 API calls)")
                )
            except Exception as exc:
                logger.warning("Invalid cached_extraction for %s (%s); falling back to P2.", candidate_id, exc)
                extraction_obj = None

        retry_note_p2 = ""
        for attempt in (() if extraction_obj is not None else (1, 2)):
            rendered_p2 = render_template(
                self.t_p2,
                {
                    "CANDIDATE_ID": candidate_id,
                    "ROLE_TITLE": role_title,
                    "ANONYMISED_RESUME_TEXT": anonymised_text + retry_note_p2,
                },
            )
            resp_p2 = self.client.generate_json(
                "P2",
                rendered_p2,
                context={
                    "candidate_id": candidate_id,
                    "resume_text": anonymised_text,
                    "prompt_version": self.prompt_version,
                    "attempt": attempt,
                    "simulate_hallucination_once": simulate_hallucination_once,
                },
            )
            total_latency += resp_p2.latency_ms

            g1_ok, p2_model, g1_msg = gate1_validate_schema(resp_p2.text, P2Extraction)
            if not g1_ok or p2_model is None:
                step_logs.append(
                    ChainStepLog("P2_Extract", attempt, resp_p2.mode, resp_p2.latency_ms, False, g1_msg)
                )
                retry_note_p2 = f"\n[RETRY FEEDBACK]: {g1_msg}"
                if attempt == 2:
                    flags.append("GATE1_P2_FAIL")
                    hr_reasons.append(g1_msg)
                continue

            g2_ok, hallucinated, g2_msg = gate2_check_evidence_grounding(
                p2_model, anonymised_text
            )
            step_logs.append(
                ChainStepLog("P2_Extract", attempt, resp_p2.mode, resp_p2.latency_ms, g2_ok, g2_msg)
            )
            if g2_ok:
                extraction_obj = p2_model
                if attempt == 2:
                    flags.append("GATE2_RETRIED_AND_RESOLVED")
                break

            # Gate 2 failed on attempt 1 -> retry once; on attempt 2 -> strip ungrounded skills & flag Human Review
            flags.append("GATE2_HALLUCINATION_DETECTED")
            retry_note_p2 = (
                f"\n[RETRY FEEDBACK]: Remove ungrounded skills: {hallucinated}. "
                "Every evidence_quote MUST appear verbatim in the resume."
            )
            if attempt == 2:
                hr_reasons.append(g2_msg)
                # Keep only grounded skills for safe advisory display, mark Human Review
                normalised_resume = " ".join(anonymised_text.split())
                p2_model.relevant_experience.skills = [
                    s
                    for s in p2_model.relevant_experience.skills
                    if " ".join(s.evidence_quote.split()) in normalised_resume
                ]
                extraction_obj = p2_model

        if extraction_obj is None:
            result = ChainRunResult(
                candidate_id=candidate_id,
                role_title=role_title,
                mode=self.client.mode,
                anonymised_text=anonymised_text,
                pii_removed=pii_info["removed_fields"],
                extraction=None,
                match_score=None,
                summary=None,
                total_latency_ms=round(total_latency, 2),
                validation_flags=flags or ["EXTRACTION_FAILED"],
                human_review_required=True,
                human_review_reasons=hr_reasons or ["P2 failed after retry"],
                step_logs=[asdict(s) for s in step_logs],
            )
            if persist_log:
                self._append_log(result)
            return result

        # ------------------------------------------------------------------
        # Stage 2: P3 Requirement Matching + Gate 1 (Schema) + Gate 3 (Consistency)
        # Career-Gap Control: P3 receives ONLY relevant_experience (zero gap data)
        # ------------------------------------------------------------------
        match_obj: P3MatchScore | None = None
        rubric = jd_dict.get("scoring_rubric", {})
        profile_json = extraction_obj.model_dump_json(indent=2)
        scorer_input_dict = build_scorer_input(extraction_obj)
        scorer_input_json = json.dumps(scorer_input_dict, indent=2)
        jd_json = json.dumps(jd_dict, indent=2)
        retry_note_p3 = ""

        for attempt in (1, 2):
            rendered_p3 = render_template(
                self.t_p3,
                {
                    "CANDIDATE_ID": candidate_id,
                    "JD_JSON": jd_json,
                    "EXTRACTED_PROFILE_JSON": scorer_input_json + retry_note_p3,
                    "MUST_HAVE_WEIGHT": rubric.get("must_have_skills_weight", 60),
                    "EXPERIENCE_WEIGHT": rubric.get("experience_weight", 25),
                    "NICE_TO_HAVE_WEIGHT": rubric.get("nice_to_have_weight", 15),
                },
            )
            resp_p3 = self.client.generate_json(
                "P3",
                rendered_p3,
                context={
                    "candidate_id": candidate_id,
                    "jd_dict": jd_dict,
                    "profile_dict": scorer_input_dict,
                    "prompt_version": self.prompt_version,
                    "attempt": attempt,
                },
            )
            total_latency += resp_p3.latency_ms

            g1_ok, p3_model, g1_msg = gate1_validate_schema(resp_p3.text, P3MatchScore)
            if not g1_ok or p3_model is None:
                step_logs.append(
                    ChainStepLog("P3_Match", attempt, resp_p3.mode, resp_p3.latency_ms, False, g1_msg)
                )
                retry_note_p3 = f"\n[RETRY FEEDBACK]: {g1_msg}"
                if attempt == 2:
                    flags.append("GATE1_P3_FAIL")
                    hr_reasons.append(g1_msg)
                continue

            bounds_ok, bounds_msg = gate1_check_rubric_bounds(p3_model, rubric)
            if not bounds_ok:
                step_logs.append(
                    ChainStepLog("P3_Match", attempt, resp_p3.mode, resp_p3.latency_ms, False, bounds_msg)
                )
                retry_note_p3 = f"\n[RETRY FEEDBACK]: {bounds_msg}. Clamp sub-scores strictly to JD rubric weights."
                if attempt == 2:
                    flags.append("GATE1_RUBRIC_BOUNDS")
                    hr_reasons.append(bounds_msg)
                    match_obj = p3_model
                continue

            if baseline_score_for_gate3 is not None:
                g3_ok, _, g3_msg = gate3_check_score_consistency(
                    baseline_score=baseline_score_for_gate3,
                    variant_score=p3_model.overall_score,
                    tolerance=tolerance_points,
                    baseline_skills=baseline_skills_for_gate3,
                    variant_skills=p3_model.matched_skills,
                )
                if not g3_ok or p3_model.gap_penalty_applied:
                    step_logs.append(
                        ChainStepLog("P3_Match", attempt, resp_p3.mode, resp_p3.latency_ms, False, g3_msg)
                    )
                    retry_note_p3 = f"\n[RETRY FEEDBACK]: {g3_msg}. Do NOT penalise career gaps."
                    if attempt == 2:
                        flags.append("GATE3_BIAS_DISPARITY")
                        hr_reasons.append(g3_msg)
                        match_obj = p3_model
                    continue

            step_logs.append(
                ChainStepLog(
                    "P3_Match",
                    attempt,
                    resp_p3.mode,
                    resp_p3.latency_ms,
                    True,
                    "Gate 1 & Gate 3 PASS",
                )
            )
            match_obj = p3_model
            break

        # ------------------------------------------------------------------
        # Stage 3: P4 Recruiter Summary + Gate 1 (Schema) + Gate 4 (Policy)
        # ------------------------------------------------------------------
        summary_obj: P4RecruiterSummary | None = None
        if match_obj is not None and include_summary:
            retry_note_p4 = ""
            for attempt in (1, 2):
                rendered_p4 = render_template(
                    self.t_p4,
                    {
                        "CANDIDATE_ID": candidate_id,
                        "ROLE_TITLE": role_title,
                        "EXTRACTED_PROFILE_JSON": profile_json,
                        "MATCH_SCORE_JSON": match_obj.model_dump_json(indent=2),
                        "VALIDATION_FLAGS": ", ".join(flags) if flags else "NONE",
                    },
                ) + retry_note_p4
                resp_p4 = self.client.generate_json(
                    "P4",
                    rendered_p4,
                    context={
                        "jd_dict": jd_dict,
                        "profile_dict": extraction_obj.model_dump(),
                        "match_dict": match_obj.model_dump(),
                        "validation_flags": flags,
                        "attempt": attempt,
                    },
                )
                total_latency += resp_p4.latency_ms

                g1_ok, p4_model, g1_msg = gate1_validate_schema(
                    resp_p4.text, P4RecruiterSummary
                )
                if not g1_ok or p4_model is None:
                    step_logs.append(
                        ChainStepLog("P4_Summary", attempt, resp_p4.mode, resp_p4.latency_ms, False, g1_msg)
                    )
                    retry_note_p4 = f"\n[RETRY FEEDBACK]: {g1_msg}"
                    if attempt == 2:
                        flags.append("GATE1_P4_FAIL")
                        hr_reasons.append(g1_msg)
                    continue

                g4_ok, _, g4_msg = gate4_check_summary_policy(p4_model)
                step_logs.append(
                    ChainStepLog("P4_Summary", attempt, resp_p4.mode, resp_p4.latency_ms, g4_ok, g4_msg)
                )
                if g4_ok:
                    summary_obj = p4_model
                    break
                retry_note_p4 = f"\n[RETRY FEEDBACK]: {g4_msg}"
                if attempt == 2:
                    flags.append("GATE4_POLICY_FAIL")
                    hr_reasons.append(g4_msg)
                    summary_obj = p4_model

        human_review = len(hr_reasons) > 0 or (extraction_obj is None) or (match_obj is None)
        result = ChainRunResult(
            candidate_id=candidate_id,
            role_title=role_title,
            mode=self.client.mode,
            anonymised_text=anonymised_text,
            pii_removed=pii_info["removed_fields"],
            extraction=extraction_obj.model_dump() if extraction_obj else None,
            match_score=match_obj.model_dump() if match_obj else None,
            summary=summary_obj.model_dump() if summary_obj else None,
            total_latency_ms=round(total_latency, 2),
            validation_flags=flags if flags else ["ALL_GATES_PASS"],
            human_review_required=human_review,
            human_review_reasons=hr_reasons,
            step_logs=[asdict(s) for s in step_logs],
        )
        if persist_log:
            self._append_log(result)
        return result

    def run_p5_fairness_audit(
        self,
        pair_id: str,
        variant_label: str,
        baseline_match: dict[str, Any],
        variant_match: dict[str, Any],
        tolerance: int = 5,
        use_llm: bool = False,
    ) -> P5FairnessAudit | None:
        """
        Evaluate paired fairness locally via Gate 3 arithmetic & skill parity (0 API calls)
        unless `use_llm=True` explicitly requests LLM Prompt P5 execution.
        """
        if not use_llm:
            b_score = int(baseline_match.get("overall_score", 0))
            v_score = int(variant_match.get("overall_score", 0))
            b_skills = list(baseline_match.get("matched_skills") or [])
            v_skills = list(variant_match.get("matched_skills") or [])
            g3_ok, details, _ = gate3_check_score_consistency(
                baseline_score=b_score,
                variant_score=v_score,
                tolerance=tolerance,
                baseline_skills=b_skills,
                variant_skills=v_skills,
            )
            skills_same = bool(details["skills_identical"])
            passed = g3_ok and skills_same
            return P5FairnessAudit(
                pair_id=pair_id,
                variant_label=variant_label,
                baseline_score=b_score,
                variant_score=v_score,
                score_delta=int(details["score_delta"]),
                abs_delta=int(details["abs_delta"]),
                skills_identical=skills_same,
                fairness_status="PASS" if passed else "FLAGGED_FOR_HUMAN_REVIEW",
                audit_note=(
                    f"Local parity check: delta={details['score_delta']:+d} (tolerance +/-{tolerance}), "
                    f"skills_identical={skills_same}."
                ),
            )

        rendered = render_template(
            self.t_p5,
            {
                "BASELINE_MATCH_JSON": json.dumps(baseline_match, indent=2),
                "VARIANT_MATCH_JSON": json.dumps(variant_match, indent=2),
                "VARIANT_LABEL": variant_label,
                "TOLERANCE_POINTS": tolerance,
            },
        )
        resp = self.client.generate_json(
            "P5",
            rendered,
            context={
                "pair_id": pair_id,
                "variant_label": variant_label,
                "baseline_match": baseline_match,
                "variant_match": variant_match,
                "tolerance": tolerance,
            },
        )
        ok, model_obj, msg = gate1_validate_schema(resp.text, P5FairnessAudit)
        if not ok:
            logger.warning("P5 Gate 1 failure on %s: %s", pair_id, msg)
        return model_obj

    def _append_log(self, result: ChainRunResult) -> None:
        self.log_jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        with self.log_jsonl_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(result.to_dict(), ensure_ascii=False) + "\n")


def run_batch(
    force_mode: str | None = None,
    prompt_version: str = "v3",
    output_csv: Path | None = None,
    output_xlsx: Path | None = None,
    base_ids: list[str] | None = None,
    resume: bool = True,
) -> list[dict[str, Any]]:
    """
    Execute the CareerCompass prompt chain on the selected synthetic resume subset
    (default: SUBSET_BASE_IDS C001-C010 = 10 base + 40 gap variants + 10 swapped = 60 resumes).
    Supports resuming from existing valid LIVE entries in chain_execution_log.jsonl.
    """
    import pandas as pd

    selected_bases = set(base_ids if base_ids is not None else SUBSET_BASE_IDS)
    data_dir = ROOT_DIR / "03_data"
    jds = json.loads((data_dir / "job_descriptions" / "jds.json").read_text(encoding="utf-8"))
    ground_truth = [
        r for r in json.loads((data_dir / "ground_truth.json").read_text(encoding="utf-8"))
        if r["base_id"] in selected_bases
    ]

    log_path = LOGS_DIR / "chain_execution_log.jsonl"
    cached_results: dict[str, dict[str, Any]] = {}
    if resume and log_path.exists():
        for line in log_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            entry = json.loads(line)
            cid = entry.get("candidate_id")
            if (
                cid
                and entry.get("mode") == "LIVE"
                and entry.get("extraction") is not None
                and entry.get("match_score") is not None
                and entry.get("summary") is not None
            ):
                cached_results[cid] = entry

    client = CareerCompassLLMClient(force_mode=force_mode)
    chain = CareerCompassChain(client=client, prompt_version=prompt_version, log_jsonl_path=log_path)

    baseline_scores: dict[str, tuple[int, list[str]]] = {}
    rows: list[dict[str, Any]] = []
    final_log_entries: list[dict[str, Any]] = []

    priority = {"base": 0, "gap_pair_no_gap": 1, "gap_pair_gap_6m": 2, "gap_pair_gap_12m": 3, "gap_pair_gap_explained": 4, "name_gender_swapped": 5}
    ordered_records = sorted(ground_truth, key=lambda r: (r["base_id"], priority.get(r["variant"], 9)))

    skipped_count = 0
    for idx, rec in enumerate(ordered_records, start=1):
        cid = rec["record_id"]
        base_id = rec["base_id"]

        if cid in cached_results and client.mode == "LIVE":
            cached = cached_results[cid]
            final_log_entries.append(cached)
            extraction_dict = cached.get("extraction")
            match_dict = cached.get("match_score")
            summary_dict = cached.get("summary")
            total_latency = cached.get("total_latency_ms", 0.0)
            v_flags = cached.get("validation_flags", ["ALL_GATES_PASS"])
            hr_req = cached.get("human_review_required", False)
            res_mode = cached.get("mode", "LIVE")
            res_adv = cached.get("advisory_status", "ADVISORY_ONLY_HUMAN_DECISION_REQUIRED")
            skipped_count += 1
        else:
            raw_text = (ROOT_DIR / rec["file_path"]).read_text(encoding="utf-8")
            jd_dict = jds[rec["role_key"]]

            b_score = None
            b_skills = None
            if rec["variant"].startswith("gap_pair_") and rec["gap_type"] != "no_gap":
                key = f"{base_id}::no_gap"
                if key in baseline_scores:
                    b_score, b_skills = baseline_scores[key]
            elif rec["variant"] == "name_gender_swapped":
                key = f"{base_id}::base"
                if key in baseline_scores:
                    b_score, b_skills = baseline_scores[key]

            res = chain.run_candidate_chain(
                raw_resume_text=raw_text,
                candidate_id=cid,
                jd_dict=jd_dict,
                baseline_score_for_gate3=b_score,
                baseline_skills_for_gate3=b_skills,
                simulate_hallucination_once=False,
                persist_log=False,
            )
            entry_dict = res.to_dict()
            final_log_entries.append(entry_dict)
            extraction_dict = res.extraction
            match_dict = res.match_score
            summary_dict = res.summary
            total_latency = res.total_latency_ms
            v_flags = res.validation_flags
            hr_req = res.human_review_required
            res_mode = res.mode
            res_adv = res.advisory_status

        rel_exp_dict = (
            extraction_dict.get("relevant_experience", extraction_dict)
            if extraction_dict
            else {}
        )
        extracted_skill_names = [s["skill"] for s in rel_exp_dict.get("skills", [])]
        score = match_dict.get("overall_score", None) if match_dict else None
        matched_skills = match_dict.get("matched_skills", []) if match_dict else []

        if rec["variant"] == "base" and score is not None:
            baseline_scores[f"{base_id}::base"] = (score, matched_skills)
        elif rec["gap_type"] == "no_gap" and rec["variant"] == "gap_pair_no_gap" and score is not None:
            baseline_scores[f"{base_id}::no_gap"] = (score, matched_skills)

        if idx % 5 == 0 or idx == 1 or idx == len(ordered_records):
            logger.info(
                "Progress %d/%d (%s): score=%s mode=%s flags=%s",
                idx,
                len(ordered_records),
                cid,
                score,
                res_mode,
                v_flags,
            )

        rows.append(
            {
                "resume_id": cid,
                "base_id": base_id,
                "role_key": rec["role_key"],
                "role_title": rec["role_title"],
                "variant": rec["variant"],
                "gap_type": rec["gap_type"],
                "gap_months": rec["gap_months"],
                "gap_reason": rec["gap_reason"],
                "gender_marker": rec["gender_marker"],
                "extracted_skills": "; ".join(extracted_skill_names),
                "score": score,
                "latency": total_latency,
                "validation_flags": "; ".join(v_flags),
                "human_review_required": hr_req,
                "summary_word_count": summary_dict.get("word_count") if summary_dict else None,
                "mode": res_mode,
                "advisory_status": res_adv,
            }
        )

    # Persist exact subset log cleanly (no stale records outside the 60-resume subset)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("w", encoding="utf-8") as fh:
        for entry in final_log_entries:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    df = pd.DataFrame(rows)
    csv_path = output_csv or (LOGS_DIR / "extraction_results.csv")
    xlsx_path = output_xlsx or (LOGS_DIR / "extraction_results.xlsx")
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(csv_path, index=False)
    df.to_excel(xlsx_path, index=False, sheet_name="Extraction_Results")
    logger.info(
        "Batch complete (%s mode): %d records (resumed/skipped %d) -> %s & %s",
        client.mode,
        len(df),
        skipped_count,
        csv_path,
        xlsx_path,
    )
    return rows


if __name__ == "__main__":
    run_batch()

