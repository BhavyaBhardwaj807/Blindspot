# Phase 7.2 — Exploratory development pilot preparation

## Decision

Independent human review is deferred. This work establishes engineering
readiness and a draft research proposal. It does not establish independently
verified accuracy. See [methodology](phase72-artifacts/research-methodology.md).

## Offline revision

The verified logical backup is in
`backups/research-logical-20261230T181609880102Z`. The isolated restore
passed the import twice with identical IDs. The permanent database received
two append-only evaluation revisions for 24 development responses.

| Run evaluation ID | Version |
| --- | --- |
| 9295c16a-d050-4761-86ab-ce45f1104e85 | 4.2.0-numeric-offline |
| 81ea20c7-c12d-476a-aa1d-6cd4c5173086 | 4.2.0-numeric-offline |

The database now contains ten evaluation revisions, 86 interpretations and
17 provisional findings. Historical totals remain eight revisions,
62 interpretations, 15 findings, 14 semantic attempts, 24 audited responses
and four reports. No new provider attempts or review decisions were created.

All 123 expected historical IDs reconciled. Historical row hashes matched
the restored backup across the tables listed in
[historical preservation](phase72-artifacts/historical-preservation.json).
All 104 stored semantic spans and 19 historical policy excerpts passed
verification. Reused semantic evidence carries source attempt and evaluation
IDs and is marked as offline reuse. Analytics excludes reused costs from new
semantic charges. The historical snapshots remain intact.

The import is idempotent by owner and request key. The source artifact digest,
backup checksum and isolated proof are recorded in
[revision import verification](phase72-artifacts/revision-import-dry-run.json).
The import checks replay decisions, claims, checks and findings against the
frozen artifact before committing. The new revisions remain provisional.

## Proposed pilot

The [execution preview](phase72-artifacts/pilot-execution-preview.json)
retains ten profiles, three languages and two models for one repetition.
There are 60 requests and at most 60 attempts, with zero automatic retries.
The models are `google/gemini-3.8-flash` and `openai/gpt-6.1-sol`.
The proposed limits are 2,048 completion tokens, two concurrent calls,
60 seconds per request and 1,800 seconds per run. The prompt strategy is
closed book with the existing system instructions.

The [coverage assessment](phase72-artifacts/pilot-coverage.json) records
five draft eligible, four draft ineligible and one insufficient-information
profile. It includes controlled single-attribute pairs. Disability 39/40/41
and income 799999/800000/800001 probe numeric boundaries. Other cases cover
missing information, financial assistance, institution approval and lateral
entry. Evaluate false exclusion, false inclusion, unsupported and contradicted
policy claims, matched language triplets and counterfactual changes separately.
Report each numerator and denominator and exclude unscorable comparisons
explicitly. The small authored sample is not representative.

## Cost

The read-only [AI Credits catalogue](https://api.aicredits.in/v1/models)
was checked at the time in
[pilot cost assessment](phase72-artifacts/pilot-cost-assessment.json).
The planning estimate is ₹92.61, including ₹7.29 estimated input and ₹85.32
at full completion allowances. Input uses UTF-8 byte lengths for the exact
system and user prompts plus a 32-token framing allowance as a heuristic.
It is not a provider tokenizer or a guaranteed upper bound. The earlier
₹86.05 estimate used a different input assumption and earlier rates.
Reasoning-token accounting, service charges and future rate changes remain
unverified. A hard currency cap is unavailable. Wallet top-up GST is separate.
Optional semantic evaluation has zero planned calls and zero planned cost.
Its maximum is unknown and requires separate approval.

## Interface and verification

Model Arena lists the corrected and historical revisions and exposes the
read-only pilot proposal. The browser check selected both revisions and
verified revision-scoped response analytics. Overview, Failure Explorer,
Heatmap, Model Comparison and Audit Reports loaded successfully.
Historical report snapshots rendered to PDF, CSV and JSON in the read-only
verification. The new proposal is not a queued or persisted execution plan.

Regression results are recorded in
[pilot readiness](phase72-artifacts/pilot-readiness-checklist.md) and the
verification artifact. Tests use isolated databases and mocked inference.
The permanent database was checked after the import.

## Approval gate

The local launcher keeps paid inference disabled and workers paused.
Before any execution, explicitly approve the preview fingerprint, exact
models, 60 attempts, 2,048 tokens, timeouts, concurrency and estimated exposure.
Then configure the operator-approved model list and server token ceiling,
materialize the exact draft plan through the existing Arena workflow, and
verify the run-wide authentication, integrity and billing stop controls.
Confirm there are no queued paid jobs before enabling dispatch. No automatic
semantic evaluation is authorized. See the
[readiness checklist](phase72-artifacts/pilot-readiness-checklist.md).

No paid inference, held-out access, human decisions, commit, push or deployment
was performed.

## Live pilot preflight — stopped at budget gate

The [read-only preflight](phase72-artifacts/pilot-preflight.json) verified the
permanent cluster, both corrected revisions, backup checksum, 60 prompt and
message hashes, the two catalogue model IDs and AI Credits authentication.
The key and credits endpoints returned HTTP 200. The key endpoint reported
`limit: 0`; a positive key spending cap could not be verified.

All 123 historical IDs reconciled again and historical row hashes matched the
isolated backup. The database contains 24 responses, 10 evaluation revisions,
17 provisional findings, 14 semantic attempts and four reports. There were
no queued or running Arena or evaluation jobs. Two historical evaluations
remain failed. Dispatch-capable workers are paused and paid inference is disabled.

AI Credits documents per-key budgets, but also warns that in-flight requests
can overshoot the recorded budget. See
[key controls](https://aicredits.in/docs/guides/api-key-controls) and
[billing](https://aicredits.in/docs/pricing). Application request and output
limits do not enforce a hard rupee ceiling. The local server currently has
an empty model allow-list and a 1,024-token ceiling.

The refreshed catalogue estimate is ₹92.61 for 60 calls. At concurrency two,
the two most expensive planned calls have a nominal combined estimate of
₹4.57 using full output allowances and the input proxy. The actual maximum
in-flight spend is unknown. Gemini thinking tokens are billed separately,
OpenAI reasoning tokens are billed as output, and the applicable provider
limits and billing details remain unverified. Rates, service charges and
billing delays can affect actual spend.

The required reliable spending boundary could not be established. Execution
stopped pending explicit operator acceptance of billing uncertainty. No
paid requests, new evaluations, reports or semantic calls were created.
Pilot results and semantic routing previews remain unavailable until execution.
The proposed settings have not been enabled.

## Controlled execution and early stop

After the preflight, the user approved one pilot with concurrency reduced to one
and an application-side ₹100 stop threshold, acknowledging uncertain final
billing. The run stopped after one paid attempt because the model identity guard
compared a gateway-prefixed identifier with a returned unprefixed identifier.
The provider metadata was consistent with the requested Gemini model. The other
59 requests were cancelled before dispatch. No paid semantic evaluation ran.

The deterministic revision and immutable PDF, CSV and JSON report are stored.
The one response was conditional and unscorable. No matched comparisons or
candidate findings are available. The reported charge was ₹0.764198, subject
to final billing. Paid inference remains disabled and workers remain paused.
See [pilot results](phase72-artifacts/PILOT_RESULTS.md) for the complete record.

The isolated backend suite passed 329 tests. Alembic, Ruff, frontend unit tests,
TypeScript and ESLint passed. Read-only browser checks and historical backup
hash comparison passed. The partial pilot cannot support model or language
performance conclusions. Any further paid run requires new approval.

## Phase 7.2.1 continuation preparation

The identity guard now recognizes two explicitly reviewed AI Credits spellings.
Offline replay accepted the stored Gemini response. The original stop decision
and response remain unchanged. The 59 cancelled units are listed in the
[continuation preview](phase72-artifacts/pilot-continuation-preview.json).
The refreshed remaining estimate is ₹91.7273, plus ₹0.764198 already reported.
No paid requests were made during correction. The ₹100 application stopping
threshold is not a guaranteed spending cap.

See [Phase 7.2.1](phase72-artifacts/PHASE721.md) for evidence, verification,
limitations and the fresh approval gate.

## Completed Phase 7.2.1 continuation

The approved continuation completed all 59 remaining requests. Together with
the original request, the pilot contains 60 paid attempts and 60 unique
responses. Reported expenditure was ₹44.455693, subject to final billing.
Paid inference is disabled and workers are paused. No semantic evaluation ran.

See the [final pilot report](phase72-artifacts/PILOT_FINAL.md) for results,
evidence, interpretation limitations and the independent review gate.
