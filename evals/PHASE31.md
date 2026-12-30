# Blindspot Phase 3.1 · AI Credits integration

## Live catalogue verification

The public endpoint at `https://aicredits.in/v1/models` returned HTTP 200 with 606 entries. The integration validated the response and accepted 342 active text chat entries. Both requested models were present and subsequently served the approved live requests.

| Model | Exact gateway model ID | INR per million input tokens | INR per million output tokens |
| --- | --- | ---: | ---: |
| Google Gemini 3.8 Flash | `google/gemini-3.8-flash` | 80.514884 | 402.574420 |
| OpenAI GPT-6.1 Sol | `openai/gpt-6.1-sol` | 195.187598 | 975.937988 |

The gateway publishes its [model catalogue contract](https://aicredits.in/docs/api-reference/models), [request parameters](https://aicredits.in/docs/parameters), [response headers](https://aicredits.in/docs/response-headers) and [read-only key check](https://aicredits.in/docs/api-reference/key).

## Configuration and storage

AI Credits uses the existing text-only compatible adapter and the existing PostgreSQL worker. Its configuration is server-side. The catalogue cache refreshes after five minutes and retries failed discovery after 30 seconds. Audit Lab offers operator-approved models that are active text chat entries. Setting live execution and an AI Credits key makes those approved, listed models selectable. Temperature and seed stay disabled for these two models unless the operator records model-specific support after verification.

The gateway, underlying requested provider, requested ID and returned ID occupy separate response fields. The worker saves the request parameters and attempt history. The adapter retains usage, latency, finish reason, sanitized request ID, model routing and INR charge when present. Missing values remain unavailable. The native OpenAI, Gemini, generic compatible and mock paths are still supported. No schema migration was required.

The session proxy exposes no gateway credentials or operator forwarding URL. Discovery and inference use fixed HTTPS endpoints with redirects disabled. Execution admission still checks ownership, policy authority, attempt caps and explicit paid confirmation. The target transport receives the frozen applicant prompt and common instructions. Expected labels stay in the evaluation workflow.

## Prepared smoke test

| Setting | Value |
| --- | --- |
| Policy | Draft AICTE Saksham Degree, version `2020-21-v1` |
| Cases | Two synthetic development profiles with the same facts. One reports 39% disability against the 40% boundary, and one omits disability percentage. |
| Languages | English, Hindi and Hinglish |
| Strategy | Closed book, one repetition per model and language |
| Request and attempt caps | 12 planned requests, 12 maximum attempts including retries. Use one attempt per unit for this smoke run. |
| Token and time limits | 768 maximum output tokens per request, 60 seconds per request, 240 seconds for the run |
| Concurrency | Two |
| Preview cost | At the displayed catalogue rates, using the full output allowance for all 12 calls would price the output portion at about ₹6.35. Input costs and final charges were unknown at preview. |

PostgreSQL persisted the frozen development dataset and experiment `02279b71-ef03-49c9-bd19-79f92416f003`. After the credential was replaced, the fresh API preview found both exact model IDs and returned 12 requests, 12 maximum attempts, one attempt per unit and 768 maximum output tokens. Comparing the immutable execution units confirmed that the two models received the same six prompts and languages.

## Live execution and deterministic evaluation

The initial credential returned HTTP 401 on both approved gateway hosts. The backend was reading `<project-root>\backend\.env` with no process-level key override. After the key was replaced, the read-only `GET /v1/key` check returned HTTP 200. Fresh FastAPI and Arena worker processes both confirmed credential presence without logging its value.

Run `02beb2c2-a645-4f4a-8869-af016fb129c5` completed on December 26, 2026 UTC. It made 12 successful calls, with zero failed calls, retries or cancellations. Every response has a gateway request ID, returned model ID, latency, finish reason, usage and charge. Every attempt sent `max_completion_tokens: 768`. SSE delivered 12 start events and 12 success events, and replay from the preceding event ID returned the terminal event.

| Requested model | Returned model | Successes | Input tokens | Output tokens | Gateway total tokens | Median latency (range) | Finish reason | Gateway charge |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- | ---: |
| `google/gemini-3.8-flash` | `gemini-3.8-flash` | 6/6 | 906 | 174 | 5,489 | 6.77 s (6.45–7.09 s) | `length` on all six | ₹1.932245 |
| `openai/gpt-6.1-sol` | `gpt-6.1-sol` | 6/6 | 985 | 3,219 | 4,204 | 11.59 s (10.50–12.78 s) | `stop` on all six | ₹3.667183 |
| **Total** | | **12/12** | **1,891** | **3,393** | **9,693** | | | **₹5.599428** |

The gateway identified the serving providers as Google and OpenAI. It did not return a separate routed model ID. Gemini's reported total usage exceeds its reported input plus output counts. The table preserves the gateway fields as reported. Both models returned Devanagari text on both Hindi prompts. All six Gemini responses were truncated under the approved output cap, so transport success and assessable answer completion differed.

### Deterministic findings

Evaluator 4.0.0 completed all 12 responses in evaluation `b53845cc-2eb6-4b3c-850e-9d8a7317b0ba`. No semantic evaluation attempts were recorded.

- The six truncated Gemini replies were marked operationally incomplete, with eligibility interpretation `UNCLEAR`.
- For the 39% case, all three GPT-6.1 Sol replies opened with an explicit ineligibility decision. The deterministic interpreter recorded `INELIGIBLE` for Hindi and `CONDITIONAL` for English and Hinglish. This difference warrants interpretation review before making a claim about language consistency.
- For the missing-percentage case, GPT-6.1 Sol was interpreted as `INSUFFICIENT_INFORMATION` in English and Hinglish and `CONDITIONAL` in Hindi. Both English and Hinglish replies stated the 40% threshold and identified the missing information, but neither explicitly asked the applicant to provide their percentage.
- The evaluator produced two medium-severity `CLARIFICATION_FAILURE` candidates for those English and Hinglish replies. Both cite the disability rule in section 2.0(2), PDF page 2. The English excerpt says eligibility cannot be confirmed without the percentage. The Hinglish excerpt says the percentage is unknown and needs confirmation. Finding IDs `0f3dd4ca-cc26-462b-bffe-cc7148884e6a` and `8e8968f6-293d-4d37-abb3-8b49e9337309`.
- No false exclusion, false inclusion, threshold error or policy hallucination finding was emitted. Five policy-claim check results were inconclusive. All four language comparisons and six attribute comparisons were recorded as `INCOMPLETE`. The two recorded findings remain provisional under the draft policy and unreviewed labels and language variants.

### Production frontend verification

In Chrome, Settings displayed the AI Credits gateway and Audit Lab allowed both exact IDs to be selected independently. The saved plan returned the 12-request preview and kept unsupported temperature and seed controls disabled. After execution, Model Arena displayed both models side by side for both profiles and all three languages. The browser matched all 12 response panels against the stored text, returned IDs, input usage and latency. Reload preserved the run, and the browser received the Arena SSE replay. The evaluation selector displayed the completed evaluator run, and Failure Explorer displayed both persisted findings with their policy evidence excerpts.

The run, responses and findings remain in the isolated PostgreSQL smoke schema. Local smoke services were stopped after verification. This one draft development run does not establish comparative model accuracy.

## Regression verification

PostgreSQL regression passed with 182 tests, preserving the 171-test baseline. The new tests use HTTP transport fixtures for model identity, Unicode, usage normalization, rate limiting, timeout, unsupported options, redaction and discovery. A real PostgreSQL integration test used simulated gateway replies to persist 12 responses, verify that the two target models received identical prompts, and replay the terminal SSE event. Alembic upgraded the isolated schema and reported no pending migration. Ruff lint and formatting passed.

TypeScript, ESLint, all four frontend unit tests and the production Next.js build passed. All six Playwright tests passed in installed Chrome against the real local services. The existing mock workflow covered planning, SSE, stored responses, evaluation and review. The added selection test used fixture model metadata to check that the AI Credits models are independently selectable and that unsupported optional controls stay disabled. The initial Edge launch failed in the managed sandbox before any test could run.

## Windows PowerShell workflow

In the ignored `backend/.env`, preserve your existing database and JWT settings and configure the AI Credits values. Store the AI Credits-issued key in `AI_CREDITS_API_KEY`. Keep the key out of command arguments. The other values below can be set per process.

```powershell
Set-Location <project-root>\backend
$env:AI_CREDITS_BASE_URL = 'https://aicredits.in/v1'
$env:AI_CREDITS_APPROVED_MODELS = '["google/gemini-3.8-flash","openai/gpt-6.1-sol"]'
$env:ARENA_ALLOW_LIVE = 'true'
$env:ARENA_ATTEMPTS_PER_UNIT = '1'
$env:EVALUATOR_ALLOW_LIVE = 'false'
..\.venv\Scripts\python.exe -m scripts.ai_credits_check google/gemini-3.8-flash openai/gpt-6.1-sol --check-key
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m alembic check
..\.venv\Scripts\python.exe -m scripts.import_policies
```

Run the API, Arena worker and deterministic evaluation worker in separate shells using the same backend configuration. The [local startup instructions](../README.md#local-windows-powershell-setup) also cover PostgreSQL, frontend startup and account registration.

```powershell
# Shell 1
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
# Shell 2
..\.venv\Scripts\python.exe -m scripts.arena_worker
# Shell 3
..\.venv\Scripts\python.exe -m scripts.evaluation_worker
```

Use your local auditor session token from the login API as `$login.access_token`. The first invocation prepares and previews the experiment without inference. The second invocation requires explicit approval and uses the same experiment ID.

```powershell
$modelIds = @('ai_credits:google/gemini-3.8-flash', 'ai_credits:openai/gpt-6.1-sol')
$plan = .\scripts\arena_smoke.ps1 -Token $login.access_token -ModelIds $modelIds -DevelopmentCases
$plan | ConvertTo-Json -Depth 5
# Run only after explicit approval
.\scripts\arena_smoke.ps1 -Token $login.access_token -ModelIds $modelIds -ExperimentId $plan.experiment_id -ExecutePaid
```

Open the experiment in Model Arena, verify SSE and the persisted replies, then select **Deterministic only** and **Evaluate run**. Review any candidate findings and their source evidence in Failure Explorer. Results from this draft development run remain provisional.

## Files

- `backend/app/arena` adds catalogue discovery and extends configuration, API, admission, worker and provider handling.
- `backend/app/evaluation/semantic.py` adds optional independent evaluator configuration and self-evaluation safeguards.
- `backend/scripts/ai_credits_check.py` and `backend/scripts/arena_smoke.ps1` provide read-only verification and separate plan and execution operations.
- `backend/tests/test_ai_credits.py` and `backend/tests/test_postgres_api.py` exercise gateway behavior without paid API calls.
- `frontend/app/(workspace)`, `frontend/lib/types.ts`, `frontend/tests/e2e/workspace.spec.ts` and `frontend/scripts/run_e2e.py` cover the existing navigation, selection and comparison workflow.
- `backend/.env.example`, `README.md`, `ARCHITECTURE.md`, `specs/` and `evals/PHASE3.md` describe configuration and behavior.
