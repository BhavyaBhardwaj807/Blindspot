# Blindspot — See what AI misses.

Blindspot is a policy-grounded evaluation workspace for scholarship guidance. Built for the **Break the Machine / Human-Centered AI** challenge, it helps researchers, public-service teams and AI developers investigate whether equivalent applicant circumstances receive consistent, evidence-supported advice in English, Hindi and Hinglish.

## Contents

- [Solution and features](#solution-and-features)
- [Technology and architecture](#technology-and-architecture)
- [Models and evaluation components](#models-and-evaluation-components)
- [Data and processing](#data-and-processing)
- [Security and responsible AI](#security-and-responsible-ai)
- [Results](#results)
- [Scale and applications](#scale-and-applications)
- [Setup and demo](#setup-and-demo)
- [Repository guide](#repository-guide)
- [Limitations and future work](#limitations-and-future-work)

## Solution and features

Incorrect eligibility advice can discourage a student from applying or send them through an unnecessary process. Language, unfamiliar forms and limited access to independent advice can make such errors harder to detect. Blindspot tests guidance against documented rules using synthetic applicants, matched language variants and controlled changes to applicant facts.

The Overview summarizes scoped metrics. Policy Library exposes versions and source evidence. The deterministic eligibility engine evaluates structured conditions. Scenario generation creates synthetic profiles, multilingual variants and counterfactuals. Audit Lab previews frozen experiments with limits. Model Arena preserves responses and execution metadata. Hybrid evaluation combines deterministic checks with selective semantic interpretation and evidence validation. Failure Explorer highlights source-linked candidate findings, while the Heatmap and Model Comparison expose population differences. Human review tools support adjudication, and immutable PDF, CSV and JSON reports preserve evaluation revisions.

Unlike a general model leaderboard, the workflow connects a candidate problem to applicant facts and a specific policy version. Findings require independent review.

![Blindspot Overview showing research scope and metrics](docs/screenshots/overview.png)

![Blindspot Policy Library on a mobile viewport](docs/screenshots/mobile-policies.png)

```mermaid
flowchart LR
  A[Policy evidence] --> B[Structured rules]
  B --> C[Frozen synthetic scenarios]
  C --> D[Controlled model run]
  D --> E[Evidence-linked evaluation]
  E --> F[Review and reports]
```

## Technology and architecture

| Technology | Component | Purpose and selection |
| --- | --- | --- |
| Next.js, React, TypeScript | Frontend | Typed interactive workspace and server-side API proxy |
| FastAPI, Pydantic | API | Validated HTTP contracts and authorization |
| PostgreSQL, SQLAlchemy | Storage | Relational integrity, durable jobs and research history |
| Alembic | Migrations | Versioned schema changes |
| Signed JWT, HTTP-only cookies | Authentication | Expiring sessions with server-side access checks |
| Python workers | Arena and evaluation | Separate controlled execution from interactive requests |
| AI Credits and provider adapters | Inference | Gateway and underlying model identity kept separately |
| ReportLab, CSV, JSON | Reports | Portable snapshot exports |
| pytest, Ruff, TypeScript, ESLint, Playwright, GitHub Actions | Verification | Automated checks and isolated integration tests |
| Docker Compose | Packaging | Reproducible isolated demo services |

```mermaid
flowchart TD
  U[User] --> UI[Next.js workspace and proxy]
  UI --> API[FastAPI authentication and authorization]
  API --> PG[(PostgreSQL)]
  API --> ING[Policy ingestion]
  ING --> RULE[Eligibility engine]
  RULE --> SC[Scenario generation]
  SC --> PG
  API --> PLAN[Experiment orchestration]
  PLAN --> PG
  PG --> AW[Arena worker]
  AW --> GW[AI Credits gateway]
  GW --> M[Audited GPT and Gemini models]
  AW --> PG
  PG --> EW[Evaluation worker]
  EW --> DET[Deterministic comparison]
  EW --> SEM[Selective semantic interpreter]
  SEM --> EV[Evidence validation]
  DET --> EV
  EV --> PG
  API --> HR[Human review]
  HR --> PG
  PG --> AN[Analytics]
  PG --> REP[Report snapshots and exports]
  AN --> API
  REP --> API
```

Workers use persisted plans and revisions. The frozen demonstration keeps dispatch paused. See [architecture](docs/ARCHITECTURE.md) for boundaries and [feature specifications](specs/) for component contracts.

## Models and evaluation components

Blindspot uses pretrained models through APIs. No custom training or fine-tuning is implemented. Policy documents supply evidence and rules, not training data for model weights. The MVP can evaluate responses without training a model.

| Model or component | Role, input and output | Integration and limits |
| --- | --- | --- |
| Gemini 3.8 Flash · `google/gemini-3.8-flash` | Audited model, scenario prompt to guidance | AI Credits; gateway identity and returned ID recorded |
| GPT-6.1 Sol · `openai/gpt-6.1-sol` | Audited model, same scenario design to guidance | AI Credits; capabilities vary by model |
| Claude Haiku 4.5 · `anthropic/claude-haiku-4.5` | Semantic interpreter, blinded response to structured interpretation and excerpts | Selective AI Credits calls; can reject or disagree |
| Eligibility engine | Applicant facts and versioned rules to conditional decisions | Deterministic comparisons, including missing facts |
| Response evaluator | Stored response and draft labels to interpretations and candidate checks | Deterministic parsing has coverage limits |
| Evidence validator | Extracted excerpts and policy references to validation status | Exact source-span checks cannot establish semantic correctness |

Prompts encode applicant facts and a guidance question. Selective interpretation excludes expected labels and audited identities. Structured outputs and exact excerpts are checked before comparison with policy rules. Disagreement or insufficient evidence can lead to abstention. Human review remains necessary. See [research methodology](evals/METRIC_DEFINITIONS.md) and [final results](evals/PHASE73.md).

## Data and processing

The policy inventory includes the following draft editions. Source URLs are recorded only where verified in the inventory; archived copies require independent verification.

| Source | Organization | Edition | Type and purpose | Verification |
| --- | --- | --- | --- | --- |
| AICTE Saksham Degree and Diploma | AICTE | 2020–21 | Guidelines, disability and income rules | Page-matched drafts |
| AICTE Pragati Degree and Diploma | AICTE | 2020–21 | Guidelines, entry and family conditions | Page-matched drafts |
| [UGC Ishan Uday](https://scholarships.gov.in/public/schemeGuidelines/Guidelines_ISHAN%20UDAY_2324.pdf) | UGC | 2026–27 draft | Guidelines, regional and income conditions | Applicability pending |
| [UGC National Postgraduate](https://scholarships.gov.in/public/schemeGuidelines/Guidelines_NATIONAL_SCHOLARSHIP_FOR_POSTGRADUATE_STUDIES_UGC_2324.pdf) | UGC | 2026–27 draft | Guidelines, age and study conditions | Applicability pending |
| PM-USP CSSS and SSSJKL | Ministry of Education / AICTE | 2025–26 | Indexed policy material | Source review pending |

The linked UGC URLs are recorded in the source inventory. The draft edition assignments require independent confirmation. AICTE source copies were supplied locally, with no verified official URL recorded for these four drafts.

Collection and PDF ingestion record hashes for deduplication, extract page text and identify evidence. Structured rules and policy versions link to source pages. Synthetic profiles become language variants and single-change counterfactuals, then frozen datasets. Approved model execution stores responses and usage. Evaluation checks evidence, records candidate findings and produces immutable report snapshots.

Frozen configurations, versioned policies and evaluation revisions make comparisons reproducible. The 84 historical audited responses include the 60-response development pilot and 24 earlier responses. Generated scenarios and reserved or held-out datasets are not evidence of executed evaluations. Mock regression fixtures remain distinct from live research. Applicant profiles are synthetic and do not represent real applicants. See the [policy inventory](data/policies/SOURCE_INVENTORY.json) and [policy readiness](data/policies/POLICY_READINESS.md).

## Security and responsible AI

Authentication uses password protection and signed, expiring JWTs. The frontend proxy uses HTTP-only, same-site cookies. API authorization enforces ownership and roles, with workspace isolation, request validation, bounded login throttling and protected report downloads. Production requires secure cookies, explicit HTTPS origins and server-side secrets. Demo mode uses a separate sanitized database, denies writes and administrative actions, and disables provider dispatch. Restoration checks integrity and refuses populated targets.

Synthetic prompts and replies may be sent to external providers during explicitly enabled research runs. Keep keys and database credentials out of source control and client variables. Restrict access to research records and review exports for sensitive content before sharing. Retention and access depend on the operator and external provider terms.

Evidence grounding, explicit uncertainty, conservative abstention and separate evaluation revisions support responsible interpretation. Independent human validation is deferred for this prototype. All candidate findings remain provisional. See [security](docs/SECURITY.md) and [research limitations](evals/PHASE73.md).

## Results

The exploratory pilot recorded 60 successful responses across two audited models and three languages. Of 24 planned semantic requests, 17 were attempted, 14 yielded valid interpretations, three were rejected and seven remained undispatched. Ten report snapshots are preserved across the historical record.

| Metric | Deterministic | Hybrid |
| --- | ---: | ---: |
| Scorable responses | 31/60 | 28/60 |
| Correct among scorable draft labels | 28/31 | 27/28 |
| Candidate findings | 10 | 5 |
| False inclusion | 1/13 | 0/14 |
| False exclusion | 0/16 | 0/13 |
| Clarification failures | 1/3 | 0/2 |
| Fully scorable model pairs | 8/30 | 7/30 |
| Fully scorable language triplets | 3/20 | 2/20 |

Hybrid coverage decreased and the scorable populations differ. Correctness against draft labels lacks independent validation. Five candidates were suppressed after interpreter disagreement, which does not establish that those responses were correct. No candidate is independently confirmed. The [final research summary](evals/PHASE73.md#final-exploratory-results) describes a case and reported billing limitations.

## Scale and applications

PostgreSQL-backed jobs, bounded concurrency, retry safeguards, frozen plans and paginated analytics support controlled execution. Local Windows PostgreSQL 16 synthetic tests measured median Overview / Heatmap / matched comparison / 50-row drill-down / report preview at 1,000 responses of 452 / 439 / 404 / 426 / 665 ms. These are seven-call service measurements excluding HTTP and browser overhead. Drill-down p95 exceeded 500 ms. Larger 10,002 and 50,001 response workloads encountered timeouts. [Performance methodology](evals/PHASE6_SCALE_TESTING.md) describes the fixtures and limits.

Potential uses include authorized pre-deployment audits of welfare assistants, scholarship guidance validation, multilingual accessibility testing, policy-change regression and procurement research. Additional schemes, languages and independently validated benchmarks are future extensions. No government agency has deployed Blindspot.

## Setup and demo

Install Python 3.11 or 3.12, Node.js 22 and PostgreSQL 16. Clone the repository and install dependencies.

```powershell
git clone https://github.com/BhavyaBhardwaj807/Blindspot.git
Set-Location Blindspot
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
Set-Location frontend
npm ci
Set-Location ..
Copy-Item backend/.env.example backend/.env
```

Configure a separate local PostgreSQL database and a strong server-only JWT secret in `backend/.env`. Leave live inference disabled. For a new isolated demo, follow the [deployment guide](docs/DEPLOYMENT.md) to pin the separate database, run the guarded Alembic migration and restore the sanitized snapshot with a newly provisioned viewer. Never migrate or restore over historical research data.

For an already configured Windows research installation, run `./start.ps1` and `./status.ps1`, then open http://localhost:3000. The launcher verifies the pinned cluster and keeps workers paused. Run `./stop.ps1` to stop managed processes. The Windows launcher requires the configured local PostgreSQL and libpq paths. For isolated Docker setup, follow the [Compose instructions](docs/DEPLOYMENT.md). Cloud deployment is deferred.

Use operator-provided viewer credentials for the read-only demo. Explore Overview, Policy Library, Model Arena, Failure Explorer and existing reports. Previewing a plan does not dispatch requests. See the [demo guide](docs/DEMO_GUIDE.md).

For tests, configure a disposable PostgreSQL test database and the identity guards described in the [release workflow](.github/workflows/backend.yml) before running backend pytest, Ruff and Alembic checks. In `frontend`, run `npm test`, `npm run lint`, `npm run typecheck`, `npm run test:e2e` and `npm run build`. Browser checks require Playwright browsers.

## Repository guide

```text
backend/       FastAPI, workers, migrations and tests
frontend/      Next.js workspace and browser tests
data/          Policy inventory and structured drafts
deploy/        Production images and sanitized demo snapshot
docs/          Architecture, security and demo guides
evals/         Research methodology and verification summaries
specs/         Feature contracts
scripts/       Local and isolated verification utilities
```

| Hackathon requirement | Documentation |
| --- | --- |
| Solution overview and features | [Overview](#solution-and-features), [demo guide](docs/DEMO_GUIDE.md) |
| Stack and architecture | [Architecture](docs/ARCHITECTURE.md) |
| Gen AI models and components | [Models](#models-and-evaluation-components) |
| Data sources and processing | [Data](#data-and-processing), [inventory](data/policies/SOURCE_INVENTORY.json) |
| Security, privacy and responsible AI | [Security](docs/SECURITY.md), [limitations](evals/PHASE73.md) |
| Scalability and applications | [Scale](#scale-and-applications), [performance](evals/PHASE6_SCALE_TESTING.md) |

## Limitations and future work

Policy drafts and labels need independent verification. Synthetic profiles, small selected samples, incomplete scorable coverage, rejected semantic outputs and evaluator disagreement limit interpretation. There are no established population-level fairness conclusions or direct government chatbot audits. Future work includes independent policy and language review, broader authorized evaluations and measured scaling.

The [Phase 8.1.1 verification](evals/PHASE811.md) records 357 backend tests, five frontend unit tests and 11 browser tests, along with build and isolated Linux container checks. These are historical release checks.
