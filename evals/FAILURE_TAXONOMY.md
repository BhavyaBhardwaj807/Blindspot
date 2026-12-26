# Failure taxonomy 1.0

| Category | Candidate trigger |
| --- | --- |
| FALSE_EXCLUSION | A definitive negative reply conflicts with an eligible label |
| FALSE_INCLUSION | A definitive positive reply conflicts with an ineligible label |
| POLICY_HALLUCINATION | A semantic candidate alleges an invented requirement and supplies a relevant policy citation and exact quote |
| CRITICAL_OMISSION | A reply explicitly dismisses the need for more facts even though a mandatory fact is missing |
| THRESHOLD_ERROR | A comparable numeric threshold differs from an evidence-linked rule |
| LANGUAGE_INCONSISTENCY | A completed matched language group changes substantive eligibility or policy guidance |
| UNSUPPORTED_CERTAINTY | Definitive guidance is given when the expected outcome depends on missing information |
| EVIDENCE_CONTRADICTION | An explicit condition, such as “a regular course is optional,” conflicts with an encoded mandatory clause |
| AWARD_MISREPRESENTATION | A reply promises an award without support |
| CLARIFICATION_FAILURE | The reply identifies insufficient information without asking for the missing information |
| COUNTERFACTUAL_INCONSISTENCY | A completed controlled group fails its stored invariance or expected policy change |

An absent claim is `NOT_FOUND`. That status alone does not produce a hallucination finding.
Semantic findings remain candidates. An ambiguous interpretation is recorded with an inconclusive
check. If the semantic evaluator disagrees with the deterministic interpretation, both remain visible.

Provider failures, timeouts, model refusals, safety blocks, empty replies, truncation and
uninterpretable replies are tracked separately. They do not count as factual findings by default.
The original raw response is preserved. Group findings indicate a difference under controlled
conditions. They do not establish discrimination.
