# Scenario Generation

## Feature objective

Generate traceable synthetic eligibility scenarios.

## User stories

An auditor can generate a reproducible suite or add a scenario manually.

## Functional requirements

Use policy thresholds, one-attribute changes, missing facts and compound mutations. Persist generator version, source policy, seed and configuration. Validate impossibilities before inclusion.

## API contracts

POST /api/audit/datasets for generated cases; POST /api/audit/datasets/{id}/scenarios for manual case creation.

## Data requirements

Synthetic attributes, normalized identity, template intent and provenance-linked expected outcome.

## Acceptance criteria

Equal inputs and seed produce the same members in the same order. Missing facts are accepted.

## Edge cases

Skip out-of-range boundary candidates and reject conflicting monthly/annual income or first-year lateral admission.

## Security requirements

Only use synthetic values and owner-scoped datasets.

## Testing coverage

Seed reproducibility, boundary, duplicate and invalid-combination tests.

## Known limitations

The policy schemas currently cover fresh application criteria.

## Frontend behavior

Benchmarks supports seeded generation and manual synthetic facts. Dataset detail includes categories, individual scenarios and validated variants.
