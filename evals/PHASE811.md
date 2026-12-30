# Phase 8.1.1 release verification

## Container verification

Docker Desktop Linux builds of both production images passed. The isolated Compose verification used a uniquely named project, private network and separate PostgreSQL volume with temporary credentials. It verified migration, restoration, health checks, application connectivity, viewer login, denied writes, policy evidence, report downloads and persistence across restart. The verification stopped its own services and retained its isolated volume. Existing services and volumes were left untouched.

Run `python scripts/verify_containers.py` with a working Docker engine to repeat the check. This creates a new isolated volume on each run.

## Data and security

The sanitized restoration contained 84 audited responses, 10 report snapshots, 53 policy evidence records, 15 evaluation revisions and 34 historical finding rows. Read-only queries against the permanent research database confirmed 84/84 response results and 10/10 report digests unchanged. The demo denies writes and paid inference. No provider requests or deployment were performed.

The final release selection excludes local environment files, database clusters, backups, private provider traces, raw research artifacts, virtual environments, dependency directories and temporary logs. Git history and selected files were scanned for credential patterns and personal paths. Pattern scans have limited coverage and do not replace manual review.

## Verification

- PostgreSQL backend suite passed 357 tests.
- A clean staged checkout passed 355 tests with two private historical-artifact checks skipped. The public release includes only the sanitized pilot preview summary.
- Frontend unit suite passed 5 tests and Playwright passed 11 tests.
- Alembic, Ruff, TypeScript, ESLint and the production frontend build passed.
- Both production Linux images built and passed isolated integration checks.

## Research limitations

The exploratory pilot has 60 successful responses, 17 semantic attempts, 14 valid interpretations, 3 rejected interpretations and 7 undispatched requests. Deterministic coverage was 31/60 and hybrid coverage was 28/60. Five final candidates remain provisional. Independent human validation is deferred and no candidate is confirmed.

## Release scope

The release targets the existing main branch. Deployment, hosting purchase, paid inference and changes to historical research conclusions are outside this release.
