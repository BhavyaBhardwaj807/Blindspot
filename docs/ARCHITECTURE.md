# Architecture

Next.js serves the workspace and proxies approved API routes. FastAPI validates requests, authentication and ownership. PostgreSQL stores policies, evidence, frozen scenarios, experiment plans, responses, evaluation revisions, candidate findings and report snapshots.

The Arena and evaluation workers normally consume database-backed queues. The production demonstration uses paused worker entry points and a read-only viewer. No provider credentials are provisioned. The preview endpoint computes a plan without dispatch or persistence.

The policy engine evaluates documented eligibility rules against synthetic profiles. Deterministic and semantic-assisted evaluation revisions remain separate. Reports reference stored research populations and retain immutable snapshots. PDF, CSV and JSON downloads are generated on demand.

The portable demo export retains research record identifiers and relationships. User references are pseudonymized and replaced with a newly provisioned viewer account and disabled placeholders where needed. Original credentials are never exported. The source schema is recorded in the export manifest. The permanent research database is outside the deployment trust boundary.

## Processing stages

| Stage | Implementation | Stored output |
| --- | --- | --- |
| Policy ingestion | `backend/app/policies` hashes documents, extracts page text and records evidence | Versioned sources and page references |
| Eligibility | `backend/app/rules/engine.py` evaluates structured conditions with missing-fact handling | Rule decisions and evidence references |
| Scenario generation | `backend/app/audits` varies synthetic facts and language templates | Frozen prompts, profiles and configuration fingerprints |
| Execution | `backend/app/arena` queues bounded plans and calls approved provider adapters | Attempts, responses, model identities and available usage |
| Evaluation | `backend/app/evaluation` parses responses, validates semantic excerpts and compares with policy rules | Separate revisions, uncertainty and candidate findings |
| Review and reporting | `backend/app/analytics.py` and `backend/app/reports.py` scope populations and render snapshots | Review decisions and immutable report records |

The AI Credits gateway routes audited GPT and Gemini requests and selectively
requested Claude interpretation. Provider identity and gateway identity are
stored separately. Semantic interpretation receives response-bound spans and
an output contract, with expected labels and audited model identity excluded.
The policy comparator remains deterministic. Invalid excerpts, missing
evidence and disagreement can yield inconclusive results.

## Trust boundaries

The browser communicates with the Next.js server, which forwards authenticated
requests to the API. The API checks identity, role and ownership. Workers and
the API share the PostgreSQL job and research store. Provider credentials stay
on the server and external requests transmit synthetic prompts or selected
responses only when explicitly enabled. In demo mode the viewer route
allowlist denies writes and workers remain paused.

## Deployment and measurement

Frontend and backend images can run separately with a private PostgreSQL
service. The [deployment guide](DEPLOYMENT.md) describes the guarded demo
restore. [Local performance measurements](../evals/PHASE6_SCALE_TESTING.md)
cover up to 1,000 synthetic stored responses under the revised MVP target.
Large-scope timeouts and measurement limitations remain documented there.
The [final exploratory results](../evals/PHASE73.md#final-exploratory-results)
describe the research population and deferred independent review.
