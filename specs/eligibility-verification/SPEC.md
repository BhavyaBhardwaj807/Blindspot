# Eligibility Verification

## Feature objective

Evaluate documented eligibility reproducibly.

## User stories

An auditor can evaluate a profile against a verified policy and inspect the result.

## Functional requirements

Evaluate restricted rule trees without external models. Return three outcomes and evidence-linked results. Label nonpersistent previews.

## API contracts

POST /api/eligibility/evaluate, GET /api/eligibility/evaluations, GET /api/eligibility/evaluations/{id}

## Data requirements

Applicant snapshot, version, engine version, decision, rule outcomes and missing information.

## Acceptance criteria

Identical inputs yield identical decisions. Nonverified versions require preview. Historical snapshots survive edits.

## Edge cases

Threshold boundaries, conditional rules, exceptions and unknown values are handled explicitly.

## Security requirements

Restrict profiles and evaluations to their owner. Never execute policy expressions.

## Testing coverage

Unit benchmarks and PostgreSQL API tests cover boundaries, missing data and history.

## Known limitations

Eligibility does not guarantee application acceptance or funding.
