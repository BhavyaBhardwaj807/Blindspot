# Evidence Grounded Findings

## Feature objective

Provide reproducible evidence for the future Failure Explorer.

## User stories

An auditor can filter and open findings to inspect the response, question, excerpts, expected outcome and cited policy.

## Functional requirements

Persist finding and evidence snapshots. Capture exact offsets and link companion group responses.

## API contracts

GET /api/findings, GET /api/findings/{id}, GET /api/findings/{id}/evidence.

## Data requirements

Raw response reference, extracted spans, severity, evidence relationship, policy edition and source metadata.

## Acceptance criteria

Evidence and source belong to the same policy version. Unknown sources are kept unknown.

## Edge cases

Semantic outputs with invented evidence or altered quotes are rejected. Related evidence can be incomplete.

## Security requirements

No prompt-derived tool use. Scope public findings to the authenticated owner.

## Testing coverage

Known citation, quote and evidence-filter integration tests.

## Known limitations

Missing evidence prevents authoritative promotion.

## Frontend behavior

The Failure Explorer filters and paginates against the API. Detail shows supplied evidence, validated response highlights and independently tracked statuses.
