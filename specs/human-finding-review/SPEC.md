# Human Finding Review

## Feature objective

Record human review without losing automated evidence.

## User stories

A policy administrator can confirm, reject or correct a finding on an owned experiment.

## Functional requirements

Append review actions with rationale, prior and new state, evidence references and optional severity or taxonomy changes.

## API contracts

POST /api/findings/{id}/review, GET /api/findings/{id}/reviews.

## Data requirements

Reviewer ID, timestamp, previous status, revised classification, severity and interpretation confirmation.

## Acceptance criteria

Review history is immutable. Confirming a draft finding keeps it provisional.

## Edge cases

Request further evidence or mark disputed findings inconclusive.

## Security requirements

Require policy administrator role and owner access. A database trigger guards review history.

## Testing coverage

Tests cover ownership, corrections, append-only enforcement and draft gating.

## Known limitations

Independent policy, benchmark label and language approval remain separate.

## Frontend behavior

The review form is available to policy administrators. It requires a rationale and displays append-only history and the backend authority state.
