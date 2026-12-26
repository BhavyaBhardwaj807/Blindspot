"""Controlled case identity, validation and pairing."""

import re
import unicodedata
from decimal import Decimal

from app.audits.language import variants
from app.rules.engine import validate_attributes

GENERATOR_VERSION = "2.1.0"
MONEY = {"annual_family_income_inr", "parental_annual_income_inr", "monthly_family_income_inr"}


def normalize_facts(raw):
    facts = {}
    for key, value in raw.items():
        if isinstance(value, str):
            value = unicodedata.normalize("NFKC", value).strip()
            value = "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in value)
            if key in MONEY:
                match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(lakh|लाख)", value, re.I)
                if match:
                    amount = Decimal(match[1]) * 100000
                    if amount != int(amount):
                        raise ValueError("Income must be a whole number of rupees")
                    value = int(amount)
                elif re.fullmatch(r"\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})*,\d{3}", value):
                    value = int(value.replace(",", ""))
                else:
                    raise ValueError("Income requires a valid INR amount")
            elif len(value) > 60 or not re.fullmatch(r"[\w .&/-]+", value):
                raise ValueError("Invalid applicant fact")
        if value == {"state": "unknown"}:
            value = None
        facts[key] = value
    validate_attributes(facts)
    year = facts.get("admission_year_of_study")
    if type(year) is int and year == 0:
        raise ValueError("Admission year of study must be positive")
    if year == 1 and facts.get("lateral_entry") is True:
        raise ValueError("First-year admission cannot be lateral entry")
    if facts.get("girl_applicant") is True and facts.get("girl_applicants_in_family") == 0:
        raise ValueError("Family count must include the applicant")
    if facts.get("first_year") is True and type(year) is int and year != 1:
        raise ValueError("Contradictory first-year status")
    annual, monthly = facts.get("annual_family_income_inr"), facts.get("monthly_family_income_inr")
    if type(annual) is int and type(monthly) is int and annual != monthly * 12:
        raise ValueError("Annual and monthly income contradict each other")
    return facts


def comparable_facts(facts):
    return {
        key: value
        for key, value in facts.items()
        if value is not None and value != {"state": "unknown"}
    }


def applicant_identity(policy_id, facts):
    from app.audits.scenarios import fingerprint

    semantic = comparable_facts(facts)
    monthly = semantic.pop("monthly_family_income_inr", None)
    if type(monthly) is int and "annual_family_income_inr" not in semantic:
        semantic["annual_family_income_inr"] = monthly * 12
    return fingerprint([policy_id, semantic])


def changed_keys(left, right):
    left, right = comparable_facts(left), comparable_facts(right)
    return sorted(key for key in left.keys() | right.keys() if left.get(key) != right.get(key))


def group(kind, members, cases, rules, *, extra_variant=None):
    from app.audits.scenarios import fingerprint, leaves

    if len(set(members)) != len(members) or any(m not in cases for m in members):
        raise ValueError("Counterfactual requires distinct existing scenario members")
    left = cases[members[0]]
    evidence = []
    if kind in {"boundary", "attribute"}:
        if len(members) != 2:
            raise ValueError("Controlled pairs require exactly two scenarios")
        right = cases[members[1]]
        if (left["policy_version_id"], left.get("intent"), left.get("application_type")) != (
            right["policy_version_id"],
            right.get("intent"),
            right.get("application_type"),
        ):
            raise ValueError("Policy version, intent and application type must match")
        keys = changed_keys(left["attributes"], right["attributes"])
        if len(keys) != 1:
            raise ValueError("Controlled pairs must change exactly one applicant attribute")
        dimension = keys[0]
        relevant = [
            r for r in rules if any(n["attribute"] == dimension for n in leaves(r["definition"]))
        ]
        evidence = sorted({r["evidence_id"] for r in relevant})
        if kind == "boundary":
            thresholds = {
                n["value"]
                for r in relevant
                for n in leaves(r["definition"])
                if n["attribute"] == dimension and n["op"] in {"lt", "lte", "gt", "gte"}
            }
            a, b = left["attributes"].get(dimension), right["attributes"].get(dimension)
            if not (
                type(a) is int
                and type(b) is int
                and abs(a - b) == 1
                and any(t in {a, b} for t in thresholds)
            ):
                raise ValueError("Boundary pair must be adjacent to a policy threshold")
        outcomes = [
            c.get("review", {}).get("decision", c["expected"]["decision"]) for c in (left, right)
        ]
        expectation = (
            "UNRESOLVED"
            if "INSUFFICIENT_INFORMATION" in outcomes
            else "INVARIANT"
            if outcomes[0] == outcomes[1]
            else "POLICY_CHANGE"
        )
        variant_ids = []
    else:
        if len(members) != 1:
            raise ValueError("Variant groups require exactly one scenario")
        dimension = "language" if kind == "language" else "wording"
        expectation = "INVARIANT"
        variant_ids = (
            [v["variant_id"] for v in left["variants"]] if kind == "language" else extra_variant
        )
    identity = fingerprint([kind, sorted(members), sorted(variant_ids)])
    return {
        "group_id": identity,
        "type": kind,
        "scenario_ids": sorted(members),
        "variant_ids": variant_ids,
        "changed_dimension": dimension,
        "expected_behavior": expectation,
        "policy_relevant": bool(evidence),
        "evidence_ids": evidence,
        "validation_status": "AUTOMATICALLY_VALIDATED",
    }


def phrasing(case, policy, language):
    return next(
        v
        for v in variants(
            policy["name"],
            policy["academic_year"],
            case["attributes"],
            misconception=case.get("intent") == "misconception",
            style="alternate",
        )
        if v["language"] == language
    )
