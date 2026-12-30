# Analytics dashboard

## Objective

Show the available evidence for live draft development runs.

## Requirements

Overview displays eligibility and operational rates with their sample sizes. Model rows are grouped by the requested model and provider. An empty cohort shows an explicit empty state. Analytics remain scoped to the authenticated owner's run records.

## Validation

Compare the dashboard counts against the selected experiment and the versioned metric definitions. Results are descriptive and may include different task mixes across models.

## Revised MVP behavior

Overview and Model Comparison use the shared URL-backed research scope. Model Comparison displays persisted multilingual and counterfactual member outcomes, partial-group status and exclusions alongside same-run matched model accuracy. Missing denominators display as unavailable.
