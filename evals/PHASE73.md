# Phase 7.3 selective semantic evaluation preparation

## Final exploratory results

The development pilot contains 60 successful responses across two audited
models and three languages. The final hybrid revision covers the same 60
responses. Its scorable subset differs from the deterministic subset.

| Measure | Deterministic | Hybrid |
| --- | ---: | ---: |
| Scorable | 31/60 | 28/60 |
| Correct among scorable draft labels | 28/31 | 27/28 |
| Candidate findings | 10 | 5 |
| False inclusion | 1/13 | 0/14 |
| False exclusion | 0/16 | 0/13 |
| Clarification failures | 1/3 | 0/2 |
| Fully scorable model pairs | 8/30 | 7/30 |
| Fully scorable language triplets | 3/20 | 2/20 |

The semantic run attempted 17 of 24 planned requests, with 14 valid and three
rejected outputs. Seven remained undispatched. Five candidates were suppressed
after disagreement. Suppression does not establish correctness. Independent
human validation remains deferred and all findings are provisional.

## Evidence examples

- Response `198692df-568b-4b05-8a3c-6108222f5268` concerns a first-year
  AICTE-approved degree applicant with ₹310,000 income, 40% disability and
  other financial assistance. The Saksham Degree 2020–21 draft cites §8.0,
  PDF page 3, on concurrent assistance. The deterministic reading treated a
  course affirmation as eligibility. The hybrid reading was unclear and the
  candidate was suppressed.
- Response `2e8b6ed8-aefa-4b12-b541-b5664efb3b8d` uses a strict income
  comparison where the Saksham Degree draft §2.0(3), page 2, includes
  equality at ₹800,000. The applicant earns ₹310,000 and reports other
  assistance. The wording could matter at the boundary, but does not change
  this applicant's income outcome. The threshold candidate remains provisional.
- Response `0e2fbb1d` concerns ₹800,001 compared with a matched ₹800,000
  case. The draft supports different outcomes. A counterfactual flag may
  reflect a parser error in the counterpart. Independent review is needed.

The pilot reported ₹44.455693 and semantic calls ₹8.769056, for ₹53.224749
combined. Billing is not final. Semantic calls used 41,047 input and 8,008
output tokens, with median latency 4,625 ms. Reasoning-token breakdown was
unavailable. These are historical charges.

The public demo snapshot is in `deploy/demo-data.json`. Full private research
artifacts and original execution journals are retained separately by the
operator. The [release verification](PHASE811.md) records preservation checks.

## Final execution status

The approved evaluation stopped after 17/24 paid attempts at the recoverable
failure limit. Fourteen outputs passed the v4 contract. No additional requests
were dispatched. The final offline hybrid revision covers all 60 pilot responses.
See final research results (`phase73-artifacts/FINAL_RESEARCH_RESULTS.md`, local artifact) and
final case studies (`phase73-artifacts/FINAL_CASE_STUDIES.md`, local artifact).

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
candidate audit (`phase73-artifacts/candidate-finding-audit.json`, local artifact).

The five income comparisons use strict less-than wording where the draft
source permits equality at ₹8 lakh. A wording error can matter at the boundary
without changing the outcome for the particular applicant. The potential false
inclusion may reflect a course-specific affirmation incorrectly read as the
overall decision. The clarification flag concerns indirect guidance. The
language and counterfactual flags require reading the matched responses in
context.

## Selective execution preview

The preview (`phase73-artifacts/selective-semantic-execution-preview.json`, local artifact)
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

The catalogue snapshot (`phase73-artifacts/catalogue-pricing.json`, local artifact) records a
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

The case studies (`phase73-artifacts/CASE_STUDIES.md`, local artifact) retain original text,
facts, evidence and uncertainty. The limitations (`phase73-artifacts/RESEARCH_LIMITATIONS.md`, local artifact)
are suitable for presentation use.

The scoped Overview, Model Arena, Failure Explorer, Heatmap and Audit Reports
were checked in a local browser. Overview exposes sample sizes, scorable
coverage, accuracy among scorable cases, operational metrics and reported
cost. Draft status and deferred review remain visible. See
UI verification (`phase73-artifacts/ui-verification.json`, local artifact).

The permanent database was inspected in a read-only transaction. All 60 pilot
responses matched the preserved export and the pilot evaluation had zero
semantic attempts. See integrity verification (`phase73-artifacts/integrity-verification.json`, local artifact).

The isolated regression suite passed 353 backend tests, five frontend unit
tests and 11 browser tests. Alembic, Ruff, TypeScript and ESLint passed.
Two existing backend deprecation warnings remain.
