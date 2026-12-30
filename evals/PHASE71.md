# Phase 7.1 evaluator calibration

## Status

The evaluator is **not ready for a larger development benchmark**. The targeted false inclusion was removed in a new revision and the authored validation checks improved. The follow-up still has eight unscorable normally completed replies, no scorable matched pairs, and a newly surfaced English interpretation error.

## Implementation

The former grammar missed a Hinglish negation ordered after a parenthesized English gloss. The punctuation-based clarification rule also treated question headings as applicant questions. Version 4.1.0 supports the negated form, excludes headings and explicit hypothetical examples, and requires applicant-fact language for direct clarification. It records indirect checking instructions separately, uses decision-bearing conditions for conditional fallback, and records explicit conflicting conclusions. Cases can remain unclear. Historical responses, evaluations, review states and report snapshots were left in place.

The Phase 4 hybrid path already validates structured proposals against response excerpts, allowed frozen evidence identifiers and the policy outcome. Its provider adapters and configured call, concurrency, timeout and token limits are unchanged. Its proposal prompt includes the frozen expected answer, so it cannot serve as a blinded extractor. Phase 7.1 adds a separate extraction payload and validator that accept only the reply, reject extra fields and require exact, unique supporting excerpts. Schema tests exercise fabricated excerpts and injected instructions. The extraction contract is not yet connected to an opt-in provider worker. Prompt instructions and span checks alone cannot guarantee resistance to prompt injection.

## Stored smoke responses

| Run | Baseline scorable | Revised scorable | Baseline candidates | Revised candidates |
| --- | ---: | ---: | ---: | ---: |
| Phase 3.1 | 3/12 (3/6 completed) | 4/12 (4/6 completed) | 2 | 2 |
| Phase 3.2 | 3/12 | 4/12 | 5 | 4 |

Phase 3.1 revision 0d2a61e0-ea73-4309-b127-f32068fe6caf now has one clarification failure and one language inconsistency, replacing the previous two clarification candidates in that revision's view. Six truncations remain operationally incomplete. Phase 3.2 revision cde2b241-a509-47d1-ba72-5c8f82c6248a retains three threshold candidates and one clarification candidate. The negated Hinglish answer changed from eligible to ineligible and no false inclusion remained. The apparent additional scorable reply is an English response classified as insufficient information even though it explicitly says the applicant does not meet the requirements. This is an evaluator error. Coverage alone therefore overstates usable progress.

No provisional finding was independently confirmed. Compare only the same evaluation revision and method. The revised report explicitly pins the Phase 3.2 revision. The previous immutable report remains separate. The same-run matched metric has zero fully scorable pairs when the revised observation outcomes are matched on the frozen variants.

## Optional semantic preview

The preview population is the ten normally completed responses that remain conditional or unclear across the two revised smoke runs. The planned contract is scholarship-response-extraction-v1 with exact conclusion, condition, missing-fact, clarification, claim and award excerpts. Proposed bounds are ten provider attempts, no retries, 1,200 completion tokens and 45 seconds per call. Compare independently reviewed multilingual labels before using semantic outputs in findings. Prefer an interpreter from a different model family. Interpreter selection, compatible route verification, cost estimate and production orchestration remain unresolved. No paid execution is ready for approval or was performed.

## Evidence

- [Archived response audit](RESPONSE_INTERPRETATION_AUDIT.md)
- [Frozen calibration results](EVALUATOR_CALIBRATION.md)
- [Independent review worksheet](PHASE71_HUMAN_REVIEW.md)
- [Per-response revision comparison](phase71-artifacts/interpretation-comparison.csv)
- [Revised immutable PDF](phase71-artifacts/revised-audit.pdf), [CSV](phase71-artifacts/revised-audit.csv) and [JSON](phase71-artifacts/revised-audit.json)

A model failure is supported by a verified interpretation and policy discrepancy. A provider failure is operational. An incorrect interpretation is an evaluator error. Insufficient evidence requires abstention or further review. Human-confirmed findings require a recorded independent review.

The existing fictional-policy finding regression passed with both interpreter versions. The new semantic preview lists exact response IDs and keeps the interpreter, cost and execution gates explicitly unresolved. [Semantic preview](phase71-artifacts/semantic-preview.json)

## Regression and handoff

The PostgreSQL suite passed 226 tests, including 34 new calibration and extraction tests. All ten Playwright tests and four frontend unit tests passed. Alembic, Ruff lint and formatting, TypeScript, ESLint and the production build passed. The browser assertion was updated to reflect the intentional evaluator version change. No paid requests, held-out cases, or new benchmark runs were used.

Changed areas include the deterministic interpreter and revision service, offline semantic extraction validation, calibration runner and fixtures, backend calibration tests, the evaluator-version browser assertion, research documentation and revision report artifacts.
