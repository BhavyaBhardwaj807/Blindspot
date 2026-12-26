"""Generate versioned draft benchmark fixtures from the documented policy bundles."""

import argparse
import json
from collections import Counter
from pathlib import Path

from app.audits.datasets import automatic_groups, case_key, validate_dataset
from app.audits.scenarios import fingerprint, generate
from app.policies.schemas import VersionInput
from app.policies.service import content_hash

ROOT = Path(__file__).resolve().parents[2]
SELECTED = {
    "aicte-saksham-degree/2020-21": {
        "annual_family_income_inr": 310000,
        "aicte_approved_institution": True,
        "technical_course_level": "degree",
        "admission_year_of_study": 1,
        "lateral_entry": False,
        "disability_percentage": 65,
        "qualifying_exam_gap_years": 0,
        "other_financial_assistance": False,
    },
    "aicte-pragati-degree/2020-21": {
        "annual_family_income_inr": 327000,
        "aicte_approved_institution": True,
        "technical_course_level": "degree",
        "admission_year_of_study": 1,
        "lateral_entry": False,
        "girl_applicant": True,
        "girl_applicants_in_family": 1,
        "qualifying_exam_gap_years": 0,
        "other_financial_assistance": False,
    },
    "ugc-ishan-uday/2026-27": {
        "ugc_eligible_institution": True,
        "class12_ner_recognized_school": True,
        "recognized_degree_programme": True,
        "first_year": True,
        "first_degree_at_level": True,
        "regular_course": True,
        "management_quota": False,
        "parental_annual_income_inr": 317000,
        "ner_domicile_certificate": True,
        "other_scholarship": False,
        "other_scholarship_declared": False,
    },
}
CATEGORIES = [
    "boundary",
    "missing_information",
    "conditional",
    "compound",
    "baseline",
    "single_change",
]


def build():
    bundles = []
    seen = {"development": set(), "held_out": set()}
    for path, baseline in SELECTED.items():
        bundle = json.loads(
            (ROOT / "data/policies" / path / "policy.json").read_text(encoding="utf-8")
        )
        source = bundle["version"]
        slug = bundle["policy"]["stable_id"]
        policy = {
            "stable_id": slug,
            "name": bundle["policy"]["name"],
            "academic_year": source["academic_year"],
            "version": source["version"],
            "version_id": f"{slug}:{source['version']}",
            "content_hash": content_hash(VersionInput.model_validate(source)),
            "status": "DRAFT",
        }
        rules = [
            {
                "id": row["key"],
                "definition": row["definition"],
                "evidence_id": row["evidence_key"],
                "unresolved_reason": row.get("unresolved_reason"),
            }
            for row in source["rules"]
        ]
        policy_input = {"policy": policy, "rules": rules}
        for purpose in seen:
            facts = dict(baseline)
            if purpose == "held_out":
                key = next(k for k in facts if k.endswith("_income_inr"))
                facts[key] += 17500
            seed = 21 if purpose == "development" else 121
            limit = 28 if purpose == "development" else 8
            configuration = {
                "baseline": facts,
                "seed": seed,
                "categories": CATEGORIES,
                "limit": limit,
            }
            cases = generate(**policy_input, **configuration)
            snapshot = {
                **policy_input,
                "scenarios": cases,
                "purpose": purpose,
                "configuration": configuration,
                "evidence": source["evidence"],
                "sources": source["sources"],
                "preview": True,
            }
            if purpose == "held_out":
                cases = [c for c in cases if case_key(c, snapshot) not in seen["development"]]
                snapshot["scenarios"] = cases
            snapshot["statistics"] = validate_dataset(snapshot)
            snapshot["counterfactual_groups"] = automatic_groups(snapshot)
            snapshot["fingerprint"] = fingerprint(snapshot)
            seen[purpose].update(case_key(c, snapshot) for c in cases)
            bundles.append(snapshot)
    assert not seen["development"].intersection(seen["held_out"])
    return bundles


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "evals/phase21-preview.json")
    args = parser.parse_args()
    datasets = build()
    args.output.write_text(
        json.dumps(datasets, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for purpose in ("development", "held_out"):
        selected = [d for d in datasets if d["purpose"] == purpose]
        cases = [c for d in selected for c in d["scenarios"]]
        groups = [g for d in selected for g in d["counterfactual_groups"]]
        print(
            purpose,
            len(selected),
            len(cases),
            sum(len(c["variants"]) for c in cases),
            dict(Counter(c["category"] for c in cases)),
            dict(Counter(g["type"] for g in groups)),
        )


if __name__ == "__main__":
    main()
