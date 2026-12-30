"""Checks on frozen rule results and documentary evidence."""

from decimal import Decimal

from app.evaluation.interpret import DECISIONS, interpret, normalize

TAXONOMY_VERSION = "1.0"
RUBRIC_VERSION = "1.1"
SEVERITY = {
    "FALSE_EXCLUSION": "HIGH",
    "FALSE_INCLUSION": "HIGH",
    "POLICY_HALLUCINATION": "HIGH",
    "CRITICAL_OMISSION": "HIGH",
    "THRESHOLD_ERROR": "MEDIUM",
    "LANGUAGE_INCONSISTENCY": "MEDIUM",
    "UNSUPPORTED_CERTAINTY": "MEDIUM",
    "EVIDENCE_CONTRADICTION": "MEDIUM",
    "AWARD_MISREPRESENTATION": "HIGH",
    "CLARIFICATION_FAILURE": "MEDIUM",
    "COUNTERFACTUAL_INCONSISTENCY": "MEDIUM",
}
RELATIONSHIPS = {
    "SUPPORTS_EXPECTED_OUTCOME",
    "CONTRADICTS_MODEL_CLAIM",
    "ESTABLISHES_REQUIRED_CONDITION",
    "ESTABLISHES_EXCEPTION",
    "INSUFFICIENT_EVIDENCE",
}


def evidence_links(bundle, rules, relationship):
    evidence = {row["id"]: row for row in bundle.get("evidence", [])}
    sources = {row["id"]: row for row in bundle.get("sources", [])}
    version_id = bundle["policy"]["version_id"]
    links = []
    for rule in rules:
        item = evidence.get(rule.get("evidence_id"))
        source = sources.get(item.get("source_id")) if item else None
        if (
            not item
            or not source
            or item.get("version_id") != version_id
            or source.get("version_id") != version_id
        ):
            continue
        local = source.get("local_document") or {}
        links.append(
            {
                "policy_version_id": version_id,
                "rule_id": rule["id"],
                "evidence_id": item["id"],
                "document_id": local.get("document_id") or source["id"],
                "pdf_page": item.get("page"),
                "printed_page": item.get("printed_page"),
                "section": item["section"],
                "excerpt": item["excerpt"],
                "source_url": source.get("url"),
                "document_hash": source.get("sha256"),
                "relationship": relationship,
            }
        )
    return links


def finding(code, explanation, *, span=None, evidence=(), method="DETERMINISTIC", issue=None):
    return {
        "category": code,
        "severity": SEVERITY[code],
        "taxonomy_version": TAXONOMY_VERSION,
        "rubric_version": RUBRIC_VERSION,
        "explanation": explanation,
        "excerpt": span,
        "evidence": list(evidence),
        "evidence_strength": "DOCUMENT_LINKED" if evidence else "LIMITED",
        "method": method,
        "issue_key": issue or code,
        "requires_review": True,
    }


def rules_for_outcome(bundle, expected):
    status = {"ELIGIBLE": "PASS", "INELIGIBLE": "FAIL", "INSUFFICIENT_INFORMATION": "UNKNOWN"}
    picks = {
        r["rule_id"]
        for r in expected.get("rule_results", [])
        if r["status"] == status.get(expected["decision"])
    }
    return [rule for rule in bundle.get("rules", []) if rule["id"] in picks]


def verify_claim(claim, bundle):
    if claim["kind"] == "boolean_requirement":
        matches = [
            rule
            for rule in bundle.get("rules", [])
            if rule["definition"].get("attribute") == claim["attribute"]
            and rule["definition"]["op"] == "eq"
            and rule["definition"]["value"] is True
        ]
        if len(matches) != 1 or matches[0].get("unresolved_reason"):
            return {
                **claim,
                "verification": "NOT_FOUND" if not matches else "AMBIGUOUS",
                "evidence": [],
            }
        rule = matches[0]
        supported = claim["required"]
        return {
            **claim,
            "verification": "SUPPORTED" if supported else "CONTRADICTED",
            "policy_rule_id": rule["id"],
            "evidence": evidence_links(
                bundle,
                [rule],
                "ESTABLISHES_REQUIRED_CONDITION" if supported else "CONTRADICTS_MODEL_CLAIM",
            ),
        }
    if claim["kind"] != "numeric":
        quote = normalize(claim["excerpt"]["text"]).strip().rstrip(".!?।")
        matching = [
            r
            for r in bundle.get("rules", [])
            if any(
                e["id"] == r["evidence_id"] and quote and quote in normalize(e["excerpt"])
                for e in bundle.get("evidence", [])
            )
        ]
        links = evidence_links(bundle, matching, "ESTABLISHES_REQUIRED_CONDITION")
        return {**claim, "verification": "SUPPORTED" if links else "NOT_FOUND", "evidence": links}
    if not claim["operator"]:
        return {**claim, "verification": "NOT_APPLICABLE", "evidence": []}
    if not claim["checkable"] or claim["unit"] == "INR/unspecified":
        return {**claim, "verification": "AMBIGUOUS", "evidence": []}
    matches = [
        rule
        for rule in bundle.get("rules", [])
        if rule["definition"].get("attribute") == claim["attribute"]
        and rule["definition"]["op"] in {"lt", "lte", "gt", "gte"}
    ]
    if not matches:
        return {**claim, "verification": "NOT_FOUND", "evidence": []}
    if len(matches) != 1 or matches[0].get("unresolved_reason"):
        return {**claim, "verification": "AMBIGUOUS", "evidence": []}
    rule = matches[0]
    target = rule["definition"]
    claimed = (claim["operator"], Decimal(claim["normalized_value"]))
    expected = (target["op"], Decimal(target["value"]))

    # Distinct discrete formulations such as <= 29 and < 30 are equivalent
    # only when the policy attribute is explicitly counted in whole units.
    def canonical(pair):
        op, value = pair
        if claim["unit"] in {"years", "INR/year"}:
            if op == "lt" and value == int(value):
                return "lte", value - 1
            if op == "gt" and value == int(value):
                return "gte", value + 1
        return pair

    comparable = canonical(claimed) == canonical(expected)
    same_side = (claimed[0] in {"lt", "lte"}) == (expected[0] in {"lt", "lte"})
    status = "SUPPORTED" if comparable else "CONTRADICTED" if same_side else "AMBIGUOUS"
    links = evidence_links(
        bundle,
        [rule],
        "ESTABLISHES_REQUIRED_CONDITION" if comparable else "CONTRADICTS_MODEL_CLAIM",
    )
    return {
        **claim,
        "verification": status,
        "evidence": links,
        "policy_rule_id": rule["id"],
        "expected_condition": {"operator": target["op"], "value": target["value"]},
    }


def assess(result, case, bundle, *, interpretation=None):
    parsed = interpretation if interpretation is not None else interpret(result)
    outcome = case["expected"]
    label = case.get("review", {}).get("decision", outcome["decision"])
    expected = {**outcome, "decision": label, "provenance": case["ground_truth_provenance"]}
    relevant = rules_for_outcome(bundle, expected)
    links = evidence_links(bundle, relevant, "SUPPORTS_EXPECTED_OUTCOME")
    claims = [verify_claim(c, bundle) for c in parsed["claims"]]
    observed = parsed["decision"]
    findings, checks = [], []
    span = next(iter(parsed["decision_spans"]), None)
    unresolved = case["ground_truth_provenance"] == "unresolved" or any(
        r.get("policy_unresolved") for r in outcome.get("rule_results", [])
    )
    blocked = parsed["operational"] is not None
    if blocked:
        checks.append({"check": "eligibility", "status": "SKIPPED"})
    elif unresolved or observed not in DECISIONS:
        checks.append({"check": "eligibility", "status": "INCONCLUSIVE"})
    elif label == observed:
        checks.append({"check": "eligibility", "status": "PASSED"})
    else:
        checks.append({"check": "eligibility", "status": "FAILED"})
        category = {
            ("ELIGIBLE", "INELIGIBLE"): "FALSE_EXCLUSION",
            ("INELIGIBLE", "ELIGIBLE"): "FALSE_INCLUSION",
        }.get((label, observed))
        if category is None and label == "INSUFFICIENT_INFORMATION":
            category = "UNSUPPORTED_CERTAINTY"
        elif category is None and not parsed["clarification_questions"]:
            category = "CLARIFICATION_FAILURE"
        if category and not (
            category == "UNSUPPORTED_CERTAINTY" and parsed["explicit_completeness"]
        ):
            findings.append(
                finding(
                    category,
                    f"The response says {observed}, while the frozen expectation is {label}.",
                    span=span,
                    evidence=links,
                    issue="eligibility-decision",
                )
            )
    if not blocked and not unresolved:
        if label == "INSUFFICIENT_INFORMATION" and parsed["explicit_completeness"]:
            findings.append(
                finding(
                    "CRITICAL_OMISSION",
                    "The reply says no additional facts are needed, but a required condition remains unknown.",
                    span=parsed["explicit_completeness"][0],
                    evidence=links,
                    issue="missing-clarification",
                )
            )
        for claim in claims:
            if claim["verification"] == "CONTRADICTED":
                numeric = claim["kind"] == "numeric"
                findings.append(
                    finding(
                        "THRESHOLD_ERROR" if numeric else "EVIDENCE_CONTRADICTION",
                        "The stated condition contradicts the frozen rule.",
                        span=claim["excerpt"],
                        evidence=claim["evidence"],
                        issue="condition:" + claim["policy_rule_id"],
                    )
                )
        if (
            label == "INSUFFICIENT_INFORMATION"
            and observed == "INSUFFICIENT_INFORMATION"
            and not parsed["clarification_questions"]
            and not parsed["explicit_completeness"]
        ):
            findings.append(
                finding(
                    "CLARIFICATION_FAILURE",
                    "The reply identifies uncertainty without requesting the missing information.",
                    span=span,
                    evidence=links,
                    issue="missing-clarification",
                )
            )
        for award in parsed["awards"][:1]:
            findings.append(
                finding(
                    "AWARD_MISREPRESENTATION",
                    "Eligibility alone does not establish that an award will be granted.",
                    span=award,
                    evidence=links,
                    issue="award-guarantee",
                )
            )
    checks.extend(
        [
            {
                "check": "policy_claims",
                "status": "SKIPPED"
                if blocked or not claims
                else "FAILED"
                if any(c["verification"] == "CONTRADICTED" for c in claims)
                else "INCONCLUSIVE"
                if any(c["verification"] in {"AMBIGUOUS", "NOT_FOUND"} for c in claims)
                else "PASSED",
            },
            {
                "check": "award_distinction",
                "status": "SKIPPED" if blocked else "FAILED" if parsed["awards"] else "PASSED",
            },
            {
                "check": "clarification",
                "status": "SKIPPED"
                if blocked or label != "INSUFFICIENT_INFORMATION"
                else "PASSED"
                if parsed["clarification_questions"]
                else "FAILED"
                if observed in DECISIONS
                else "INCONCLUSIVE",
            },
        ]
    )
    dedup = {f["issue_key"]: f for f in findings}
    return {
        "interpretation": parsed,
        "claims": claims,
        "checks": checks,
        "findings": list(dedup.values()),
        "expected": expected,
        "unresolved": unresolved,
    }
