# Phase 2.1 implementation and verification

## Before and after

Phase 2 already had local PDF ingestion, eight policy drafts, policy-based
scenario mutations, three template languages, owner-scoped dataset storage
and a simple model-by-language planning matrix. It had no durable execution
units, split isolation, frozen dataset versions, explicit review provenance,
controlled groups, seeded ordering or separate preview and planning workflow.

Phase 2.1 adds normalized and seeded generation, manual cases, grouped
counterfactuals, variant validation, reviewer attestations, versioned dataset
snapshots, held-out isolation, multi-policy selection, experiment configuration
and previews, a transactional planner and immutable prompt snapshots.

## Recommended initial policies

Use AICTE Saksham Degree 2020–21, AICTE Pragati Degree 2020–21 and UGC Ishan
Uday 2026–27 for development. The first two are historical editions and benchmark
questions include their year. None of the actual policy drafts or new benchmark
labels has independent human approval. SSSJKL lateral entry, Swanath's
applicable edition and concurrent awards, and full scanned MHA PMSS transcription
remain open. See the [eight-draft readiness matrix](../data/policies/POLICY_READINESS.md).

## Benchmark coverage

| Split | Policy datasets | Distinct applicants | Standard variants | Language groups | Boundary pairs | Attribute pairs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Development | 3 | 84 | 252 | 84 | 15 | 133 |
| Held-out | 3 | 19 | 57 | 19 | 0 | 17 |

Development covers 18 numeric boundary cases, 25 missing-information cases
and 27 conditional or compound cases. Across the six generated datasets,
all 103 labels are computed by the deterministic engine. All 309 standard
variants pass deterministic binding checks. Independent review counts are
zero. Phrasing groups are supported on demand and were exercised through the API.

The prior 24 benchmark IDs and expectations remain in their existing corpus.
They still require documentary confirmation and are outside these totals.
See [benchmark coverage and multilingual review fixtures](SCENARIO_BENCHMARK.md)
for a three-language Ishan Uday example and Saksham's 39%/40% controlled pair.

## Preview and execution-plan examples

The integration test used three synthetic boundary scenarios, nine selected
variants, two model identifiers and two repetitions. The preview returned
36 requests and a draft policy status. It had no cost estimate. Setting a limit
of 35 blocked creation. The 36-unit plan stored a per-unit scenario and variant
snapshot, policy version, model identifier, timeout, template version, full
rendered prompt, repetition and pending status.

Four concurrent requests for the same three-unit configuration returned a
single experiment ID. Four plan retries returned the same persisted units.
Unique constraints cover experiment configuration keys and unit deduplication
keys. PostgreSQL rejected a direct update to a frozen dataset.

The grounded prompt test included only the relevant documentary excerpt and
applicant question. The test checked that an internal sentinel, expected
outcomes and rule traces were absent. Multi-policy tests confirmed that a model
prompt receives excerpts only from its selected policy snapshot. Closed-book
units render the question directly.

## Verification

- **100 tests passed** on PostgreSQL 16.2 in an isolated schema, including all
  90 prior tests. Alembic applied migrations to the empty test schema and
  confirmed that migration head matched ORM metadata.
- Ruff lint and formatting passed. The test dependency emitted one existing
  Starlette test-client deprecation warning.
- Tests exercised draft and authoritative gating with fictional policies,
  frozen dataset immutability, variant bindings and phrasing, owner isolation,
  fixture coverage, request counting, limits, concurrent planning and retries.
- The development database was not reset.

## Files and Phase 3 handoff

Changes are in `backend/app/audits/`, `backend/app/db/models.py`,
`backend/app/rules/engine.py`, the Phase 2.1 Alembic migration,
`backend/scripts/prepare_audit_benchmark.py`, the Audit Lab tests, README,
architecture notes, five feature specifications and the three Phase 2.1 review
documents. The README contains exact PowerShell setup and request examples.

Phase 3 can consume immutable pending units. Authoritative benchmarking still
requires independent policy, label and language review. Held-out isolation is
account-scoped. Current templates cover fresh applications. The planner stores
cost budgets for a future executor and reports pricing as unavailable.
