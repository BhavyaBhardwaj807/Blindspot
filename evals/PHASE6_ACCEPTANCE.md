# Phase 6 acceptance matrix

Statuses reflect behavior and verification. The Phase 6 baseline was 183 backend tests, eight browser tests and four frontend unit tests.

| Original requirement | Status at Phase 6.1 start | Source and prior verification | Gap and corrective action |
| --- | --- | --- | --- |
| Persisted, authorized analytics | COMPLETE | analytics.py and PostgreSQL owner-isolation test | Preserve owner scope and terminal-attempt deduplication. |
| Shared filters and drill-down | PARTIAL | Analytics Scope, Heatmap and Reports pages, browser cell test | Propagate scenario and finding filters and distinguish filtered findings from response denominators. |
| Eligibility and evaluation metrics | PARTIAL | analytics.py and METRIC_DEFINITIONS.md, zero-denominator integration check | Add metrics with explicit applicability and independently calculate fixture expectations. |
| Multilingual and counterfactual comparisons | PARTIAL | Persisted group outcomes and analytics counterfactual route | Expose comparison exclusions and completeness in the UI and exports. |
| Matched model comparisons | MISSING | Existing model totals are descriptive | Build explicit same-run matched cohorts and expose incomplete groups. |
| Operational reliability, usage and cost | PARTIAL | Operations route, basic integration check | Show usage and cost availability in the UI and report; test mixed coverage. |
| Versioned metric definitions and uncertainty | PARTIAL | METRIC_DEFINITIONS.md | Add definitions for new denominators and document dependence limitations. |
| Scope and provenance separation | PARTIAL | Live/mock, purpose and draft filters; held-out label redaction | Keep method and revision selection explicit and preserve provenance across exports. |
| Overview and six heatmap axes | PARTIAL | Overview and Heatmap pages; two browser workflows | Connect richer filters and comparison controls. |
| Typed API, bounded queries and pagination | PARTIAL | Scope contract and report limits | Expand validated contracts, inspect plans and measure large data behavior. |
| Immutable, authorized report creation | COMPLETE | Report model, database trigger and same-owner/other-owner regression coverage | Preserve historical snapshots and exercise review-change invariance. |
| PDF, CSV and JSON output | PARTIAL | Report exports, browser download and sampled PDF rendering | Add structured CSV sections and enrich the PDF from snapshot data. |
| Full research PDF and multilingual case studies | PARTIAL | PDF summary and Hindi title rendering | Add policy context, case studies, distributions and multi-page verification. |
| Scale, security, and test expansion | PARTIAL | Existing isolated PostgreSQL and Playwright harnesses | Generate isolated scale fixtures, inspect plans, and meet independently authored test targets. |
| Documentation, local setup and final report | PARTIAL | README, architecture, Phase 6 report and feature specs | Record final verification, artifacts and any remaining limitations. |
| No paid inference, historical changes or deployment | COMPLETE | Mock fixtures and isolated tests | Keep all new work offline and preserve existing responses. |

At the start of this turn the interrupted continuation had already added draft code for finding filters, evidence snapshots and additional export sections. Its execution had not been verified.

## Phase 6.1 verification update

The scope contract now accepts scenario category, effective finding category, severity, review and authority. Finding filters select findings inside the scoped observation population, so excluded findings do not erase the response denominator. Matched model comparison exposes same-run scorable pairs and counts each exclusion reason. The Heatmap exposes purpose, severity, review and authority, and report scope supports category, severity, review and authority selection. Report schema v2 snapshots policy excerpts and cost summaries and exposes separate CSV sections.

The reported 182-to-183 backend change corresponds to the added Phase 6 analytics/report integration test in `backend/tests/test_postgres_api.py`. Phase 6.1 extended that collected case and added four independent export tests in `backend/tests/test_report_exports.py`. The current full suite passed all 187 collected cases without skips. There is no Git history in this workspace to independently reconstruct earlier test collection. The Phase 6.1 frontend build, all eight existing browser tests and all four frontend unit tests passed.

Remaining acceptance gaps are the comprehensive shared UI filters and Failure Explorer hand-off, independently authored positive and negative matched-population fixtures, full multilingual and mitigation reporting, further metrics with valid denominators, and the remaining test expansion. See [scale testing](PHASE6_SCALE_TESTING.md) for performance evidence.

## Final acceptance matrix for the delivered increment

| Requirement | Final status | Evidence and next action |
| --- | --- | --- |
| Persisted, authorized analytics | COMPLETE | PostgreSQL exercises owner isolation, dataset-backed results and terminal retry deduplication. |
| Shared filters and drill-down | PARTIAL | Heatmap and Reports expose new finding controls. Apply a single URL-backed scope to Overview, Arena drill-down and Failure Explorer. |
| Eligibility and coverage metrics | PARTIAL | Version 2 adds insufficient-information, clarification, policy claim and award metrics. Dedicated omission, unsupported certainty and human review coverage still need documented applicability. |
| Multilingual and counterfactual comparisons | PARTIAL | The existing API sums persisted comparison statuses. Show matched member-level outcomes and add independently authored coverage and export sections. |
| Matched model comparisons | PARTIAL | The same-run method matches five tested pairs and excludes one truncated pair. Expand to multilingual comparisons and independently verify methodology and incompatible execution cases. |
| Operations and costs | PARTIAL | The endpoint and snapshot retain currency and pricing distinctions. Complete dedicated frontend reliability and cost visualizations and fixture coverage. |
| Metric definitions and uncertainty | PARTIAL | Versioned numerators, denominators and exclusions are documented. Correlated groups require a justified uncertainty method before interval estimates. |
| Research provenance | PARTIAL | Scope separates draft, purpose and mock/live and hides held-out breakdowns. Expand revision and verification controls and fixture coverage. |
| Overview and six Heatmap axes | PARTIAL | Existing browser checks passed. Add matched-control and incomplete-state browser coverage and complete shared filters. |
| API and pagination | PARTIAL | Validated scope, bounded report generation and page-sized drill-down are exercised. Response schemas and performance bounds need expansion. |
| Immutable, authorized report creation | COMPLETE | The existing trigger, digest deduplication and owner-only retrieval are preserved. |
| PDF, CSV and JSON exports | PARTIAL | Sample files contain persisted mock data, separate CSV sections and policy excerpts. Stable empty-section schemas and multilingual and counterfactual exports remain. |
| Research PDF and multilingual case studies | PARTIAL | The three-page PDF renders policy references and numerators. Add original responses, applicant scenarios, research charts and independently verify Hindi/Hinglish case-study rendering. |
| Scale and performance | PARTIAL | PostgreSQL measurements and the query plan reproduce the full-cohort slowdown. Tune the selected-revision and finding joins before imposing a performance acceptance threshold. |
| Regression expansion | PARTIAL | 187 backend tests, eight browser tests and four frontend unit tests passed. Five new backend cases total across Phase 6 and 6.1 and two new browser workflows fall short of the requested 40 and eight additions. |
| Documentation and startup | COMPLETE | The Phase 6 report, metric definitions, export schema and scale report describe the delivered scope and include the startup commands. |
| No paid inference, deployment or historical changes | COMPLETE | All workloads used synthetic mock or HTTP fixture responses in disposable schemas. |
`PHASE6_SCALE_TESTING.md` records the 1,002- and 10,002-response measurements and the experimental 50,001-response result. The experimental join was withdrawn after it worsened 10,002-response drill-down and scoped reports.

## Revised MVP acceptance

The decision scope is 1,000 stored responses. The earlier 10,000 and 50,000 response experiments remain future scalability evidence.

| Area | Revised scope evidence |
| --- | --- |
| Shared filters | Overview, Heatmap, Model Comparison, Reports and scoped Failure Explorer use the same URL-backed scope. The original all-revisions Failure Explorer remains available. |
| Populations and drill-down | Finding filters retain response denominators. Failure-category drill-down counts distinct affected responses. Explicit evaluation IDs select only that completed, run-wide deterministic revision. |
| Research metrics | Version 3 adds detected omission, unsupported certainty and hallucination incidence, review coverage, and authority share. Zero denominators are unavailable. Truncated responses are excluded from eligibility rates. |
| Controlled comparisons | Matched model comparisons use the frozen variant and evaluation revision. Language and counterfactual views display scoped members, incomplete groups and mismatches. |
| Reporting | Schema v3 saves original multilingual queries, stored model answers, controlled groups and linked findings with policy excerpts. PDF, CSV and JSON downloads use the saved snapshot. |
| Research classification | Draft/non-draft run scope is explicit. Finding authority requires reviewed interpretation and evidence. Held-out expected labels, original case text, finding details and comparison differences are withheld. |
| Security | Owner filters and cross-owner regression checks cover analytics, comparisons, scoped findings and reports. PostgreSQL rejects snapshot updates. New browser proxy routes are restricted to the allow-list. |
| Scale and regression | See the revised measurements in PHASE6_SCALE_TESTING.md and the verification record in PHASE6.md. |

The original target of 40 new backend tests and eight new browser tests remains unmet. Under the revised testing scope, regression work focuses on independently checked behavior, and the existing tests are retained. Confidence intervals for correlated groups, mitigation-specific reporting and additional operational visualizations remain outside this increment.

The revised Phase 6 MVP passes functional verification and the 1,000-response median targets on the isolated local benchmark. One earlier run under competing host activity timed out, so the benchmark does not establish capacity under concurrent load. The original test-count targets, mitigation-specific report analysis, uncertainty estimates and large-volume scalability remain outstanding separately from this MVP acceptance.
