# Phase 1 implementation report

## Outcome

The backend foundation is implemented and tested. The seeded policies remain
drafts. Authoritative benchmark use is blocked until an administrator completes
independent source review and resolves the JKL lateral-entry ambiguity.

## Implemented features

- FastAPI lifecycle, configuration, CORS, request size limits, correlation IDs,
  structured request logs, sanitized errors, health and database readiness.
- Registration, login, JWT validation, Argon2 hashing, role checks and interactive
  local administrator bootstrap.
- Versioned policy library, source and evidence records, typed rules, review and
  retirement workflow, and idempotent import.
- Owner-scoped synthetic applicant CRUD and evaluation history.
- Deterministic three-outcome evaluation with evidence-linked rule results,
  missing information, snapshots and explicit draft previews.
- PostgreSQL publication immutability triggers, migrations, tests, CI configuration,
  optional Compose database and PowerShell setup instructions.
- Six feature specifications and a reusable template.

## Repository structure and files

| Location | Contents |
| --- | --- |
| `backend/app` | API routes and contracts, auth, configuration, middleware, database models, policy services and rule engine |
| `backend/migrations` | Initial schema and published-policy guards |
| `backend/scripts` | Administrator bootstrap, policy import and synthetic profile seed |
| `backend/tests` | Engine benchmarks and PostgreSQL API tests |
| `backend/requirements.txt`, `pyproject.toml`, `alembic.ini` | Dependency pins and tooling configuration |
| `data/policies` | Two 2025–26 policy bundles, manifest and verification notes |
| `evals/fresh-2025-26.json` | 24 independently reasoned synthetic cases |
| `specs` | Authentication, policy library, version management, profiles, verification and evidence specifications |
| `.github/workflows/backend.yml` | PostgreSQL CI checks |
| `README.md`, `ARCHITECTURE.md`, `docker-compose.yml`, `.gitignore` | Setup, architecture and local infrastructure |

## Architecture and database

A modular monolith keeps the API and pure rule engine separate from persistence.
PostgreSQL stores users, policies, policy_versions, policy_sources, policy_evidence,
policy_rules, applicant_profiles, eligibility_evaluations,
eligibility_rule_results and policy_reviews. Foreign keys preserve history.
Published content is protected by PostgreSQL triggers and application workflow.
Draft preview results are not persisted.

## API

OpenAPI is available at `/docs`. The principal routes are

| Area | Routes |
| --- | --- |
| Operations | GET /health, GET /ready, GET /docs |
| Authentication | POST /api/auth/register, POST /api/auth/login, GET /api/auth/me |
| Library | GET /api/policies, GET /api/policies/{id}, GET /api/policies/{id}/versions |
| Version evidence | GET /api/policy-versions/{id}, GET /api/policy-versions/{id}/rules, GET /api/policy-versions/{id}/evidence |
| Administration | POST /api/admin/policies, POST /api/admin/policies/{id}/versions, PUT /api/admin/policy-versions/{id} |
| Review | POST /api/admin/policy-versions/{id}/submit-review, /verify, /retire |
| Profiles | POST and GET /api/applicants, GET, PUT and DELETE /api/applicants/{id} |
| Evaluation | POST /api/eligibility/evaluate, GET /api/eligibility/evaluations, GET /api/eligibility/evaluations/{id} |

## Policy research

Both bundles use academic year 2025–26 and cover fresh applications.

- [PM-USP CSSS FAQ](https://www.education.gov.in/sites/upload_files/mhrd/files/upload_document/FAQs_PM_USP2526.pdf) and [guidelines](https://www.education.gov.in/sites/upload_files/mhrd/files/upload_document/PM_USP_CSSS_guidelines.pdf).
  Modeled conditions include the ₹450,000 inclusive income ceiling, board list,
  regular degree, recognition, first year, recent Class XII completion and
  scholarship, reimbursement, diploma and gap exclusions.
- [PM-USP Special Scholarship Scheme for Jammu & Kashmir and Ladakh FAQ](https://www.education.gov.in/sites/upload_files/mhrd/files/upload_document/PM-USP-FAQs.pdf).
  Modeled conditions include the ₹800,000 inclusive income ceiling, domicile,
  academic qualification, school or lateral route, registration, verification,
  admission route, management quota and concurrent scholarship exclusion.

The Ministry of Education indexed document text was inspected on 25 December 2026.
Direct PDF downloads returned 404. No document hash was fabricated. Evidence is
paraphrased and both versions remain DRAFT. The JKL FAQ's lateral-entry answer
mentions 2024–25 vacancies within a 2025–26 document. Its rule is marked unresolved,
which blocks submission and publication. Document requirements and available
renewal information are recorded as evidence, outside the fresh eligibility engine.
An independent reviewer must confirm source accessibility, applicability, complete
criteria and exceptions before publication.

## Evaluation semantics and examples

Mandatory failure gives INELIGIBLE. Unknown mandatory conditions give
INSUFFICIENT_INFORMATION unless another condition establishes failure. A false
conditional trigger skips its requirement. OR passes if any alternative passes.
Exceptions waive a requirement only when their condition passes. Explicit N/A
cannot establish a mandatory condition. Unresolved policy rules produce uncertainty.
ELIGIBLE means the modeled criteria pass, with no guarantee of an award.

The following actual engine outputs use the pending CSSS draft and synthetic cases.
They are previews, not official decisions.

| Case | Decision | Evidence |
| --- | --- | --- |
| CSS-01 | ELIGIBLE | All modeled conditions pass |
| CSS-04 | INELIGIBLE | Income ₹450,001 fails the inclusive ceiling |
| CSS-07 | INSUFFICIENT_INFORMATION | Institution recognition is unknown |

## Verification results

- Python 3.11 and PostgreSQL 16.2 were used locally.
- PostgreSQL connectivity, migration upgrade from an empty isolated schema and
  Alembic schema check passed.
- Pytest reported **87 passed**, with one upstream Starlette/httpx deprecation
  warning. The run included actual PostgreSQL integration tests.
- Ruff lint and formatting checks passed.
- The 24 benchmark cases passed against independently written expected outcomes.
  All remain pending human review. Boundary tests cover values below, equal to
  and above thresholds, including synthetic engine-only age and percentile tests.
- Security tests cover role injection, expired tokens, private resource access,
  invalid rule expressions, SQL injection inputs, request size and sanitized errors.
  PostgreSQL guards were tested against direct changes to published content.
- A new application lifespan retrieved a previously persisted evaluation.
- GitHub Actions configuration is present. Remote CI was not run. Docker Desktop
  was unavailable, so Compose was not exercised.

## Local setup

Use the full PowerShell instructions in [README.md](README.md). With a local
PostgreSQL role and database already created, the core commands from the root are

```powershell
python -m venv .venv
\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
$dbPassword = [System.Net.NetworkCredential]::new('', (Read-Host 'Database password' -AsSecureString)).Password
$encodedPassword = [uri]::EscapeDataString($dbPassword)
$env:DATABASE_URL = "postgresql+psycopg://blindspot:${encodedPassword}@localhost:5432/blindspot"
$env:JWT_SECRET = python -c "import secrets; print(secrets.token_hex(32))"
Set-Location backend
python -m alembic upgrade head
python -m alembic check
python -m scripts.bootstrap_admin
python -m scripts.import_policies
python -m uvicorn app.main:app --reload
```

Register an auditor in the API docs, then use
`python -m scripts.seed_applicants --email auditor@example.test` from the backend
with the same environment. Run `python -m pytest -q`,
`python -m ruff check .` and `python -m ruff format --check .` for local checks.
Set TEST_DATABASE_URL to a PostgreSQL test database to include integration tests.

## Limitations and Phase 2 readiness

The engineering foundation is ready for Phase 2 development. The official source
downloads, human review of both policy bundles and independent review of benchmark
cases remain release blockers for authoritative evaluation. JKL requires resolution
of the year conflict. Renewal, document readiness, quotas and final award decisions
are outside the modeled fresh eligibility scope.

No model integrations, frontend, heatmaps, reports, deployment, commits or pushes
were performed.
