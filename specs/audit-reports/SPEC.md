# Audit reports

## Objective

Save reproducible, owner-scoped snapshots and export them as PDF, CSV, and JSON.

## Requirements

Preview a bounded scope before generating a report. Persist the snapshot digest and reject subsequent mutations. Display saved report history and download through the authenticated workspace proxy. An identical snapshot for the same owner reuses its report ID.

## Validation

Verify same-owner downloads, cross-account denial, duplicate creation, the export format signatures, and separation of live and mock scopes.

## Revised MVP behavior

Saved schema v3 reports retain scoped case studies, finding relationships, evidence excerpts and controlled comparison members. PDF renders the original query and stored response in the recorded language. JSON retains the complete saved snapshot. CSV sections expose comparison and case study records.
