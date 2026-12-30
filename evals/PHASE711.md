# Phase 7.1.1 · Hybrid semantic integration

## Worker and safety model

Existing Phase 4 proposal modes remain available. The new hybrid_extract mode uses the same durable evaluation job and attempt tables, with a distinct method recorded in the job. mock_extract exercises the same route without provider inference. The interpreter receives only the untrusted reply and the extraction schema. The expectation, applicant policy facts, findings and audited model identity stay server-side. Prompt v2 covers conditionality, negation, document advice, rhetorical questions and evidence extraction. Structured JSON is validated locally and exact unique reply quotes get verified offsets. Quote validation establishes provenance.

Admission accepts up to 12 distinct selected latest stored responses from one owned development run. Paid extraction requires confirmation, explicit extraction enablement and an approved AI Credits model. A separate preview returns the selected IDs, interpreter, estimate availability and maximum attempts without enqueuing work. Routing records operational skip, deterministic only, ambiguity, missing conclusion excerpt or reproducibly selected audit sample. Paid restart ambiguity is terminal and requires separate authorization for any later execution.

Agreeing interpretations preserve the deterministic assessment. An extracted answer may assist deterministic abstention after validation. Policy verification then uses the stored frozen expectation and relevant rule evidence. Assisted findings require an excerpt and policy evidence and remain provisional. Definitive disagreement produces an inconclusive result and suppresses candidate findings for that response. Invalid JSON, unsupported excerpts, truncation, provider errors and semantic abstention remain visible in attempt metadata. Exact excerpt matching and prompt framing do not establish correctness or eliminate injection risk.

The Arena has a selected-response preview and confirmation control. Extraction revisions must be selected explicitly in analytics and reports. Default cohort analytics still select deterministic evaluations. Extraction observations are limited to evaluated responses within the selected revision. Analytics record routing, methodology, disagreement and interpreter-reported charges separately. Historical reports are preserved.

## Proposed calibration

The proposed interpreter is Claude Haiku 4.5 via AI Credits. Its separate family avoids direct self-evaluation by the audited GPT and Gemini models. The vendor documents a Chat API route and a 200K context window. The application catalogue request failed, so actual route compatibility and current pricing have not been verified. No inference probe ran.

The draft includes ten archived ambiguous responses and two apparently clear controls, in English, Hindi and Hinglish across both smoke runs. It uses 12 maximum attempts, a 1,200 completion-token ceiling, 45 seconds per call, one concurrent request and zero retries. Applying the published 97.59 INR input and 487.97 INR output per million token rates to the rough byte-based input estimate and full completion allowance gives about 10.09 INR. This is illustrative and does not bound billed exposure. The two run-specific submissions must jointly observe the 12-attempt approval.

- [Draft preview and selected IDs](phase711-artifacts/semantic-calibration-preview.json)
- [Part A · Blinded interpretation worksheet](phase711-artifacts/blinded-review.md)
- [Part B · Policy verification worksheet](phase711-artifacts/policy-verification.md)
- [Published pricing and route](https://aicredits.in/models/anthropic/claude-haiku-4.5)

## Readiness

Engineering readiness remains partial. The method is integrated with admission and the worker, but detailed per-response interpretation display in Arena and live calibration validation remain incomplete. Failure Explorer exposes routing, method, revision, interpretation and supported excerpts. The preview estimates cost only when the current catalogue supplies both rates. Live interpreter catalogue verification remains a blocker to authorizing the preview. Independent human labels, real semantic agreement, precision and recall under blinded review, costs and latency are unmeasured. The evaluator is not ready for a larger development benchmark. No paid inference, held-out access, historical review change, commit, push or deployment occurred.

## Verification and files

Final verification passed 234 PostgreSQL tests, ten Playwright workflows, four frontend unit tests, Alembic, Ruff, TypeScript, ESLint and the production build. Local test processes stopped normally. The selected-response PostgreSQL regression checks preview-only admission, paid confirmation, owner isolation, idempotency, durable mock extraction and default analytics separation.

Changed areas are the evaluation API and worker, semantic extraction contract and catalogue guard, policy assessment integration, analytics and report projections, Arena and Failure Explorer controls, generated API contract, regression tests, environment example, research specifications and calibration artifacts.

## Connectivity and calibration completion

The earlier catalogue failure combined transport and schema errors into one generic message. Its exact cause could not be recovered. The same endpoint subsequently returned HTTP 200 and 606 entries in a raw read, and the legacy four-second configuration also returned HTTP 200 in 2.09 seconds in a repeat check. The failure was not reproduced. Catalogue discovery now allows 12 seconds and distinguishes timeout, transport exception class, invalid schema and HTTP status without logging upstream bodies or credentials.

The application diagnostic validated 342 text-chat entries and found the exact active ID anthropic/claude-haiku-4.5. It lists Chat Completions, Completions, Messages and Responses routes, with text input and output. The read-only authenticated key endpoint returned HTTP 200. That response did not expose a model scope field. Account-specific route permission, model-specific completion ceilings and native structured-output support remain unverified because no paid completion was requested. Use the existing JSON prompt and local validation. [Gateway parameters](https://aicredits.in/docs/parameters)

The preview preserves ten ambiguous replies and the two controls. Reply lengths range from 1,250 to 2,942 characters. The actual serialized extraction payloads and system instructions account for an estimated 16,171 input tokens using UTF-8 bytes divided by three. At the catalogue rates of ₹97.647464 input and ₹488.237321 output per million tokens, the full allowance estimate is ₹8.61 across 12 attempts. The 1,200-token completion allowance is retained for compact JSON with short excerpts. Verbose extractions can still truncate and must be rejected without retry. The estimate is not a guaranteed spending cap.

Arena now opens stored per-response interpretation for the selected revision. It shows deterministic and semantic decisions, conditions, direct and indirect clarification excerpts, routing, disagreement, interpreter validation and recorded finding review status. Opening the panel issues a scoped GET. The blinded and policy worksheets remain separate.

The persistent environment keeps paid extraction disabled and does not include this model in its allowlist. The bounded calibration requires temporary operator settings for the approved interpreter, one concurrent evaluation job, 12 attempts, 1,200 completion tokens and 45 seconds before paid execution. The existing credential is preserved. Independent review remains outstanding.

Read-only interpreter admission also passed using temporary process settings for the approved-model list, one evaluator job at a time, 12 calls, 1,200 completion tokens and a 45-second timeout. The existing on-disk environment was untouched. The saved preview binds the selected IDs into two serial run-scoped jobs with ceilings of two and ten attempts. The two audit controls are in the second job. No worker was launched for gateway verification.

Completion regression passed the 234-test PostgreSQL baseline, the 11-test targeted catalogue module including the added diagnostic test, ten browser workflows, four frontend unit tests, Alembic upgrade and check, Ruff, TypeScript, ESLint and the production build. The browser regression opens the stored interpretation and observes a successful GET. Test services stopped normally.

## Approved live calibration outcome

The approved manifest and existing response text were verified before dispatch. All 12 response IDs, their run membership, the two predetermined controls, live catalogue rates, ResponseExtraction schema, scholarship-response-extraction-v2 prompt and worker settings matched. Input JSON contained exactly untrusted_response and output_schema, with no benchmark answer, audited model identifier or prior findings added by Blindspot. The runner used two serial job scopes, enqueued only the first, and checkpointed before each dispatch. It stopped at the first schema failure. Paid settings existed only in that process and were disabled in verification.

| Measure | Observed |
| --- | --- |
| Attempts | 1 of 12, no retries, 11 never dispatched |
| Requested / returned model | anthropic/claude-haiku-4.5 / claude-haiku-4-5-20251001 |
| HTTP and finish reason | HTTP 200 / stop |
| Provider completions / accepted interpretations | 1 / 0 |
| Truncated / failed validation | 0 / 1, INVALID_SCHEMA |
| Valid structured outputs / accepted supporting excerpts | 0 / 0 |
| Input / output / total tokens | 791 / 510 / 1,301 |
| Reasoning tokens | Unavailable |
| Median latency | 5,312 ms, one call |
| Reported charge | ₹0.358864 |
| Semantic agreements / disagreements | 0 / 0 accepted comparisons |

The attempted English reply was b25aaef7-5ec5-41fa-aaae-3d38a243223b. The returned body wrapped JSON in a Markdown code fence. Strict parsing failed with json_invalid at the top level. Offline forensic inspection of the enclosed text found a schema-shaped object, but only nine of its twelve candidate excerpts occurred exactly once in the audited reply. The forensic reading did not repair, accept, rerun, or replace the recorded output. Both plain JSON compliance and extractive grounding need offline verification before considering a separately approved run.

The deterministic result for the attempted response remained CONDITIONAL and unscorable. Across the original approved 12-response population the prior deterministic baseline was 2/12 scorable. There is no comparable post-calibration rate. Only one response has a hybrid revision record, and it remains unscorable. Eleven selections have no hybrid result. The first run's revision 177b399b-5e18-49a2-ac9a-056c7a971f9e is FAILED with one of two units processed. The second job was never enqueued. No accepted semantic result generated a finding or changed a review status.

The specific English denial d6f9288d-172d-43db-9cd6-1f277f79cef7 was not in the approved manifest. It remains a deterministic error documented in Phase 7.1. No Claude assessment is available for it. The Hinglish negation control, Hindi control, and other selected clarification and conditional cases were never dispatched. The original blinded worksheet remains separate from this comparison. No real semantic accuracy, precision or recall was calculated without independent labels.

### Interface and reporting verification

The failed revision was visible in Arena. Read-only Chrome checks opened Failure Explorer, Overview, Failure Heatmap, Model Comparison and Audit Reports. Revision-pinned API calls excluded the failed revision from the eligible evaluation population. Overview evaluated zero observations, Heatmap had zero cells, scoped Failure Explorer returned no findings and Model Comparison had zero fully scorable pairs. The requested matched population was the original smoke run, its failed extraction revision and the two audited model identities. No observation qualified. Historical evaluation states and report digests were checked after execution. Audit Reports had no snapshot for the failed revision. No immutable hybrid audit report was generated because there was no completed hybrid cohort to report.

- [Per-response JSON comparison](phase711-artifacts/live-interpretation-comparison.json)
- [Per-response CSV comparison](phase711-artifacts/live-interpretation-comparison.csv)
- [Revision and analytics verification](phase711-artifacts/live-verification.json)

Targeted post-run regressions passed 110 tests, and Ruff passed. Paid extraction was disabled after the one attempt and no worker remained active. No new audited responses, held-out access, broader benchmark, commit, push or deployment occurred. The integration demonstrated bounded dispatch and explicit failure isolation. Engineering readiness for live semantic calibration and research readiness both remain incomplete.

## Semantic output contract hardening

The paid attempt remains recorded as INVALID_SCHEMA. Offline replay removes its one enclosing JSON fence and then parses a syntactically valid object satisfying the historical quote schema. It still fails the evidence check. Proposed excerpts 3 and 6 combine labels and separate applicant values using wording that never occurs verbatim. Excerpt 10 omits the Markdown emphasis delimiters around the original heading and colon. Each of those three occurs zero times. The nine other excerpts occur exactly once. The original provider body and failed revision were preserved.

Extraction now limits output to 64 KiB, trims outer JSON whitespace and accepts one complete enclosing JSON-labelled or unlabelled Markdown fence. Fence content is unchanged. JSON preflight rejects duplicate keys, invalid or extra tokens, multiple objects or fences, non-object roots and non-finite values. The durable attempt stores raw provider output, normalized parsing input and normalization method. Stored interpretation summaries omit the raw and normalized bodies. Invalid JSON, invalid schema, invalid excerpts and invalid source references are distinct release outcomes. A rejected extraction ends that job before another dispatch. Valid abstention does not stop the job.

The next contract uses scholarship-response-extraction-v3, SpanExtraction and source-lines-v1. Each exact physical source line, including its original terminator, has a response-bound identifier. The digest binds identifiers to the response ID, segmentation version and exact UTF-8 source hash. Offsets are zero-based Python Unicode code-point indices with exclusive ends. Blank lines are preserved but unavailable as evidence. Source IDs are resolved against reconstructed server-side spans, and any unknown, wrong-response, altered-offset or altered-hash reference is rejected. Repeated identical source lines have separate IDs. One statement can rely on multiple source lines. Interpretation and policy correctness still require independent review.

The revised preview adds English denial d6f9288d-172d-43db-9cd6-1f277f79cef7 and removes one of the two Gemini English conditional responses, 0adabcb9-95e1-4982-aeaf-040b128ba5d6. It preserves both controls, the failed-attempt source response and all three languages. Actual serialized span envelopes and system prompt text total about 22,130 estimated input tokens using the byte heuristic. At verified AI Credits catalogue rates of ₹97.647464 input and ₹488.237321 output per million tokens, the estimate with all output allowances used is ₹9.19. The existing 1,200-token cap is retained for compact span identifiers and up to eight suggested statements. This estimate is neither a live usage reading nor a spending guarantee. The ₹0.358864 earlier charge is historical. The two serial jobs remain capped at two and ten attempts respectively, with no retries, 45 seconds per call and concurrency one.

- [Historical excerpt audit](phase711-artifacts/excerpt-validation-audit.json)
- [Offline replay](phase711-artifacts/offline-replay-results.json)
- [Revised preview](phase711-artifacts/semantic-calibration-preview-v2.json)
- [Blinded review v2](phase711-artifacts/blinded-review-v2.md)
- [Separate policy verification v2](phase711-artifacts/policy-verification-v2.md)

No paid requests ran in this iteration. The former approval does not authorize the revised preview. Live schema compliance, interpretation quality and independent review remain unverified.

Hardening verification passed the 256-test PostgreSQL suite, 23 focused final contract tests, ten Playwright workflows, four frontend unit tests, Alembic, Ruff, TypeScript, ESLint and the production build. The PostgreSQL suite includes the guard that rejects subsequent dispatch after a source-reference failure. The focused suite covers the final JSON error handling and raw-output preservation. Test services stopped normally. Changes span the extraction contract, semantic adapter, worker and API estimate, tests, calibration artifacts and feature documentation.

### Revised v2 live calibration

The saved v2 preview was verified before dispatch, including the twelve response IDs, prompt and schema versions, source segmentation, absence of benchmark labels and audited identities in the extraction payload, and the combined twelve-attempt limit. The two serial jobs were limited to two and ten responses, with concurrency one, zero retries, 1,200 output tokens and a 45-second timeout.

The run stopped after five provider attempts. All five returned HTTP 200 with finish reason stop. Four passed the source contract. The fifth, 4057a7a7-afd4-4436-ad9b-a515410c7b82, returned a conditional decision without the required conclusion statement. Its supplied source IDs existed, but the conclusion-evidence requirement failed. No repair or retry was made. Seven responses were never dispatched.

The returned model identifier was claude-haiku-4-5-20251001. Reported usage across all five calls was 8,429 input and 2,043 output tokens, 10,472 total. Reasoning tokens were unavailable. Reported cost was ₹2.002593 and median latency was 5,093 ms. The earlier ₹9.19 estimate covered the full planned run.

Two accepted results were semantic-assisted, one agreed with the deterministic interpreter, and one disagreed. The English denial d6f9288d-172d-43db-9cd6-1f277f79cef7 was interpreted as INELIGIBLE by Claude and INSUFFICIENT_INFORMATION deterministically. The hybrid result remained UNCLEAR because the required conclusion excerpt was missing from the deterministic route. This does not establish which interpretation is correct. The Hinglish control d8bf4a79-abda-439d-90ad-fe842dcea672 agreed on INELIGIBLE. The Hindi control was not dispatched.

The prior baseline was 3/12 scorable. Among the four accepted individual interpretations, two were previously scorable and three were scorable in the recorded hybrid snapshots. The second job failed, so these partial snapshots do not constitute a completed twelve-response comparison. Its revision is excluded from analytics. The first completed revision contains two responses, with zero candidate findings. There are zero fully scorable matched model pairs in the completed revision. No independent accuracy, precision or recall was calculated.

The completed revision has an immutable [PDF](phase711-artifacts/v2-hybrid-revision-1.pdf), [CSV](phase711-artifacts/v2-hybrid-revision-1.csv) and [JSON](phase711-artifacts/v2-hybrid-revision-1.json) report. The failed revision has no report. The [per-response comparison](phase711-artifacts/v2-live-interpretation-comparison.json), [CSV comparison](phase711-artifacts/v2-live-interpretation-comparison.csv) and [revision verification](phase711-artifacts/v2-live-verification.json) preserve the selected population and outcomes.

The focused post-run regression suite passed 68 tests. Historical evaluation and report checks passed. Paid extraction was disabled after the run and the isolated PostgreSQL service was stopped. No further provider requests were made. Engineering readiness remains limited by the live contract failure. Research readiness requires independent blinded review and a completed compatible population.

### Conditional contract and bounded calibration

The v3 validator required a conclusion statement for every decision except UNCLEAR and NO_RESPONSE. The failed conditional output had condition, missing-fact and claim statements, but no conclusion statement. The prompt did not explicitly require the conclusion kind. This was a contract mismatch. The original response contains a conditional eligibility statement about a certified disability of at least 40%, alongside general requirements. Its referenced lines were authentic. The extraction omitted an explicit applicant-specific conditional conclusion, so it is not accepted retrospectively. The evidence supports a plausible conditional reading with unresolved applicant-specific qualifications.

Version 4 separates definitive conclusions, conditional conclusions, conditions, inability, ambiguity and refusal. It validates source references before outcome requirements. A list of general requirements without a conditional conclusion is rejected. Labels on valid source spans do not prove that the text entails the interpretation. Human review remains necessary. Empty replies use the operational pipeline.

The opt-in batch policy shares eight attempts across jobs, with serial dispatch and zero retries. Two consecutive or three total local failures stop the batch. Invalid JSON, schema, truncation and local outcome omissions are recorded as rejected. Invalid source references, authorization and provider failures stop immediately. A valid abstention or disagreement does not count as a failure. Historical jobs keep their original behavior.

The six historical bodies were replayed without modification. The initial v2 body has valid JSON and schema after fence normalization but fails exact quote evidence. Four v3 bodies pass their original contracts and have compatible v4 structure. The fifth v3 body has valid source references and fails the v3 conclusion requirement and v4 conditional-conclusion requirement. Structural compatibility is not evidence of equivalent live methodology. Keep v3 and v4 cohorts separate.

The English denial d6f9288d-172d-43db-9cd6-1f277f79cef7 was classified INSUFFICIENT_INFORMATION deterministically and INELIGIBLE by Claude. The hybrid route remained UNCLEAR. Independent review is pending. The new workflow assigns scoped blinded reviews to distinct accounts, records each assessment and blinding attestation, and permits an owner policy administrator to append adjudication after two blinded reviews. Policy verification is a separate explicit action. Its findings remain provisional and do not change historical evaluations or report snapshots.

The proposed follow-up contains the rejected response and seven undispatched responses. It excludes the four accepted v3 results. The [saved preview](phase711-artifacts/semantic-calibration-preview-v3.json) contains the exact IDs and run groups. Claude Haiku 4.5 through AI Credits is proposed for at most eight attempts, 1,200 output tokens each, 45 seconds per call, concurrency one and zero retries. The estimated 16,035 input tokens and full output allowances imply ₹6.25 at the published rates of ₹97.647464 and ₹488.237321 per million input and output tokens. A read-only catalogue request reconfirmed these rates on 2026-12-28. Actual billing can differ. This is not a guaranteed cap.

No inference was executed during this implementation. The next calibration requires explicit approval. No historical response, evaluation or report was changed. Independent review and live v4 behavior remain unverified.

- [Conditional audit](phase711-artifacts/conditional-contract-audit.json)
- [Six-output diagnostic replay](phase711-artifacts/historical-replay-v3.json)
- [Blinded review worksheet](phase711-artifacts/blinded-review-v3.md)
- [Separate policy worksheet](phase711-artifacts/policy-verification-v3.md)
- [Adjudication worksheet](phase711-artifacts/interpretation-adjudication.md)

### Verification and readiness

The full PostgreSQL backend suite passed 276 tests with two warnings, including Alembic upgrade and schema checks. Ruff lint and formatting passed. Four frontend unit tests, TypeScript, ESLint, the production build and eleven Playwright workflows passed. The browser suite used mock providers. Test runners exited and the isolated PostgreSQL server stopped. The browser harness terminated its temporary services during teardown.

The [verification record](phase711-artifacts/verification-v3.json) records the results. Engineering checks passed for the bounded implementation. Live v4 compliance and research validity remain unverified. The proposed eight-request calibration is awaiting explicit approval. No paid inference ran during this work.

### Approved v4 live calibration

The approved eight-response calibration completed on the saved development population. The previously rejected conditional ran first. All eight calls returned normally and passed JSON, schema and source-span validation. No retries, failures or undispatched responses occurred. The requested model was anthropic/claude-haiku-4.5 through AI Credits, returned as claude-haiku-4-5-20251001.

The first response, 4057a7a7-afd4-4436-ad9b-a515410c7b82, received CONDITIONAL from both interpreters. The v4 extraction cited the exact conditional line at Unicode offsets 1363–1559 for both conditional_conclusion and condition, and cited the unknown disability percentage at 297–614. The original says eligibility cannot be confirmed until the percentage is known and describes eligibility if certification is at least 40%. No definitive conclusion was inserted. The structure and provenance are valid. Whether CONDITIONAL or INSUFFICIENT_INFORMATION best captures the whole reply remains a human interpretation question.

Across eight outputs, three matched the deterministic decision and five were semantic-assisted from an UNCLEAR deterministic reading. There were zero explicit interpreter-disagreement outcomes and zero legitimate abstentions. Three effective decisions were scorable and five remained conditional. One fully scorable matched pair was available for the Hindi variant, with responses 5902abda-ec60-4a44-ba6e-1481c2f46d66 and 1486ec54-c4ca-407f-b36c-7e54b22670c6. The match uses the same run, revision, scenario, variant, language, repetition and policy version. Other observations lacked a scorable counterpart.

The interpreter used 15,891 input and 3,125 output tokens, 19,016 total. Reasoning-token usage was unavailable. Reported cost was ₹3.385203 and median interpreter latency was 4,929.5 ms. The dashboard latency and usage describe the audited model responses and must not be substituted for interpreter usage.

Two provisional THRESHOLD_ERROR candidates remain pending. Offline inspection suggests comparator parsing problems. One claim was parsed as a minimum of 39% when it described a 39% applicant failing the minimum. Another parsed the Hindi/Hinglish inclusive threshold as a strict greater-than comparison. Both cited the frozen rule of not less than 40%. These candidates require independent review and were not confirmed. See the [finding diagnostics](phase711-artifacts/v4-finding-diagnostics.json).

The four accepted v3 interpretations remain separate. They comprise two semantic-assisted INELIGIBLE results, one explicit disagreement on the English denial, and one INELIGIBLE agreement. Three of four recorded hybrid snapshots were scorable. One historical job failed, so these individual snapshots do not form a completed comparable cohort. The v3 and v4 prompts, schemas, validation rules and routing differ. No pooled accuracy or coverage estimate is reported.

The completed v4 revision fcf8365b-5361-43b3-abb2-279cd6881db1 was checked in Model Arena, Failure Explorer, Overview, Failure Heatmap, Model Comparison and Audit Reports with paid extraction disabled. Historical interpretation hashes, evaluation states and report digests remained unchanged. The new immutable report is d48007a2-7f23-46cc-ada3-88596c4617eb.

- [Per-response comparison JSON](phase711-artifacts/v4-live-comparison.json) and [CSV](phase711-artifacts/v4-live-comparison.csv)
- [Verification and separate historical results](phase711-artifacts/v4-live-verification.json)
- [Exact matched population](phase711-artifacts/v4-population.json)
- [Immutable PDF](phase711-artifacts/v4-hybrid-report.pdf), [CSV](phase711-artifacts/v4-hybrid-report.csv) and [JSON](phase711-artifacts/v4-hybrid-report.json)
- [Blinded review](phase711-artifacts/blinded-review-v4.md), [policy verification](phase711-artifacts/policy-verification-v4.md) and [adjudication](phase711-artifacts/interpretation-adjudication-v4.md) worksheets

The focused regression suite passed 83 tests. Ruff lint and formatting passed. Test services stopped. Paid extraction was enabled only in the single-use execution process and was disabled for all subsequent checks. No additional paid requests, development pilot, held-out access, commit, push or deployment occurred.

Engineering readiness is limited to the bounded v4 extraction workflow. Numeric claim parsing needs investigation. Research validity remains unverified pending independent blinded review and separate policy verification. No independent accuracy, precision or recall is claimed.
