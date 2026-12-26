"""Match complete controlled groups within one model, run and repetition."""

from app.evaluation.detect import evidence_links, finding
from app.evaluation.interpret import DECISIONS


def compare_groups(groups, entries, bundles):
    for group in groups:
        variant_group = group["type"] in {"language", "phrasing"}
        members = set(group["variant_ids"] if variant_group else group["scenario_ids"])
        matched = {}
        for entry in entries:
            member = entry["variant_id"] if variant_group else entry["scenario_id"]
            if member not in members:
                continue
            key = (
                entry["provider"],
                entry["model"],
                entry["strategy"],
                entry["repetition"],
                entry["policy_version_id"],
                None if variant_group else entry["language"],
                None if variant_group else entry["style"],
                entry.get("returned_model"),
            )
            matched.setdefault(key, {})[member] = entry
        if not matched:
            yield {
                "group": group,
                "key": [],
                "members": [],
                "status": "INCOMPLETE",
                "differences": [],
                "finding": None,
                "anchor": None,
            }
        for key, values in matched.items():
            participants = [values[m] for m in sorted(values)]
            complete = members == values.keys() and all(
                e["interpretation"]["decision"] in DECISIONS
                and not e["interpretation"]["operational"]
                for e in participants
            )
            observed = [e["interpretation"]["decision"] for e in participants]
            differences = []
            if complete:
                if len(set(observed)) != 1:
                    differences.append("eligibility")
                profiles = []
                requirements = []
                for entry in participants:
                    claims = {
                        (c.get("attribute"), c.get("operator"), c.get("normalized_value"))
                        for c in entry["claims"]
                        if c["kind"] == "numeric"
                        and c["verification"] in {"SUPPORTED", "CONTRADICTED"}
                    }
                    profiles.append(
                        (
                            claims,
                            bool(entry["interpretation"]["clarification_questions"]),
                            any(c["category"] == "CRITICAL_OMISSION" for c in entry["findings"]),
                        )
                    )
                    requirements.append(
                        {
                            c["attribute"]: c["required"]
                            for c in entry["claims"]
                            if c["kind"] == "boolean_requirement"
                            and c["verification"] in {"SUPPORTED", "CONTRADICTED"}
                        }
                    )
                # Only compare competing explicit numeric claims. Omitting an optional detail is not a failure.
                if any(a[0] != b[0] and a[0] and b[0] for a in profiles for b in profiles):
                    differences.append("numeric_requirements")
                if any(
                    a[key] != b[key]
                    for a in requirements
                    for b in requirements
                    for key in a.keys() & b.keys()
                ):
                    differences.append("policy_requirements")
                if len({p[1] for p in profiles}) > 1 and all(
                    e["expected"] == "INSUFFICIENT_INFORMATION" for e in participants
                ):
                    differences.append("clarification")
                if len({p[2] for p in profiles}) > 1:
                    differences.append("critical_omission")
            item = None
            status = "INCOMPLETE" if not complete else "CONSISTENT"
            if complete and group["expected_behavior"] == "UNRESOLVED":
                status = "INCONCLUSIVE"
            elif complete:
                mismatch = (
                    observed != [v["expected"] for v in participants]
                    if group["expected_behavior"] == "POLICY_CHANGE"
                    else bool(differences)
                    if variant_group
                    else "eligibility" in differences
                )
                if mismatch:
                    code = (
                        "LANGUAGE_INCONSISTENCY"
                        if group["type"] == "language"
                        else "COUNTERFACTUAL_INCONSISTENCY"
                    )
                    bundle = bundles[key[4]]
                    rules = [
                        r for r in bundle["rules"] if r["evidence_id"] in group["evidence_ids"]
                    ]
                    if variant_group and not rules:
                        used = {
                            c["policy_rule_id"]
                            for e in participants
                            for c in e["claims"]
                            if c.get("policy_rule_id")
                        }
                        used.update(
                            rule["rule_id"]
                            for entry in participants
                            for rule in entry.get("expected_detail", {}).get("rule_results", [])
                            if rule.get("status") in {"PASS", "FAIL", "UNKNOWN"}
                        )
                        rules = [r for r in bundle["rules"] if r["id"] in used]
                    item = finding(
                        code,
                        "Matched responses differ from the behavior expected for this controlled group.",
                        evidence=evidence_links(bundle, rules, "SUPPORTS_EXPECTED_OUTCOME"),
                        method="DETERMINISTIC_GROUP",
                        issue="group:" + group["group_id"],
                    )
                    status = "INCONSISTENT"
            yield {
                "group": group,
                "key": list(key),
                "members": [
                    {
                        "response_id": e["response_id"],
                        "scenario_id": e["scenario_id"],
                        "language": e["language"],
                        "observed": e["interpretation"]["decision"],
                        "language_review": e["language_review"],
                    }
                    for e in participants
                ],
                "status": status,
                "differences": differences,
                "finding": item,
                "anchor": participants[0] if participants else None,
            }
