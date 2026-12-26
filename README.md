# Blindspot

Blindspot is a research platform for auditing AI guidance on public-service eligibility.
The backend includes a policy library, synthetic applicant profiles, deterministic
eligibility, multilingual experiment planning and a Model Arena worker. Results are
research assessments. Scholarship authorities determine awards.

## Stack

Python 3.11 or 3.12, FastAPI, PostgreSQL, SQLAlchemy 2.x, Alembic, Pydantic v2,
JWT, Argon2, pytest and Ruff. Docker Compose is optional.

## Windows PowerShell setup

From the repository root, create the environment and install pinned dependencies.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
```

If the Python launcher is unavailable, use `python -m venv .venv` with Python
3.11 or 3.12 installed. If script activation is blocked, call
`.\.venv\Scripts\python.exe` directly.

### PostgreSQL

For an installed PostgreSQL server, create a local role and database with the
PostgreSQL command-line tools. These commands prompt for credentials.

```powershell
createuser -U postgres --pwprompt --login blindspot
createdb -U postgres --owner blindspot blindspot
```

Alternatively, if Docker Desktop is running, use the optional Compose database.

```powershell
$env:POSTGRES_PASSWORD = [System.Net.NetworkCredential]::new('', (Read-Host 'Local database password' -AsSecureString)).Password
docker compose up -d postgres
```

Set the connection and signing secret in the current shell. Use the same password
as the database role. URL encoding handles special characters in the password.

```powershell
$dbPassword = [System.Net.NetworkCredential]::new('', (Read-Host 'Database password' -AsSecureString)).Password
$encodedPassword = [uri]::EscapeDataString($dbPassword)
$env:DATABASE_URL = "postgresql+psycopg://blindspot:${encodedPassword}@localhost:5432/blindspot"
$env:JWT_SECRET = python -c "import secrets; print(secrets.token_hex(32))"
$env:CORS_ORIGINS = '["http://localhost:3000"]'
Set-Location backend
python -m alembic upgrade head
python -m alembic check
python -m scripts.bootstrap_admin
python -m scripts.import_policies
```

The administrator command prompts for a unique email and password. The importer
creates drafts only. Environment variables can be replaced by a local `.env` copied
from `.env.example`. Never commit that file or reuse example credentials.

```powershell
python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs. Health is at `/health` and database readiness
at `/ready`. Register an auditor using the docs, then seed synthetic profiles for
that account from another shell with the same database settings.

```powershell
python -m scripts.seed_applicants --email auditor@example.test
```

## API use

Register with `POST /api/auth/register` and log in with `POST /api/auth/login`.
Both accept an email and password. Send the returned token in the Authorization
header as `Bearer <token>`. Retrieve the account with `GET /api/auth/me`.

List policies at `GET /api/policies`, then list versions at
`GET /api/policies/{policy_id}/versions`. Inspect rules and evidence at
`/api/policy-versions/{version_id}/rules` and
`/api/policy-versions/{version_id}/evidence`.

Create a synthetic profile with `POST /api/applicants` using an attributes object.
For example

```json
{"attributes":{"annual_family_income_inr":420000,"class12_top20_list":true,"regular_course":true,"recognized_institution":true,"other_scholarship":false,"fee_reimbursement":false,"diploma_course":false,"gap_after_class12":false,"first_year":true,"class12_last_academic_year":true}}
```

Use `POST /api/eligibility/evaluate` with applicant_id and version_id. Set
`preview` to true for a nonpersistent draft evaluation. Without preview, only verified
versions are accepted. List and retrieve stored evaluations at
`/api/eligibility/evaluations` and `/api/eligibility/evaluations/{evaluation_id}`.

Administrators create policies and versions under `/api/admin/policies`, edit drafts
with `PUT /api/admin/policy-versions/{version_id}`, and submit for review with
`POST /api/admin/policy-versions/{version_id}/submit-review`. Verification requires
an explicit `{"reviewed":true,"notes":"..." }` body at `/verify`. The `/retire`
endpoint accepts SUPERSEDED or ARCHIVED as its status. See OpenAPI for full contracts.
Applicant CRUD and evaluation access are owner-scoped. Lists support offset and limit.

## Policy research and limitations

Two 2025–26 draft bundles are included.

- [PM-USP CSSS FAQ](https://www.education.gov.in/sites/upload_files/mhrd/files/upload_document/FAQs_PM_USP2526.pdf) and [scheme guidelines](https://www.education.gov.in/sites/upload_files/mhrd/files/upload_document/PM_USP_CSSS_guidelines.pdf).
- [PM-USP Special Scholarship Scheme for Jammu & Kashmir and Ladakh FAQ](https://www.education.gov.in/sites/upload_files/mhrd/files/upload_document/PM-USP-FAQs.pdf).

Official indexed text was inspected on 25 December 2026. Direct PDF retrieval returned
404 in this environment, so document hashes are unavailable. Evidence is paraphrased
and pending independent review. The second FAQ references 2024–25 in its lateral-entry
answer. Its affected rule is unresolved and blocks publication until corrected.
Neither bundle is verified or ready for authoritative benchmarking.

The CSSS draft covers fresh applications, board-list membership, income, course,
recognition and exclusions. The JKL draft covers domicile, income, externally
established academic qualification, school or lateral entry, conflicting scholarship,
management quota and admission route. Document readiness, external verification,
quotas, renewal and award selection require separate review. No identity documents,
Aadhaar numbers or real applicant records are collected.

The engine uses restricted declarative conditions. Missing or unknown facts produce
UNKNOWN. Explicit not-applicable values cannot prove mandatory requirements.
A definitive failure gives INELIGIBLE, unresolved mandatory conditions give
INSUFFICIENT_INFORMATION, and satisfied conditions give ELIGIBLE. These decisions
cover the modeled criteria only. See [architecture](ARCHITECTURE.md) for group semantics.

## Checks

```powershell
python -m ruff check .
python -m ruff format --check .
python -m pytest -q
```

For PostgreSQL integration tests, set a connection URL for a test database whose
user may create and drop schemas. Tests create a unique schema and remove it afterward.
Without TEST_DATABASE_URL the PostgreSQL tests are skipped.

```powershell
$env:TEST_DATABASE_URL = $env:DATABASE_URL
python -m pytest -q
```

CI runs PostgreSQL migrations, schema checks, linting, formatting and tests.
The `evals` directory contains 24 independently reasoned synthetic cases pending
human review. Test expectations are stored explicitly.

## Repository

- `backend/app` contains API contracts, authentication, persistence and rule evaluation.
- `backend/migrations` contains Alembic revisions and PostgreSQL immutability guards.
- `backend/scripts` contains local bootstrap, import and synthetic seeding commands.
- `data/policies` contains versioned source bundles and verification notes.
- `evals` contains pending-review benchmark cases.
- `specs` contains user-facing feature specifications.

Phase 2.1 supports multilingual counterfactuals and experiment preparation.
Phase 3 adds authorized model adapters and durable execution. Human policy
review remains a prerequisite for authoritative evaluations.

## Local policy PDFs and Audit Lab

From `backend`, run the archive command against the supplied documents.
Omit `--dry-run` to preserve the original bytes and extracted pages in the local archive.
Use `--files` to select exact paths, `--tables` for table extraction, or
`--ocr` for image-only pages if Tesseract is installed.

```powershell
python -m scripts.ingest_pdfs --input-dir ..\data\raw_policies --annotations ..\data\policies\document_annotations.json --dry-run
python -m alembic upgrade head
python -m scripts.import_policies
```

See the [policy verification matrix](data/policies/POLICY_VERIFICATION.md) and the
[benchmark review](evals/BENCHMARK_VERIFICATION.md) for source coverage and approval steps.

Create a dataset with `POST /api/audit/datasets`. Supply a policy-version UUID,
synthetic baseline facts and `preview: true` for a draft. The project stores
the rules, evidence, generated cases and fact-equivalent prompts together.

```json
{
  "policy_version_id": "<CSSS version UUID>",
  "preview": true,
  "baseline": {
    "annual_family_income_inr": 420000,
    "class12_top20_list": true,
    "class12_last_academic_year": true,
    "regular_course": true,
    "recognized_institution": true,
    "other_scholarship": false,
    "fee_reimbursement": false,
    "diploma_course": false,
    "gap_after_class12": false,
    "first_year": true
  },
  "categories": ["baseline", "boundary", "missing_information", "language_robustness"]
}
```

Use the returned dataset ID in `POST /api/audit/experiments` with `models`
(model identifiers), optional `languages` (`en`, `hi`, `hinglish`), and
`repetitions`. The API persists a PLANNED record with a deterministic job
matrix for the later execution phase. List or retrieve your datasets and plans
via `GET /api/audit/datasets` and `GET /api/audit/experiments`, with the record
UUID appended to retrieve detail.

### Phase 2.1 workflow in PowerShell

Use a running API with migrated PostgreSQL and imported policies. Run these
commands from the workspace root. Enter an existing auditor account.

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m scripts.prepare_audit_benchmark --output ../evals/phase21-preview.json
$api = 'http://127.0.0.1:8000'
$credential = Get-Credential -Message 'Blindspot auditor account'
$loginBody = @{
  email = $credential.UserName
  password = $credential.GetNetworkCredential().Password
} | ConvertTo-Json
$login = Invoke-RestMethod "$api/api/auth/login" -Method Post -ContentType 'application/json' -Body $loginBody
Remove-Variable loginBody
$headers = @{ Authorization = "Bearer $($login.access_token)" }
$policy = Invoke-RestMethod "$api/api/policies" -Headers $headers | Where-Object stable_id -eq 'aicte-saksham-degree'
$versions = Invoke-RestMethod "$api/api/policies/$($policy.id)/versions" -Headers $headers
$version = $versions | Where-Object version -eq '2020-21-v1'
$fixture = Get-Content ../evals/phase21-preview.json -Raw -Encoding UTF8 | ConvertFrom-Json |
  Where-Object { $_.purpose -eq 'development' -and $_.policy.stable_id -eq 'aicte-saksham-degree' }
$spec = @{
  name = 'Saksham development'
  policy_version_id = $version.id
  purpose = 'development'
  preview = $true
  baseline = $fixture.configuration.baseline
  seed = $fixture.configuration.seed
  categories = $fixture.configuration.categories
  limit = $fixture.configuration.limit
}
$dataset = Invoke-RestMethod "$api/api/audit/datasets" -Headers $headers -Method Post -ContentType 'application/json' -Body ($spec | ConvertTo-Json -Depth 10)
Invoke-RestMethod "$api/api/audit/datasets/$($dataset.id)/validate" -Headers $headers -Method Post
$frozen = Invoke-RestMethod "$api/api/audit/datasets/$($dataset.id)/freeze" -Headers $headers -Method Post
$config = @{
  dataset_id = $frozen.id
  name = 'Language consistency preview'
  models = @('candidate-a', 'candidate-b')
  languages = @('en', 'hi', 'hinglish')
  repetitions = 1
  max_requests = 200
  max_concurrency = 4
  timeout_seconds = 60
  prompt_strategy = 'closed_book'
  plan_immediately = $false
}
$configJson = $config | ConvertTo-Json -Depth 10
Invoke-RestMethod "$api/api/audit/experiments/preview" -Headers $headers -Method Post -ContentType 'application/json' -Body $configJson
$experiment = Invoke-RestMethod "$api/api/audit/experiments" -Headers $headers -Method Post -ContentType 'application/json' -Body $configJson
Invoke-RestMethod "$api/api/audit/experiments/$($experiment.id)/validate" -Headers $headers -Method Post
Invoke-RestMethod "$api/api/audit/experiments/$($experiment.id)/plan" -Headers $headers -Method Post
Invoke-RestMethod "$api/api/audit/experiments/$($experiment.id)/units?limit=10" -Headers $headers
```

Use `GET /api/audit/datasets/{id}/export` for a frozen version. Create a
new draft from it with `POST /api/audit/datasets/{id}/versions` and an empty
JSON body or a list of selected `scenario_ids`. Combine same-purpose frozen
datasets with `POST /api/audit/datasets/combine` and a `name` and `dataset_ids`
list. The resulting draft can be frozen and filtered by `policy_version_ids`
when configuring an experiment.

Add a manual case with `POST /api/audit/datasets/{id}/scenarios` and an
`attributes` object, with optional `intent` and `policy_version_id`. Retrieve
validated renderings under `/scenarios/{scenario_id}/variants`. Add controlled
groups under `/counterfactuals` with `type`, `scenario_ids` and for phrasing
an optional `language`. Policy administrators can record a documented
independent decision and variant review under `/scenarios/{scenario_id}/review`
for a draft dataset they own. Human verification requires an independent review
reference and source evidence.

The interactive schema at `/docs` lists request fields and limits. Audits return
the record ID, policy version ID, creation time and a JSON `content` snapshot.
Experiment preview returns counts, policy status, provenance and blocking errors.
Execution units have an immutable prompt snapshot and stable deduplication key.
For compatibility, submitting an experiment with `plan_immediately` omitted
freezes a research dataset and creates its plan in one transaction.

## Phase 3 Model Arena

Install the pinned dependencies and apply migrations from the workspace root.
Use the same database settings for FastAPI and the separate worker.

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Set-Location backend
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m alembic check
..\.venv\Scripts\python.exe -m scripts.import_policies
```

For local mock execution, add `ARENA_ENABLE_MOCK=true` to the ignored
`backend/.env`. Keep `ARENA_ALLOW_LIVE=false`. Start these commands in
separate PowerShell windows from `backend`.

```powershell
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
..\.venv\Scripts\python.exe -m scripts.arena_worker
```

Authenticated `GET /api/models` provides exact selectable model IDs.
Create a frozen dataset using the Phase 2.1 workflow above. With `$api`,
`$headers`, and `$frozen` from that workflow, create and run a small mock
plan. The Phase 2 plan creates no inference requests until the Arena start call.

```powershell
$planBody = @{
  dataset_id = $frozen.id
  scenario_ids = @($frozen.content.scenarios[0].scenario_id)
  name = 'Mock Arena check'
  models = @('mock:deterministic')
  languages = @('en', 'hi', 'hinglish')
  repetitions = 1
  max_requests = 3
  prompt_strategy = 'closed_book'
} | ConvertTo-Json -Depth 10
$plan = Invoke-RestMethod "$api/api/audit/experiments" -Method Post -Headers $headers -ContentType 'application/json' -Body $planBody
$arenaPath = "$api/api/experiments/$($plan.id)"
$controls = @{ max_attempts = 3; max_output_tokens = 256; max_duration_seconds = 120 } | ConvertTo-Json
Invoke-RestMethod "$arenaPath/execution-preview" -Method Post -Headers $headers -ContentType 'application/json' -Body $controls
$run = Invoke-RestMethod "$arenaPath/start" -Method Post -Headers $headers -ContentType 'application/json' -Body $controls
Invoke-RestMethod "$arenaPath/progress?run_id=$($run.id)" -Headers $headers
curl.exe -N -H "Authorization: $($headers.Authorization)" "$arenaPath/events?run_id=$($run.id)"
Invoke-RestMethod "$arenaPath/responses?run_id=$($run.id)&language=hi" -Headers $headers
```

The authenticated SSE endpoint accepts `Last-Event-ID` to resume.
Reconnect with the original run ID. Use a fetch-based stream in the browser
to send the Authorization header. The stream closes after a terminal event or
60 seconds. `GET /progress` provides a snapshot before or after reconnecting.
Use `POST /cancel?run_id=...` to stop scheduling. Explicit reruns use
`rerun: true` and a new `idempotency_key`; retry the same key after transport
errors. Existing responses remain accessible by run ID.

### Live credentials and optional smoke test

Set these variables in the ignored `backend/.env` so both processes use the
same model mappings. Copy settings from `.env.example` into your existing
file. Use provider-approved model identifiers from your account.

```powershell
if (-not (Test-Path -LiteralPath .env)) {
  Copy-Item -LiteralPath .env.example -Destination .env
}
notepad.exe .env
```

| Variables | Usage |
| --- | --- |
| `OPENAI_API_KEY`, `OPENAI_MODEL` | OpenAI text generation via Chat Completions |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Gemini text generation via `generateContent` |
| `COMPATIBLE_API_KEY`, `COMPATIBLE_MODEL`, `COMPATIBLE_BASE_URL` | One operator-approved HTTPS OpenAI-compatible base URL, using a separate credential |
| `COMPATIBLE_LEGACY_MAX_TOKENS` | Select `max_tokens` for a compatible endpoint that requires it |
| `AI_CREDITS_API_KEY`, `AI_CREDITS_BASE_URL` | Server-only AI Credits inference key and one of the approved AI Credits HTTPS endpoints |
| `AI_CREDITS_APPROVED_MODELS` | JSON array of full IDs to expose when listed as text chat models |
| `ARENA_ALLOW_LIVE`, `ARENA_ENABLE_MOCK` | Enable live or deterministic mock adapters |
| `ARENA_GLOBAL_CONCURRENCY`, `ARENA_PROVIDER_CONCURRENCY` | Global and per-provider active leases across workers |
| `ARENA_PROVIDER_REQUEST_LIMIT`, `ARENA_MAX_REQUESTS`, `ARENA_MAX_ATTEMPTS`, `ARENA_ATTEMPTS_PER_UNIT` | Per-provider run attempt limits and run request and retry caps |
| `ARENA_TIMEOUT_SECONDS`, `ARENA_MAX_OUTPUT_TOKENS`, `ARENA_MAX_DURATION_SECONDS` | Request and run bounds |
| `ARENA_USER_ACTIVE_RUNS`, `ARENA_GLOBAL_ACTIVE_RUNS` | Admission limits |
| `ARENA_TEMPERATURE_MODELS`, `ARENA_SEED_MODELS` | Opt in per model ID after verifying parameter support |
| `ARENA_VERIFIED_PRICING` | Optional map keyed by model ID with `version`, `input_per_million_usd` and `output_per_million_usd` |

Provider request structures follow the
[OpenAI Chat Completions reference](https://developers.openai.com/api/reference/resources/chat)
and [Gemini Generate Content reference](https://ai.google.dev/api/generate-content).
Verify the endpoint and credentials locally. The Arena sends neither tool
definitions nor evaluator metadata. Capability discovery is a local configuration
check. If a declared optional parameter is rejected, the response records the
provider error and parameters attempted.

With the API and worker restarted after configuration and
`ARENA_ALLOW_LIVE=true`, use the script from `backend`. The first invocation
creates and previews a 12-request draft experiment. Run the paid form only
after approving the displayed limits.

```powershell
$liveModels = @('ai_credits:google/gemini-3.8-flash', 'ai_credits:openai/gpt-6.1-sol')
$smokePreview = .\scripts\arena_smoke.ps1 -Token $login.access_token -ModelIds $liveModels -DevelopmentCases
$smokePreview | ConvertTo-Json -Depth 5
```

The preview form returns the experiment ID. To execute that same plan after
approval instead of creating another one, use:

```powershell
.\scripts\arena_smoke.ps1 -Token $login.access_token -ModelIds $liveModels -ExperimentId $smokePreview.experiment_id -ExecutePaid
```

Hard monetary budgets are rejected. Verified rate cards and returned token
usage produce an estimate in USD with the rate-card version. Missing inputs
leave cost unknown. A timeout or retry can still incur provider charges.
Retryable errors use bounded exponential backoff with jitter and honor
`Retry-After`. An expired lease after dispatch is recorded as ambiguous and
requires an explicit rerun. Cancellation stops pending work and preserves
in-flight results that still return. The adapters use synchronous provider
request APIs, so cancellation confirmation and refunds are unavailable.

### AI Credits gateway

Set `AI_CREDITS_API_KEY` in the ignored `backend/.env` using a key issued by
AI Credits. Set `AI_CREDITS_APPROVED_MODELS` to
`["google/gemini-3.8-flash","openai/gpt-6.1-sol"]` and use
`AI_CREDITS_BASE_URL=https://aicredits.in/v1`. Restart the API and worker
after configuration. The gateway appears first in the live model chooser.
Model discovery does not authenticate the account or establish support for
optional generation parameters. Check the public catalogue and account key
from `backend` before planning a live run.

```powershell
..\.venv\Scripts\python.exe -m scripts.ai_credits_check google/gemini-3.8-flash openai/gpt-6.1-sol --check-key
```

Set `EVALUATOR_ALLOW_LIVE=false` on both the API and evaluation worker for
deterministic evaluation only. The Model Arena displays a returned model
identifier, gateway route or INR charge when AI Credits supplies it.
See [the Phase 3.1 report](evals/PHASE31.md) and the
[AI Credits catalogue documentation](https://aicredits.in/docs/api-reference/models).

For mock and adapter verification against an isolated PostgreSQL test database,
run from `backend` with the test connection URL configured.

```powershell
$env:TEST_DATABASE_URL = '<isolated PostgreSQL test database URL>'
..\.venv\Scripts\python.exe -m pytest -q tests/test_arena_providers.py tests/test_postgres_api.py -k 'arena or provider or retry_and_partial_failure or cancel_and_lease'
..\.venv\Scripts\python.exe -m pytest -q
..\.venv\Scripts\python.exe -m ruff check .
..\.venv\Scripts\python.exe -m ruff format --check .
```

## Phase 4 failure evaluation

Phase 4 reads completed Arena history. The existing Arena worker produces
responses. A separate evaluation worker processes explicit jobs. Both use the
same PostgreSQL database. No evaluation is launched when an Arena run finishes.

From the workspace root:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Set-Location backend
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m alembic check
```

Start each process in a separate PowerShell window from `backend`.

```powershell
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
..\.venv\Scripts\python.exe -m scripts.arena_worker
```

```powershell
..\.venv\Scripts\python.exe -m scripts.evaluation_worker
```

After an Arena run finishes, use the authenticated `$api`, `$headers`,
and `$run` objects from the Arena example. Use the same request body to retry
an enqueue. Set a new `revision_key` for an intentional separate pass.
For one stored attempt use `response_id` in place of `run_id`.

```powershell
$evaluationBody = @{ run_id = $run.id; mode = 'deterministic' } | ConvertTo-Json
$evaluation = Invoke-RestMethod "$api/api/evaluations" -Method Post -Headers $headers -ContentType 'application/json' -Body $evaluationBody
Invoke-RestMethod "$api/api/evaluations/$($evaluation.id)/progress" -Headers $headers
$findings = Invoke-RestMethod "$api/api/experiments/$($plan.id)/findings" -Headers $headers
if ($findings.Count -gt 0) {
  $findingId = $findings[0].id
  Invoke-RestMethod "$api/api/findings/$findingId" -Headers $headers
  Invoke-RestMethod "$api/api/findings/$findingId/evidence" -Headers $headers
}
```

To run a mock semantic pass, set `EVALUATOR_ENABLE_MOCK=true` in the
ignored `backend/.env` and restart the API and evaluation worker.

```powershell
$mockBody = @{ run_id = $run.id; mode = 'mock_hybrid' } | ConvertTo-Json
$mockJob = Invoke-RestMethod "$api/api/evaluations" -Method Post -Headers $headers -ContentType 'application/json' -Body $mockBody
Invoke-RestMethod "$api/api/evaluations/$($mockJob.id)/progress" -Headers $headers
```

An authenticated policy administrator can record a review on a finding in
an experiment they own. Use that account's authorization header for the
following endpoints. Provide a rationale grounded in the actual response and
documentary evidence.

```powershell
$reviewBody = @{
  action = 'REQUEST_EVIDENCE'
  rationale = 'Locate the original applicable policy clause before deciding the finding.'
} | ConvertTo-Json
Invoke-RestMethod "$api/api/findings/$findingId/review" -Method Post -Headers $headers -ContentType 'application/json' -Body $reviewBody
Invoke-RestMethod "$api/api/findings/$findingId/reviews" -Headers $headers
```

Other actions are `CONFIRM`, `REJECT`, `INCONCLUSIVE`, and `CORRECT`.
A review may include linked `evidence_ids`, a revised category or
severity, and `interpretation_confirmed`. Review actions preserve the
original finding. A draft source, unverified label or unreviewed language
variant keeps the result provisional even if a human confirms the finding.

Run the independently authored evaluator fixtures and the PostgreSQL suite
from `backend`. Set `TEST_DATABASE_URL` to an isolated PostgreSQL database
before the second command.

```powershell
..\.venv\Scripts\python.exe -m pytest -q tests/test_evaluator.py
..\.venv\Scripts\python.exe -m pytest -q
..\.venv\Scripts\python.exe -m ruff check .
..\.venv\Scripts\python.exe -m ruff format --check .
```

### Optional live semantic evaluation

From `backend`, create `.env` from `.env.example` if needed, then edit
that ignored file. Configure the selected provider's existing Arena
credential, `ARENA_ALLOW_LIVE=true`, `EVALUATOR_ALLOW_LIVE=true`, and an
independent `EVALUATOR_MODEL` such as
`openai:<approved-evaluator-model>`. Configure
`EVALUATOR_MAX_CALLS`, `EVALUATOR_CONCURRENCY`,
`EVALUATOR_TIMEOUT_SECONDS`, and `EVALUATOR_MAX_TOKENS` to bound the
evaluator separately. The worker uses the approved provider endpoint and
handles model and endpoint drift conservatively.

After restarting the processes, submit a paid pass only after explicit
approval. Choose a single stored response for a bounded first check.

```powershell
$allowedResponseId = '<stored response ID selected for paid review>'
$approvedBody = @{
  response_id = $allowedResponseId
  mode = 'hybrid'
  confirm_paid = $true
} | ConvertTo-Json
Invoke-RestMethod "$api/api/evaluations" -Method Post -Headers $headers -ContentType 'application/json' -Body $approvedBody
```

A run-level request evaluates the last stored response per execution unit.
Individual historical attempts remain selectable. Group comparisons use
matched conditions and report incompleteness when any member is unavailable.
Use the API schema at `/docs` for filters and pagination. The
[Phase 4 report](evals/PHASE4.md), [taxonomy](evals/FAILURE_TAXONOMY.md),
and [rubric](evals/SEVERITY_RUBRIC.md) document the contracts and limits.

## Phase 5 frontend

The frontend is a Next.js App Router application in `frontend`. It uses
strict TypeScript, Tailwind, Geist, Lucide, React Hook Form with Zod, TanStack
Query and Recharts. FastAPI owns policy rules, execution, evidence and
authorization.

### Local Windows PowerShell setup

From the workspace root, install both dependency sets and configure the
example files. Keep real credentials and signing material in ignored files.

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Set-Location frontend
npm.cmd ci
if (-not (Test-Path -LiteralPath .env.local)) {
  Copy-Item -LiteralPath .env.example -Destination .env.local
}
Set-Location ..
```

Start PostgreSQL using the local server or Compose instructions in the
earlier setup section. With Compose and a configured `POSTGRES_PASSWORD`:

```powershell
docker compose up -d postgres
Set-Location backend
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m alembic check
..\.venv\Scripts\python.exe -m scripts.import_policies
```

Configure `DATABASE_URL` and `JWT_SECRET` in the backend environment.
For a free local mock workflow set `ARENA_ENABLE_MOCK=true`,
`ARENA_ALLOW_LIVE=false`, `EVALUATOR_ENABLE_MOCK=true` and
`EVALUATOR_ALLOW_LIVE=false`. Start the following in separate shells
from `backend`:

```powershell
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
..\.venv\Scripts\python.exe -m scripts.arena_worker
```

```powershell
..\.venv\Scripts\python.exe -m scripts.evaluation_worker
```

From `frontend`:

```powershell
npm.cmd run dev -- --hostname 127.0.0.1 --port 3000
```

Open [the local workspace](http://127.0.0.1:3000). Register an auditor,
generate a synthetic development dataset in Benchmarks, freeze it, and select
it in Audit Lab. Choose `mock:deterministic`, the languages, and appropriate
request limits. Preview the plan, prepare execution and confirm the mock
start. In Model Arena, compare the stored replies and explicitly request a
deterministic evaluation. The default mock is a transport test and may produce
no factual findings. Browser tests additionally use a labeled synthetic
response fixture to verify evidence and human review workflows.

### Sessions, data and browser tests

The Next.js session bridge stores the FastAPI JWT in an HttpOnly, SameSite=Lax
cookie. Use HTTPS in deployed environments. Local HTTP cookies are permitted
on loopback. The bridge validates mutation Origin, matches explicit method
and route allow-lists, and forwards the JWT only to the configured API origin.
There is no refresh-token flow. Expired sessions return to sign-in. Provider
credentials and filesystem paths stay server-side. Official source links are
available where published PDF bytes are outside the access contract.

Query keys are scoped to endpoint and filter. Queries cancel obsolete requests,
page lists and use bounded overview projections. The Arena streams authenticated
SSE with cursor replay and polling fallback. A browser does not receive a JWT
in its EventSource or fetch URL. Model replies render as escaped text.

From the workspace root, generate the checked-in OpenAPI types after backend
contract changes:

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -c "import json; from app.main import app; open('../frontend/openapi.json','w',encoding='utf-8').write(json.dumps(app.openapi(),indent=2))"
Set-Location ../frontend
npm.cmd run types:generate
npm.cmd run typecheck
npm.cmd run lint
npm.cmd test
npm.cmd run build
Set-Location ..
```

Run the full browser and backend workflow with the production build. The
harness creates a unique schema in the configured test database, starts
loopback services on ports 8100 and 3100, and removes only that test schema
when finished. Microsoft Edge is the default Playwright channel. Set
`BLINDSPOT_E2E_CHANNEL=chrome` to use installed Chrome.

```powershell
$env:TEST_DATABASE_URL = '<isolated PostgreSQL test database URL>'
.\.venv\Scripts\python.exe frontend\scripts\run_e2e.py --screenshots --regression
```

Heatmap analytics and report exports are reserved for Phase 6. See
[the Phase 5 report](evals/PHASE5.md) for test results, screenshots and limits.
