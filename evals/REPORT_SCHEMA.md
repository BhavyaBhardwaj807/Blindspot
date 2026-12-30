# Audit report schema

Version 1 stores an account-owned immutable JSON snapshot. The digest is SHA-256 over sorted-key UTF-8 JSON with the snapshot's own schema and metric versions. The saved payload contains scope, experiment name, frozen dataset fingerprint, policy snapshot, metric values, terminal response identifiers and states, evaluation revision IDs, finding references, effective review status, and evidence identifiers. Metadata adds the report ID, creation time, and digest.

The service captures the payload in a PostgreSQL repeatable-read transaction. Inserting a duplicate owner and digest returns the existing record. A database trigger rejects updates and deletes. Report creation accepts an experiment scope of at most 500 run units and 500 findings. Downloads render in memory and are restricted to the report owner. PDF provides a summary and evidence references, CSV exports terminal observation rows, and JSON preserves the full snapshot. CSV prefixes text fields that could be interpreted as formulas.

## Version 2

Version 2 adds selected policy evidence excerpts and operational charges and estimates to the stored snapshot. The PDF uses the snapshot's saved metric version and includes selected evidence excerpts and operational totals. CSV downloads accept an optional `section` parameter with `observations`, `evaluation`, `findings`, `evidence`, `metrics` and `operations`. Currency and pricing version are separate columns. Older snapshots may have no evidence or operational cost rows.

## Version 3

Version 3 includes the research classification, scoped comparison members, and response case studies. Each case links the frozen query and stored answer to its response, evaluation and finding IDs. Group-level findings can link to multiple scoped members. Policy excerpts and page references are resolved from the same snapshot. Held-out exports suppress original query and answer text, expected labels, finding details and comparison differences.

CSV adds comparisons and case_studies sections. Empty sections retain headers. Nested values use JSON within CSV cells. Report creation is capped at 500 units, 500 findings and 5,000 evidence records. Historical schema versions remain downloadable.
