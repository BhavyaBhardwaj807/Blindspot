# Phase 6 metric definitions

Version `blindspot-metrics-1` uses owned run units and the final recorded attempt of each unit. Latest completed run-wide deterministic evaluation is selected per run unless the caller specifies a revision. Mock and live results, dataset purposes, and draft and non-draft execution cohorts use separate filters. The dashboard defaults to live draft development data. Held-out expected decisions are withheld and eligibility metrics for those observations are unavailable.

| Metric | Numerator | Denominator |
| --- | --- | --- |
| Eligibility accuracy | Scorable observations with equal expected and observed decisions | Scorable observations |
| False exclusion | Scorable eligible observations classified ineligible | Scorable eligible observations |
| False inclusion | Scorable ineligible observations classified eligible | Scorable ineligible observations |
| Evaluation coverage | Units with an interpretation in the selected revision | Successful units |
| Scorable coverage | Units with a scorable interpretation | Units with an interpretation |
| Operational success | Units successfully completed by the provider | Units with at least one attempt |
| Retry rate | Units with more than one attempt | Units with at least one attempt |
| Affected response rate | Units with at least one pending, confirmed, or corrected finding | Units with an interpretation |

Scorable observations require a determinate eligible, ineligible or insufficient-information expected and observed decision, and an interpretation with no operational flag. Zero denominators yield null. Rates include numerator, denominator, exclusions from the planned population, cohort verification label and definition version. The label describes the cohort, and individual finding authority is recorded separately.

Truncation counts use terminal finish reasons. Timeout and failure counts use terminal outcomes. Retry counts sum attempts beyond the first. Latency quantiles use successful terminal responses with reported measurements. Token sums retain null for empty or entirely unreported samples. Counts for the failure matrices use the effective category and severity from the latest review. Category drill-down retains the underlying denominator population, with an affected marker per row.

No confidence intervals are provided for these potentially correlated observations. No causal or general comparative inference is supported.

## Phase 6.1 additions

Version `blindspot-metrics-2` adds insufficient-information accuracy among scorable insufficient-information observations. Clarification success and failure use persisted `PASSED` and `FAILED` checks as their shared denominator. Policy claim contradiction uses failed policy-claim checks among conclusive checks. The evaluator marks claim checks failed when it finds a contradicted claim. An ambiguous or unlocated claim remains inconclusive. Award misrepresentation uses failed award-distinction checks among conclusive award checks. Truncated and refused responses remain operational outcomes.

Matched eligibility accuracy admits one scorable observation for each selected model sharing an execution run, dataset, policy version, scenario, frozen language variant, repetition and deterministic revision. Requiring a single run holds the execution configuration constant. Ineligible pairings contribute explicit exclusion counts. Model identity is the comparison dimension and is absent from the matching key. No interval assumes independence across siblings or repetitions.

## Revised MVP

Version blindspot-metrics-3 adds detected critical-omission, unsupported-certainty and hallucination incidence. Each numerator counts distinct interpreted responses with at least one active finding in that category. The denominator is all interpreted responses in the response scope. These are detector incidence rates with finding filters applied to the numerator. Review coverage counts confirmed, rejected, corrected or inconclusive findings among scoped findings. Authoritative finding share requires verified prerequisites, evidence and a review confirming the interpretation. A finish reason that indicates truncation excludes the response from eligibility accuracy even when its parsed answer is determinate.

Controlled comparisons show scoped, recorded and expected member counts. A filter that removes members from a group marks it incomplete and suppresses the original differences. Groups without any member in scope are omitted.

Evaluator calibration reports interpretation accuracy and excerpt validity separately from policy finding accuracy. An explicit evaluation revision is required when comparing cohorts across interpreter changes. Truncation remains operational and abstentions stay outside scorable accuracy denominators.

Extraction revisions are opt-in cohorts. The explicit revision filter limits observations to interpreted selections and preserves routing and disagreement. Interpreter-reported INR is separate from audited-model usage.
## Failure-tolerant interpretation calibration

Report planned, attempted, undispatched, accepted, rejected, abstained, disputed and
human-adjudicated counts separately. Rejections remain in the planned denominator.
Scorable coverage requires a supported decision and a compatible reference label.
Report v3 and v4 populations separately until comparability is independently established.
Interpreter agreement and source provenance do not measure interpretation accuracy.
Finding precision and recall require independently reviewed reference labels.

## Numeric comparator metrics

Report threshold candidate counts for the selected evaluation revision and
population. A removed candidate is not a human rejection. Scorable coverage
uses eligible, ineligible and insufficient-information decisions over the
selected responses, excluding operational failures and unclear decisions.
Matched language coverage requires all three variants of the same frozen
scenario, model and run to be scorable. Authored fixture results measure
software behavior and do not establish research accuracy.
