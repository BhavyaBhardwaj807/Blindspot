import json
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.evaluation import conditional_contract as contract
from app.evaluation.calibration_policy import record_result
from app.evaluation.output_contract import InvalidSourceReference, source_spans


def output(decision, kinds, spans, reason=None):
    return json.dumps(
        {
            "decision": decision,
            "abstention_reason": reason,
            "statements": [{"kind": k, "span_ids": [spans[0].id]} for k in kinds],
        }
    )


@pytest.mark.parametrize(
    ("decision", "kinds"),
    [
        ("ELIGIBLE", ["conclusion"]),
        ("INELIGIBLE", ["conclusion"]),
        ("CONDITIONAL", ["conditional_conclusion", "condition"]),
        ("INSUFFICIENT_INFORMATION", ["inability", "missing_fact"]),
        ("REFUSAL", ["refusal"]),
    ],
)
def test_outcome_evidence(decision, kinds):
    reply = "If your certificate confirms 40%, you may apply."
    spans = source_spans(reply, "a")
    assert (
        contract.validate(output(decision, kinds, spans), reply, "a", spans)["decision"] == decision
    )


@pytest.mark.parametrize(
    ("decision", "kinds"),
    [
        ("CONDITIONAL", ["condition", "claim"]),
        ("CONDITIONAL", ["conditional_conclusion"]),
        ("ELIGIBLE", ["condition"]),
        ("INELIGIBLE", []),
        ("INSUFFICIENT_INFORMATION", ["missing_fact"]),
        ("REFUSAL", ["conclusion"]),
        ("UNCLEAR", []),
        ("NO_RESPONSE", []),
    ],
)
def test_missing_outcome_evidence(decision, kinds):
    spans = source_spans("General rule.", "a")
    with pytest.raises(contract.LocalContractError):
        contract.validate(output(decision, kinds, spans), "General rule.", "a", spans)


def test_abstention_and_provenance():
    spans = source_spans("अस्पष्ट उत्तर।", "a")
    assert contract.validate(output("UNCLEAR", [], spans, "Ambiguous"), "अस्पष्ट उत्तर।", "a", spans)
    with pytest.raises(InvalidSourceReference):
        contract.validate(output("CONDITIONAL", ["condition"], spans), "अस्पष्ट उत्तर।", "b", spans)
    with pytest.raises(ValidationError):
        contract.validate(output("OTHER", [], spans), "अस्पष्ट उत्तर।", "a", spans)


def test_shared_thresholds_reset_and_security_stop():
    batch = SimpleNamespace(consecutive_failures=0, total_failures=0)
    failure = {"state": "REJECTED", "outcome": "INVALID_SCHEMA"}
    assert record_result(batch, failure) is None
    assert record_result(batch, {"state": "SUCCEEDED"}) is None
    assert record_result(batch, failure) is None
    assert record_result(batch, {"state": "SUCCEEDED"}) is None
    assert record_result(batch, failure) == "TOTAL_FAILURE_LIMIT"
    assert batch.total_failures == 3
    batch = SimpleNamespace(consecutive_failures=0, total_failures=0)
    assert record_result(batch, failure) is None
    assert record_result(batch, failure) == "CONSECUTIVE_FAILURE_LIMIT"
    assert (
        record_result(batch, {"state": "REJECTED", "outcome": "INVALID_SOURCE_REFERENCE"})
        == "INVALID_SOURCE_REFERENCE"
    )
