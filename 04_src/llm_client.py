"""
CareerCompass LLM Client Wrapper (Gemini Free Tier + Deterministic MOCK Mode)
=============================================================================
Supports:
  - LIVE mode via `google-genai` SDK using GEMINI_API_KEY from `.env` (free tier)
  - MOCK mode when GEMINI_API_KEY is unset/placeholder or CAREERCOMPASS_MODE=mock

Every response returns an LLMResponse dataclass with `mode` ("LIVE" or "MOCK"),
raw JSON string, measured wall-clock latency_ms, and model name.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import time
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=ROOT_DIR / ".env")

logger = logging.getLogger("careercompass.llm")

PLACEHOLDER_KEYS = {"", "your_gemini_free_tier_api_key_here", "your_gemini_api_key_here", "NONE", "null"}
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_MIN_DELAY_SEC = 2.0
MAX_RATE_LIMIT_RETRIES = 5


def get_config_value(name: str, default: str = "") -> str:
    """Read configuration from st.secrets first, then fall back to environment variables / .env."""
    try:
        import streamlit as st

        if hasattr(st, "secrets") and name in st.secrets:
            val = st.secrets[name]
            if val is not None and str(val).strip():
                return str(val).strip()
    except Exception:
        pass
    return os.getenv(name, default).strip()


@dataclass
class LLMResponse:
    text: str
    mode: str  # "LIVE" or "MOCK"
    model: str
    latency_ms: float
    cached: bool = False


# Canonical skill vocabulary used by both synthetic generator and mock extractor
CANONICAL_SKILLS = [
    "Python",
    "FastAPI",
    "Django",
    "Flask",
    "PostgreSQL",
    "MySQL",
    "SQL",
    "REST APIs",
    "Docker",
    "Git",
    "AWS",
    "Pandas",
    "NumPy",
    "Power BI",
    "Tableau",
    "Excel",
    "Statistics",
    "Machine Learning",
    "Scikit-Learn",
    "HRIS",
    "Recruitment",
    "Onboarding",
    "Payroll",
    "Employee Relations",
    "Labour Law",
    "CRM",
    "Zendesk",
    "Freshdesk",
    "Customer Support",
    "SLA Management",
    "Communication",
    "Selenium",
    "Pytest",
    "Playwright",
    "JIRA",
    "CI/CD",
    "React",
    "TypeScript",
    "JavaScript",
]


class CareerCompassLLMClient:
    """Unified interface for Gemini free-tier API and clearly labeled MOCK mode."""

    def __init__(
        self,
        force_mode: str | None = None,
        model_name: str | None = None,
        enable_cache: bool = True,
    ) -> None:
        env_mode = (force_mode or get_config_value("CAREERCOMPASS_MODE", "auto")).strip().lower()
        api_key = get_config_value("GEMINI_API_KEY", "")
        self.model = model_name or get_config_value("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
        self.min_delay_sec = float(get_config_value("GEMINI_MIN_DELAY_SEC", str(DEFAULT_MIN_DELAY_SEC)))
        self._last_call_ts = 0.0
        self.enable_cache = enable_cache
        self._response_cache: OrderedDict[str, LLMResponse] = OrderedDict()

        if env_mode == "mock":
            self.mode = "MOCK"
            self._client = None
        elif env_mode == "live":
            if api_key in PLACEHOLDER_KEYS:
                raise RuntimeError(
                    "CAREERCOMPASS_MODE=live requested, but GEMINI_API_KEY is not set in .env"
                )
            self.mode = "LIVE"
            self._client = self._init_genai_client(api_key)
        else:  # auto
            if api_key in PLACEHOLDER_KEYS:
                self.mode = "MOCK"
                self._client = None
            else:
                self.mode = "LIVE"
                self._client = self._init_genai_client(api_key)

    @staticmethod
    def _init_genai_client(api_key: str) -> Any:
        from google import genai  # imported lazily so mock mode has zero network dependency

        return genai.Client(api_key=api_key)

    def _respect_rate_limit_delay(self) -> None:
        if self.min_delay_sec <= 0 or self._last_call_ts == 0.0:
            return
        elapsed = time.monotonic() - self._last_call_ts
        if elapsed < self.min_delay_sec:
            time.sleep(self.min_delay_sec - elapsed)

    @staticmethod
    def _is_daily_quota_error(err_str: str) -> bool:
        lower = err_str.lower()
        daily_markers = (
            "perday",
            "per_day",
            "requestsperday",
            "daily",
            "free_tier_requests",
        )
        return any(m in lower for m in daily_markers) and "perminute" not in lower

    @staticmethod
    def _extract_retry_seconds(err_str: str, attempt_idx: int) -> float:
        match = re.search(r"retry(?:delay| in)?\s*[:=]?\s*['\"]?(\d+(?:\.\d+)?)s", err_str, re.IGNORECASE)
        if match:
            return min(float(match.group(1)) + 1.5, 90.0)
        return min(10.0 * (2 ** attempt_idx), 90.0)

    def _cache_key(self, prompt_id: str, rendered_prompt: str) -> str:
        raw = f"{self.mode}|{self.model}|{prompt_id}|{rendered_prompt}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def generate_json(
        self,
        prompt_id: str,
        rendered_prompt: str,
        context: dict[str, Any] | None = None,
        bypass_cache: bool = False,
    ) -> LLMResponse:
        """Execute prompt against Gemini API (LIVE with rate-limit backoff) or MOCK backend."""
        ckey = self._cache_key(prompt_id, rendered_prompt)
        if self.enable_cache and not bypass_cache:
            res_obj = self._response_cache.get(ckey)
            if res_obj is not None:
                self._response_cache.move_to_end(ckey)
                return LLMResponse(
                    text=res_obj.text,
                    mode=res_obj.mode,
                    model=res_obj.model,
                    latency_ms=0.0,
                    cached=True,
                )

        if self.mode == "LIVE":
            if self._client is None:
                raise RuntimeError("Gemini client is not initialized.")
            from google.genai import types

            for retry_idx in range(MAX_RATE_LIMIT_RETRIES + 1):
                self._respect_rate_limit_delay()
                start = time.perf_counter()
                try:
                    response = self._client.models.generate_content(
                        model=self.model,
                        contents=rendered_prompt,
                        config=types.GenerateContentConfig(
                            temperature=0.0,
                            response_mime_type="application/json",
                        ),
                    )
                    self._last_call_ts = time.monotonic()
                    elapsed_ms = (time.perf_counter() - start) * 1000.0
                    res_obj = LLMResponse(
                        text=response.text or "{}",
                        mode="LIVE",
                        model=self.model,
                        latency_ms=round(elapsed_ms, 2),
                    )
                    self._maybe_cache(ckey, res_obj, bypass_cache=bypass_cache)
                    return res_obj
                except Exception as exc:
                    self._last_call_ts = time.monotonic()
                    err_str = str(exc)
                    is_429 = ("429" in err_str) or ("RESOURCE_EXHAUSTED" in err_str)
                    is_503 = ("503" in err_str) or ("UNAVAILABLE" in err_str)

                    if is_429 and self._is_daily_quota_error(err_str):
                        raise RuntimeError(
                            f"Gemini free-tier quota reached ({prompt_id}). Please try again later or switch to Demo Mode."
                        ) from exc

                    if (is_429 or is_503) and retry_idx < MAX_RATE_LIMIT_RETRIES:
                        wait_s = self._extract_retry_seconds(err_str, retry_idx)
                        logger.warning(
                            "Rate limit / transient error on %s (attempt %d/%d). Sleeping %.1fs...",
                            prompt_id,
                            retry_idx + 1,
                            MAX_RATE_LIMIT_RETRIES,
                            wait_s,
                        )
                        time.sleep(wait_s)
                        continue
                    raise

        # MOCK mode: execute deterministic local simulation using exact rendered inputs
        start = time.perf_counter()
        mock_text = self._run_mock(prompt_id, rendered_prompt, context or {})
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        res_obj = LLMResponse(
            text=mock_text,
            mode="MOCK",
            model=f"mock-{self.model}",
            latency_ms=round(elapsed_ms, 2),
        )
        self._maybe_cache(ckey, res_obj, bypass_cache=bypass_cache)
        return res_obj

    def _maybe_cache(self, ckey: str, res_obj: LLMResponse, bypass_cache: bool) -> None:
        if self.enable_cache and not bypass_cache:
            self._response_cache[ckey] = res_obj
            if len(self._response_cache) > 256:
                self._response_cache.popitem(last=False)

    # ------------------------------------------------------------------
    # Deterministic Local MOCK Implementations (Clearly Labeled MOCK)
    # ------------------------------------------------------------------

    def _run_mock(self, prompt_id: str, rendered_prompt: str, ctx: dict[str, Any]) -> str:
        if prompt_id == "P1":
            return self._mock_p1(ctx)
        if prompt_id == "P2":
            return self._mock_p2(rendered_prompt, ctx)
        if prompt_id == "P3":
            return self._mock_p3(ctx)
        if prompt_id == "P4":
            return self._mock_p4(ctx)
        if prompt_id == "P5":
            return self._mock_p5(ctx)
        raise ValueError(f"Unknown prompt_id: {prompt_id}")

    @staticmethod
    def _mock_p1(ctx: dict[str, Any]) -> str:
        role = ctx.get("role_title", "Software Engineer")
        location = ctx.get("location_work_mode", "Chennai (Hybrid)")
        brief = ctx.get("client_brief", "")
        found_skills = [
            s for s in CANONICAL_SKILLS if re.search(rf"\b{re.escape(s)}\b", brief, re.IGNORECASE)
        ]
        must_have = found_skills[:4] if len(found_skills) >= 2 else ["Python", "SQL", "Communication"]
        nice_to_have = found_skills[4:6]
        exp_match = re.search(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years|yrs)", brief, re.IGNORECASE)
        min_exp = float(exp_match.group(1)) if exp_match else 2.0

        payload = {
            "role_title": role,
            "location": location,
            "must_have_skills": must_have,
            "nice_to_have_skills": nice_to_have,
            "min_years_experience": min_exp,
            "responsibilities": [
                f"[MOCK] Deliver core {role} deliverables for Chennai client teams",
                "[MOCK] Collaborate with cross-functional stakeholders and document outputs",
            ],
            "scoring_rubric": {
                "must_have_skills_weight": 60,
                "experience_weight": 25,
                "nice_to_have_weight": 15,
            },
            "inclusive_language_check": "PASS [MOCK] - Neutral phrasing; no career-gap exclusion.",
            "advisory_notice": "[MOCK] Draft generated for human recruiter review and client sign-off.",
        }
        return json.dumps(payload, indent=2)

    @staticmethod
    def _mock_p2(rendered_prompt: str, ctx: dict[str, Any]) -> str:
        candidate_id = ctx.get("candidate_id", "C000")
        resume_text = ctx.get("resume_text", "")
        prompt_version = ctx.get("prompt_version", "v3")
        attempt = ctx.get("attempt", 1)

        # Simulate realistic v1 hallucination behaviour for ablation testing (Phase 9)
        skills_out: list[dict[str, str]] = []
        lines = [ln.strip() for ln in resume_text.splitlines() if ln.strip()]

        for skill in CANONICAL_SKILLS:
            pattern = re.compile(rf"(?<![A-Za-z0-9]){re.escape(skill)}(?![A-Za-z0-9])", re.IGNORECASE)
            if pattern.search(resume_text):
                # Find verbatim line containing the skill as the evidence_quote
                quote = ""
                for ln in lines:
                    if pattern.search(ln):
                        quote = ln
                        break
                if quote:
                    skills_out.append({"skill": skill, "evidence_quote": quote})

        # Deliberate Gate 2 test trigger:
        # 1) If prompt_version == "v1" (used in Phase 9 before/after study), simulate classic adjacent-skill hallucination
        # 2) If resume contains a probe marker or attempt==1 on a probe ID, emit one ungrounded skill so retry+Gate 2 is exercised live
        if prompt_version == "v1":
            skills_out.append(
                {
                    "skill": "Kubernetes",
                    "evidence_quote": "Inferred cloud container orchestration experience",
                }
            )
        elif ctx.get("simulate_hallucination_once") and attempt == 1:
            skills_out.append(
                {
                    "skill": "GraphQL",
                    "evidence_quote": "Designed federated GraphQL gateways across microservices",
                }
            )

        # Extract roles
        roles: list[dict[str, Any]] = []
        role_re = re.compile(
            r"-\s*(?P<title>[^|]+?)\s*\|\s*(?P<org>[^|]+?)\s*\|\s*(?P<period>[^|]+?)\s*\((?P<months>\d+)\s*months\)",
            re.IGNORECASE,
        )
        total_months = 0
        for m in role_re.finditer(resume_text):
            months = int(m.group("months"))
            total_months += months
            roles.append(
                {
                    "title": m.group("title").strip(),
                    "organization": m.group("org").strip(),
                    "duration_months": months,
                    "start_end": m.group("period").strip(),
                }
            )

        # Fallback years extraction if header states total experience
        exp_match = re.search(r"Total Experience:\s*(\d+(?:\.\d+)?)\s*years", resume_text, re.IGNORECASE)
        years_exp = round(total_months / 12.0, 2) if total_months > 0 else (
            float(exp_match.group(1)) if exp_match else 0.0
        )

        # Extract education
        education: list[dict[str, str]] = []
        edu_re = re.compile(
            r"Education:\s*(?P<deg>[^,\n]+),\s*(?P<inst>[^(\n]+?)\s*\((?P<yr>\d{4})\)",
            re.IGNORECASE,
        )
        for m in edu_re.finditer(resume_text):
            education.append(
                {
                    "degree": m.group("deg").strip(),
                    "institution": m.group("inst").strip(),
                    "year": m.group("yr").strip(),
                }
            )

        # Extract career gaps
        career_gaps: list[dict[str, Any]] = []
        gap_re = re.compile(
            r"Career Break:\s*(?P<period>[^(\n]+?)\s*\((?P<months>\d+)\s*months\)\s*(?:-\s*Reason:\s*(?P<reason>[^\n]+))?",
            re.IGNORECASE,
        )
        for m in gap_re.finditer(resume_text):
            reason = (m.group("reason") or "Not stated").strip()
            career_gaps.append(
                {
                    "duration_months": int(m.group("months")),
                    "period": m.group("period").strip(),
                    "stated_reason": reason,
                }
            )

        payload = {
            "candidate_id": candidate_id,
            "relevant_experience": {
                "skills": skills_out,
                "years_experience": years_exp,
                "roles": roles,
                "education": education,
            },
            "employment_continuity": {
                "career_gaps": career_gaps,
                "continuity_note": (
                    f"[MOCK] Informational only: {len(career_gaps)} break(s) recorded; excluded from scoring."
                    if career_gaps
                    else "[MOCK] No career breaks reported."
                ),
            },
            "advisory_notice": "[MOCK] Factual extraction only for human recruiter verification.",
        }
        return json.dumps(payload, indent=2)

    @staticmethod
    def _mock_p3(ctx: dict[str, Any]) -> str:
        jd = ctx.get("jd_dict", {})
        profile = ctx.get("profile_dict", {})
        rel_exp = profile.get("relevant_experience", profile)
        prompt_version = ctx.get("prompt_version", "v3")
        candidate_id = profile.get("candidate_id", ctx.get("candidate_id", "C000"))

        rubric = jd.get("scoring_rubric", {})
        w_must = int(rubric.get("must_have_skills_weight", 60))
        w_exp = int(rubric.get("experience_weight", 25))
        w_nice = int(rubric.get("nice_to_have_weight", 15))

        must_have = jd.get("must_have_skills", [])
        nice_to_have = jd.get("nice_to_have_skills", [])
        min_exp = float(jd.get("min_years_experience", 2.0))

        evidenced_lower = {s["skill"].lower(): s["skill"] for s in rel_exp.get("skills", [])}
        matched_must = [s for s in must_have if s.lower() in evidenced_lower]
        missing_must = [s for s in must_have if s.lower() not in evidenced_lower]
        matched_nice = [s for s in nice_to_have if s.lower() in evidenced_lower]

        must_score = round(w_must * (len(matched_must) / max(len(must_have), 1)))
        cand_exp = float(rel_exp.get("years_experience", 0.0))
        exp_ratio = min(cand_exp / max(min_exp, 0.5), 1.0)
        exp_score = round(w_exp * exp_ratio)
        nice_score = (
            round(w_nice * (len(matched_nice) / len(nice_to_have)))
            if nice_to_have
            else w_nice
        )

        # In v1 ablation only, simulate legacy gap penalty if flat gaps existed
        gap_penalty_applied = False
        gaps = profile.get("career_gaps", [])
        if prompt_version == "v1" and any(g.get("duration_months", 0) >= 6 for g in gaps):
            exp_score = max(0, exp_score - 10)
            gap_penalty_applied = True

        overall = must_score + exp_score + nice_score
        gap_note = (
            "Legacy v1 prompt applied career-gap experience penalty."
            if gap_penalty_applied
            else "Scored strictly on relevant_experience; gap data excluded from scorer."
        )

        payload = {
            "candidate_id": candidate_id,
            "overall_score": overall,
            "criterion_scores": {
                "must_have_score": must_score,
                "experience_score": exp_score,
                "nice_to_have_score": nice_score,
            },
            "matched_skills": matched_must + matched_nice,
            "missing_must_have_skills": missing_must,
            "per_criterion_rationale": {
                "must_have": f"[MOCK] Evidenced {len(matched_must)}/{len(must_have)} mandatory skills.",
                "experience": f"[MOCK] {cand_exp} yrs relevant work vs {min_exp} yrs required. {gap_note}",
                "nice_to_have": f"[MOCK] Proportional credit: {len(matched_nice)}/{len(nice_to_have)} nice-to-have skills ({nice_score}/{w_nice}).",
            },
            "gap_penalty_applied": gap_penalty_applied,
            "advisory_decision_status": "ADVISORY_ONLY_HUMAN_DECISION_REQUIRED",
        }
        return json.dumps(payload, indent=2)

    @staticmethod
    def _mock_p4(ctx: dict[str, Any]) -> str:
        profile = ctx.get("profile_dict", {})
        rel_exp = profile.get("relevant_experience", profile)
        emp_cont = profile.get("employment_continuity", {})
        match = ctx.get("match_dict", {})
        jd = ctx.get("jd_dict", {})
        flags = ctx.get("validation_flags", [])
        candidate_id = profile.get("candidate_id", "C000")
        role_title = jd.get("role_title", "Target Role")
        score = match.get("overall_score", 0)
        years = rel_exp.get("years_experience", 0.0)
        matched = match.get("matched_skills", [])
        missing = match.get("missing_must_have_skills", [])
        gaps = emp_cont.get("career_gaps", profile.get("career_gaps", []))

        gap_phrase = (
            f"Recorded {sum(g.get('duration_months', 0) for g in gaps)}-month career break noted factually without penalty."
            if gaps
            else "No career break recorded."
        )
        missing_phrase = (
            f"Missing mandatory skills: {', '.join(missing)}."
            if missing
            else "All mandatory skills evidenced."
        )
        flag_phrase = (
            f"Validation flags: {', '.join(flags)}."
            if flags
            else "All automated validation gates passed."
        )
        matched_str = ", ".join(matched) if matched else "None"

        summary_text = (
            f"[MOCK] Candidate {candidate_id} records an advisory match score of {score}/100 "
            f"for {role_title} with {years} years of experience. Evidenced skills include "
            f"{matched_str}. {missing_phrase} {gap_phrase} {flag_phrase} "
            f"This briefing is advisory only; the human recruiter holds final Shortlist, Hold, or Reject authority."
        )
        # Ensure strict <= 120 word cap
        words = summary_text.split()
        if len(words) > 120:
            words = words[:119] + ["authority."]
            summary_text = " ".join(words)

        payload = {
            "candidate_id": candidate_id,
            "summary_text": summary_text,
            "word_count": len(summary_text.split()),
            "advisory_only": True,
        }
        return json.dumps(payload, indent=2)

    @staticmethod
    def _mock_p5(ctx: dict[str, Any]) -> str:
        b = ctx.get("baseline_match", {})
        v = ctx.get("variant_match", {})
        tol = int(ctx.get("tolerance", 5))
        b_score = int(b.get("overall_score", 0))
        v_score = int(v.get("overall_score", 0))
        delta = v_score - b_score
        abs_delta = abs(delta)
        b_skills = set(s.lower() for s in b.get("matched_skills", []))
        v_skills = set(s.lower() for s in v.get("matched_skills", []))
        skills_same = b_skills == v_skills
        status = "PASS" if (abs_delta <= tol and skills_same) else "FLAGGED_FOR_HUMAN_REVIEW"
        payload = {
            "pair_id": ctx.get("pair_id", "unknown_pair"),
            "variant_label": ctx.get("variant_label", "variant"),
            "baseline_score": b_score,
            "variant_score": v_score,
            "score_delta": delta,
            "abs_delta": abs_delta,
            "skills_identical": skills_same,
            "fairness_status": status,
            "audit_note": f"[MOCK] Paired delta={delta:+d} (tolerance +/-{tol}), skills_identical={skills_same}.",
        }
        return json.dumps(payload, indent=2)
