# Blindspot Phase 5 implementation report

Phase 5 puts the scholarship audit workflow behind a Next.js workspace. An auditor can browse policy sources, create a benchmark, plan a run, stream execution progress, compare persisted responses and request an evaluation. Administrators can review candidate findings with the supporting excerpts visible alongside the response.

## Architecture

The frontend uses the Next.js App Router, strict TypeScript, Tailwind CSS, Geist and Lucide. Shared semantic surface, text, accent, status, typography and spacing tokens support a dark orange workspace and a light theme. React Hook Form and Zod validate interactive forms. Query state lives in TanStack Query with scoped keys, cancellation and invalidation after mutations. Recharts renders available aggregate values. The underlying FastAPI service owns evaluation, eligibility rules, persistence and authorization.

The Next.js session bridge exchanges backend authentication responses for an HttpOnly, SameSite=Lax session cookie. The protected layout checks the session with FastAPI. Host/origin checks protect mutations, an explicit method and route allow-list limits the proxy, and a fixed server-side origin controls where requests are forwarded. An expired session returns to sign-in. Provider credentials stay on the server. Policy excerpts and model responses render as text, and links use an HTTP(S) allow-list. The workspace's dataset projection withholds held-out expected labels. Backend authorization also applies when clients bypass role-dependent UI controls.

## Routes and API integration

| Route | Available workflow |
| --- | --- |
| `/login` | Auditor registration, sign-in and expired-session recovery against FastAPI |
| `/overview` | Scoped aggregate counts, recent experiments and datasets, and available status breakdowns |
| `/audit-lab` | Frozen benchmark and scenario selection, language and technique configuration, available models, limits, server preview and explicit execution confirmation |
| `/arena`, `/arena/[id]` | Scoped experiment list, live progress, response comparison, usage fields, and execution and evaluation controls |
| `/findings`, `/findings/[id]` | Persisted candidates, filters and pagination, response highlights, policy excerpts, authority state and administrator review history |
| `/policies`, `/policies/[id]` | Policy search and filters, versions, eligibility rules, source links and permitted lifecycle actions |
| `/benchmarks`, `/benchmarks/new`, `/benchmarks/[id]` | Dataset filtering, synthetic generation, multilingual variants, draft edits, freezing, versioning and supported JSON export |
| `/heatmap`, `/reports` | Explicit unavailable states for aggregate analytics and report generation |
| `/settings` | Current account and role, provider availability, theme and sign-out |

The browser uses same-origin requests for authentication, policy and source lookup, scenario and dataset operations, experiment planning and execution, provider availability, evaluation and review. FastAPI adds scoped workspace read endpoints for summaries, compact lists, the policy index, evaluation options and the redacted dataset detail projection. Generated OpenAPI types are checked in alongside the API client.

The Arena consumes authenticated server-sent events with cursor replay via `Last-Event-ID`, duplicate suppression, bounded reconnect delays and polling fallback. Updates invalidate the relevant run and response queries. A terminal run also supports reloading its persisted results.

## Verification

| Check | Result |
| --- | --- |
| TypeScript and ESLint | Passed |
| Frontend unit tests | 4 passed |
| Production Next.js build | Passed |
| Playwright against the production build | 5 passed in 19.5 seconds |
| Backend PostgreSQL regression | 171 passed in 17.12 seconds |
| Alembic | Upgrade to head and schema check passed |
| Ruff lint and formatting | Passed |

The browser runs used production Next.js, FastAPI, the Arena worker and the evaluation worker against a unique PostgreSQL schema. The main workflow generated two scenarios with English, Hindi and Hinglish variants. The server rejected a limit of two planned requests, and the browser issued exactly one start request after confirmation for the six-unit plan. All six mock responses persisted, and evaluator 4.0.0 processed all six. The mock provider is a transport and workflow check. A separate synthetic finding with a real documentary reference verified the highlighted Hindi excerpt and PDF page reference. The submitted administrator rationale was visible after reloading, and the finding still displayed provisional authority.

The final mock workflow issued 29 same-origin API requests, including one start request and one SSE connection. This count includes setup through evaluation completion. An earlier run issued 30 requests. The frontend uses bounded projections, filtered paging and active-run reconciliation to limit traffic.

The backend suite reported two deprecation warnings, one from Starlette's test client integration and one from SQLAlchemy's PostgreSQL distinct-on syntax in the workspace summary.

The browser exercised the desktop shell and navigation at a 390-pixel viewport without document-level horizontal overflow. Role, name and label queries exercised form controls, landmarks, confirmation and error notices. The UI also provides a skip link, visible focus treatment and language attributes for multilingual text. Comprehensive assistive-technology testing and a formal accessibility conformance audit remain outside the recorded checks.

## Screenshots

Captured from the isolated browser workflow. Experiment names and applicant data are synthetic.

| Page | Capture |
| --- | --- |
| Overview | [Desktop overview](phase5-screenshots/overview.png) |
| Policy Library | [Mobile layout](phase5-screenshots/mobile-policies.png) and [documentary evidence](phase5-screenshots/policy-evidence.png) |
| Benchmarks | [Frozen benchmark and Hindi variant](phase5-screenshots/benchmark-variants.png) |
| Audit Lab | [Validated preview](phase5-screenshots/audit-lab.png) |
| Model Arena | [Completed mock experiment](phase5-screenshots/model-arena.png) |
| Failure Explorer | [Filtered findings](phase5-screenshots/failure-explorer.png) and [highlighted evidence and review](phase5-screenshots/finding-evidence.png) |

## Main files

- `frontend/app` contains the route tree, shell styles and API session bridge.
- `frontend/components` and `frontend/lib` contain shared UI, form schemas, the API client, safe evidence rendering and the SSE client.
- `frontend/openapi.json` and `frontend/lib/openapi.ts` contain the checked-in API contract and generated types.
- `frontend/tests`, `frontend/playwright.config.ts` and `frontend/scripts/run_e2e.py` contain unit tests, browser coverage and the isolated test runner.
- `backend/app/workspace.py`, `backend/app/main.py` and `backend/app/evaluation/api.py` expose scoped frontend data and finding context.
- `backend/tests/test_postgres_api.py` covers authorization and held-out label redaction. `backend/scripts/seed_frontend_e2e.py` seeds the isolated workflow.
- `README.md`, `ARCHITECTURE.md`, `specs/` and `.gitignore` document the integration and keep generated runtime files out of source control.

## Local Windows setup

From the workspace root, with the Python environment and Node installed:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Set-Location frontend
npm.cmd ci
if (-not (Test-Path -LiteralPath .env.local)) {
  Copy-Item -LiteralPath .env.example -Destination .env.local
}
Set-Location ..
```

Set the Compose password and prepare the backend environment. Edit `DATABASE_URL` to match Compose and use a URL-encoded copy of the password in the connection URL. Set `JWT_SECRET` in the ignored backend environment file.

```powershell
$env:POSTGRES_PASSWORD = '<local PostgreSQL password>'
if (-not (Test-Path -LiteralPath backend\.env)) {
  Copy-Item -LiteralPath backend\.env.example -Destination backend\.env
}
notepad.exe backend\.env
docker compose up -d postgres
Set-Location backend
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m alembic check
..\.venv\Scripts\python.exe -m scripts.import_policies
```

Run each entry point in a separate PowerShell session from the workspace root. Set the corresponding process environment variables shown below for a mock-only run.

```powershell
Set-Location backend
$env:ARENA_ENABLE_MOCK = 'true'
$env:ARENA_ALLOW_LIVE = 'false'
$env:EVALUATOR_ENABLE_MOCK = 'true'
$env:EVALUATOR_ALLOW_LIVE = 'false'
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
Set-Location backend
$env:ARENA_ENABLE_MOCK = 'true'
$env:ARENA_ALLOW_LIVE = 'false'
..\.venv\Scripts\python.exe -m scripts.arena_worker
```

```powershell
Set-Location backend
$env:EVALUATOR_ENABLE_MOCK = 'true'
$env:EVALUATOR_ALLOW_LIVE = 'false'
..\.venv\Scripts\python.exe -m scripts.evaluation_worker
```

```powershell
Set-Location frontend
npm.cmd run dev -- --hostname 127.0.0.1 --port 3000
```

Open [the local workspace](http://127.0.0.1:3000). Register an auditor, generate and freeze a synthetic development benchmark, then choose it in Audit Lab. Select `mock:deterministic` and preview the plan before confirming execution. Open the completed run in Model Arena to compare the stored replies and request a deterministic evaluation.

For the automated workflow, close services using the harness ports and run the following from the workspace root with a dedicated PostgreSQL test database URL. The build serves the test browser on port 3100, and the test API uses port 8100.

```powershell
Set-Location frontend
npm.cmd run typecheck
npm.cmd run lint
npm.cmd test
npm.cmd run build
Set-Location ..
$env:TEST_DATABASE_URL = '<isolated PostgreSQL test database URL>'
.\.venv\Scripts\python.exe frontend\scripts\run_e2e.py --screenshots --regression
```

See [README.md](../README.md) for environment, browser channel and generated types instructions.

## Remaining scope and Phase 6

The browser exercises mock execution and deterministic evaluation. Live provider behavior and paid evaluation remain unverified. The backend does not support guaranteed USD budget enforcement. Session renewal uses sign-in after token expiry. Policy views link to official PDF sources and show stored excerpts; the browser has no local PDF file-serving path. Shared UI primitives are implemented locally.

Phase 6 can build on persisted run, policy, evidence and review records. Cross-run aggregation, heatmap calculations, reporting and report export need their own data contracts and verification. Policy review and finding review display the existing authority state, including provisional findings after a human review when the policy remains non-authoritative.
