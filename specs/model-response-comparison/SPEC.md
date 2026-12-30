# Model Response Comparison

## Feature objective

Compare persisted responses across language, model and repetition.

## User stories

An auditor can open a scenario and inspect the original question, run status, responses and usage.

## Functional requirements

Provide filterable response history and scenario comparison. Keep raw responses separate from evaluation.

## API contracts

GET /api/experiments/{id}/responses, GET /api/model-responses/{response_id}, GET /api/experiments/{id}/comparison/{scenario_id}.

## Data requirements

Raw response, requested and returned model IDs, attempt parameters, prompt hash, finish reason, safety, token counts and latency.
AI Credits responses also record the gateway and underlying requested provider. Model routing and gateway charges are retained when returned.

## Acceptance criteria

Responses retain the correct language variant, policy version and repetition. Refusals remain visible.

## Edge cases

Missing usage or provider IDs remain null. Versions and USD rates are recorded when available.

## Security requirements

Treat all model text as untrusted and scope indirect response access to the run owner.

## Testing coverage

Test comparison with mock outputs, response isolation, refused outputs and priced HTTP fixtures.

## Known limitations

No accuracy scores, automated classifications or rankings in this phase.

## Frontend behavior

Stored model responses are rendered as escaped plain text. Language, scenario and repetition selectors constrain the comparison.

## Research comparison

Model Comparison also provides an account-scoped research view. Matching holds the run, dataset, policy version, scenario, frozen variant, repetition and deterministic evaluation revision constant. The API reports exact scorable denominators and exclusion reasons. The comparison-members endpoint exposes persisted controlled groups and the visible members of incomplete groups.

Keep evaluation revision and methodology fixed when comparing model results. A report can pin a revised evaluation while prior immutable snapshots remain available.

An extraction attempt can retain a raw provider result and a separately normalized JSON input. Semantic diagnostics distinguish INVALID_JSON, INVALID_SCHEMA, INVALID_EXCERPT, INVALID_SOURCE_REFERENCE and TRUNCATED_INTERPRETATION. Effective application conclusions require validated response-bound source spans. Historical quote-based interpretations remain readable.
