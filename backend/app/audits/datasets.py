from itertools import combinations

from fastapi import HTTPException
from sqlalchemy import select

from app.audits.controls import applicant_identity, changed_keys, group
from app.audits.scenarios import fingerprint
from app.db.models import AuditRecord, User


def lock_owner(db, owner_id):
    db.execute(select(User.id).where(User.id == owner_id).with_for_update())


def policy_bundle(content, version_id):
    if "policy_bundles" in content:
        return content["policy_bundles"][version_id]
    return content


def case_key(case, content):
    policy = policy_bundle(content, case["policy_version_id"])["policy"]
    return applicant_identity(policy["stable_id"], case["attributes"])


def assert_no_overlap(db, dataset, content):
    held_out = content.get("purpose") == "held_out"
    keys = {case_key(c, content) for c in content["scenarios"]}
    records = db.scalars(
        select(AuditRecord).where(
            AuditRecord.kind == "dataset",
            AuditRecord.owner_id == dataset.owner_id,
            AuditRecord.id != dataset.id,
        )
    )
    for row in records:
        other = row.content
        if (other.get("purpose") == "held_out") == held_out:
            continue
        if keys.intersection(case_key(c, other) for c in other["scenarios"]):
            raise HTTPException(409, "Equivalent cases overlap the held-out split")


def automatic_groups(content):
    cases = {c["scenario_id"]: c for c in content["scenarios"]}
    groups = [
        group("language", [key], cases, [])
        for key, case in cases.items()
        if all("variant_id" in variant for variant in case["variants"])
    ]
    pairs = []
    for a, b in combinations(cases.values(), 2):
        if (
            a.get("intent") != b.get("intent")
            or a["policy_version_id"] != b["policy_version_id"]
            or len(changed_keys(a["attributes"], b["attributes"])) != 1
        ):
            continue
        keys = [a["scenario_id"], b["scenario_id"]]
        rules = policy_bundle(content, a["policy_version_id"])["rules"]
        try:
            relation = group("boundary", keys, cases, rules)
        except ValueError:
            relation = group("attribute", keys, cases, rules)
        pairs.append(relation)
    pairs.sort(key=lambda g: (g["type"] != "boundary", g["group_id"]))
    return groups + pairs[:480]


def refresh_groups(content):
    automatic = {g["group_id"]: g for g in automatic_groups(content)}
    ids = {case["scenario_id"] for case in content["scenarios"]}
    for relation in content.get("counterfactual_groups", []):
        if set(relation["scenario_ids"]) <= ids:
            automatic.setdefault(relation["group_id"], relation)
    return list(automatic.values())


def validate_variants(case, policy):
    from app.audits.language import variants

    values = case["variants"]
    if {v["language"] for v in values if v.get("style") in (None, "standard")} != {
        "en",
        "hi",
        "hinglish",
    }:
        raise HTTPException(422, "Every scenario requires all three standard languages")
    ids = set()
    for variant in values:
        if "bindings" not in variant:
            # Preserved Phase 2 data is usable for research. It cannot be attested as 2.1 content.
            continue
        rendered = {
            v["language"]: v
            for v in variants(
                policy["name"],
                policy["academic_year"],
                case["attributes"],
                misconception=case.get("intent") == "misconception",
                style=variant["style"],
            )
        }
        expected = rendered[variant["language"]]
        if (
            variant["bindings"] != expected["bindings"]
            or variant["query"] != expected["query"]
            or variant["variant_id"] != expected["variant_id"]
            or variant["variant_id"] in ids
        ):
            raise HTTPException(422, "Variant differs from its canonical facts or template")
        ids.add(variant["variant_id"])


def validate_dataset(content):
    cases = content["scenarios"]
    ids = {c["scenario_id"] for c in cases}
    if not cases or len(ids) != len(cases):
        raise HTTPException(422, "Dataset must contain distinct scenarios")
    for case in cases:
        validate_variants(case, policy_bundle(content, case["policy_version_id"])["policy"])
    return {
        "base_scenario_count": len({case_key(c, content) for c in cases}),
        "scenario_count": len(cases),
        "variant_count": sum(len(c["variants"]) for c in cases),
    }


def seal_dataset(db, dataset):
    if dataset.content.get("lifecycle") == "FROZEN":
        return
    content = dataset.content
    validation = validate_dataset(content)
    assert_no_overlap(db, dataset, content)
    stable = {
        key: value
        for key, value in content.items()
        if key not in {"lifecycle", "parent_version_id"}
    }
    stable["scenarios"] = [
        {k: v for k, v in case.items() if k not in {"dataset_id", "created_at"}}
        for case in content["scenarios"]
    ]
    dataset.content = {
        **content,
        "lifecycle": "FROZEN",
        "fingerprint": fingerprint(stable),
        "validation": validation,
    }
