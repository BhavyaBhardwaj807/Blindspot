# Auditor Authentication

## Feature objective

Authenticate auditors and enforce role boundaries.

## User stories

An auditor can register and access private profiles. A policy administrator can manage policy versions.

## Functional requirements

Registration creates auditor accounts only. Login issues expiring JWTs. Local bootstrap creates administrators interactively.

## API contracts

POST /api/auth/register, POST /api/auth/login, GET /api/auth/me

## Data requirements

Users store normalized email, Argon2 hash and role.

## Acceptance criteria

Duplicate email returns 409. Invalid credentials or expired tokens return 401. Auditor administration returns 403.

## Edge cases

Concurrent duplicate registration is constrained by the database. Role changes in the database take effect on subsequent requests.

## Security requirements

Never return password hashes. Require a strong signing secret and validate issuer and audience.

## Testing coverage

PostgreSQL API tests cover registration, expiry, role enforcement and ownership.

## Known limitations

No password recovery, OAuth or token revocation in Phase 1.

## Frontend behavior

The workspace restores the role through FastAPI and stores its JWT in a same-origin HttpOnly session cookie. Login, registration, logout and expired-session handling are available.
