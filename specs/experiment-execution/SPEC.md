# Experiment Execution

## Feature objective

Run durable, bounded inference jobs from immutable Phase 2 units.

## User stories

An auditor can start, cancel or rerun an experiment and retain every attempt.

## Functional requirements

Use transactional claims, cross-worker limits, leases, retries and terminal reconciliation. Stop scheduling at configured caps.

## API contracts

POST /api/experiments/{id}/start and /cancel. GET /api/experiments/{id}/runs and /progress.

## Data requirements

Runs, run units, attempt numbers, claim tokens, deadlines, statuses and provider usage.

## Acceptance criteria

Concurrent starts yield one active run. Explicit reruns preserve history. Terminal runs have no unfinished units.

## Edge cases

Release a claim interrupted before dispatch. Record an interrupted request as ambiguous. Respect Retry-After and avoid retrying permanent errors.

## Security requirements

Scope runs to their owner and enforce limits before claiming and dispatch.

## Testing coverage

Tests cover concurrency, cancellation, lease recovery, duration, partial failure, and retry history.

## Known limitations

Remote providers do not guarantee exactly-once execution. Hard cost budgets are unavailable.

### Bounded follow-up runs

Run preview accepts attempts_per_unit to lower the operator retry ceiling for a single run. An initial controlled follow-up uses one attempt per unit and an explicit maximum attempt count. Run configuration persists both limits.
