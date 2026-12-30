# Phase 8.1 release verification

## Status

The frozen research demo is prepared for operator review. The application build, isolated PostgreSQL restoration, production identity guards and read-only access checks passed locally. Cloud deployment and Linux container builds remain unverified. Docker Desktop's engine was unavailable on this Windows host. No deployment or purchase was performed.

## Research preservation

The permanent database was queried in read-only transactions. Its verified identity, schema and revision remained unchanged. All 84 response result objects and all 10 report digests matched the export. Counts were 84 responses, 15 evaluation revisions, 34 historical finding rows, 31 semantic-attempt rows and 10 reports. These historical totals include earlier work and revisions. The final exploratory pilot has 60 successful responses, 17 semantic attempts, 14 valid interpretations, 3 rejected interpretations and 7 undispatched requests. Deterministic coverage was 31/60 and hybrid coverage was 28/60. Five final candidates remain provisional and none is independently confirmed.

The export contains synthetic research records and policy evidence. User references are pseudonymized. A new viewer account is provisioned during restore. Local storage paths and stored filenames are removed. Original research record IDs and report snapshots are retained. Report snapshot hashes were verified. No provider calls, paid semantic evaluations or new research runs were initiated.

## Portable data

The controlled export is [deploy/demo-data.json](../deploy/demo-data.json). Its file SHA-256 is `843185556a19caaf46144d8bc930351178ee60e3f317b9de2f75db070106b93c`. The embedded payload checksum is `51ab82d29f2c20d24d206b7a5a0ce1bcefe5c02891bc9b0f73d6faa76531cd02`. The checksum is an integrity check and does not establish authenticity.

Restoration uses a transaction, verifies the checksum, requires an empty migrated target and preserves foreign key relationships. Protected cluster identities are rejected. The production path requires a separately pinned cluster and the database name blindspot_demo. Migration requires an explicit one-off flag. The original database was never migrated or restored.

## Security review

The release adds a default-deny viewer route policy, disables public registration in demo mode, rejects non-viewer accounts in demo mode and disables all write and review actions. The non-persisting Audit Lab preview is allowed. Model catalogue requests are served from local configuration in demo mode without contacting a gateway.

Production startup rejects provider credentials and live or mock execution settings. Worker entry points remain paused. Authentication uses signed, expiring JWTs. The frontend uses HTTP-only same-site cookies and validates POST origins. Production requires HTTPS origins. Request size limits and a bounded login throttle are enforced. Report downloads check ownership and CSV cells are escaped for spreadsheet use.

The repository includes local-only scripts, historical research artifacts, test fixtures and Windows launchers. These are excluded from the container context or the backend image as appropriate. The working tree already contained extensive uncommitted changes. Review the full diff before any later release. The configured Git remote was inspected without changing it.

The heuristic secret scan covered 438 text files with no unreviewed matches. Known example and test database URLs were reviewed as placeholders. A scan cannot establish the absence of all sensitive content. Review the synthetic export before public sharing. Dependency audits reported zero known vulnerabilities for the pinned Python requirements and npm dependencies at the time of the check.

## Verification

- PostgreSQL backend suite passed 357 tests.
- Frontend unit suite passed 5 tests.
- Playwright regression passed 11 tests.
- TypeScript, ESLint, Ruff, Alembic check and the Next.js production build passed.
- Docker Compose configuration validation passed without a running Docker engine.
- A separate isolated PostgreSQL cluster passed production identity and migration checks, restore, count checks, viewer login, denied mutations, read-only preview and PDF, CSV and JSON downloads.
- The built frontend was checked against the restored demo across the workspace pages and on a mobile viewport. Hindi and Hinglish pilot views were exercised. The overview and mobile policy screenshots were visually inspected and are in [docs/screenshots](../docs/screenshots).
- The permanent database was checked read-only after export. No paid inference was run.

## Remaining operator gates

Verify Linux image builds and the Compose configuration with a working Docker engine. Confirm the target host permits the PostgreSQL identity query. Review the sanitized data for public release, configure TLS and private networking, set unique secrets and edge throttling, and verify backup restoration. Independent research validation remains deferred.

The proposed Render architecture and estimated costs are in [deployment](../docs/DEPLOYMENT.md). Prices are subject to change. Deployment, hosting purchase and any release commit require separate approval.

## Phase 8.1 files

- Release configuration and images in deploy/, .dockerignore and compose.production.example.yml
- Read-only authorization and startup guards in backend/app/auth, backend/app/core, backend/app/db and backend/app/arena/api.py
- Guarded migration and restoration in backend/migrations/env.py and backend/scripts/demo_data.py
- Paused workers and isolated verification in backend/scripts/production_worker.py, backend/scripts/verify_demo.py and scripts/
- Viewer presentation and review guide in frontend/app, frontend/components and frontend/lib
- Release guidance in README.md, docs/ and this report
