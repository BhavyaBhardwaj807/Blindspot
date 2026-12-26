# Policy Version Management

## Feature objective

Control review and publication of policy versions.

## User stories

An administrator can prepare and review a version. An auditor can distinguish drafts from verified ground truth.

## Functional requirements

Create and edit drafts, submit for review, attest verification and retire published versions. Block unresolved rules.

## API contracts

POST /api/admin/policies, POST /api/admin/policies/{id}/versions, PUT /api/admin/policy-versions/{id}, POST /api/admin/policy-versions/{id}/submit-review, /verify, /retire

## Data requirements

Version identifier, year, source references, content hash, rules, limitations and review record.

## Acceptance criteria

Only pending versions can be verified with explicit attestation. Published content cannot be edited.

## Edge cases

Identical imports are skipped. Changed content under an existing version is rejected. Retirement preserves history.

## Security requirements

Administrator role required. PostgreSQL triggers protect published contents.

## Testing coverage

Tests cover workflow, invalid definitions, immutability and idempotent import.

## Known limitations

Human source verification is required before publishing the seeded drafts.

## Frontend behavior

An owned policy view displays limitations and the administrator-only submit and verify controls. Verification requires attestation and notes.
