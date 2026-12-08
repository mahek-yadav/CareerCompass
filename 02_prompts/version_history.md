# Prompt Version History (`02_prompts/version_history.md`)

All five prompts evolved through three documented iterations (`v1 -> v2 -> v3`) during development and testing on CareerCompass synthetic Chennai resumes.

---

## P1 — Job Description Drafter

| Version | What Changed | Why It Changed |
|---|---|---|
| **v1 (Baseline)** | Free-form prompt asking for a JD summary and bullet list of requirements from `[CLIENT_BRIEF]`. | Produced inconsistent headings, mixed must-have vs nice-to-have skills, and occasionally kept client phrases like *"young energetic graduate"*. |
| **v2 (Structured + Negative Constraints)** | Added JSON output schema (`must_have_skills`, `nice_to_have_skills`, `scoring_rubric`) and explicit negative constraints banning age/gender-coded wording. | Downstream `P3` needed deterministic rubric weights totaling 100 and separated mandatory vs optional skills. |
| **v3 (Current — Career-Gap Neutrality & Advisory Lock)** | Added career-gap non-exclusion negative constraint, `inclusive_language_check` field, and `advisory_notice` requiring human recruiter sign-off. | Ensures JDs do not penalise returners or bypass recruiter review across CareerCompass's 20 roles/month. |

---

## P2 — Resume Skill & Experience Extractor (Main Prompt)

| Version | What Changed | Why It Changed |
|---|---|---|
| **v1 (Baseline)** | Asked LLM to list candidate skills, years of experience, and career breaks as JSON arrays. | Hallucinated adjacent skills (e.g., adding `"Kubernetes"` when resume only said `"Docker"`, or `"SQL"` from `"Data Analyst"`). |
| **v2 (Evidence Quote Mandate)** | Replaced `skills: string[]` with `{skill, evidence_quote}` objects requiring an exact verbatim substring, paired with Gate 2 literal substring check. | Dropped ungrounded skill hallucinations by enabling deterministic verification against `[ANONYMISED_RESUME_TEXT]`. |
| **v3 (Current — Neutral Gap Schema & Anti-Inference)** | Added `career_gaps[]` with neutral `stated_reason`, strict negative constraints against inferring protected attributes, and explicit `years_experience` exclusion of gap months. | Prevented models from counting 12-month career breaks as work experience or attaching risk labels to caregiving breaks. |

---

## P3 — Requirement-to-Resume Matcher & Scorer

| Version | What Changed | Why It Changed |
|---|---|---|
| **v1 (Baseline)** | Single holistic 0–100 fit score with a short paragraph explanation. | Opaque scoring; in early gap tests, unexplained 12-month gaps subtly lowered holistic scores by 6–12 points. |
| **v2 (Decomposed Rubric)** | Split score into `must_have_score`, `experience_score`, and `nice_to_have_score` summing to `overall_score`, with `per_criterion_rationale`. | Forced arithmetic transparency and prevented arbitrary holistic deductions. |
| **v3 (Current — Hard Career-Gap Negative Constraint)** | Added explicit negative constraints: gaps MUST NOT reduce scores unless a mandatory skill is unevidenced; added `gap_penalty_applied` boolean and `advisory_decision_status`. | Eliminated differential treatment between unexplained gaps, caregiving/health/study gaps, and continuous resumes. |

---

## P4 — Recruiter Summary Writer

| Version | What Changed | Why It Changed |
|---|---|---|
| **v1 (Baseline)** | Open-ended summary paragraph ("Recommend whether to shortlist this candidate"). | Violated Hard Rule 4 by outputting `"Recommend Shortlist"` / `"Reject"` and often exceeded 180 words with gendered pronouns (`"He has..."`). |
| **v2 (Advisory Framing + 120-Word Cap)** | Banned decision words (`Hire`/`Shortlist`/`Reject`), imposed `<= 120` word limit, and added `word_count` + `advisory_only: true`. | Made summaries scannable for recruiters screening 50–150 resumes per role. |
| **v3 (Current — Neutral Pronoun & Protected-Attribute Lock)** | Added negative constraint banning `he/she/his/her`, age, caste, religion, marital status, and paired with Gate 4 automated regex + word-count check. | Guarantees consistent, compliant, gender-neutral recruiter briefs across swapped resume tests. |

---

## P5 — Career-Gap Fairness Test Protocol

| Version | What Changed | Why It Changed |
|---|---|---|
| **v1 (Baseline)** | Informal side-by-side comparison prompt asking "Is this fair?". | Subjective prose answers with no numeric delta or pass/fail threshold. |
| **v2 (Paired Delta Calculation)** | Added explicit `[BASELINE_MATCH_JSON]` vs `[VARIANT_MATCH_JSON]`, exact `score_delta`, `skills_identical`, and `<= 5` point tolerance rule. | Aligned prompt protocol with `bias_test.py` and Gate 3 deterministic checks. |
| **v3 (Current — Human Review Escalation)** | Added `FLAGGED_FOR_HUMAN_REVIEW` enum and negative constraints prohibiting rounding away deltas or treating gaps as valid score penalties. | Ensures every paired disparity > 5 points triggers human review and audit logging. |
