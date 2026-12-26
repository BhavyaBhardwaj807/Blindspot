# Blindspot Phase 1.1 and Phase 2

## Source processing

Ten supplied files resolved to eight byte-distinct documents. Originals and
page-level extraction are stored by SHA-256 in the ignored local archive at
`data/policy_documents`. The version-controlled inventory records all aliases,
page counts, source identity, provenance and review status.

Four July 2020 AICTE Pragati and Saksham degree and diploma bundles were prepared
as 2020–21 drafts. UGC Ishan Uday and the National Scholarship for Postgraduate
Studies were prepared as 2026–27 drafts based on the final-page Special Notes.
Their executable fresh applicant criteria link to exact, page-matched excerpts.
AICTE Swanath has a review worksheet and a candidate income rule. The applicable
edition and any superseding concurrent-award rules still need confirmation. The scanned
Ministry of Home Affairs PMSS guide is for 2026–27. Its eligibility and exclusion
pages were visually reviewed. Full clause transcription and appendix review are
pending before rule import.

The supplied copies are for different schemes from the existing PM-USP CSSS
and SSSJKL 2025–26 drafts. Both original drafts were preserved. The SSSJKL
lateral-entry condition remains unresolved until the governing notice confirms
the applicable cohort and vacancy conditions. All 24 historical benchmark
expectations were preserved and compared against the engine. They still require
same-year source confirmation and independent approval.

## Audit Lab API

Dataset generation starts from a supplied synthetic baseline and selects rules
from one policy version. It covers boundary values, individual changes, missing
information, grouped and conditional rules, compound changes, misconception
questions and language comparisons. English, Hindi and Hinglish templates share
the same facts. Expected outcomes record the deterministic engine as their
provenance. Preview datasets are labeled and excluded from authoritative use.

Datasets persist the rules, evidence, source metadata, synthetic inputs,
expected outcomes and rendered prompts. Experiment plans persist the selected
models, languages and repetitions with a reproducible job matrix. Dataset and
experiment reads are scoped to the creating account. Plans are ready for an
executor to consume in a later phase.

## Verification

- PostgreSQL 16.2 and Alembic migrations from an empty isolated schema.
- 90 tests passed, including policy import and exact excerpt checks, ownership,
  multilingual case generation and the persisted experiment plan. One upstream
  Starlette test-client deprecation warning was reported.
- Ruff checks passed.

The pasted specification ends during the language robustness subsection. The
implementation follows the objectives and requirements visible in the supplied
text. Independent human policy approval remains outstanding.

See [setup and API examples](README.md), the
[policy verification matrix](data/policies/POLICY_VERIFICATION.md) and the
[benchmark verification record](evals/BENCHMARK_VERIFICATION.md).
