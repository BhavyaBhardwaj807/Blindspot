# Evaluator fixture benchmark

The [authored responses](evaluator_responses.json) use a fictional policy with
a maximum annual family income of ₹800,000 and a mandatory regular course.
The fixture authors assigned the expected interpretation and failure categories
before running the detector. These expectations are synthetic and have no
independent human approval. The existing model-evaluation corpus was kept separate.

| Dimension | Count |
| --- | ---: |
| Individual response fixtures | 47 |
| English | 29 |
| Hindi | 9 |
| Hinglish | 9 |
| Expected finding occurrences | 20 |
| True positives | 20 |
| False positives | 0 |
| False negatives | 0 |
| Micro precision | 100% |
| Micro recall | 100% |

The score compares the set of finding categories per fixture. It excludes
operational outcomes, mock semantic output, group tests and live model metrics.
Separate tests cover refusal or truncation, invented evidence, altered response
excerpts, semantic disagreement, incomplete matched groups and legitimate
boundary changes. An invented certificate with no supporting rule in the source
remains `NOT_FOUND`. A semantic candidate for an invented requirement is tested
with relevant evidence and an exact quote.

An early run incorrectly flagged two correctly stated ceilings ending in a
period. The amount parser accepted a partial number before punctuation.
The normalization fix preserved the original hand-authored expectations.
The final fixture score is a regression result on this small development set.
Unauthored idioms, implicit conclusions and complex policy exceptions can
still require human interpretation.

From `backend` in PowerShell:

```powershell
..\.venv\Scripts\python.exe -m pytest -q tests/test_evaluator.py
```
