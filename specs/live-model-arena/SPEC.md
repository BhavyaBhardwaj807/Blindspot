# Live Model Arena

## Feature objective

Execute a frozen scholarship experiment on configured model providers.

## User stories

An auditor can discover available models, preview execution limits and explicitly start a small draft research run.

## Functional requirements

Support OpenAI Chat Completions, Gemini Generate Content, an operator-approved HTTPS compatible endpoint and a deterministic mock.
AI Credits is the primary gateway. Only operator-approved, active catalogue IDs that support text chat are selectable when live execution is enabled.

## API contracts

GET /api/models/providers, GET /api/models, POST /api/experiments/{id}/execution-preview and /start.

## Data requirements

Provider/model IDs, run controls and frozen prompt metadata. Credentials remain in process configuration.

## Acceptance criteria

Starting a plan requires authentication and ownership. Live runs additionally require confirmation.

## Edge cases

A model unavailable under current server settings blocks dispatch. Unknown model metadata stays null.

## Security requirements

No tool definitions or arbitrary user-configured endpoints. Redirects are disabled and known secrets are redacted.

## Testing coverage

HTTP request/response fixtures and PostgreSQL mock integration.

## Known limitations

Availability is locally configured. Live account access and model parameter support require provider verification.
Catalogue rates are indicative. Overall cost remains unavailable until billable usage or gateway charges are known.

## Frontend behavior

The Arena displays stored models, policy context, attempts, token usage and run progress. Starting, rerunning and cancelling require explicit confirmation.

AI Credits chat normalization preserves explicit compatible reasoning-token metadata as an observation. The gateway input, completion and total counters remain independent reported values.

Arena can preview a selected-response extraction revision when the operator enables it. Paid submission requires an explicit confirmation after the preview.

## Phase 7.2 development proposal

Model Arena displays the read-only 60-request development pilot preview.
The proposal remains unqueued and requires separate paid approval, current
pricing and operator configuration. Draft research is provisional. Authoritative
and held-out verification requirements remain unchanged. See
[Phase 7.2](../../evals/PHASE72.md).

## Phase 7.2.1 identity verification

The pilot guard accepts only explicitly reviewed AI Credits spellings for the
two approved models. It requires matching gateway, requested model, provider
and family, and rejects redirects and conflicting routed IDs. Missing routed
model IDs are accepted only for these reviewed spellings with matching provider
metadata. Preserve the raw response and record the offline identity decision
with its evidence and result hash. Gateway metadata does not attest to weights.

Continuation previews link only unattempted original units. A new paid run
requires explicit approval, a linked execution record and combined attempt and
spending controls. The preview cannot dispatch work.
