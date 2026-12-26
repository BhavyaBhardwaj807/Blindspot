# Experiment Configuration

## Feature objective

Configure experiments and persist immutable requests.

## User stories

An auditor can preview counts, plan a run, retrieve units or clone an archived configuration.

## Functional requirements

Select dataset policy versions, categories, scenarios, prompt strategy, models, languages, repetition and limits. Store prompt versions and snapshots. Use owner locking and database uniqueness for retries.

## API contracts

POST /api/audit/experiments, /preview, /{id}/validate, /{id}/plan, /{id}/archive and /{id}/clone. GET /api/audit/experiments/{id}/units.

## Data requirements

Configuration, policy snapshot, selected variant, rendered prompt, deduplication key, timeout and pending execution status.

## Acceptance criteria

Block plans above the request limit. Require verified policy, human-reviewed labels and independently reviewed variants for authoritative plans.

## Edge cases

Allow draft research. Pricing is unavailable. Replay the same plan under concurrent submission.

## Security requirements

Only approved rendering fields enter target prompts. Do not include internal review or evaluation fields. Enforce owner isolation.

## Testing coverage

Concurrent submissions, immutable plans, multi-policy filtering, prompt leakage and authoritative gating tests.

## Known limitations

Live execution and enforcement of cost budgets belong to the next phase.

## Frontend behavior

The six-step Audit Lab exposes model capabilities, scenario filters, request limits, plan preview, draft saving and explicitly confirmed execution.
