# Architecture

Next.js serves the workspace and proxies approved API routes. FastAPI validates requests, authentication and ownership. PostgreSQL stores policies, evidence, frozen scenarios, experiment plans, responses, evaluation revisions, candidate findings and report snapshots.

The Arena and evaluation workers normally consume database-backed queues. The production demonstration uses paused worker entry points and a read-only viewer. No provider credentials are provisioned. The preview endpoint computes a plan without dispatch or persistence.

The policy engine evaluates documented eligibility rules against synthetic profiles. Deterministic and semantic-assisted evaluation revisions remain separate. Reports reference stored research populations and retain immutable snapshots. PDF, CSV and JSON downloads are generated on demand.

The portable demo export retains research record identifiers and relationships. User references are pseudonymized and replaced with a newly provisioned viewer account and disabled placeholders where needed. Original credentials are never exported. The source schema is recorded in the export manifest. The permanent research database is outside the deployment trust boundary.
