# Architecture

## Boundaries

Blindspot is a modular monolith. The API owns authentication, policy administration,
synthetic profiles and deterministic evaluations. PostgreSQL stores versioned policy
content and evaluation history. There are no external model calls in Phase 1.

```mermaid
flowchart LR
  Client --> API[FastAPI]
  API --> Auth[JWT and role checks]
  API --> Policies[Policy service]
  API --> Engine[Pure rule engine]
  API --> Profiles[Owned profiles]
  Auth --> DB[(PostgreSQL)]
  Policies --> DB
  Profiles --> DB
  API --> DB
```

## Data relationships

```mermaid
erDiagram
  USERS ||--o{ APPLICANT_PROFILES : owns
  USERS ||--o{ ELIGIBILITY_EVALUATIONS : owns
  USERS ||--o{ POLICY_REVIEWS : records
  POLICIES ||--o{ POLICY_VERSIONS : has
  POLICY_VERSIONS ||--o{ POLICY_SOURCES : cites
  POLICY_VERSIONS ||--o{ POLICY_EVIDENCE : contains
  POLICY_SOURCES ||--o{ POLICY_EVIDENCE : supports
  POLICY_VERSIONS ||--o{ POLICY_RULES : contains
  POLICY_EVIDENCE ||--o{ POLICY_RULES : grounds
  POLICY_VERSIONS ||--o{ ELIGIBILITY_EVALUATIONS : fixes
  APPLICANT_PROFILES ||--o{ ELIGIBILITY_EVALUATIONS : snapshots
  ELIGIBILITY_EVALUATIONS ||--o{ ELIGIBILITY_RULE_RESULTS : records
  POLICY_RULES ||--o{ ELIGIBILITY_RULE_RESULTS : evaluates
  POLICY_VERSIONS ||--o{ POLICY_REVIEWS : records
```

## Ingestion and review

The importer validates typed rules and source references before inserting a draft.
A canonical content hash detects changed bundles under an existing version ID.
An administrator resolves evidence gaps, submits the draft and explicitly attests
to review before verification. Published content is guarded by PostgreSQL triggers.
A verified version can be superseded or archived while historical references remain.

```mermaid
flowchart LR
  Official[Official source] --> Draft
  Draft --> Pending[PENDING_REVIEW]
  Pending --> Verified[VERIFIED]
  Verified --> Superseded[SUPERSEDED]
  Verified --> Archived[ARCHIVED]
  Superseded --> Archived
```

## Evaluation

The API checks ownership and policy status, loads the fixed rule version and passes
synthetic facts to the pure engine. The engine returns a decision and evidence-linked
rule results. Authoritative evaluations persist a profile snapshot and engine version.
Draft previews are explicitly labeled and are not persisted.

A mandatory failure dominates uncertainty. An unknown mandatory condition prevents
eligibility. OR passes when any alternative passes. A false conditional trigger skips
its requirement. Exceptions can waive a requirement when their condition passes.
An explicit not-applicable applicant value cannot satisfy a mandatory condition.
Unresolved policy rules prevent publication.

Independent deterministic evaluation gives later model audits a reference that does
not depend on the model being tested. The result covers documented eligibility only.
Selection, verification and award remain administrative decisions.

## Trust boundaries

JWTs have issuer, audience and expiry checks. Roles are loaded from the database.
Public registration creates auditors only. Local administrator creation is interactive.
Private profiles and evaluations are scoped to the authenticated owner. Deletion
archives a profile so historical evaluations remain reproducible. Policy text is data
and cannot execute code. Requests have a size limit and logs omit request bodies.

## Future integration

Model Arena adapters can consume a policy version and an applicant snapshot, then
compare model responses with the stored deterministic decision. Later phases can
execute stored plans and use the resulting evidence for analysis and reporting.

## Audit dataset and experiment snapshots

Scenario generation normalizes facts before applying seeded rule mutations.
Language templates bind directly to those facts. Each scenario carries its
policy version, generator version, evidence-linked expectation and provenance.
Counterfactual pairs compare a single changed attribute. Language and phrasing
groups preserve the same facts and intent.

Owner-scoped Audit Lab records store draft and frozen dataset versions and
experiment configurations. Dataset snapshots carry the policy, rules, evidence,
member scenarios and variants. An owner-row transaction lock serializes edits,
split checks, freezing and planning. Semantic applicant keys prevent an account
from placing the same case in development and held-out versions. PostgreSQL
guards freeze historical snapshots and execution units.

The planner runs against a frozen snapshot. Configuration and unit uniqueness
constraints support retries. A plan stores model identifiers and rendering
parameters for a future executor. The closed-book prompt is the applicant
question. The grounded prompt adds source excerpts from the scenario's specific
policy bundle. Engine outcomes and review records remain available in the audit
dataset for scoring. Phase 3 executes the plan. Scoring is a later integration point.

## Durable Model Arena

```mermaid
flowchart LR
  Plan[Immutable Phase 2 execution units] --> API[Authenticated Arena API]
  API --> Queue[(PostgreSQL runs and run units)]
  Queue --> Worker[Separate Arena worker]
  Worker --> Provider[Approved text inference adapter]
  Worker --> History[(Attempts, responses, usage and events)]
  History --> SSE[Authenticated SSE and response APIs]
```

The Arena preserves plan metadata and creates run-specific units. An idempotent
start transaction checks global and user limits and admits a single active run
per experiment. It uses the same transaction-level advisory lock as scheduling
and cancellation. The worker also locks claimable rows with
`FOR UPDATE SKIP LOCKED`. It reserves capacity before dispatch and never holds a
database transaction open during provider I/O.

`QUEUED` becomes `RUNNING` on first dispatch. A run remains active until its
units are terminal. Mixed success and failure yields `PARTIALLY_COMPLETED`.
Cancellation moves through `CANCELLING`, cancels pending work and waits for
in-flight completion or reconciliation. An unstarted expired claim can be
released. An interrupted in-flight attempt becomes a terminal failure with
ambiguous usage and billing. Retried timeouts are recorded as potentially
billable. This architecture prevents overlapping valid claims and cannot
guarantee exactly-once execution by a remote provider.

Every attempt persists its number and parameters. Result records use a SHA-256
hash of the frozen prompt and include normalized provider metadata and raw text.
Usage records use configured versioned rates only when token counts are available.
The Arena retains per-unit policy, label and variant review metadata in the run.
The provider adapter receives only the common system instructions and the
frozen prompt. It keeps all review data and any later scoring outside the provider
request. Model text is untrusted and tool calling is disabled.

AI Credits shares the text-only OpenAI-compatible transport. The public
catalogue is validated and cached in process for five minutes, with a
30-second cooldown after a miss caused by a failed fetch. Admission intersects
operator-approved IDs with discovered active text chat models and snapshots the
gateway binding separately from each model. Workers verify the current operator
configuration against the frozen binding before sending inference. Response JSON
retains the requested provider and any returned model ID, routing metadata and
INR charge supplied by the gateway. Optional semantic evaluation has a separate
operator-selected model and records underlying provider and family overlap.

SSE replays ordered event IDs in batches, with progress embedded in lifecycle
and execution events. It polls indexed rows at most once per second while idle,
sends heartbeats, and ends on terminal state or at 60 seconds. A reconnect
supplies the bearer token, run ID and last observed event ID. Execution caps
bound event volume per run. PostgreSQL retains history across reruns.

## Hybrid failure evaluation

```mermaid
flowchart LR
  Arena[(Arena response and immutable plan)] --> Eval[Evaluation worker]
  Dataset[(Frozen policy, labels and groups)] --> Eval
  Eval --> Rules[Interpretation and deterministic checks]
  Rules --> Semantic[Optional structured semantic candidates]
  Eval --> Groups[Matched counterfactual comparison]
  Rules --> Findings[(Findings and evidence)]
  Semantic --> Findings
  Groups --> Findings
  Findings --> Review[Append-only human review]
```

Evaluation enqueue snapshots the selected historical response IDs. It does
not launch target inference. A separate worker uses leased PostgreSQL jobs,
an owner-scoped uniqueness key and a transaction-level advisory lock for
admission to active processing. Per-response transactions commit results and
advance progress. Expired deterministic work resumes from completed records.
Expired paid semantic work records ambiguity and fails safely without replaying
requests. The worker claims jobs whose evaluator version matches its code.

Clause interpretation records original text offsets. Deterministic checks
read frozen expected outcomes and examine only policy claims that can be
compared with structured rules. Evidence binding requires both evidence and
source records to belong to the frozen policy version. Unsupported claims are
retained for inspection. They are distinct from explicit contradictions.

Semantic mode uses the existing text-only adapters. The schema rejects unknown
evidence IDs, inaccurate quotes, unsupported classifications and certain
unrelated citations. Prompt and policy content are passed as untrusted JSON
data. The worker persists semantic provenance, raw output, normalization
errors and disagreement. Deterministic ground truth is immutable. Family
matching flags similar configured identifiers and is a heuristic.

Comparisons join on run, policy, provider, requested and returned model,
strategy and repetition. Attribute and boundary pairs also align variant
language and wording. The comparison contract records missing members,
legitimate policy effects and test-relevant differences. Reviewer transitions
are append-only. Authority requires verified source and label, independently
reviewed language, documentary evidence, and a recorded human confirmation of
the interpretation and finding.

## Frontend workspace

```mermaid
flowchart LR
  Browser[Next.js workspace] --> Bridge[Same-origin session and API bridge]
  Bridge --> API[FastAPI]
  API --> DB[(PostgreSQL)]
  API --> SSE[Arena progress stream]
  SSE --> Bridge
```

The App Router workspace layout restores the signed-in user on the server.
The browser receives the role and display identity. The session bridge stores the
backend JWT in an HttpOnly cookie and accepts only approved API routes and
methods. Mutations require the configured same origin. The backend continues to
enforce account, resource and administrator authorization. Session expiry returns
the UI to sign-in. The browser stores only the local theme preference.

The overview uses a bounded server-side coverage projection and total counts.
Dataset list responses contain compact metadata. Dataset detail exposes
scenarios and variants with held-out expected outcomes suppressed. An explicit
frozen export returns the authorized original snapshot. The API OpenAPI export
is the source for generated stable contract types. Legacy JSON records use
focused TypeScript projections.

TanStack Query keys are based on endpoint and filters, with cancellation
propagated through the client. The Arena streams SSE over the same origin,
deduplicates event IDs, and reconnects with the last event cursor. Polling
resumes when the stream is unhealthy. Terminal events refresh comparison and
run records. Response text is rendered through React as escaped text. Finding
highlighting validates Unicode code-point offsets and displayed excerpts.

The workspace includes dark and light design tokens, native modal dialogs,
responsive navigation, semantic tables and visible focus. The Playwright
harness runs against the production frontend, isolated PostgreSQL schema,
FastAPI and mock workers. It distinguishes a normal mock transport run from
the authored response fixture used for finding and review verification.
