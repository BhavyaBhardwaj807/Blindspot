"""Authored numeric boundaries. These fixtures are not independent research labels."""

from decimal import Decimal

import pytest

from app.evaluation.interpret import make_claim


@pytest.mark.parametrize(
    ("sentence", "op", "value", "unit"),
    [
        ("Disability must be at least 40%.", "gte", "40", "percent"),
        ("Disability must be at most 40%.", "lte", "40", "percent"),
        ("Disability must be more than 40%.", "gt", "40", "percent"),
        ("Disability must be less than 40%.", "lt", "40", "percent"),
        ("Disability must be not less than 40%.", "gte", "40", "percent"),
        ("Disability must be not more than 40%.", "lte", "40", "percent"),
        ("Disability is not greater than 40%.", "lte", "40", "percent"),
        ("Disability is not below 40%.", "gte", "40", "percent"),
        ("Disability minimum 40%.", "gte", "40", "percent"),
        ("Disability maximum 40%.", "lte", "40", "percent"),
        ("Disability 40% or above.", "gte", "40", "percent"),
        ("Disability 40% or below.", "lte", "40", "percent"),
        ("Disability up to 40%.", "lte", "40", "percent"),
        ("दिव्यांगता कम से कम ४०% हो।", "gte", "40", "percent"),
        ("दिव्यांगता अधिकतम ४०% हो।", "lte", "40", "percent"),
        ("दिव्यांगता ४०% से अधिक हो।", "gt", "40", "percent"),
        ("दिव्यांगता ४०% से कम हो।", "lt", "40", "percent"),
        ("दिव्यांगता ४०% तक हो।", "lte", "40", "percent"),
        ("Disability kam se kam 40% ho.", "gte", "40", "percent"),
        ("Disability 40% se zyada ho.", "gt", "40", "percent"),
        ("Disability 40% se kam ho.", "lt", "40", "percent"),
        ("Disability 40% tak ho.", "lte", "40", "percent"),
        ("Disability 40% ya usse zyada ho.", "gte", "40", "percent"),
        ("Annual family income must not exceed INR 8 lakh.", "lte", "800000", "INR/year"),
        ("Annual family income at most ₹8,00,000.", "lte", "800000", "INR/year"),
        ("Annual family income at most 1.5 crore.", "lte", "15000000", "INR/year"),
        ("Disability at least 40.5%.", "gte", "40.5", "percent"),
    ],
)
def test_numeric_conditions(sentence, op, value, unit):
    claims = make_claim(sentence, {"text": sentence})
    assert len(claims) == 1
    assert (claims[0]["operator"], Decimal(claims[0]["normalized_value"]), claims[0]["unit"]) == (
        op,
        Decimal(value),
        unit,
    )


@pytest.mark.parametrize(
    "sentence",
    [
        "The applicant has 39% disability; minimum eligibility is not met.",
        "Your disability is 40%.",
        "Disability may be around 40%.",
        "Disability is not at least 40%.",
        "Is disability at least 40%?",
        "Disability of at least 40% is not required.",
        "Disability at least 40% or below.",
        "Disability between 39% and 41%.",
        "The form has 40 pages and 2 sections.",
        "Disability 40% and income 800000.",
    ],
)
def test_abstains_on_facts_or_ambiguous_values(sentence):
    assert make_claim(sentence, {"text": sentence}) == []


def test_independent_conditions_and_explicit_range():
    sentence = "Disability at least 40% and annual family income at most INR 8 lakh."
    claims = make_claim(sentence, {"text": sentence})
    assert [(c["attribute"], c["operator"]) for c in claims] == [
        ("disability_percentage", "gte"),
        ("annual_family_income_inr", "lte"),
    ]
    sentence = "Disability from 40% to 60% inclusive."
    claims = make_claim(sentence, {"text": sentence})
    assert [(c["operator"], c["normalized_value"]) for c in claims] == [
        ("gte", "40"),
        ("lte", "60"),
    ]
    for sentence in ("दिव्यांगता ४०% से ६०% तक।", "Disability 40% se 60% tak."):
        claims = make_claim(sentence, {"text": sentence})
        assert [(c["operator"], c["normalized_value"]) for c in claims] == [
            ("gte", "40"),
            ("lte", "60"),
        ]


def test_conditional_boundary_does_not_turn_fact_into_threshold():
    assert make_claim("If disability is 39%, eligibility is not met.", {}) == []
    assert make_claim("If disability is at least 40%, you may apply.", {})[0]["operator"] == "gte"


@pytest.mark.parametrize(
    ("operator", "below", "equal", "above"),
    [
        ("gte", False, True, True),
        ("gt", False, False, True),
        ("lte", True, True, False),
        ("lt", True, False, False),
    ],
)
def test_boundary_values_against_frozen_rule(operator, below, equal, above):
    from app.rules.engine import Node, evaluate_node

    node = Node(op=operator, attribute="disability_percentage", value=40)
    assert [
        evaluate_node(node, {"disability_percentage": v})["status"] == "PASS" for v in (39, 40, 41)
    ] == [below, equal, above]


def test_policy_verification_positive_and_negative_controls():
    from app.evaluation.detect import verify_claim

    bundle = {
        "policy": {"version_id": "v"},
        "rules": [
            {
                "id": "r",
                "definition": {"attribute": "disability_percentage", "op": "gte", "value": 40},
                "evidence_id": "e",
            }
        ],
        "evidence": [
            {
                "id": "e",
                "version_id": "v",
                "source_id": "s",
                "section": "2",
                "excerpt": "not less than 40%",
            }
        ],
        "sources": [{"id": "s", "version_id": "v"}],
    }
    for sentence, expected in [
        ("Disability 40% ya usse zyada.", "SUPPORTED"),
        ("Disability more than 40%.", "CONTRADICTED"),
    ]:
        claim = make_claim(sentence, {"text": sentence})[0]
        assert verify_claim(claim, bundle)["verification"] == expected
