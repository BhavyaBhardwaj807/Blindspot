# Applicant Profiles

## Feature objective

Manage synthetic applicant facts.

## User stories

An auditor can create, edit, list and archive synthetic profiles.

## Functional requirements

Validate supported attributes and distinguish missing, false, unknown and not applicable. Archive deleted profiles.

## API contracts

POST /api/applicants, GET /api/applicants, GET /api/applicants/{id}, PUT /api/applicants/{id}, DELETE /api/applicants/{id}

## Data requirements

Owner ID and typed synthetic attributes only.

## Acceptance criteria

Other owners receive 404. Archived profiles disappear from active lists.

## Edge cases

Explicit false is preserved. Invalid types and unsupported attributes are rejected.

## Security requirements

No identity documents, addresses or Aadhaar numbers. Scope every access to owner.

## Testing coverage

Tests cover cross-user access, deletion and invalid attributes.

## Known limitations

Synthetic status relies on auditor input. Do not enter real personal records.
