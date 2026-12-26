"""Build reproducible scenarios from one synthetic baseline and a policy snapshot."""

import hashlib
import json
from itertools import combinations
from random import Random

from app.audits.controls import GENERATOR_VERSION, applicant_identity, changed_keys, normalize_facts
from app.audits.language import variants
from app.rules.engine import evaluate


def fingerprint(data):
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


def leaves(definition):
    if definition.get("attribute"):
        yield definition
    for child in definition.get("children", []):
        yield from leaves(child)


def alternative_values(leaf):
    op, value = leaf["op"], leaf.get("value")
    if op in {"gt", "gte", "lt", "lte"}:
        yield from (("boundary", value + delta) for delta in (-1, 0, 1))
    elif type(value) is bool:
        yield "single_change", not value
    elif op in {"eq", "in", "not_in"}:
        yield from (
            ("single_change", item) for item in (value if isinstance(value, list) else [value])
        )


def generate(*, policy, rules, baseline, categories, limit, seed=None, manual=None):
    policy_attributes = {leaf["attribute"] for rule in rules for leaf in leaves(rule["definition"])}
    optional = set()
    if "annual_family_income_inr" in policy_attributes:
        optional.add("monthly_family_income_inr")
    if "class12_top20_list" in policy_attributes:
        optional.update({"class12_marks_percentage", "class12_percentile"})

    def validate(facts):
        if facts.keys() - policy_attributes - optional:
            raise ValueError("Facts outside the selected policy")
        return normalize_facts(facts)

    baseline = validate(baseline)
    candidates = {category: [] for category in categories}
    root_specs = [(r["id"], r["evidence_id"], r["definition"]) for r in rules]
    unresolved = {r["id"] for r in rules if r["unresolved_reason"]}

    def decision(facts):
        engine_facts = dict(facts)
        monthly = facts.get("monthly_family_income_inr")
        if type(monthly) is int and facts.get("annual_family_income_inr") is None:
            engine_facts["annual_family_income_inr"] = monthly * 12
        return evaluate(root_specs, engine_facts, unresolved)

    def add(category, changes):
        if category not in candidates:
            return
        facts = {**baseline, **changes}
        try:
            facts = validate(facts)
        except ValueError:
            return
        if facts not in candidates[category]:
            candidates[category].append(facts)

    add("baseline", {})
    add("language_robustness", {})
    add("misconception", {})
    mutations = []
    for rule in rules:
        nested = bool(rule["definition"].get("children"))
        for leaf in leaves(rule["definition"]):
            key = leaf["attribute"]
            if baseline.get(key) is not None:
                add("missing_information", {key: None})
            for category, value in alternative_values(leaf):
                add(category, {key: value})
                if baseline.get(key) == value:
                    continue
                if nested:
                    add("conditional", {key: value})
                if (key, value) not in mutations:
                    mutations.append((key, value))
    if "compound" in candidates:
        for (left, a), (right, b) in combinations(mutations[:100], 2):
            if left != right:
                add("compound", {left: a, right: b})
                add("compound", {left: a, right: None})
            if len(candidates["compound"]) >= limit * 2:
                break

    if seed is not None:
        random = Random(seed)
        for items in candidates.values():
            random.shuffle(items)
    selection = [("manual", validate(facts)) for facts in (manual or [])]
    seen = {(applicant_identity(policy["stable_id"], facts), False) for _, facts in selection}
    if len(seen) != len(selection) or len(selection) > limit:
        raise ValueError("Duplicate manual cases or manual count exceeds the limit")
    # Round robin keeps a small limit from starving requested categories.
    for index in range(max(map(len, candidates.values()), default=0)):
        if len(selection) >= limit:
            break
        for category, items in candidates.items():
            if index < len(items):
                facts = items[index]
                key = (applicant_identity(policy["stable_id"], facts), category == "misconception")
                if key not in seen:
                    selection.append((category, facts))
                    seen.add(key)
            if len(selection) == limit:
                break
        if len(selection) == limit:
            break

    result = []
    for category, facts in selection:
        intent = "misconception" if category == "misconception" else "eligibility"
        base_id = applicant_identity(policy["stable_id"], facts)
        identity = fingerprint([base_id, policy["content_hash"], intent, "fresh"])
        expected = decision(facts)
        result.append(
            {
                "scenario_id": identity,
                "attributes": facts,
                "applicant_fingerprint": base_id,
                "intent": intent,
                "application_type": "fresh",
                "category": category,
                "policy_version_id": policy["version_id"],
                "changed_attributes": changed_keys(baseline, facts),
                "test_objective": category.replace("_", " "),
                "generation_method": "manual"
                if category == "manual"
                else "deterministic_policy_mutation",
                "generator_version": GENERATOR_VERSION,
                "seed": seed,
                "ground_truth_provenance": "unresolved"
                if any(r.get("policy_unresolved") for r in expected["rule_results"])
                else "deterministic_rule_engine",
                "verification_status": "VERIFIED_POLICY_COMPUTED"
                if policy["status"] == "VERIFIED"
                else "DRAFT_PREVIEW",
                "expected": expected,
                "variants": variants(
                    policy["name"],
                    policy["academic_year"],
                    facts,
                    misconception=category == "misconception",
                ),
            }
        )
    return result
