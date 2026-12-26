# Policy Library

## Feature objective

Browse versioned scholarship policies.

## User stories

An auditor can locate a policy and inspect its applicable year.

## Functional requirements

List policies and versions. Expose verification state and limitations.

## API contracts

GET /api/policies, GET /api/policies/{policy_id}, GET /api/policies/{policy_id}/versions, GET /api/policy-versions/{version_id}

## Data requirements

Stable policy ID, authority, jurisdiction, URLs and version metadata.

## Acceptance criteria

Responses identify the version and state. Drafts remain visibly labeled.

## Edge cases

Multiple academic years remain separate. Missing IDs return 404.

## Security requirements

Policy reads require authentication. Source URLs are treated as data.

## Testing coverage

API tests exercise policy creation and version retrieval.

## Known limitations

Only two pending-review source bundles are seeded.

## Frontend behavior

The Policy Library presents searchable schemes, version history, per-version rule and evidence counts and official source links.
