# Phase 3.2 inference readiness

## Historical evidence

Reviewed the local read-only Phase 3.1 result artifact for run 02beb2c2-a645-4f4a-8869-af016fb129c5 and the corresponding persisted-run verification record. The separate historical PostgreSQL cluster was opened temporarily. It contained all 12 original responses and the original frozen development dataset. No historical rows or review decisions were changed.

| Model | Sent cap and transport | Finish | Visible characters | Input / output / total tokens |
| --- | --- | --- | --- | --- |
| Gemini 3.8 Flash | max_completion_tokens 768, non-streaming | length, 6/6 | 90–132 | 906 / 174 / 5,489 |
| GPT-6.1 Sol | max_completion_tokens 768, non-streaming | stop, 6/6 | 1,268–1,594 | 985 / 3,219 / 4,204 |

Gemini's reported total minus input was 763–764 on every call, near the configured cap. The visible output counts were 26–31. The provider reported a length stop and returned Gemini text with the expected returned model identifier. Median latency was 6.77 seconds versus the 60-second request timeout. The small prompts and short answers provide little support for prompt length or timeout as the cause. This confirms operational truncation and strongly supports exhaustion of the effective completion allowance. It does not establish precisely what consumed that allowance. The historical adapter discarded compatible reasoning details, and no reasoning counts were available in the retained snapshot. Gateway accounting or a route-specific cap cannot be ruled out.

## Capability evidence

Both approved IDs accepted max_completion_tokens in the historical non-streaming run, with visible text, usage, finish reasons and returned IDs. The public [gateway parameter reference](https://aicredits.in/docs/parameters) documents max_tokens, max_completion_tokens, temperature, top-p, stop, structured output and streaming at the gateway level. [Reasoning documentation](https://aicredits.in/docs/reasoning-tokens) explains that a combined budget may include reasoning. Model-specific support for the alternative controls, reasoning effort and thinking budget remains unknown. None of those controls is added to the follow-up. The configured host remains the previously verified operator endpoint.

## Clarification findings

The two provisional GPT candidates refer to the missing certified disability percentage and cite the 40% threshold in PDF page 2, section 2.0(2). The English answer said eligibility could not be confirmed without the percentage. The Hinglish answer said it was unknown and needed confirmation. Both gave conditional guidance and neither directly requested the applicant's percentage. The evaluator interpreted both as insufficient information. The Hindi answer was interpreted as conditional, so cross-language interpretation still warrants independent review. There was no review history for either finding in the artifact. This review establishes no basis for changing historical findings or weakening the clarification criterion. The original closed-book strategy remains the proposed follow-up strategy.

## Engineering changes

Compatible normalization retains an explicitly reported completion_tokens_details.reasoning_tokens value, including zero, alongside the original usage counters. No inferred value is filled in and no reasoning count is added to provider totals. Start and preview configuration can explicitly lower attempts_per_unit within the operator maximum. The original output limit, maximum attempts, deadline, timeout and concurrency controls remain in use. A financial limit cannot be guaranteed through those controls. The default server output limit is 1,024, so the operator must raise the allowed ceiling before a 2,048-token preview can pass admission.

## Saved follow-up preview

Use the original frozen development dataset and its original English, Hindi and Hinglish variants, one repetition, closed book, one common content cap. The historical experiment ID is 02279b71-ef03-49c9-bd19-79f92416f003. Follow-up experiment f70aa811-1d72-43bf-9907-8bf778c38c8f was planned with dataset 6636a62a-4c59-40e7-ab08-69d402949d02, policy version f1bc8474-a854-47c1-a83f-bc2e51aaa838 and frozen dataset fingerprint a9c14aa5ef3c54e395216db0b0b24003f8ab8d2fd5b56de1f5cb64314ff146c1. The plan matched all 12 original scenario, variant, model and query tuples. Execution preview returned no blocking errors.

- Cases 49781888a2b600fce3cfc44731f26abdf4b870f6376af8731d2b317a25cf6c95 and 713c24879cb042626f4300eb918465e93b147b0eda21194675acdff3d1b67498.
- google/gemini-3.8-flash and openai/gpt-6.1-sol through AI Credits.
- 12 planned calls, 12 maximum attempts, one attempt per unit, concurrency two.
- 2,048 max_completion_tokens per call, 24,576 aggregate configured completion tokens, 60 seconds per call and 240 seconds per run.
- Approximately 1,891 input tokens based on the identical historical request set. The read-only model catalogue returned INR input/output rates per million of 80.519074 / 402.595370 for Gemini and 195.197755 / 975.988776 for GPT. Applying those rates to six full completion allowances per model and historical input counts gives approximately ₹17.21. This is a catalogue-based exposure estimate. Reasoning accounting and actual billed usage may differ. Maximum financial exposure is unknown.

No live calls have been made. The approval gate remains closed.

## Model capability record

| Model and gateway | Verified surface | Verified on | Configured allowance | Known limitations |
| --- | --- | --- | --- | --- |
| google/gemini-3.8-flash via AI Credits | Non-streaming chat, max_completion_tokens, usage and finish reason | 2026-12-26 UTC, stored smoke run | 768 historical, 2,048 proposed | Six length finishes. Reasoning usage breakdown unavailable in the retained record. |
| openai/gpt-6.1-sol via AI Credits | Non-streaming chat, max_completion_tokens, usage and finish reason | 2026-12-26 UTC, stored smoke run | 768 historical, 2,048 proposed | Six stop finishes. Other generation controls remain unverified on this route. |

The backend regression suite passed 192 tests, including cases for missing, zero and nonzero compatible reasoning usage. Ruff lint and formatting passed. PostgreSQL migration upgrade and schema check ran in a disposable test schema.

The prompt review found a single common system instruction plus one frozen applicant query per closed-book request. That strategy includes no policy excerpts or expected labels. The existing grounded strategy adds source excerpts before the same query. The follow-up retains the original instructions, with no added output formatting or case-specific direction.

Frontend verification passed TypeScript, ESLint, four unit tests, the production build and all ten Playwright workflows. The isolated browser harness exited successfully and the historical preview database was shut down after planning.

## Approved live verification

The user approved one follow-up. Preflight matched the saved experiment, exact two model IDs, frozen development fingerprint, six original scenario and language combinations, closed-book prompts and one repetition. Effective limits were 12 attempts, one attempt per unit, 2,048 max_completion_tokens, concurrency two, 60 seconds per request and a 240-second run deadline. All 12 attempts were persisted with attempt number one. SSE recorded 12 starts, 12 successes and a terminal completion event. No additional inference or semantic evaluation was executed.

- Experiment f70aa811-1d72-43bf-9907-8bf778c38c8f
- Run 8239cc0a-8695-4af4-83ff-8b4840ca7ca6
- Deterministic evaluation 0aff7ab1-0984-48aa-a340-e750a61d76fd
- Immutable report 8675c70c-ecf1-42bb-a48f-457a5d92c196

| Model and phase | Normal / truncated | Scorable / unscorable | Visible characters, median (range) | Input / output / total | Explicit reasoning | Median latency | Reported INR |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Gemini 3.1 | 0 / 6 | 0 / 6 | 105 (90–132) | 906 / 174 / 5,489 | Unavailable | 6.77 s | 1.932245 |
| Gemini 3.2 | 6 / 0 | 2 / 4 | 2,264 (1,951–2,942) | 906 / 3,493 / 10,259 | Unavailable | 14.66 s | 3.986347 |
| GPT 3.1 | 6 / 0 | 3 / 3 | 1,400 (1,268–1,594) | 985 / 3,219 / 4,204 | Unavailable | 11.59 s | 3.667183 |
| GPT 3.2 | 6 / 0 | 1 / 5 | 1,390 (1,250–1,502) | 985 / 3,266 / 4,251 | 989 | 12.88 s | 3.717834 |

New run totals were 12/12 operationally successful and normally completed, 0 truncated, 3/12 scorable and 9/12 unscorable. Overall median latency was 13.375 seconds. Total reported charges went from ₹5.599428 to ₹7.704181. The new totals were 1,891 input, 6,759 output and 14,510 gateway total tokens. GPT's 989 reported reasoning tokens are a breakdown and are not added to output or total. Gemini still has no explicit reasoning breakdown. Its reported total exceeds input plus output by 5,860 tokens, whose classification is unknown. The six Gemini length stops resolved at the higher cap in this run. This supports operational readiness for the tested setting. The small corpus supports no general accuracy or statistical improvement claim.

### Clarification and evaluation review

For the missing-percentage case, both English answers identified the missing disability percentage and offered conditional guidance without asking directly for the percentage. In Hindi, GPT explicitly requested the certified percentage. Gemini explained the threshold and the need to establish the missing fact. In Hinglish, GPT asked whether the certificate showed at least 40%. Gemini told the applicant to check the certificate. A Gemini heading about what the applicant should do was parsed as a clarification question even though it did not ask for an applicant fact. The GPT Hindi and Hinglish answers had explicit questions and still received UNCLEAR eligibility labels. Clarification detection and eligibility interpretation are separate checks.

The evaluator persisted five evidence-linked candidates, comprising three threshold errors, one false inclusion and one clarification failure. All remain provisional and pending, with zero confirmed. The Hinglish false inclusion cites a sentence saying the applicant is **not** eligible. The three threshold candidates also warrant review because the quoted passages describe either the applicant's stated 39% or a conditional 40% threshold. These are interpretation concerns, not verified model failures. No historical or new review state was changed. There were no scorable matched pairs. One model's scorable observations always had an unscorable counterpart.

### Product and regression checks

Chrome verified the saved run in Model Arena, Overview, Failure Explorer, Failure Heatmap, Model Comparison and Audit Reports with live inference disabled. The historical schema needed the existing audit-report migration before the report could be saved. Alembic upgrade and check completed. The report has 12 case studies, five candidate findings, five linked evidence excerpts and 16 PDF pages. The offline provider and export regression suite passed 26 tests and Ruff passed. The isolated historical server was stopped after verification.

- [Immutable PDF](phase32-artifacts/audit-report.pdf)
- [Observation CSV](phase32-artifacts/audit-report.csv)
- [Snapshot JSON](phase32-artifacts/audit-report.json)
- [Per-response before-and-after measurements](phase32-artifacts/response-comparison.csv)

Phase 3.2 live operational verification is complete for this single approved run. Independent review of the multilingual interpretations and improved scorable coverage remain open before using this cohort to compare model quality.
