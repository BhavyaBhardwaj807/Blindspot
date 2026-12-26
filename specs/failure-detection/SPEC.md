# Failure Detection

## Feature objective

Turn stored response attempts into evidence-grounded candidate findings.

## User stories

An auditor can evaluate a historical response or finished Arena run with a deterministic or hybrid worker.

## Functional requirements

Interpret multilingual clauses, run eligibility and policy checks, and retain operational outcomes independently.

## API contracts

POST /api/evaluations, GET /api/evaluations/{id}, GET /api/evaluations/{id}/progress.

## Data requirements

Evaluator version, normalized interpretation, expected label provenance, checks, candidate classifications and semantic metadata.

## Acceptance criteria

The evaluator preserves original responses. Repeated requests reuse the same job and a deliberate revision preserves both histories.

## Edge cases

Abstain when the interpretation conflicts or source rules are unresolved. Keep refusals and timeouts separate.

## Security requirements

Require ownership, provider approval for paid evaluation and separate semantic limits.
Keep live semantic evaluation disabled by default. An independently configured AI Credits evaluator records provider and model-family overlap. Direct self-evaluation through the gateway is blocked.

## Testing coverage

Authored response fixtures and PostgreSQL evaluation integration.

## Known limitations

Template coverage is conservative. Paid evaluator behavior has not been measured.

## Frontend behavior

Arena controls enqueue deterministic or configured semantic evaluation and show evaluator version and progress. Paid evaluation requires confirmation.
