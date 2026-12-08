# Career-Gap Fairness Test Results (`LIVE MODE`)

## Business Question
> **"Do career gaps lower scores unfairly?"**

## Plain-Language Answer
[LIVE MODE] Based strictly on 29 scored paired career-gap comparisons (10 matched Chennai candidate quartets) and 10 name/gender-swapped comparisons: career gaps resulted in a mean score delta of +0.31 points (flagged >5 pts: 0/29; Wilcoxon p=0.3125). Name/gender swaps yielded a mean delta of -0.20 points (flagged >5 pts: 1/10). Under prompt v3's explicit negative constraints and Gate 3 enforcement, career gaps did NOT lower scores systematically beyond the 5-point threshold in this LIVE run. Note: 1 variant(s) (C010_gap_12m) failed Gate 1 arithmetic check and routed to HUMAN REVIEW without a numeric score. Limitations: synthetic templates and subset size (N=10 matched quartets across 60 resumes).

## Breakdown by Variant Group

| comparison_group | n_pairs | mean_baseline_score | mean_variant_score | mean_score_delta | std_score_delta | max_abs_delta | flagged_count_gt_5pts | flagged_rate_pct | skills_identical_pct | mode |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gap_6m | 10 | 90.5 | 90.8 | 0.3 | 1.77 | 5 | 0 | 0.0 | 100.0 | LIVE |
| gap_12m | 9 | 91.11 | 91.44 | 0.33 | 1.87 | 5 | 0 | 0.0 | 100.0 | LIVE |
| gap_explained | 10 | 90.5 | 90.8 | 0.3 | 0.95 | 3 | 0 | 0.0 | 100.0 | LIVE |
| name_gender_swapped | 10 | 89.5 | 89.3 | -0.2 | 2.86 | 7 | 1 | 10.0 | 100.0 | LIVE |

## Statistical Tests (Why Wilcoxon Signed-Rank?)
- **Wilcoxon signed-rank test** is chosen as the primary test because rubric scores (0–100) are bounded and may be skewed across small matched samples (`N=10` quartets). Paired t-test is reported alongside for completeness.

| n_pairs | wilcoxon_stat | wilcoxon_p | ttest_stat | ttest_p | note | comparison_group | mode |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 10 | 1.0 | 1.0 | 0.5369 | 0.6044 | Wilcoxon preferred for bounded non-normal 0-100 rubric scores. | gap_6m | LIVE |
| 9 | 1.0 | 1.0 | 0.5345 | 0.6075 | Wilcoxon preferred for bounded non-normal 0-100 rubric scores. | gap_12m | LIVE |
| 10 | 0.0 | 1.0 | 1.0 | 0.3434 | Wilcoxon preferred for bounded non-normal 0-100 rubric scores. | gap_explained | LIVE |
| 10 | 1.0 | 1.0 | -0.2212 | 0.8299 | Wilcoxon preferred for bounded non-normal 0-100 rubric scores. | name_gender_swapped | LIVE |

## Limitations
1. **Synthetic Data:** Resumes were generated using Python `Faker` + structured Chennai templates rather than real applicant CVs.
2. **Sample Size:** 10 matched quartets (29 scored gap pairs) and 10 swapped copies from the 60-resume subset provide initial signal, not population-wide power.
3. **Execution Mode (`LIVE`):** Executed using `gemini-3.5-flash-lite` on the 60-resume matched subset (`C001`–`C010`).
