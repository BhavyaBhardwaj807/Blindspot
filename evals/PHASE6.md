# Blindspot Phase 6 implementation report

## Delivered

- Account-scoped analytics use PostgreSQL aggregation over run units and one final attempt per unit. Draft development, mock and live observations can be selected separately. Rates expose sample counts and use null for unavailable values.
- Overview shows the live draft development cohort and a model comparison table. The Heatmap provides six matrices, rate and count controls, and paginated drill-down with links into Arena.
- Reports support preview and generation with bounded scopes, saved history, and PDF, CSV, and JSON downloads. Generation captures the population in a repeatable-read transaction. PostgreSQL enforces snapshot immutability. The same owner and digest share one report record.
- The analytics API provides overview, metrics, models, coverage, operations, counterfactuals, heatmap and response drill-down. Report routes cover preview, creation, listing, metadata, status and download.
- Migration `20261230_audit_reports` adds the report table, its owner index and uniqueness constraint, and the immutability trigger.

See [metric definitions](METRIC_DEFINITIONS.md) and [report schema](REPORT_SCHEMA.md).

## Example

The captured browser run uses synthetic mock responses from the evidence-review fixture. Its PDF shows three scorable responses, with two matching classifications, one false exclusion among three scorable eligible observations, and zero scorable ineligible observations. The report marks the two linked findings provisional. These counts describe the fixture only.

- [Sample PDF](phase6-artifacts/sample-report.pdf)
- [Heatmap screenshot](phase6-artifacts/heatmap.png)
- [Reports screenshot](phase6-artifacts/reports.png)

## Verification

The final PostgreSQL run passed 183 tests. Chrome passed all eight Playwright tests. All four frontend unit tests passed. Alembic upgrade and schema check, Ruff lint and formatting, TypeScript, ESLint, generated OpenAPI types, and the production Next.js build passed. The backend suite reported two existing dependency deprecation warnings.

The PostgreSQL integration test exercises account isolation, missing denominators, terminal response aggregation, report deduplication and all three download formats. The browser suite uses the authenticated frontend proxy for report downloads and heatmap drill-down. The PDF was rendered and visually checked. A separate rendering sample displayed a Devanagari title. No paid inference was used.

Aggregations use bounded API output and existing execution and evaluation indexes. Report creation caps stored observations and findings at 500 each. The browser and backend tests used small fixtures, so query-plan tuning and representative scale testing remain outstanding.

## Remaining acceptance work

- The scope UI exposes a subset of the analytics filters. Shared URL filters, review-status and authority filters, and matched-population options for model comparisons remain outstanding.
- The implemented rates cover eligibility, false inclusion and exclusion, coverage, retry, operational success and affected responses. Dedicated rates for clarification, unsupported certainty, omission, contradictions, hallucination and award misrepresentation still need their own applicability rules. Counterfactual summaries group persisted comparison status, while detailed consistency breakdowns and their dashboard views remain outstanding.
- The operational endpoint preserves reported INR charges, currency-specific estimates, usage and latency. Full operational visualizations and deeper attempt-level diagnostics remain outstanding.
- CSV exports observation rows. Dedicated evidence, finding, metrics and operations CSV collections remain outstanding. The PDF renders metric summaries, finding metadata and evidence identifiers. The full section set, report charts and multilingual evidence case studies remain outstanding.
- Snapshot authority and current effective review status are captured with finding references. The full append-only review history and source excerpt reproduction are not included in the export.
- The specification targets 40 new backend tests and eight new browser tests. This increment adds one PostgreSQL integration test covering several workflows and two browser tests, so both expansion targets remain outstanding.

## Local startup

Use the existing PostgreSQL and frontend setup described in [README](../README.md). Apply the new migration to the configured development database before starting the API.

```powershell
Set-Location D:\BlindSpot\backend
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second PowerShell window:

```powershell
Set-Location D:\BlindSpot\frontend
npm.cmd run dev -- --hostname 127.0.0.1 --port 3000
```

## Files

Backend analytics and report routes live in `backend/app/analytics.py` and `backend/app/reports.py`. The report model and migration are in `backend/app/db/models.py` and `backend/migrations/versions/20261230_audit_reports.py`. Frontend changes cover Overview, Heatmap, Reports, Arena, the authenticated proxy and generated OpenAPI types. Tests extend the existing PostgreSQL and browser suites. The analytics-dashboard, failure-heatmap and audit-reports specifications document the delivered behavior.


A Phase 6.1 increment adds matched comparison, additional deterministic metrics, finding and authority filters, separate CSV export types, and evidence excerpts in reports. See [the acceptance matrix](PHASE6_ACCEPTANCE.md) for outstanding requirements and [scale testing](PHASE6_SCALE_TESTING.md) for benchmark evidence.

## Phase 6.1 samples and matched validation

The independent matched fixture specified five scorable pairs and one truncated counterpart. PostgreSQL returned 5/5 and 4/5 for the two synthetic models and excluded one observation per model, with distinct exclusion reasons. The sample report recorded 2/3 eligibility accuracy, 1/3 false exclusion, no applicable clarification observations, and zero observed award misrepresentations among three applicable checks.

- [Sample report PDF](phase6-artifacts/sample-report.pdf)
- [Sample metric CSV](phase6-artifacts/sample-report.csv)
- [Sample report JSON](phase6-artifacts/sample-report.json)
- [Reports screenshot](phase6-artifacts/reports.png)
- [Heatmap screenshot](phase6-artifacts/heatmap.png)

## Revised MVP delivery

The continuation adds a shared scope to five research views, a Model Comparison page, persisted multilingual and counterfactual group details, and scenario-level PDF case studies from schema v3 snapshots. It also adds descriptive finding incidence, review coverage and authority metrics. The case-study sample contains English, Hindi and Hinglish queries, a false exclusion in Hindi, original stored answers and linked policy excerpts. All six PDF pages were visually inspected. JSON and CSV provide the saved structured values.

Changed areas include analytics and report query code, the isolated MVP benchmark, PostgreSQL and Playwright regression cases, the shared React scope and five workspace routes, the proxy allow-list and generated OpenAPI contract, and the related specifications and README.

The original numerical test targets remain outstanding. Seven backend cases and four browser workflows have been added relative to the pre-Phase 6 baseline recorded in the acceptance matrix. The revised suite emphasizes population and revision correctness, snapshot stability and export behavior.

The revised regression run passed 189 PostgreSQL backend tests, 10 Playwright browser workflows and four frontend unit tests. Alembic upgrade and check, Ruff lint and formatting, TypeScript, ESLint and the production build passed. The backend suite emitted two existing dependency deprecation warnings. The test and benchmark harnesses used disposable PostgreSQL schemas and synthetic mock execution. The integration case with AI Credits model identifiers used an HTTP transport fixture. Paid inference was unused.
