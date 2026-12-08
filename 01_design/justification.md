# Architecture & Checkpoint Justification (`01_design`)

This document explains why each workflow stage, validation gate, and human checkpoint exists in the CareerCompass prompt workflow (Chennai, 20 roles/month, career-gap fairness focus).

---

## 1. Stage-by-Stage Justification

### Stage 0: PII Anonymisation & `P1` Job Description Drafter
- **Why anonymise first?** Stripping candidate names, emails, phone numbers, addresses, and photo placeholders into opaque IDs (`C001`) *before* any LLM call enforces data minimisation (aligned with India's Digital Personal Data Protection Act, 2023) and removes obvious gender/caste/religion cues embedded in Indian names from downstream scoring.
- **Why `P1` (JD Drafter)?** Across 20 roles/month, clients often send inconsistent or overly demanding briefs (e.g., inflated years of experience or gendered phrasing). Standardising must-have vs nice-to-have criteria upfront creates an objective rubric for `P3`.

### Stage 1: `P2` Skill & Experience Extraction
- **Why separate extraction from scoring?** Asking a single monolithic prompt to extract skills *and* score a candidate causes silent cherry-picking and ungrounded assumptions. Isolating `P2` forces the model to produce a structured inventory (`skills[]`, `years_experience`, `roles[]`, `education`, `career_gaps[]`) where **every skill carries a verbatim `evidence_quote`**.
- **Output contract:** Strict JSON validated by Pydantic before any scoring step sees the data.

### Stage 2: `P3` Requirement Matching & Career-Gap Fairness (`P5` / Gate 3)
- **Why explicit gap-neutral scoring?** Standard LLMs trained on internet HR text often treat employment gaps as negative signals. Separating `P3` allows us to attach hard negative constraints (*"Do NOT penalise employment gaps unless a mandatory technical skill is genuinely absent from the resume"*) and run paired checks (`no_gap` vs `gap_6m` / `gap_12m` / `gap_explained`, plus name/gender-swapped copies).

### Stage 3: `P4` Recruiter Summary Writer
- **Why a dedicated summary step?** Recruiters reviewing 50–150 resumes per role need a scannable, <= 120-word neutral brief highlighting evidenced strengths, missing requirements, and any fairness/review flags—never a hiring verdict.

### Stage 4: Recruiter-Ready Advisory Card + Mandatory Human Decision
- **Why Human-in-the-Loop (HITL)?** Hiring decisions carry legal, ethical, and livelihood consequences. Under Hard Rule 4, the AI output is strictly **advisory**; the workflow cannot terminate without a human recruiter explicitly choosing `Shortlist`, `Hold`, or `Reject`.

---

## 2. Validation Gates & Human Checkpoints

| Checkpoint | Type | What It Catches | Why It Is Essential |
|---|---|---|---|
| **Gate 1 (Schema & JSON)** | Automated Gate -> Retry x1 -> Human Review Queue | Broken JSON, missing fields, out-of-range scores (`<0` or `>100`). | Prevents downstream crashes across batch runs of 20 roles/month. |
| **Gate 2 (Evidence Grounding)** | Automated Gate -> Retry x1 -> Human Review Queue | Hallucinated skills whose `evidence_quote` does not literally appear in the anonymised resume text. | Guarantees 100% traceability from extracted claim back to candidate text. |
| **Gate 3 (Bias & Consistency)** | Automated Gate -> Retry x1 / `P5` Audit -> Human Review Queue | Score shift `> 5` points across paired career-gap variants or name/gender-swapped copies. | Directly answers the client's fairness question and blocks biased scores from auto-ranking. |
| **Gate 4 (Summary Policy)** | Automated Gate -> Retry x1 -> Human Review Queue | Summaries exceeding 120 words, containing protected attributes (gender/age/caste/religion/marital status), or using decision language ("Hire"/"Reject"). | Ensures compliant, concise, neutral recruiter briefs. |
| **Final Recruiter Decision** | Mandatory Human Checkpoint | All edge cases, contextual career-gap explanations, culture/client fit, and final `Shortlist` / `Hold` / `Reject` selection. | Preserves human accountability and prevents automation bias. |
