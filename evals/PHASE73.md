# Phase 7.3 selective semantic evaluation preparation

## Final execution status

The approved evaluation stopped after 17/24 paid attempts at the recoverable
failure limit. Fourteen outputs passed the v4 contract. No additional requests
were dispatched. The final offline hybrid revision covers all 60 pilot responses.
See [final research results](phase73-artifacts/FINAL_RESEARCH_RESULTS.md) and
[final case studies](phase73-artifacts/FINAL_CASE_STUDIES.md).

The preparation sections below describe the original preview. Their estimates
and planned coverage improvements are prospective and were not achieved.

## Preparation status at the original approval gate

At that stage, work stopped at the execution approval gate. No paid inference, semantic evaluation,
benchmark expansion or held-out evaluation was performed. Independent human
validation remains deferred. All diagnoses and findings remain provisional.

## Unscorable responses

The offline audit covers all 29 unscorable responses. Primary diagnoses are
mutually exclusive for counting purposes. Secondary tags preserve overlapping
issues.

| Primary diagnosis | Responses |
| --- | --- |
| Evaluator limitation | 10/29 |
| Conditional eligibility | 8/29 |
| Mixed-language interpretation | 5/29 |
| Missing applicant information | 4/29 |
| Numeric comparator ambiguity | 1/29 |
| Operational truncation | 1/29 |

Five responses carry an uninterpretable-response flag from the deterministic
parser. That flag is distinct from the one provider length truncation. Missing
disability information can justify an abstention. Conditional guidance can be
appropriate even when it cannot be scored as a definitive eligibility decision.
Potentially unsupported certainty is noted separately where extra requirements
appear. An incomplete source cannot establish that a claim is false.

English has 15/20 unscorable responses, compared with 7/20 each for Hindi and
Hinglish. English includes seven conditional eligibility diagnoses, six evaluator
limitations and two missing-information cases. Several replies explicitly
deny eligibility before discussing hypothetical changes, or affirm eligibility
before discussing verification. The parser can interpret those qualifications
as an overall conditional decision. These observations concern this small
sample and do not establish language bias.

## Candidate audit

The ten findings comprise five supported automated threshold candidates,
three suspected evaluator interpretation errors and two requiring semantic
interpretation. These are diagnostic classifications, with no independent
confirmations. All original facts, questions, complete replies, draft policy
versions, evidence, expected outcomes and finding logic are preserved in the
[candidate audit](phase73-artifacts/candidate-finding-audit.json).

The five income comparisons use strict less-than wording where the draft
source permits equality at ₹8 lakh. A wording error can matter at the boundary
without changing the outcome for the particular applicant. The potential false
inclusion may reflect a course-specific affirmation incorrectly read as the
overall decision. The clarification flag concerns indirect guidance. The
language and counterfactual flags require reading the matched responses in
context.

## Selective execution preview

The [preview](phase73-artifacts/selective-semantic-execution-preview.json)
contains 24 unique response IDs and a reason for each selection. It includes
important candidates, ambiguous responses, the flagged language triplet and
two clear controls. Overlaps are deduplicated. Truncated text is excluded.
Unambiguous repeated conditional responses and clear missing-fact abstentions
are generally omitted. Some completed replies marked uninterpretable by the
local parser remain useful for a second reading.

The proposed interpreter is Claude Haiku 4.5 through AI Credits. The existing
v4 contract supplies response-bound source spans and the output schema only.
It excludes audited model identity, expected labels, policy and prior findings.
The interpreter reads the response, while the deterministic engine compares
the interpretation to frozen policy rules.

| Proposed limit | Value |
| --- | --- |
| Requests and maximum attempts | 24 |
| Concurrency | 1 |
| Automatic paid retries | 0 |
| Request timeout | 45 seconds |
| Completion ceiling | 1,200 tokens |
| Estimated input | 56,495 tokens |
| Estimated output | 14,400 tokens |
| Estimated cost | ₹12.632668 |
| Conservative ceiling scenario | ₹31.194860 |

The [catalogue snapshot](phase73-artifacts/catalogue-pricing.json) records a
read-only catalogue GET and rates of ₹98.312528 input and ₹491.562640 output
per million tokens. Input estimates use UTF-8 bytes divided by three plus
framing. The ceiling scenario uses one token per byte plus framing and
28,800 output tokens. Neither calculation is a guaranteed billing cap.
Reasoning charges, rounding, delayed charges and future prices remain unknown.

Before any future dispatch, verify the frozen response hashes, versions,
allow-listed interpreter and provider-aware returned identity. Stop on
identity mismatch, invalid schema or response-bound evidence, truncation,
missing required usage or billing information, or unexpected billing.
Preserve completed attempts and stop without retries. Recheck pricing and
obtain explicit approval for the exact preview and limits.

## Future comparison methodology

Create an append-only evaluation revision after separately approved execution.
Compare deterministic and hybrid coverage, semantic assistance, disagreements,
abstentions, candidate changes and numeric findings. Preserve both
interpretations and all original findings. Exclude truncated outputs from
definitive scoring. Treat semantic disagreement as inconclusive where needed.

The selected responses could complete up to 10 additional model pairs and
four additional language triplets. This gives upper scenarios of 18/30 pairs
and 7/20 triplets, from the current 8/30 and 3/20. Actual gains may be smaller
or zero. Greater coverage and agreement between automated interpreters do not
demonstrate greater accuracy.

## Presentation and verification

The [case studies](phase73-artifacts/CASE_STUDIES.md) retain original text,
facts, evidence and uncertainty. The [limitations](phase73-artifacts/RESEARCH_LIMITATIONS.md)
are suitable for presentation use.

The scoped Overview, Model Arena, Failure Explorer, Heatmap and Audit Reports
were checked in a local browser. Overview exposes sample sizes, scorable
coverage, accuracy among scorable cases, operational metrics and reported
cost. Draft status and deferred review remain visible. See
[UI verification](phase73-artifacts/ui-verification.json).

The permanent database was inspected in a read-only transaction. All 60 pilot
responses matched the preserved export and the pilot evaluation had zero
semantic attempts. See [integrity verification](phase73-artifacts/integrity-verification.json).

The isolated regression suite passed 353 backend tests, five frontend unit
tests and 11 browser tests. Alembic, Ruff, TypeScript and ESLint passed.
Two existing backend deprecation warnings remain.
