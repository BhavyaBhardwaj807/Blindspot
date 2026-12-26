# Phase 3 implementation report

The follow-up [Phase 3.1 report](PHASE31.md) tracks AI Credits discovery, integration verification and live smoke-test status.

## Architecture and adapters

Phase 2.1 already stored frozen policy datasets, multilingual variants,
experiment configurations and immutable execution units. Phase 3 reuses
those units and their exact prompt snapshots. It adds a FastAPI Arena layer
and a separately launched PostgreSQL worker.

The adapters support OpenAI Chat Completions, Google Gemini Generate Content,
an operator-approved HTTPS OpenAI-compatible endpoint and a deterministic
mock. Models come from operator environment configuration. Availability checks
are local. Temperature and seed require confirmed per-model support.
Compatible endpoints use separate credentials and reject redirects. HTTP
tests verify request shapes, shared substantive instructions, optional
parameters, response normalization, safety metadata and secret redaction.

Implementation references are the
[OpenAI Chat Completions reference](https://developers.openai.com/api/reference/resources/chat)
and [Gemini Generate Content reference](https://ai.google.dev/api/generate-content).

## Storage and lifecycle

The Alembic revision adds six tables for runs, run units, attempts, responses,
usage and events. A run preserves the experiment and dataset fingerprint,
selected review metadata, provider settings and execution limits. Each
attempt records the model, provider, timestamps and request parameters.
Responses store raw text, a SHA-256 prompt hash, usage, finish reason,
provider IDs, latency and sanitized errors. Provider request IDs and response
IDs are distinct fields.

A ready Phase 2.1 plan can be queued explicitly. The first dispatch changes
the run to running. Final states include completed, partially completed,
failed and cancelled. Cancellation stops pending and claimed work. Already
submitted requests may complete, and their results are preserved. Scheduled
work is bounded by run, provider, user and global controls.

## Observed integration results

| Verification | Result |
| --- | --- |
| Mock provider | Two scenarios × three languages × one mock model yielded six persisted responses and a completed run |
| Concurrent start | Three simultaneous start calls returned one run ID |
| Concurrent worker claims | Three claim calls with mock provider concurrency set to one yielded one valid claim |
| Retry and partial failure | A simulated 429 retried after its delay. A permanent 401 did not retry. The two units produced three attempt records and a partially completed run |
| Cancellation and restart recovery | An expired undispatched claim was recovered. Cancelling with work in flight stopped pending units. The expired in-flight attempt was recorded as ambiguous, and its stale lease could not overwrite the result |
| Limits | Startup rejected undersized attempt budgets and hard monetary budgets. An elapsed run deadline cancelled queued work without dispatch |
| Replay and authorization | The SSE replay contained queued, execution and completed events. Reconnecting after the first cursor omitted the queued event. Another user received 404 for private events and responses |
| Reproducibility | Rerun produced a separate run ID. Repeating the same rerun key returned the same run |
| Cost metadata | A fictional HTTP fixture returned 10 input and 20 output tokens. Configured fictional rates yielded a USD estimate of 0.0001 with pricing version `fixture-v1` |

Mock-response rows contained a deterministic text value beginning with
`Mock response`. Provider token counts and costs were null. The comparison
endpoint returned three language entries for the selected scenario and its
draft research status. Each entry retained its own repetition and response
history.

## Example API contracts

- `POST /api/experiments/{id}/execution-preview` returns planned requests,
  caps, review state, pricing availability and blocking errors.
- `GET /api/experiments/{id}/comparison/{scenario_id}?run_id={run}` returns
  applicant facts, policy version, language questions, strategy, provenance
  and grouped model attempts.
- `GET /api/experiments/{id}/responses?run_id={run}&language=hi` returns
  paginated response records, attempted parameters and usage.
- `GET /api/experiments/{id}/events?run_id={run}` returns SSE frames with
  `id`, `event` and JSON `data`. The integration run's terminal
  `experiment.completed` payload had `state: COMPLETED`, `total: 6`,
  `successful: 6` and `completion_percent: 100.0`.

Target requests contain the stored applicant prompt plus common system
instructions. Grounded prompts retain the frozen source context. The
adapter tests check that wire payloads exclude internal expected results,
rule traces and evaluation data. Existing prompt leakage, mixed-policy
snapshot and authoritative gating tests remain in the suite.

## Live smoke test and costs

Live credentials were unavailable in the workspace environment, and paid
execution was not approved. No live requests were issued. Actual provider
usage and costs remain unknown. The PowerShell smoke script was syntax
checked and prepares exactly 12 planned requests with two scenarios, three
languages, two configured live models and one repetition. It prints the
preview before any optional start.

## Local setup and verification

Exact environment, plan, preview, SSE and smoke-test commands are in
[README.md](../README.md). Start the API and worker in separate shells from
`backend` after setting the workspace database and JWT configuration.

```powershell
# From the workspace root
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Set-Location backend
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m alembic check
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
# Separate shell from backend
..\.venv\Scripts\python.exe -m scripts.arena_worker
# Test shell with an isolated TEST_DATABASE_URL
..\.venv\Scripts\python.exe -m pytest -q
```

All **115 tests passed** against PostgreSQL 16.2, preserving the 100-test
baseline and adding 15 provider and Arena tests. Alembic upgraded the empty
test schema and confirmed ORM metadata alignment. The development database
was preserved. Ruff lint and formatting passed. The existing Starlette test
client deprecation warning remains.

## Files and Phase 4 handoff

The implementation lives under `backend/app/arena`, registered in
`backend/app/main.py`. It extends `backend/app/db/models.py` and adds
`20261228_model_arena.py` under migrations. Local operations use
`scripts/arena_worker.py`, `scripts/arena_smoke.ps1` and the updated
`.env.example`. Provider and integration tests live in
`tests/test_arena_providers.py` and `tests/test_postgres_api.py`.
README, architecture notes and four feature specifications document the API.

Phase 4 can consume the persisted response and attempt records. Independent
policy, language and label review still gates authoritative benchmarking.
Legacy Phase 2 plans without frozen units require cloning and replanning.
The worker records ambiguous failures but cannot guarantee remote
exactly-once processing, cancellation or refunds. Estimated token cost
requires a verified rate card and complete usage. SSE streams progress
through replayable event batches and does not stream response tokens.
