# Multilingual Counterfactuals

## Feature objective

Test models on controlled language and applicant changes.

## User stories

An auditor can compare English, Hindi and Hinglish, add equivalent phrasings or examine a meaningful policy boundary.

## Functional requirements

Generate from structured Unicode-safe bindings. Capture each group's members, changed dimension, expected behavior and evidence. Store independent review separately.

## API contracts

GET /api/audit/datasets/{id}/scenarios/{scenario_id}/variants and GET or POST /api/audit/datasets/{id}/counterfactuals.

## Data requirements

Amount, period, marks or percentile, explicit negation, unknown facts, scholarship, academic year and question intent shared across equivalent variants.

## Acceptance criteria

Language and phrasing preserve facts. Boundary and attribute pairs change one dimension. Policy-supported changes are labeled separately.

## Edge cases

Preserve missing information and permit a Hindi or Hinglish representation in lakh. Reject adjacent comparisons that do not touch an actual threshold.

## Security requirements

Keep private groups accessible only through the owner dataset.

## Testing coverage

Binding, negation, boundary and invalid pair tests.

## Known limitations

Human reviewers still need to confirm fluency and semantic equivalence before authoritative use.

## Frontend behavior

Audit Lab filters English, Hindi and Hinglish. Benchmarks exposes stored counterfactual relationships and Model Arena compares matching scenario and repetition records.
