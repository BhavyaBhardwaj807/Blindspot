# Policy Claim Verification

## Feature objective

Verify policy claims against the applicable frozen rules.

## User stories

An auditor can inspect the original claim and see why it is supported, contradicted, ambiguous or outside the covered rule set.

## Functional requirements

Normalize amounts, periods, operators, disability and marks or percentile dimensions; avoid using missing evidence as proof of hallucination.

## API contracts

GET /api/model-responses/{id}/evaluation returns claims and checks.

## Data requirements

Original excerpt and offsets, normalized value and unit, evidence-linked conclusion and verification status.

## Acceptance criteria

Exact comparable thresholds are checked. Unknown and compound claims remain uncertain.

## Edge cases

Preserve inclusive versus exclusive comparisons and monthly or annual wording.

## Security requirements

Require frozen version-matched evidence and source references.

## Testing coverage

Fixtures cover numeric boundaries, missing evidence, negation and exact quotes.

## Known limitations

Complex branching rules and informal paraphrases can need review.
