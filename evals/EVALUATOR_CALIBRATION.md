# Evaluator calibration

The authored corpus has 54 text fixtures in 18 groups, with English, Hindi and Hinglish variants. Rows 1–10 are development groups (30 texts). Rows 11–18 were reserved for validation (24 texts) and scored once after development. Labels are engineering annotations pending independent review. This is a separate evaluator corpus and contains no held-out scholarship cases.

From the backend directory, run `python -m scripts.evaluator_calibration`. The script compares a pinned Git interpreter with the current implementation over the same reserved texts.

| Metric | Baseline | Revised |
| --- | ---: | ---: |
| Interpretation agreement | 21/24 | 24/24 |
| Clearly classifiable eligibility and missing-information cases | 9/9 | 9/9 |
| Explicit negation cases | 3/3 | 3/3 |
| Conditional cases | 3/3 | 3/3 |
| Correct abstentions | 9/12 | 12/12 |
| Heading-only clarifications detected | 3/3 | 0/3 |
| Clarification precision | 3/6 | 3/3 |
| Clarification recall | 3/3 | 3/3 |
| Clarification false positives / false negatives | 3 / 0 | 0 / 0 |
| Scorable coverage | 12/24 | 9/24 |
| Multilingual decision consistency | 8/8 | 8/8 |
| Evidence span offset round trips | 15/15 | 12/12 |

The three baseline errors were question headings. No revised fixture was misclassified on this set. The short, balanced authored texts provide limited coverage of real formatting and compound arguments. The experiment did not independently label and score policy finding precision or recall. Exact span matching checks excerpt provenance and cannot establish correct interpretation.

A separate finding regression used the existing 47 independently authored fictional scholarship cases with expected finding categories. Both interpreters produced 20 true positives, zero false positives and zero false negatives, for precision 20/20 and recall 20/20. This is existing regression coverage and is not an independent finding-validation set for Phase 7.1. The observed errors in the archived multilingual smoke responses remain material.

Extraction calibration uses the archived response cohort and leaves the 30-development and 24-validation split unchanged. Future agreement, abstention and clarification metrics require independent labels. Mock outputs test workflow safety and do not count as model accuracy evidence.

### Live calibration outcome

The approved Claude calibration stopped after one normal provider completion. Its code-fenced body failed strict JSON validation, so zero semantic interpretations and zero evidence excerpts were accepted. Eleven approved selections were not dispatched. The deterministic baseline was 2/12 scorable across the planned population. The one attempted response remained unscorable, leaving no comparable hybrid coverage denominator and no fully scorable matched pair. Independent human review is still required, and no semantic accuracy, precision or recall was calculated.

The historical Claude body passed JSON and schema checks after narrowly scoped fence removal but failed exact excerpt validation on three claims. The revised source-span contract was tested with authored mock outputs only. Neither offline replay nor supporting span provenance measures LLM interpretation accuracy. The revised blinded population includes the previously omitted English denial and retains both controls.

### Revised v2 calibration outcome

Five of twelve approved calls were dispatched. Four passed the contract and one was rejected for a missing conclusion statement. The run stopped without retries. Two semantic-assisted outcomes, one agreement and one disagreement were recorded. The English denial remains inconclusive in the hybrid route. The completed revision contains two observations and no matched model pairs. The failed revision is excluded from analytics. Independent blinded review remains necessary. The [verification](phase711-artifacts/v2-live-verification.json) and [response comparisons](phase711-artifacts/v2-live-interpretation-comparison.json) retain the evidence.

### Outcome-specific contract

The v4 contract requires distinct evidence for definitive, conditional, insufficient-information and refusal interpretations. Unclear responses require explicit abstention. Source integrity remains mandatory. Structural validation does not establish semantic accuracy.

The [historical replay](phase711-artifacts/historical-replay-v3.json) covers six unchanged Claude outputs. Four v3 outputs have compatible structure. The conditional output remains rejected without an explicit conditional conclusion. The initial v2 quote output fails evidence validation. No live v4 outputs or human labels are available.

Two independent blinded assessments are required for adjudication. Policy verification is separately initiated and remains provisional. The [proposed preview](phase711-artifacts/semantic-calibration-preview-v3.json) covers eight remaining responses at an estimated ₹6.25. No paid execution has been approved or started for this preview.

The [verification record](phase711-artifacts/verification-v3.json) covers the 276-test PostgreSQL suite, eleven browser workflows and frontend checks. No paid inference ran. The eight-request preview remains unapproved.

### Live v4 calibration

The approved eight calls completed without retries or contract failures. Three decisions agreed exactly and five were semantic-assisted from UNCLEAR. Three of eight were scorable, with one fully scorable matched pair. Two provisional threshold findings require review for possible numeric comparator parsing errors. Reported interpreter cost was ₹3.385203 for 19,016 tokens, with median latency 4,929.5 ms.

The [verification](phase711-artifacts/v4-live-verification.json) keeps historical v3 results separate. The [blinded worksheet](phase711-artifacts/blinded-review-v4.md) is ready for two independent reviewers. Policy verification and adjudication remain separate. Paid extraction is disabled. Independent research validity remains unverified.
