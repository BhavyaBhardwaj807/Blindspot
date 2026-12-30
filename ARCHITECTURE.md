# Blindspot architecture

The Next.js workspace proxies authenticated requests to FastAPI. PostgreSQL stores policy versions, evidence, frozen scenarios, experiment plans, responses, evaluation revisions and immutable report snapshots.

The Arena and evaluation workers consume database-backed queues in controlled research installations. The production demonstration uses paused workers, a read-only viewer and no provider credentials.

The policy engine evaluates documented rules against synthetic profiles. Deterministic and semantic-assisted revisions remain separate. PDF, CSV and JSON downloads are generated from stored report snapshots.

The portable demo export retains research identifiers and relationships. User references are pseudonymized. The restore process creates a new viewer account and disabled placeholders where necessary. The permanent research database remains outside the deployment trust boundary.

See [architecture](docs/ARCHITECTURE.md), [deployment](docs/DEPLOYMENT.md) and [security](docs/SECURITY.md).
