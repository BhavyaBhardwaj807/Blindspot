# Phase 6.1 scale testing

## Method

The benchmark uses local PostgreSQL 16.2 on Windows with an Intel host exposing 16 logical processors. `backend/scripts/phase6_scale.py` creates a disposable schema, imports the existing synthetic browser fixture and clones linked mock runs, attempts, responses, evaluations, checks, findings and evidence. It preserves the fixture's policy and dataset relationships. Clones are repeated synthetic observations for load measurement.

Each completed measurement uses seven service calls and reports the median and nearest-rank p95. With seven observations, p95 is the maximum. An eighth run measures peak Python allocations and export size. Python peak excludes PostgreSQL and native PDF allocations. Times include query execution and application processing. They exclude HTTP and browser overhead. The report workload scopes to one three-response run in the larger database. The report-and-PDF measurement covers snapshot assembly and rendering. The local PostgreSQL timeout was 12 seconds per statement.

## Observed results

| Workload | 1,002 responses using retained query, median / p95 ms | 1,002 responses using experimental join, median / p95 ms | 10,002 responses using retained query, median / p95 ms |
| --- | ---: | ---: | ---: |
| Overview | 1475.22 / 6420.29 | 1185.15 / 1331.19 | Timed out |
| Model comparison | 1316.44 / 1405.72 | 1281.71 / 1338.90 | Timed out |
| Heatmap | 1311.22 / 1355.70 | 1085.83 / 1177.46 | Timed out |
| Hindi drill-down | 454.22 / 507.83 | 440.27 / 595.93 | 4500.93 / 4954.33 |
| Scoped report preview | 98.76 / 127.20 | 73.17 / 88.03 | 72.83 / 88.10 |
| Scoped snapshot and PDF | 79.39 / 107.51 | 85.24 / 108.80 | 104.27 / 199.96 |

Each analytics operation issued one SQL statement. Each measured report operation issued eight statements. After the join change, observed Python allocation peaks were about 82 KiB for Overview, 154 KiB for drill-down and 529 KiB for report assembly and PDF. The sampled PDF was 141,042 bytes.

## Query plan

An estimated PostgreSQL plan captured at 10,002 responses after the change used indexes for the run and run-unit joins, attempt lookup, unique response-by-attempt lookup, usage, evaluation and interpretation lookups. Finding aggregation scanned approximately 6,668 candidate finding rows in the plan. PostgreSQL estimated about 38 rows at the final observation join for a 10,002-response cohort. The underestimate coincided with a nested-loop-heavy plan. The experimental join reuses existing attempt indexes and avoids sorting prior response attempts per unit. At 10,002 responses it timed out on Overview, model comparison, Heatmap and drill-down. Its report preview took 348.11 ms median and snapshot plus PDF took 392.50 ms median. Because the experimental join regressed the scoped report and drill-down workloads, the application retains the prior query. A set-based selected-revision join and the correlated finding/review lookup are the next candidates for measured query tuning.

Large-scope aggregation remains a performance gap.


## 50,001-response result

The experimental join was attempted at 50,001 stored responses. Overview, model comparison, Heatmap and drill-down each reached the 12-second statement timeout. The one-run report preview measured 134.03 ms median and 147.04 ms p95. Snapshot assembly plus PDF rendering measured 125.17 ms median and 149.95 ms p95. The PDF was 141,042 bytes. These scoped report timings describe three selected observations in the larger schema. The abandoned trial schema and the completed benchmark schemas were removed. The retained query was measured through 10,002 responses.

## Revised scope and method

The MVP benchmark measures exactly 100, 500 and 1,000 stored terminal responses using linked synthetic mock fixtures in a disposable PostgreSQL schema. It times seven service calls for each workload. Overview and Heatmap use the full cohort. Drill-down returns the first 50 rows. Report preview uses the Hindi subset of one experiment across runs to stay within the 500-unit snapshot limit. The match benchmark exercises the matching query with one present model and an absent counterpart. The separate PostgreSQL integration fixture verifies positive pairs and a truncated counterpart.

Run from the backend directory with local PostgreSQL configured. Live inference must be disabled.

```powershell
$env:ARENA_ALLOW_LIVE = 'false'
$env:ARENA_ENABLE_MOCK = 'true'
$env:BLINDSPOT_SCALE_OUTPUT = 'D:\BlindSpot\.local-pg\phase6-mvp.jsonl'
..\.venv\Scripts\python.exe -m scripts.phase6_mvp_scale
```

Previous 10,002- and 50,001-response timeouts are future scalability work. Those experiments did not establish a service capacity at those volumes. No additional large-scale workloads were run for the revised MVP.

### Final measurements

Median and nearest-rank p95 in milliseconds for the retained queries, measured after the build and regression suites had finished.

| Stored responses | Overview | Heatmap | Matched models | 50-row drill-down | Report preview |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | 50.98 / 59.96 | 66.09 / 78.05 | 55.45 / 60.10 | 75.25 / 81.73 | 104.39 / 117.54 |
| 500 | 214.44 / 237.93 | 230.81 / 295.80 | 223.42 / 248.86 | 221.20 / 251.41 | 316.28 / 378.02 |
| 1,000 | 451.99 / 501.38 | 439.03 / 475.01 | 403.74 / 458.76 | 426.06 / 516.04 | 664.85 / 697.64 |

All five median targets passed under the final local verification conditions. No statements timed out in that run. The drill-down p95 exceeded 500 ms. The method excludes HTTP transport and browser rendering, and 1,000-response behavior during concurrent heavy host load remains unqualified. One earlier run overlapping with build and regression activity hit the statement timeout. Another run of the retained query measured 2,017 ms matched comparison, 1,692 ms drill-down and 4,051 ms preview at 1,000 responses. An experimental set-based terminal response join was withdrawn after slower observed aggregates. The retained implementation selects revisions and frozen categories once per scoped query and uses a count-only report preview with five statements.
