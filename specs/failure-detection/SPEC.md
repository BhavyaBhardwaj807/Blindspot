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

Length-stopped responses are operationally incomplete. Provider reasoning usage can help explain truncation when reported. Missing reasoning metadata cannot establish the amount of hidden generation.

The interpreter records direct applicant-fact requests separately from indirect advice to check documentation. Evaluation 4.1.0 adds an extraction-only semantic schema for offline validation. It does not replace the existing semantic proposal worker.

The selected-response extraction job preserves original deterministic interpretation, semantic extraction, routing and verified excerpts as separate fields. The separate preview admits no worker task. Definitive disagreement suppresses candidates and remains inconclusive.

Version 3 extraction validates a strict JSON envelope, binds evidence IDs to the original response hash and Unicode offsets, and stops further dispatch on contract rejection. A normal provider finish and an accepted interpretation remain separate outcomes.
## Outcome-specific extraction

The v4 extraction contract requires outcome-specific source evidence. Eligible and
ineligible decisions require an applicant-specific conclusion. Conditional decisions
require a conditional conclusion and its relevant condition. Insufficient information
requires evidence of inability to decide, with missing facts where stated. Refusal
requires refusal evidence. Unclear results require an abstention reason. Empty responses
remain in the operational validation pipeline.

Source identifiers are resolved against the original response and checked for ownership,
hash and offsets. Structural validation cannot prove that a labelled span actually
entails the claimed meaning. Independent review remains necessary.

An explicitly approved calibration batch shares an eight-attempt budget, serial dispatch,
zero retries, a 1,200-token allowance and a 45-second timeout. Local malformed output is
rejected and retained in the denominator. Two consecutive or three total local failures
stop the batch. Integrity, authorization, provider and unknown failures stop it immediately.
These thresholds are operational safeguards. Historical jobs retain their original policy.

## Numeric comparator verification

The Phase 7.2 offline replay is stored as a separate provisional revision.
Reused semantic extractions retain their source IDs and do not count as new
provider calls. Select the revision explicitly in analytics to avoid combining
its interpretations with historical evaluations. Independent review remains
deferred and no candidate is automatically confirmed.

Evaluator 4.2.0 binds numeric comparisons to local threshold expressions.
An applicant fact alone is not a policy requirement. Conflicting or ambiguous
comparators require review. The offline Phase 7.1.2 replay preserves historical
findings and records corrected candidates separately. See evals/PHASE712.md.
