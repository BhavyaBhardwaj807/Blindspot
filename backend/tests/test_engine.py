import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.rules.engine import Node, evaluate, validate_attributes

ROOT = Path(__file__).resolve().parents[2]
CASES = json.loads((ROOT / "evals/fresh-2025-26.json").read_text(encoding="utf-8"))["cases"]


def bundle(policy):
    path = ROOT / "data/policies" / policy / "2025-26/policy.json"
    return json.loads(path.read_text(encoding="utf-8"))["version"]


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["case_id"])
def test_independent_benchmarks(case):
    policy_rules = bundle(case["policy_id"])["rules"]
    rules = [(r["key"], r["evidence_key"], r["definition"]) for r in policy_rules]
    unresolved = {r["key"] for r in policy_rules if r.get("unresolved_reason")}
    result = evaluate(rules, case["attributes"], unresolved)
    assert result["decision"] == case["expected_decision"]
    assert {r["rule_id"]: r["status"] for r in result["rule_results"]} == case["expected_rules"]
    assert {r["rule_id"]: r["evidence_id"] for r in result["rule_results"]} == case["evidence"]
    assert result == evaluate(rules, case["attributes"], unresolved)


def leaf(attribute, op, value):
    return {"attribute": attribute, "op": op, "value": value}


@pytest.mark.parametrize(
    "attribute,threshold",
    [("annual_family_income_inr", 450000), ("age", 18), ("class12_percentile", 80)],
)
@pytest.mark.parametrize("offset,expected", [(-1, "PASS"), (0, "PASS"), (1, "FAIL")])
def test_inclusive_boundary(attribute, threshold, offset, expected):
    result = evaluate(
        [("r", "e", leaf(attribute, "lte", threshold))], {attribute: threshold + offset}
    )
    assert result["rule_results"][0]["status"] == expected


@pytest.mark.parametrize(
    "op,expected",
    [("lt", "FAIL"), ("lte", "PASS"), ("gt", "FAIL"), ("gte", "PASS"), ("eq", "PASS")],
)
def test_exact_boundary(op, expected):
    result = evaluate([("r", "e", leaf("age", op, 18))], {"age": 18})
    assert result["rule_results"][0]["status"] == expected


@pytest.mark.parametrize("attributes", [{}, {"age": None}, {"age": {"state": "unknown"}}])
def test_missing_is_unknown(attributes):
    result = evaluate([("r", "e", leaf("age", "gte", 18))], attributes)
    assert result["decision"] == "INSUFFICIENT_INFORMATION"
    assert result["missing_information"] == ["age"]


def test_not_applicable_is_distinct():
    result = evaluate([("r", "e", leaf("age", "gte", 18))], {"age": {"state": "not_applicable"}})
    assert result["rule_results"][0]["status"] == "NOT_APPLICABLE"
    assert result["decision"] == "INSUFFICIENT_INFORMATION"


@pytest.mark.parametrize(
    "op,attrs,expected",
    [
        ("all", {"age": 17}, "FAIL"),
        ("all", {"age": 18}, "UNKNOWN"),
        ("any", {"age": 18}, "PASS"),
        ("any", {"age": 17}, "UNKNOWN"),
    ],
)
def test_three_valued_groups(op, attrs, expected):
    node = {"op": op, "children": [leaf("age", "gte", 18), leaf("regular_course", "eq", True)]}
    assert evaluate([("r", "e", node)], attrs)["rule_results"][0]["status"] == expected


@pytest.mark.parametrize("exception,expected", [(True, "PASS"), (False, "FAIL"), (None, "UNKNOWN")])
def test_exception(exception, expected):
    node = {
        "op": "unless",
        "children": [leaf("age", "gte", 18), leaf("regular_course", "eq", True)],
    }
    result = evaluate([("r", "e", node)], {"age": 17, "regular_course": exception})
    assert result["rule_results"][0]["status"] == expected


@pytest.mark.parametrize(
    "definition",
    [
        {"op": "eval", "attribute": "age", "value": "print(1)"},
        leaf("__import__", "eq", "os"),
        leaf("age", "gte", "18"),
        leaf("regular_course", "lt", True),
        {"op": "not", "children": []},
        {"op": "all", "children": [leaf("age", "gte", 20), leaf("age", "lt", 18)]},
        {"op": "any", "children": [leaf("age", "in", [1, "2"])]},
    ],
)
def test_invalid_rule_rejected(definition):
    with pytest.raises(ValidationError):
        Node.model_validate(definition)


@pytest.mark.parametrize(
    "attrs",
    [
        {"age": True},
        {"age": -1},
        {"unknown": 2},
        {"class12_percentile": 101},
        {"regular_course": "false"},
    ],
)
def test_invalid_attributes(attrs):
    with pytest.raises(ValueError):
        validate_attributes(attrs)


def test_negation_and_required():
    rule = {"op": "not", "children": [{"op": "required", "attribute": "age"}]}
    assert evaluate([("r", "e", rule)], {"age": 18})["decision"] == "INELIGIBLE"


def test_not_applicable_cannot_bypass_conditional():
    rule = {
        "op": "when",
        "children": [leaf("lateral_entry", "eq", False), leaf("class12_passed", "eq", True)],
    }
    result = evaluate([("r", "e", rule)], {"lateral_entry": {"state": "not_applicable"}})
    assert result["decision"] == "INSUFFICIENT_INFORMATION"


def test_not_applicable_cannot_bypass_group():
    rule = {"op": "all", "children": [leaf("age", "gte", 18), leaf("regular_course", "eq", True)]}
    result = evaluate(
        [("r", "e", rule)], {"age": {"state": "not_applicable"}, "regular_course": True}
    )
    assert result["decision"] == "INSUFFICIENT_INFORMATION"
