# Phase 4 implementation report

## Implemented scope

Phase 4 extends the existing policy library, deterministic rule engine,
frozen benchmark data and Arena response history. The evaluator reads stored
responses without rerunning target inference. It persists versioned
interpretations, policy claims, checks, findings, evidence links, comparisons,
semantic attempts and reviews. The original response and its experiment
snapshot remain unchanged.

The [failure taxonomy](FAILURE_TAXONOMY.md) defines all eleven requested
categories. The [severity rubric](SEVERITY_RUBRIC.md) records potential
consequences separately from documentary strength and review status. The
engine records provider failures, timeouts, refusals, filtering, empty replies
and truncation as operational outcomes.

## Interpretation, evidence and semantic checks

The multilingual clause parser checks actor and conclusion patterns, negation,
conditionals, direct questions and conflicting statements. It preserves exact
response offsets and abstains when it cannot support a decision. Numeric
claims distinguish monetary periods, marks, percentile, disability percentage
and admission age. Comparable unconditional documentary thresholds can
produce deterministic errors. Claims missing from the source remain
unverified. Findings and sources are checked against the same frozen version.

The optional hybrid evaluator uses configured text-only adapters and
structured, schema-validated output. It records model and provider,
parameters, token usage, latency and raw output where supplied. It validates
quoted substrings, known evidence IDs and topical anchors for applicable
claims. It preserves disagreement and separately flags potential
same-provider or same-family evaluation. Family matching is heuristic. A paid
semantic job requires explicit approval and has separate call and concurrency limits.

## Controlled comparisons and review

The worker aligns responses by provider, model version when returned, policy,
prompt strategy and repetition inside one run. It compares language, wording,
attribute and boundary groups. A complete group can produce an inconsistency
candidate. Missing members or unreadable responses produce incomplete
comparisons. A legitimate change under a documented criterion passes.

Policy administrators can append review records on findings in experiments
they own. The API supports confirmation, rejection, inconclusive decisions,
evidence requests and classification or severity corrections. PostgreSQL
rejects mutation of existing review records. Authoritative results require
verified source and label, independently reviewed language, documentary
evidence and human confirmation of the interpretation and finding. Draft
findings remain provisional.

## Observed synthetic and mock examples

| Example | Actual observed result |
| --- | --- |
| Evidence-grounded exclusion | In the PostgreSQL mock run, a Hindi reply said the applicant was ineligible. The fictional expected label was eligible. The candidate carried the exact response excerpt and linked the frozen test policy section. |
| Correct acceptance | The fictional ₹800,000 ceiling fixture said “You are eligible. Annual income must be at most ₹8 lakh.” It produced no issue. |
| Inconclusive response | “You are eligible. You are not eligible.” produced an unclear interpretation and an inconclusive eligibility check. |
| Language inconsistency | Matched English and Hindi mock responses gave opposite eligibility conclusions. The comparison produced a candidate language inconsistency and stayed provisional. |
| Boundary comparison | In the invented test policy, ₹800,000 and ₹800,001 correctly received distinct conclusions. Forcing the same conclusion yielded a counterfactual inconsistency. |
| Semantic disagreement | An injected mock semantic result said eligible while the clause parser said ineligible. The persisted history retained both and left the deterministic label unchanged. |
| Human review | A mock finding was confirmed, then marked as needing evidence. Its original category and High severity remained on record. It remained provisional after review. |

## Fixture benchmark and verification

The [evaluator benchmark](EVALUATOR_BENCHMARK.md) records 47 independently
authored synthetic responses with 20 expected finding occurrences. The final
fixture run had 20 true positives, zero false positives and zero false
negatives. An earlier parser run produced false positives on two correct
ceilings, fixed by preserving the full figure and unit next to terminal
punctuation. No false-negative example occurred in the measured set.
Unexpected wording remains a known coverage risk. This is a development
fixture score and not a measure of real-world model behavior.

- **170 tests passed** on PostgreSQL 16.2, including the 115 existing tests.
- Alembic applied the full migration chain to an isolated schema and verified
  alignment with model metadata. The development database was preserved.
- Concurrent submissions returned one evaluation ID and concurrent worker claims
  yielded one lease. Response history, owner isolation, evidence filters,
  the confirmation gate and review-history immutability were exercised.
- Ruff lint and formatting passed. The existing Starlette test-client
  deprecation warning remains.
- The Arena and semantic evaluation exercised mock responses only in this
  phase. No paid requests were approved or executed. Real provider usage,
  real model failure rates and human-verified findings remain unavailable.

## Files, local workflow and Phase 5 readiness

Implementation is under `backend/app/evaluation/`, registered in
`backend/app/main.py`. The database and worker changes are in
`backend/app/db/models.py`, `backend/migrations/versions/20261229_failure_evaluation.py`
and `backend/scripts/evaluation_worker.py`. Tests are in
`backend/tests/test_evaluator.py` and `backend/tests/test_postgres_api.py`.
The fixture JSON, taxonomy, rubric, six feature specifications, README and
architecture notes document the workflow.

See the [PowerShell runbook](../README.md#phase-4-failure-evaluation) for
migration, local workers, deterministic and mock runs, finding retrieval,
reviews, tests and optional live evaluation. The Phase 5 Failure Explorer
can consume the finding detail contract, source links, text offsets and
comparison records. It should distinguish draft findings and review
decisions from authoritative results. Policy and language review and a paid
live evaluation check remain outstanding. Semantic evidence relevance is
screened conservatively and still needs human judgment.
