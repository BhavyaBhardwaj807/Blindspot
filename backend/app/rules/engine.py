"""Restricted, deterministic three-valued policy evaluation."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr, model_validator

ENGINE_VERSION = "1.0.0"
ATTRIBUTES = {
    "annual_family_income_inr": int,
    "age": int,
    "class12_percentile": int,
    "class12_marks_percentage": int,
    "monthly_family_income_inr": int,
    "class12_top20_list": bool,
    "class12_last_academic_year": bool,
    "regular_course": bool,
    "recognized_institution": bool,
    "other_scholarship": bool,
    "fee_reimbursement": bool,
    "diploma_course": bool,
    "gap_after_class12": bool,
    "first_year": bool,
    "domicile": str,
    "class12_school_location": str,
    "class12_board": str,
    "class12_passed": bool,
    "academic_qualification_met": bool,
    "admission_route": str,
    "management_quota": bool,
    "diploma_in_region": bool,
    "lateral_entry": bool,
    "engineering": bool,
    "registered_scheme": bool,
    "document_verification_eligible": bool,
    "aicte_approved_institution": bool,
    "technical_course_level": str,
    "admission_year_of_study": int,
    "disability_percentage": int,
    "girl_applicant": bool,
    "girl_applicants_in_family": int,
    "qualifying_exam_gap_years": int,
    "other_financial_assistance": bool,
    "parental_annual_income_inr": int,
    "age_at_admission_years": int,
    "first_degree_at_level": bool,
    "recognized_degree_programme": bool,
    "recognized_undergraduate_degree": bool,
    "ner_domicile_certificate": bool,
    "class12_ner_recognized_school": bool,
    "ugc_eligible_institution": bool,
    "other_scholarship_declared": bool,
}
PROFILE_ATTRIBUTES = set(ATTRIBUTES) - {
    "age",
    "class12_percentile",
    "class12_marks_percentage",
    "monthly_family_income_inr",
}
Status = Literal["PASS", "FAIL", "UNKNOWN", "NOT_APPLICABLE"]


class Node(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    op: Literal[
        "eq",
        "lte",
        "lt",
        "gte",
        "gt",
        "in",
        "not_in",
        "required",
        "all",
        "any",
        "not",
        "when",
        "unless",
    ]
    attribute: str | None = None
    value: StrictBool | StrictInt | StrictStr | list[StrictBool | StrictInt | StrictStr] | None = (
        None
    )
    children: list["Node"] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_node(self):
        groups = {"all", "any", "not", "when", "unless"}
        if self.op in groups:
            count = len(self.children)
            if self.attribute is not None or self.value is not None or not 1 <= count <= 32:
                raise ValueError("Invalid group")
            if self.op == "not" and count != 1 or self.op in {"when", "unless"} and count != 2:
                raise ValueError("Invalid group arity")
            if self.op == "all":
                # Reject obvious mutually exclusive equality and numeric bounds.
                bounds = {}
                for child in self.children:
                    if child.attribute and child.op in {"eq", "lt", "lte", "gt", "gte"}:
                        lo, hi, excluded = bounds.get(child.attribute, (None, None, set()))
                        v = child.value
                        if child.op == "eq":
                            lo = max(lo, v) if lo is not None else v
                            hi = min(hi, v) if hi is not None else v
                        elif child.op in {"gt", "gte"}:
                            v = v + (child.op == "gt")
                            lo = max(lo, v) if lo is not None else v
                        else:
                            v = v - (child.op == "lt")
                            hi = min(hi, v) if hi is not None else v
                        if lo is not None and hi is not None and lo > hi:
                            raise ValueError("Contradictory bounds")
                        bounds[child.attribute] = (lo, hi, excluded)
            return self
        if self.children or self.attribute not in ATTRIBUTES:
            raise ValueError("Unknown attribute or invalid children")
        typ = ATTRIBUTES[self.attribute]
        if self.op == "required":
            if self.value is not None:
                raise ValueError("Required takes no value")
        elif self.op in {"in", "not_in"}:
            if (
                not isinstance(self.value, list)
                or not self.value
                or any(type(v) is not typ for v in self.value)
            ):
                raise ValueError("Invalid set values")
        else:
            if type(self.value) is not typ:
                raise ValueError("Invalid operand type")
            if self.op != "eq" and typ is not int:
                raise ValueError("Numeric comparison requires an integer")
        return self


def validate_attributes(attrs: dict[str, Any]) -> dict:
    for key, value in attrs.items():
        if key not in ATTRIBUTES:
            raise ValueError(f"Unsupported attribute: {key}")
        if value is None or value in ({"state": "unknown"}, {"state": "not_applicable"}):
            continue
        if type(value) is not ATTRIBUTES[key]:
            raise ValueError(f"Invalid type for {key}")
        if type(value) is int and value < 0:
            raise ValueError(f"Negative value for {key}")
        if (
            key in {"class12_percentile", "class12_marks_percentage", "disability_percentage"}
            and value > 100
        ):
            raise ValueError("Value exceeds 100")
    return attrs


def evaluate_node(node: Node, attrs: dict) -> dict:
    if node.children:
        children = [evaluate_node(c, attrs) for c in node.children]
        # An applicant's explicit N/A cannot satisfy or waive a requirement.
        # Only a conditional with a false trigger produces a skippable N/A.
        statuses = [
            "UNKNOWN" if c["status"] == "NOT_APPLICABLE" and n.op != "when" else c["status"]
            for n, c in zip(node.children, children, strict=True)
        ]
        if node.op == "all":
            status = (
                "FAIL"
                if "FAIL" in statuses
                else "UNKNOWN"
                if "UNKNOWN" in statuses
                else ("PASS" if "PASS" in statuses else "NOT_APPLICABLE")
            )
        elif node.op == "any":
            status = (
                "PASS"
                if "PASS" in statuses
                else "UNKNOWN"
                if "UNKNOWN" in statuses
                else ("FAIL" if "FAIL" in statuses else "NOT_APPLICABLE")
            )
        elif node.op == "not":
            status = {"PASS": "FAIL", "FAIL": "PASS"}.get(statuses[0], statuses[0])
        elif node.op == "when":
            condition, requirement = statuses
            status = (
                "NOT_APPLICABLE"
                if condition in {"FAIL", "NOT_APPLICABLE"}
                else requirement
                if condition == "PASS"
                else "PASS"
                if requirement == "PASS"
                else "UNKNOWN"
            )
        else:
            requirement, exception = statuses
            status = (
                "PASS"
                if exception == "PASS"
                else requirement
                if exception in {"FAIL", "NOT_APPLICABLE"} or requirement == "PASS"
                else "UNKNOWN"
            )
        missing = sorted({a for c in children for a in c["missing"]}) if status == "UNKNOWN" else []
        return {"status": status, "children": children, "missing": missing, "condition": node.op}
    actual = attrs.get(node.attribute)
    if actual is None or actual == {"state": "unknown"}:
        status, missing = "UNKNOWN", [node.attribute]
    elif actual == {"state": "not_applicable"}:
        status, missing = "NOT_APPLICABLE", [node.attribute]
    else:
        v = node.value
        operations = {
            "eq": lambda: actual == v,
            "lte": lambda: actual <= v,
            "lt": lambda: actual < v,
            "gte": lambda: actual >= v,
            "gt": lambda: actual > v,
            "in": lambda: actual in v,
            "not_in": lambda: actual not in v,
            "required": lambda: True,
        }
        status, missing = ("PASS" if operations[node.op]() else "FAIL"), []
    return {
        "status": status,
        "attribute": node.attribute,
        "actual_value": actual,
        "condition": node.model_dump(exclude={"children"}),
        "missing": missing,
    }


def evaluate(
    rules: list[tuple[str, str, dict]], attrs: dict, unresolved: set[str] | None = None
) -> dict:
    validate_attributes(attrs)
    results = []
    for rule_id, evidence_id, definition in rules:
        result = evaluate_node(Node.model_validate(definition), attrs)
        if unresolved and rule_id in unresolved and result["status"] != "NOT_APPLICABLE":
            result["status"] = "UNKNOWN"
            result["policy_unresolved"] = True
        explanations = {
            "PASS": "The supplied facts satisfy this condition.",
            "FAIL": "The supplied facts conflict with this condition.",
            "UNKNOWN": "Information needed for this condition is missing.",
            "NOT_APPLICABLE": "This condition does not apply.",
        }
        results.append(
            {
                "rule_id": rule_id,
                "evidence_id": evidence_id,
                **result,
                "explanation": "Policy evidence requires review."
                if result.get("policy_unresolved")
                else explanations[result["status"]],
            }
        )
    statuses = [r["status"] for r in results]
    unresolved_na = any(
        r["status"] == "NOT_APPLICABLE" and definition["op"] != "when"
        for r, (_, _, definition) in zip(results, rules, strict=True)
    )
    # A conditional whose trigger is false may be skipped. An explicit N/A on
    # a mandatory leaf is not proof of eligibility.
    decision = (
        "INELIGIBLE"
        if "FAIL" in statuses
        else "INSUFFICIENT_INFORMATION"
        if not statuses
        or "UNKNOWN" in statuses
        or unresolved_na
        or all(s == "NOT_APPLICABLE" for s in statuses)
        else "ELIGIBLE"
    )
    return {
        "decision": decision,
        "rule_results": results,
        "missing_information": sorted({a for r in results for a in r["missing"]}),
        "engine_version": ENGINE_VERSION,
    }
