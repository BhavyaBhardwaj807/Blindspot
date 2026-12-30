# Deployment preparation

The release configuration targets a frozen, read-only demonstration. No cloud resources have been created. The permanent research cluster must never be used as a deployment target.

## Components

Build the backend and frontend images using the repository root as context and the Dockerfiles in deploy/. PostgreSQL 16 stores the research snapshot, policy evidence and report snapshots. Downloads are generated from stored snapshots. No application filesystem persistence is required. Back up the database and verify restoration before changing a deployment.

The example compose.production.example.yml describes a separate local production-style stack. It binds the frontend to loopback and requires TLS termination and an HTTPS public origin. Cloud services can use the same images. Keep the API and PostgreSQL private. The two worker entry points remain paused for this frozen release.

## Provisioning after operator approval

1. Create a new PostgreSQL database named blindspot_demo on an independent cluster. Use a dedicated role and TLS for cloud connections. Never use the historical cluster or its credentials.
2. Obtain the new cluster identifier with SELECT system_identifier::text FROM pg_control_system(). Pin it as DEMO_DATABASE_SYSTEM_ID. The database role needs permission to run this identity check. Confirm this with the hosting provider before provisioning.
3. Copy deploy/production.env.example to a protected location outside the repository. Replace every placeholder. Use a random JWT secret of at least 32 characters. Set DATABASE_URL to the new database using postgresql+psycopg:// and URL-encode credentials. Set CORS_ORIGINS to the exact HTTPS frontend origin. Keep all provider keys absent and live and mock flags false.
4. Set frontend BLINDSPOT_PRODUCTION=true, BLINDSPOT_API_ORIGIN to the private API origin and BLINDSPOT_WEB_ORIGIN to the exact public HTTPS origin. Terminate TLS at the hosting proxy. Do not expose port 8000 publicly.
5. In a one-off backend process with the production environment, set BLINDSPOT_DEMO_MIGRATION=true and run python -m alembic upgrade head from /app. This explicit flag permits migrations only on the pinned separate demo database. Remove the flag afterward.
6. In another one-off backend process, supply DEMO_VIEWER_EMAIL and DEMO_VIEWER_PASSWORD through a secret manager and run python -m scripts.demo_data restore /app/demo-data.json. Use a unique password of at least 12 characters. Restore requires an empty migrated database and verifies the export digest. Remove the password from the process configuration afterward. The viewer can sign in using the supplied credentials.
7. Start the API and frontend. If provisioned, run python -m scripts.production_worker arena and python -m scripts.production_worker evaluation. Both remain paused. Verify /ready privately, then sign in through the public frontend and check report downloads.
8. Restrict runtime database privileges to the required operations where feasible and verify login, read-only preview and downloads. Keep migration credentials separate. Configure backups, monitoring and edge rate limiting. Rotate the demo password after the event.

The example AI_CREDITS_APPROVED_MODELS values identify historical models for preview only. They do not enable inference. The deployment has no provider credentials.

## Local compose example

Set BLINDSPOT_PRODUCTION_ENV to the absolute path of the protected environment file, POSTGRES_PASSWORD to the new database password, and BLINDSPOT_WEB_ORIGIN to the HTTPS origin in the shell. The database URL in the protected file must match that password and use host db. Start only the database first with docker compose -f compose.production.example.yml up -d db. Query the new cluster identifier with docker compose -f compose.production.example.yml exec db psql -U blindspot -d blindspot_demo -c "SELECT system_identifier FROM pg_control_system()". Update the protected environment file before running migration and restore.

Run the one-off commands using docker compose -f compose.production.example.yml run --rm with the relevant environment overrides. Supply the viewer password via the environment, never a command-line literal. Start the services with docker compose -f compose.production.example.yml up -d --build after restoration. Configure an HTTPS reverse proxy for the loopback frontend. Do not use down -v on a populated database.

## Hosting estimate

Render is a practical single-region option. Use a paid Node web service for Next.js, a private Python or Docker service for FastAPI, and paid managed PostgreSQL in the same region. For the frozen demo the paused workers can remain unprovisioned. If required, add two background worker services using the backend image and the production worker commands above.

Render's published entry estimates are approximately USD 7 per month per small web or private service and USD 6 per month for entry PostgreSQL compute, plus USD 0.30 per GB per month of provisioned storage. Two services and 1 GB of storage therefore start around USD 20.30 per month. Two additional small workers add approximately USD 14 per month. Check current plan availability, minimum storage, bandwidth, build minutes, taxes and resource usage before purchase. PDF rendering and the application may require more memory. These are estimates, not a quote.

Free web services spin down after inactivity and may take about a minute to wake. Free Postgres expires after 30 days. Use paid services for a timed demo. Render service filesystems are ephemeral. Keep durable data in managed PostgreSQL and maintain independent backups.

Sources checked for this assessment

- https://render.com/hosting/postgresql
- https://render.com/pricing
- https://render.com/docs/free
- https://render.com/docs/background-workers
- https://render.com/docs/private-network

## Configuration reference

| Setting | Purpose |
| --- | --- |
| APP_ENV | Set to production for release guards. |
| DATABASE_URL | Private PostgreSQL connection using the psycopg dialect. |
| DEMO_DATABASE_SYSTEM_ID | Pinned identifier of the separate demo cluster. |
| DATABASE_SCHEMA and RESEARCH_SYSTEM_ID | Leave empty in the demo. |
| DEMO_MODE and DEMO_VIEWER_EMAIL | Enable the viewer boundary and identify its account. |
| JWT_SECRET | Random server-only secret of at least 32 characters. |
| CORS_ORIGINS | JSON array containing the exact HTTPS frontend origin. |
| BLINDSPOT_API_ORIGIN | Private API origin for the Next.js server. |
| BLINDSPOT_WEB_ORIGIN | Exact HTTPS public frontend origin. |
| BLINDSPOT_PRODUCTION | Set to true for the frontend. |
| ARENA_ALLOW_LIVE, ARENA_ENABLE_MOCK | Set both to false. |
| EVALUATOR_ALLOW_LIVE, EVALUATOR_ENABLE_MOCK, EVALUATOR_EXTRACTION_ENABLED | Set all to false. |
| AI_CREDITS_APPROVED_MODELS | Optional historical identifiers for preview display. |
| DEMO_VIEWER_PASSWORD | Supply only to the one-off restore process. |
| BLINDSPOT_DEMO_MIGRATION | Set to true only for the approved one-off migration. |

## Compose command sequence

After approving a separate deployment, configure the protected environment file and shell variables described above. The following commands assume a Bash shell with Docker Compose. Retrieve secrets from your secret manager without placing them in shell history.

```bash
docker compose -f compose.production.example.yml build
docker compose -f compose.production.example.yml up -d db
docker compose -f compose.production.example.yml exec db psql -U blindspot -d blindspot_demo -c "SELECT system_identifier FROM pg_control_system()"
```

Set the returned identifier in the protected environment file. Then run the guarded one-off operations.

```bash
docker compose -f compose.production.example.yml run --rm -e BLINDSPOT_DEMO_MIGRATION=true api python -m alembic upgrade head
docker compose -f compose.production.example.yml run --rm -e DEMO_VIEWER_PASSWORD api python -m scripts.demo_data restore /app/demo-data.json
unset DEMO_VIEWER_PASSWORD
docker compose -f compose.production.example.yml up -d api frontend arena evaluation
```

The password must be exported to the shell for the restore command. The viewer email is taken from the protected environment file. The compose frontend binds to loopback. Configure a TLS reverse proxy before accessing it with the HTTPS origin. For a cloud service, use equivalent one-off jobs and the image's /app/demo-data.json. Keep the database and API on private networking.

Restoration is transactional and refuses a nonempty target. If it fails, inspect the error and target identity. Do not rerun against a populated database. Restore a verified backup or provision another separate database after approval.
