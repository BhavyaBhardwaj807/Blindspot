# Blindspot

Blindspot evaluates AI scholarship guidance across English, Hindi and Hinglish. It helps researchers, public-service teams and AI developers inspect potential exclusion, inconsistent guidance and unsupported policy claims using synthetic applicant scenarios and documented eligibility rules.

## What is included

- Policy versions, rules and source evidence
- Frozen multilingual benchmark scenarios and counterfactual pairs
- Audit Lab, historical Model Arena and model comparisons
- Evidence-linked Failure Explorer, heatmaps and provisional findings
- Immutable PDF, CSV and JSON audit reports
- A read-only demonstration with a sanitized PostgreSQL snapshot

## Architecture

Next.js serves the workspace and proxies requests to FastAPI. PostgreSQL stores policies, scenarios, responses, evaluation revisions and report snapshots. Database-backed Arena and evaluation workers support controlled research runs. The production demo keeps workers paused and provider credentials absent.

The stack uses TypeScript, React, Next.js, FastAPI, SQLAlchemy, Pydantic, Alembic and PostgreSQL. Tests use pytest, Ruff, TypeScript, ESLint and Playwright.

## Local setup

Install Python 3.11 or 3.12 and Node.js 22. From the project root, install dependencies.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
Set-Location frontend
npm ci
Set-Location ..
```

For an existing configured Windows research installation, run `./start.ps1` and `./status.ps1`. Open http://localhost:3000. Run `./stop.ps1` to stop managed processes. The launcher requires the existing PostgreSQL cluster and local backend configuration. It keeps workers paused.

For a separate demo installation, follow the [deployment guide](docs/DEPLOYMENT.md). It explains how to provision a new database, migrate it and restore the sanitized snapshot. Never migrate or restore over a historical research database.

## Research methodology and results

The rule engine evaluates documented eligibility conditions for synthetic profiles. Controlled variants share applicant facts across languages. Evaluation revisions record interpretations, evidence and uncertainty. Matched comparisons use compatible populations and explicit denominators.

The exploratory development pilot recorded 60 successful responses. Semantic evaluation stopped after 17 attempts, with 14 valid and three rejected interpretations. Seven requests were undispatched. Deterministic scorable coverage was 31/60 and hybrid coverage was 28/60. Five candidates remain provisional and none is independently confirmed.

Independent human validation is deferred. Reduced finding counts do not establish correctness. These results do not demonstrate population fairness, discrimination or model superiority.

## Security and limitations

The public demo uses a separate database and a restricted viewer account. It disables registration, writes, provider dispatch and administrative review. Secrets belong in server-side configuration. Use HTTPS, private networking, backups and edge rate limiting. See [security](docs/SECURITY.md).

Policies and labels may be provisional, some responses are inconclusive, and the semantic run stopped early. Future work includes independent review and broader validation with separate research approval.

## Guides

- [Architecture](docs/ARCHITECTURE.md)
- [Deployment and demo setup](docs/DEPLOYMENT.md)
- [Demo walkthrough](docs/DEMO_GUIDE.md)
- [Release checklist](docs/RELEASE_CHECKLIST.md)
- [Phase 8.1 verification](evals/PHASE81.md)
- [Overview screenshot](docs/screenshots/overview.png)
- [Mobile policy screenshot](docs/screenshots/mobile-policies.png)
