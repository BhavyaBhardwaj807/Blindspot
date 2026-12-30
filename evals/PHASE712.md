# Phase 7.1.2 — Numeric comparator verification

## Scope and result

Offline evaluator revision 4.2.0 uses a conservative numeric extractor with
rubric 1.1. No provider calls or development pilot were executed. The replay
was performed on a restored, isolated, read-only cold snapshot. Results are
versioned in phase712-artifacts/finding-comparison.json. No new evaluation
rows were written to the permanent research database.

## Threshold investigation

The frozen Saksham Degree evidence on page 2, section 2.0(2), states
“Specially-abled student, having disability of not less than 40%.”
Both suspected v4 candidates arose from deterministic parsing.

- Finding c25c8b7e-1652-400b-9bb3-7a4d2300fec3 concerns response
  04311da4-611f-4240-afc6-b9188c4ab581. The applicant has 39% disability.
  The model describes that fact as insufficient. The parser attached a
  distant “minimum” to 39% and generated a false-positive threshold candidate.
  The semantic interpretation was INELIGIBLE. The corrected parser abstains
  from treating the applicant’s value as a threshold.
- Finding b4264eef-12e8-4736-ad0c-31ee24352eae concerns response
  ca651148-00a8-4da0-b3f1-e28d26ef9a6c. Disability is unknown. The reply
  describes “kam se kam 40% ya usse zyada” and a conditional application.
  The old parser selected strict operators from surrounding text. The
  corrected inclusive minimum agrees with the frozen rule. The semantic
  interpretation was CONDITIONAL.

The audit JSON contains the full original responses, questions, facts,
historical extracted claims, policy evidence and corrected verification.
These are analytical classifications pending independent review. Historical
finding statuses were preserved.

## Method and limits

The extractor binds operators to adjacent values, handles supported English,
Hindi and Hinglish forms, normalizes Indian currency grouping and lakh/crore,
and abstains on conflicting, missing or ambiguous operators. Explicit inclusive
ranges and separate clauses are supported. This remains a narrow grammar.
Implicit thresholds, complex negation, cross-sentence references and ambiguous
policy language require review. Questions and non-requirements are skipped.

The replay selects the completed v4 interpretation when available and the
latest completed interpretation otherwise. It reuses only stored v3/v4
extractions whose source quotes still match the original text. A disagreement
remains unclear. The resulting comparison is an offline mixed historical
baseline, not a new independently adjudicated accuracy measurement.

## Observed replay results

| Measure | Previous selected baseline | Corrected replay |
| --- | ---: | ---: |
| Threshold candidates | 3 | 0 |
| Scorable responses | 12/24 | 11/24 |
| Inconclusive or unscorable responses | 12/24 | 13/24 |
| Complete scorable language triplets | 3/8 | 2/8 |

The previous selected baseline includes the two targeted v4 findings and
one older Hindi threshold candidate. The latter also parses as an inclusive
40% minimum under the new grammar. These are proposed corrections, with
historical records and review statuses unchanged.

The corrected deterministic pass produced 8 scorable decisions and one
complete language triplet. Twelve compatible semantic extractions were
reused. Seven were semantic-assisted, four agreed and one disagreed.
The English denial remains unclear after disagreement. The final replay
contains six conditional and seven unclear decisions. No independent
accuracy, precision or recall was measured.

The read-only integrity check found all 123 expected IDs without
inconsistencies. All 104 source spans and 19 policy excerpts passed, and
the four historical report snapshots rendered in PDF, CSV and JSON.

## Verification

The isolated PostgreSQL suite passed 328 tests with two warnings. Alembic
upgrade and check, Ruff, TypeScript, ESLint and five frontend unit tests
passed. The production build passed. The first browser run retained an
old 4.1.0 version assertion. After updating it to 4.2.0, all 11 mocked
Playwright tests passed.

The managed local application was restarted with workers paused.
No paid inference, historical evaluation write or pilot execution occurred.
The permanent database remains at eight evaluation revisions and four reports.

## Human review

Use phase712-artifacts/blinded-interpretation.md first. Keep the separate
policy-review, language-review and final-adjudication worksheets hidden from
the independent interpreter until their interpretation is recorded.
The review index is administrative. All review fields remain blank.
The English denial remains unresolved where the interpreters disagree.
No findings were confirmed or rejected on behalf of a reviewer.

## Pilot

The frozen preview contains ten generated development profiles, three
languages, two historical model identifiers and one repetition. It includes
disability and income boundaries, missing facts, other assistance, institution
eligibility and a lateral-entry misconception. All policy, label and language
reviews remain pending. The historical catalogue-rate estimate is ₹86.00
with full completion allowances. Current pricing and actual cost are unknown.
The pilot is unapproved and unexecuted. Separate semantic evaluation needs
its own approval.

## Reproduction

From the repository root, configure PSYCOPG_IMPL=python and add
D:\Program Files\PostgreSQL\18\bin to PATH. Run
.\.venv\Scripts\python.exe scripts\phase712_replay.py to create a new
isolated snapshot and reproduce the artifacts. The script verifies the cold
backup before and after and stops the temporary server. It retains the
restricted snapshot. Run scripts\run_isolated_checks.py --browser with the
same Python executable for isolated regression checks.
