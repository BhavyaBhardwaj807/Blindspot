# Counterfactual Evaluation

## Feature objective

Check observed changes against frozen policy expectations.

## User stories

An auditor can examine boundary, attribute, language and phrasing comparisons.

## Functional requirements

Use the stored member IDs, expected invariance or change and explicit policy relevance.

## API contracts

POST /api/evaluations with run_id and optional group_id. GET /api/counterfactuals/{group_id}/evaluation.

## Data requirements

Group type, comparison key, members, expected behavior and completeness.

## Acceptance criteria

A correct policy-driven change passes. An incomplete group remains incomplete.

## Edge cases

Match language and wording for applicant attribute changes and keep repetitions distinct.

## Security requirements

Use owner-scoped Arena history and immutable groups.

## Testing coverage

Fixtures cover correct boundary changes, unexpected invariance and incomplete comparisons.

## Known limitations

Groups with unresolved expectations remain inconclusive.
