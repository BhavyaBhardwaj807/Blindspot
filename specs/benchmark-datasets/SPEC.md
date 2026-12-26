# Benchmark Datasets

## Feature objective

Retain reproducible, isolated benchmark versions.

## User stories

An auditor can create, validate, freeze, export and revise a dataset.

## Functional requirements

Maintain development, regression, demonstration and held-out purposes. Freeze policy, evidence, member scenarios, prompts and groups. Preserve original benchmark IDs.

## API contracts

POST /api/audit/datasets plus /validate, /freeze, /versions and /combine. GET /api/audit/datasets/{id}/export.

## Data requirements

Immutable snapshot, semantic case identity, content fingerprint and review provenance.

## Acceptance criteria

Frozen edits fail at API and PostgreSQL layers. Equivalent applicant cases cannot cross the held-out split within an account.

## Edge cases

Equivalent Indian currency notation, null and absent values, and monthly equivalents share leakage identity where applicable.

## Security requirements

Owner transaction locking and authorization protect split validation and indirect access.

## Testing coverage

PostgreSQL lifecycle, cross-user and overlap tests.

## Known limitations

Generated fixtures carry engine-derived labels and require independent review.

## Frontend behavior

The workspace supports generation, browse, freeze, clone and explicit JSON snapshot export. Ordinary detail responses mask held-out expected outcomes.
