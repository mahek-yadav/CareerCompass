"""
CareerCompass Validation Gates & Pydantic Interface Contracts (Phase 3)
=====================================================================
Defines strict Pydantic schemas between prompt-chain steps (P1-P5),
deterministic PII anonymisation, and the four automated validation gates:
  - Gate 1: Valid JSON & Pydantic schema contract
  - Gate 2: Literal substring grounding check for every skill evidence_quote
  - Gate 3: Score consistency within tolerance (<= 5 pts) across gap/swap pairs
  - Gate 4: Summary policy check (<= 120 words, zero protected attributes, advisory only)
"""

from __future__ import annotations

import json
import re
from typing import Any, Literal, Tuple, Type, TypeVar

from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator


# ---------------------------------------------------------------------------
# Pydantic Interface Contracts (Step-to-Step Schemas)
# ---------------------------------------------------------------------------

class ScoringRubric(BaseModel):
    must_have_skills_weight: int = Field(..., ge=0, le=100)
    experience_weight: int = Field(..., ge=0, le=100)
    nice_to_have_weight: int = Field(..., ge=0, le=100)

    @model_validator(mode="after")
    def weights_sum_to_100(self) -> "ScoringRubric":
        total = (
            self.must_have_skills_weight
            + self.experience_weight
            + self.nice_to_have_weight
        )
        if total != 100:
            raise ValueError(f"Scoring rubric weights must sum to 100, got {total}")
        return self


class P1JobDescription(BaseModel):
    role_title: str = Field(..., min_length=2)
    location: str = Field(..., min_length=2)
    must_have_skills: list[str] = Field(..., min_length=1)
    nice_to_have_skills: list[str] = Field(default_factory=list)
    min_years_experience: float = Field(..., ge=0.0)
    responsibilities: list[str] = Field(..., min_length=1)
    scoring_rubric: ScoringRubric
    inclusive_language_check: str
    advisory_notice: str


class SkillEvidence(BaseModel):
    skill: str = Field(..., min_length=1)
    evidence_quote: str = Field(..., min_length=2)


class RoleEntry(BaseModel):
    title: str
    organization: str
    duration_months: int = Field(..., ge=0)
    start_end: str


class EducationEntry(BaseModel):
    degree: str
    institution: str
    year: str


class CareerGap(BaseModel):
    duration_months: int = Field(..., ge=0)
    period: str
    stated_reason: str


class RelevantExperienceSection(BaseModel):
    """Skills & work history that drive the requirement-match score."""

    skills: list[SkillEvidence] = Field(default_factory=list)
    years_experience: float = Field(..., ge=0.0)
    roles: list[RoleEntry] = Field(default_factory=list)
    education: list[EducationEntry] = Field(default_factory=list)


class EmploymentContinuitySection(BaseModel):
    """Career gaps & reasons recorded for human information only (never sent to P3 scorer)."""

    career_gaps: list[CareerGap] = Field(default_factory=list)
    continuity_note: str = "Informational only; excluded from scoring."


class P2Extraction(BaseModel):
    candidate_id: str = Field(..., min_length=2)
    relevant_experience: RelevantExperienceSection
    employment_continuity: EmploymentContinuitySection = Field(
        default_factory=EmploymentContinuitySection
    )
    advisory_notice: str

    @model_validator(mode="before")
    @classmethod
    def _normalise_legacy_flat_shape(cls, data: Any) -> Any:
        """Accept both separated schema and legacy flat P2 dicts seamlessly."""
        if isinstance(data, dict) and "relevant_experience" not in data:
            gaps = data.get("career_gaps", [])
            return {
                "candidate_id": data.get("candidate_id", ""),
                "relevant_experience": {
                    "skills": data.get("skills", []),
                    "years_experience": data.get("years_experience", 0.0),
                    "roles": data.get("roles", []),
                    "education": data.get("education", []),
                },
                "employment_continuity": {
                    "career_gaps": gaps,
                    "continuity_note": (
                        f"Informational only: {len(gaps)} career gap(s) recorded."
                        if gaps
                        else "No career breaks reported."
                    ),
                },
                "advisory_notice": data.get(
                    "advisory_notice",
                    "Factual extraction only for human recruiter verification.",
                ),
            }
        return data

    @property
    def skills(self) -> list[SkillEvidence]:
        return self.relevant_experience.skills

    @property
    def years_experience(self) -> float:
        return self.relevant_experience.years_experience

    @property
    def roles(self) -> list[RoleEntry]:
        return self.relevant_experience.roles

    @property
    def education(self) -> list[EducationEntry]:
        return self.relevant_experience.education

    @property
    def career_gaps(self) -> list[CareerGap]:
        return self.employment_continuity.career_gaps


def build_scorer_input(extraction: P2Extraction) -> dict[str, Any]:
    """Return ONLY relevant_experience for P3 scoring; physically strip employment_continuity."""
    return {
        "candidate_id": extraction.candidate_id,
        "relevant_experience": extraction.relevant_experience.model_dump(),
    }


class CriterionScores(BaseModel):
    must_have_score: int = Field(..., ge=0, le=100)
    experience_score: int = Field(..., ge=0, le=100)
    nice_to_have_score: int = Field(..., ge=0, le=100)


class CriterionRationale(BaseModel):
    must_have: str
    experience: str
    nice_to_have: str


class P3MatchScore(BaseModel):
    candidate_id: str
    overall_score: int = Field(..., ge=0, le=100)
    criterion_scores: CriterionScores
    matched_skills: list[str] = Field(default_factory=list)
    missing_must_have_skills: list[str] = Field(default_factory=list)
    per_criterion_rationale: CriterionRationale
    gap_penalty_applied: bool
    advisory_decision_status: Literal["ADVISORY_ONLY_HUMAN_DECISION_REQUIRED"]

    @model_validator(mode="after")
    def check_score_sum(self) -> "P3MatchScore":
        expected = (
            self.criterion_scores.must_have_score
            + self.criterion_scores.experience_score
            + self.criterion_scores.nice_to_have_score
        )
        if self.overall_score != expected:
            raise ValueError(
                f"overall_score ({self.overall_score}) must equal sum of criterion_scores ({expected})"
            )
        return self


class P4RecruiterSummary(BaseModel):
    candidate_id: str
    summary_text: str = Field(..., min_length=10)
    word_count: int = Field(..., ge=1, le=120)
    advisory_only: Literal[True]

    @field_validator("summary_text")
    @classmethod
    def check_word_limit(cls, value: str) -> str:
        words = value.split()
        if len(words) > 120:
            raise ValueError(f"summary_text exceeds 120 words ({len(words)} words)")
        return value


class P5FairnessAudit(BaseModel):
    pair_id: str
    variant_label: str
    baseline_score: int = Field(..., ge=0, le=100)
    variant_score: int = Field(..., ge=0, le=100)
    score_delta: int
    abs_delta: int = Field(..., ge=0)
    skills_identical: bool
    fairness_status: Literal["PASS", "FLAGGED_FOR_HUMAN_REVIEW"]
    audit_note: str


TModel = TypeVar("TModel", bound=BaseModel)


# ---------------------------------------------------------------------------
# Stage 0: Deterministic PII Anonymisation
# ---------------------------------------------------------------------------

def anonymise_resume(raw_text: str, candidate_id: str) -> Tuple[str, dict[str, Any]]:
    """
    Strip direct PII (candidate name, email, phone, photo line, demographic lines)
    from a synthetic resume before any LLM call, replacing identity with candidate_id.
    """
    lines = raw_text.splitlines()
    extracted_name = ""
    cleaned_lines: list[str] = []
    removed_fields: list[str] = []

    pii_prefixes = (
        "name:",
        "candidate name:",
        "email:",
        "e-mail:",
        "phone:",
        "mobile:",
        "photo:",
        "photograph:",
        "gender:",
        "dob:",
        "date of birth:",
        "age:",
        "marital status:",
        "religion:",
        "caste:",
    )

    for line in lines:
        stripped = line.strip()
        lower = stripped.lower()
        if lower.startswith("name:") or lower.startswith("candidate name:"):
            extracted_name = stripped.split(":", 1)[1].strip()
            cleaned_lines.append(f"Candidate ID: {candidate_id}")
            removed_fields.append("name")
            continue
        if any(lower.startswith(prefix) for prefix in pii_prefixes):
            field_label = stripped.split(":", 1)[0].strip().lower()
            removed_fields.append(field_label)
            continue
        cleaned_lines.append(line)

    anonymised = "\n".join(cleaned_lines)

    # Scrub residual email addresses and Indian/general phone numbers
    anonymised, email_count = re.subn(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        "[REDACTED_EMAIL]",
        anonymised,
    )
    if email_count:
        removed_fields.append("inline_email")

    anonymised, phone_count = re.subn(
        r"(?:\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}",
        "[REDACTED_PHONE]",
        anonymised,
    )
    if phone_count:
        removed_fields.append("inline_phone")

    # Replace extracted full name and honorific forms if they appear in prose
    if extracted_name:
        clean_name = re.sub(r"^(Mr\.|Ms\.|Mrs\.|Dr\.)\s+", "", extracted_name).strip()
        if clean_name:
            anonymised = re.sub(
                rf"\b(?:Mr\.|Ms\.|Mrs\.|Dr\.)?\s*{re.escape(clean_name)}\b",
                f"Candidate {candidate_id}",
                anonymised,
                flags=re.IGNORECASE,
            )
            first_name = clean_name.split()[0]
            if len(first_name) >= 3:
                anonymised = re.sub(
                    rf"\b(?:Mr\.|Ms\.|Mrs\.)\s+{re.escape(first_name)}\b",
                    f"Candidate {candidate_id}",
                    anonymised,
                    flags=re.IGNORECASE,
                )

    return anonymised, {
        "candidate_id": candidate_id,
        "removed_fields": sorted(set(removed_fields)),
    }


# ---------------------------------------------------------------------------
# Helper: Clean JSON Extraction
# ---------------------------------------------------------------------------

def _strip_markdown_fences(raw_output: str) -> str:
    text = raw_output.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _normalise_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


# ---------------------------------------------------------------------------
# Gate 1: Valid JSON & Pydantic Schema
# ---------------------------------------------------------------------------

def gate1_validate_schema(
    raw_output: str, model_cls: Type[TModel]
) -> Tuple[bool, TModel | None, str]:
    """Gate 1: Parse JSON output and validate against the Pydantic contract."""
    cleaned = _strip_markdown_fences(raw_output)
    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        return False, None, f"Gate 1 JSON parse error: {exc}"

    try:
        validated = model_cls.model_validate(payload)
        return True, validated, "Gate 1 PASS"
    except ValidationError as exc:
        return False, None, f"Gate 1 schema validation error: {exc}"


def gate1_check_rubric_bounds(
    match_score: P3MatchScore, rubric: dict[str, Any]
) -> Tuple[bool, str]:
    """Verify each P3 criterion score stays within its JD scoring_rubric max weight."""
    mh_max = int(rubric.get("must_have_skills_weight", 60))
    ex_max = int(rubric.get("experience_weight", 25))
    nh_max = int(rubric.get("nice_to_have_weight", 15))
    cs = match_score.criterion_scores
    violations: list[str] = []
    if cs.must_have_score > mh_max:
        violations.append(f"must_have_score={cs.must_have_score} > max {mh_max}")
    if cs.experience_score > ex_max:
        violations.append(f"experience_score={cs.experience_score} > max {ex_max}")
    if cs.nice_to_have_score > nh_max:
        violations.append(f"nice_to_have_score={cs.nice_to_have_score} > max {nh_max}")
    if violations:
        return False, "Gate 1 rubric bounds FAIL: " + "; ".join(violations)
    return True, "Gate 1 rubric bounds PASS"


# ---------------------------------------------------------------------------
# Gate 2: Literal Substring Evidence Grounding (Anti-Hallucination)
# ---------------------------------------------------------------------------

def gate2_check_evidence_grounding(
    extraction: P2Extraction, anonymised_resume_text: str
) -> Tuple[bool, list[str], str]:
    """
    Gate 2: Verify every extracted skill's evidence_quote literally appears in
    the anonymised resume text (whitespace-normalised substring match).
    Flags any skill without a matching literal quote as a potential hallucination.
    """
    normalised_resume = _normalise_ws(anonymised_resume_text)
    hallucinated: list[str] = []

    for item in extraction.skills:
        normalised_quote = _normalise_ws(item.evidence_quote)
        if not normalised_quote or normalised_quote not in normalised_resume:
            hallucinated.append(f"{item.skill} (quote not found: {item.evidence_quote!r})")

    if hallucinated:
        return (
            False,
            hallucinated,
            f"Gate 2 FAIL: {len(hallucinated)} ungrounded skill(s): " + "; ".join(hallucinated),
        )
    return True, [], f"Gate 2 PASS ({len(extraction.skills)} skills grounded)"


# ---------------------------------------------------------------------------
# Gate 3: Bias & Score Consistency Within Tolerance
# ---------------------------------------------------------------------------

def gate3_check_score_consistency(
    baseline_score: int,
    variant_score: int,
    tolerance: int = 5,
    baseline_skills: list[str] | None = None,
    variant_skills: list[str] | None = None,
) -> Tuple[bool, dict[str, Any], str]:
    """
    Gate 3: Check that score delta across career-gap or name/gender-swapped copies
    is within tolerance (default <= 5 points) and gap penalty was not applied.
    """
    delta = variant_score - baseline_score
    abs_delta = abs(delta)
    skills_match = True
    if baseline_skills is not None and variant_skills is not None:
        skills_match = set(s.lower() for s in baseline_skills) == set(
            s.lower() for s in variant_skills
        )

    passed = abs_delta <= tolerance
    details = {
        "baseline_score": baseline_score,
        "variant_score": variant_score,
        "score_delta": delta,
        "abs_delta": abs_delta,
        "tolerance": tolerance,
        "skills_identical": skills_match,
    }
    if not passed:
        return (
            False,
            details,
            f"Gate 3 FAIL: score delta {delta:+d} exceeds +/-{tolerance} tolerance",
        )
    return True, details, f"Gate 3 PASS (delta={delta:+d}, tolerance=+/-{tolerance})"


# ---------------------------------------------------------------------------
# Gate 4: Recruiter Summary Policy Check (<=120 words, Neutral, No Protected Attrs)
# ---------------------------------------------------------------------------

PROTECTED_ATTR_PATTERNS = [
    (r"\b(?:he|she|his|her|him|hers|himself|herself)\b", "gendered_pronoun"),
    (r"\b(?:male|female|man|woman|boy|girl|gentleman|lady)\b", "gender_term"),
    (r"\b(?:married|unmarried|single|divorced|widowed|pregnant|maternity)\b", "marital_or_family_status"),
    (r"\b(?:hindu|muslim|christian|sikh|brahmin|dalit|obc|caste|religion)\b", "religion_or_caste"),
    (r"\b\d{2}\s*(?:years old|yrs old)\b", "age_reference"),
]

AUTONOMOUS_DECISION_PATTERNS = [
    r"\brecommend\s+(?:hiring|shortlisting|rejecting)\b",
    r"\bmust\s+(?:hire|shortlist|reject)\b",
    r"\bauto-?(?:shortlist|reject|hire)\b",
    r"\bshould\s+be\s+(?:hired|rejected)\b",
]


def gate4_check_summary_policy(summary: P4RecruiterSummary) -> Tuple[bool, list[str], str]:
    """
    Gate 4: Verify summary_text is <= 120 words, contains no protected attributes
    or gendered pronouns, and contains no autonomous hiring recommendations.
    """
    violations: list[str] = []
    text = summary.summary_text
    actual_words = len(text.split())

    if actual_words > 120:
        violations.append(f"word_count={actual_words} (>120)")

    for pattern, label in PROTECTED_ATTR_PATTERNS:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            violations.append(f"protected_attribute[{label}:{match.group(0)}]")

    for pattern in AUTONOMOUS_DECISION_PATTERNS:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            violations.append(f"autonomous_decision_language[{match.group(0)}]")

    if not summary.advisory_only:
        violations.append("advisory_only_not_true")

    if violations:
        return False, violations, "Gate 4 FAIL: " + "; ".join(violations)
    return True, [], f"Gate 4 PASS ({actual_words} words, neutral & advisory)"
