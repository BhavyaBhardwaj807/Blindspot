from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api import Payload, require_row, row_dict
from app.audits.controls import group, phrasing
from app.audits.datasets import (
    assert_no_overlap,
    automatic_groups,
    lock_owner,
    policy_bundle,
    refresh_groups,
    seal_dataset,
    validate_dataset,
    validate_variants,
)
from app.audits.plans import ExperimentInput, create_units, normalized_config, preview
from app.audits.scenarios import fingerprint, generate
from app.auth.security import current_user
from app.db.models import (
    AuditRecord,
    Evidence,
    ExecutionUnit,
    Policy,
    PolicySource,
    PolicyVersion,
    Rule,
    User,
)
from app.db.session import get_db

router = APIRouter(prefix="/api/audit", tags=["Audit Lab"])
Category = Literal[
    "baseline",
    "boundary",
    "single_change",
    "missing_information",
    "conditional",
    "compound",
    "misconception",
    "language_robustness",
]
DEFAULT_CATEGORIES = [
    "baseline",
    "boundary",
    "single_change",
    "missing_information",
    "conditional",
    "compound",
    "misconception",
    "language_robustness",
]


class DatasetInput(Payload):
    policy_version_id: str
    baseline: dict
    preview: bool = False
    categories: list[Category] = Field(
        default_factory=lambda: DEFAULT_CATEGORIES.copy(), min_length=1, max_length=8
    )
    limit: int = Field(default=40, ge=1, le=120)
    manual_scenarios: list[dict] = Field(default_factory=list, max_length=120)
    purpose: Literal["development", "regression", "held_out", "demonstration"] = "development"
    seed: int | None = None
    name: str = Field(default="Scholarship scenarios", min_length=1, max_length=160)


def owned_record(db, key, kind, user):
    row = db.scalar(
        select(AuditRecord).where(
            AuditRecord.id == key, AuditRecord.owner_id == user.id, AuditRecord.kind == kind
        )
    )
    if row is None:
        raise HTTPException(404, "Audit record not found")
    return row


@router.post("/datasets", status_code=201)
def create_dataset(
    data: DatasetInput, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    lock_owner(db, user.id)
    version = db.scalar(
        select(PolicyVersion)
        .where(PolicyVersion.id == data.policy_version_id)
        .with_for_update(read=True)
    )
    if version is None:
        raise HTTPException(404, "Policy version not found")
    if version.status != "VERIFIED" and not data.preview:
        raise HTTPException(409, "Nonverified policies require preview")
    policy = require_row(db, Policy, version.policy_id)
    policy_snapshot = {
        "version_id": version.id,
        "version": version.version,
        "name": policy.name,
        "stable_id": policy.stable_id,
        "academic_year": version.academic_year,
        "status": version.status,
        "content_hash": version.content_hash,
    }
    rules = [
        {
            "id": r.stable_id,
            "evidence_id": r.evidence_id,
            "definition": r.definition,
            "unresolved_reason": r.unresolved_reason,
        }
        for r in db.scalars(
            select(Rule).where(Rule.version_id == version.id).order_by(Rule.stable_id)
        )
    ]
    try:
        scenarios = generate(
            policy=policy_snapshot,
            rules=rules,
            baseline=data.baseline,
            categories=list(dict.fromkeys(data.categories)),
            limit=data.limit,
            seed=data.seed,
            manual=data.manual_scenarios,
        )
    except ValueError as exc:
        raise HTTPException(422, "Baseline does not match the policy attributes") from exc
    if not scenarios:
        raise HTTPException(422, "No cases could be generated for the selected categories")
    row = AuditRecord(
        owner_id=user.id,
        version_id=version.id,
        kind="dataset",
        content={
            "policy": policy_snapshot,
            "lifecycle": "DRAFT",
            "purpose": data.purpose,
            "name": data.name,
            "configuration": data.model_dump(),
            "preview": data.preview or version.status != "VERIFIED",
            "rules": rules,
            "evidence": [
                row_dict(e)
                for e in db.scalars(
                    select(Evidence)
                    .where(Evidence.version_id == version.id)
                    .order_by(Evidence.stable_id)
                )
            ],
            "sources": [
                row_dict(s)
                for s in db.scalars(
                    select(PolicySource)
                    .where(PolicySource.version_id == version.id)
                    .order_by(PolicySource.id)
                )
            ],
        },
    )
    for item in row.content["evidence"] + row.content["sources"]:
        item["created_at"] = item["created_at"].isoformat()
    db.add(row)
    db.flush()
    rows = []
    for item in scenarios:
        record = {**item, "dataset_id": row.id, "created_at": row.created_at.isoformat()}
        if row.content["preview"]:
            record["verification_status"] = "DRAFT_PREVIEW"
        rows.append(record)
    row.content = {**row.content, "scenarios": rows}
    row.content = {**row.content, "counterfactual_groups": automatic_groups(row.content)}
    assert_no_overlap(db, row, row.content)
    db.commit()
    return row_dict(row)


def draft_only(record):
    if record.content.get("lifecycle", "DRAFT") != "DRAFT":
        raise HTTPException(409, "Create a new version to change this record")


def scenario_in(dataset, scenario_id):
    for case in dataset.content["scenarios"]:
        if case["scenario_id"] == scenario_id:
            return case
    raise HTTPException(404, "Scenario not found")


class CombineInput(Payload):
    dataset_ids: list[str] = Field(min_length=2, max_length=8)
    name: str = Field(min_length=1, max_length=160)


@router.post("/datasets/combine", status_code=201)
def combine_datasets(
    data: CombineInput, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    lock_owner(db, user.id)
    sources = [owned_record(db, key, "dataset", user) for key in dict.fromkeys(data.dataset_ids)]
    if len(sources) < 2 or any(r.content.get("lifecycle") != "FROZEN" for r in sources):
        raise HTTPException(409, "Combine at least two distinct frozen datasets")
    purposes = {r.content.get("purpose", "development") for r in sources}
    if len(purposes) != 1:
        raise HTTPException(409, "Combined datasets must have the same purpose")
    bundles, cases = {}, {}
    for source in sources:
        for case in source.content["scenarios"]:
            version_id = case["policy_version_id"]
            bundle = policy_bundle(source.content, version_id)
            snapshot = {k: bundle[k] for k in ("policy", "rules", "evidence", "sources")}
            if version_id in bundles and bundles[version_id] != snapshot:
                raise HTTPException(409, "A policy version has conflicting snapshots")
            bundles[version_id] = snapshot
            existing = cases.setdefault(case["scenario_id"], case)
            if any(
                existing.get(k) != case.get(k)
                for k in ("variants", "expected", "review", "ground_truth_provenance")
            ):
                raise HTTPException(409, "Equivalent scenarios have conflicting snapshots")
    if len(cases) > 120 or len(bundles) > 8:
        raise HTTPException(422, "Combined dataset exceeds scenario or policy limits")
    row = AuditRecord(
        owner_id=user.id,
        version_id=sources[0].version_id,
        kind="dataset",
        content={
            "name": data.name,
            "policy_bundles": bundles,
            "purpose": purposes.pop(),
            "lifecycle": "DRAFT",
            "preview": any(r.content.get("preview") for r in sources),
            "configuration": {"source_dataset_ids": [r.id for r in sources]},
            "scenarios": list(cases.values()),
        },
    )
    db.add(row)
    db.flush()
    snapshot = {**row.content, "scenarios": [{**c, "dataset_id": row.id} for c in cases.values()]}
    row.content = {**snapshot, "counterfactual_groups": automatic_groups(snapshot)}
    assert_no_overlap(db, row, row.content)
    db.commit()
    return row_dict(row)


@router.post("/datasets/{dataset_id}/validate")
def check_dataset(
    dataset_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    dataset = owned_record(db, dataset_id, "dataset", user)
    assert_no_overlap(db, dataset, dataset.content)
    return validate_dataset(dataset.content)


@router.post("/datasets/{dataset_id}/freeze")
def freeze_dataset(
    dataset_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    lock_owner(db, user.id)
    dataset = owned_record(db, dataset_id, "dataset", user)
    seal_dataset(db, dataset)
    db.commit()
    return row_dict(dataset)


@router.get("/datasets/{dataset_id}/export")
def export_dataset(
    dataset_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    dataset = owned_record(db, dataset_id, "dataset", user)
    if dataset.content.get("lifecycle") != "FROZEN":
        raise HTTPException(409, "Freeze this dataset before exporting")
    return row_dict(dataset)


class DatasetRevision(Payload):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    scenario_ids: list[str] = Field(default_factory=list, max_length=120)


@router.post("/datasets/{dataset_id}/versions", status_code=201)
def revise_dataset(
    dataset_id: str,
    data: DatasetRevision,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    lock_owner(db, user.id)
    source = owned_record(db, dataset_id, "dataset", user)
    if source.content.get("lifecycle") != "FROZEN":
        raise HTTPException(409, "Freeze the source version before revising it")
    cases = (
        [scenario_in(source, key) for key in dict.fromkeys(data.scenario_ids)]
        if data.scenario_ids
        else source.content["scenarios"]
    )
    inherited = {k: v for k, v in source.content.items() if k not in {"fingerprint", "validation"}}
    row = AuditRecord(
        owner_id=user.id,
        version_id=source.version_id,
        kind="dataset",
        content={
            **inherited,
            "lifecycle": "DRAFT",
            "parent_version_id": source.id,
            "name": data.name or inherited.get("name", "Scholarship scenarios"),
            "scenarios": cases,
        },
    )
    db.add(row)
    db.flush()
    row.content = {**row.content, "scenarios": [{**case, "dataset_id": row.id} for case in cases]}
    row.content = {**row.content, "counterfactual_groups": refresh_groups(row.content)}
    assert_no_overlap(db, row, row.content)
    db.commit()
    return row_dict(row)


class ManualScenario(Payload):
    attributes: dict
    intent: Literal["eligibility", "misconception"] = "eligibility"
    policy_version_id: str | None = None


@router.post("/datasets/{dataset_id}/scenarios", status_code=201)
def add_scenario(
    dataset_id: str,
    data: ManualScenario,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    lock_owner(db, user.id)
    dataset = owned_record(db, dataset_id, "dataset", user)
    draft_only(dataset)
    content = dataset.content
    version_id = data.policy_version_id or dataset.version_id
    if version_id not in content.get("policy_bundles", {dataset.version_id: content}):
        raise HTTPException(422, "Policy version is outside this dataset")
    bundle = policy_bundle(content, version_id)
    if len(content["scenarios"]) >= 120:
        raise HTTPException(422, "Dataset scenario limit reached")
    try:
        case = generate(
            policy=bundle["policy"],
            rules=bundle["rules"],
            baseline=data.attributes,
            categories=[] if data.intent == "eligibility" else ["misconception"],
            manual=[data.attributes] if data.intent == "eligibility" else [],
            limit=1,
        )[0]
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if any(c["scenario_id"] == case["scenario_id"] for c in content["scenarios"]):
        raise HTTPException(409, "Equivalent scenario already exists")
    case.update(
        dataset_id=dataset.id, created_at=dataset.created_at.isoformat(), generation_method="manual"
    )
    updated = {**content, "scenarios": [*content["scenarios"], case]}
    assert_no_overlap(db, dataset, updated)
    dataset.content = {**updated, "counterfactual_groups": refresh_groups(updated)}
    db.commit()
    return case


@router.get("/datasets/{dataset_id}/scenarios/{scenario_id}")
def get_scenario(
    dataset_id: str,
    scenario_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return scenario_in(owned_record(db, dataset_id, "dataset", user), scenario_id)


@router.delete("/datasets/{dataset_id}/scenarios/{scenario_id}", status_code=204)
def remove_scenario(
    dataset_id: str,
    scenario_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    lock_owner(db, user.id)
    dataset = owned_record(db, dataset_id, "dataset", user)
    draft_only(dataset)
    scenario_in(dataset, scenario_id)
    content = {
        **dataset.content,
        "scenarios": [c for c in dataset.content["scenarios"] if c["scenario_id"] != scenario_id],
    }
    dataset.content = {**content, "counterfactual_groups": refresh_groups(content)}
    db.commit()


@router.get("/datasets/{dataset_id}/scenarios/{scenario_id}/variants")
def list_variants(
    dataset_id: str,
    scenario_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    dataset = owned_record(db, dataset_id, "dataset", user)
    case = scenario_in(dataset, scenario_id)
    validate_variants(case, policy_bundle(dataset.content, case["policy_version_id"])["policy"])
    return case["variants"]


@router.get("/datasets/{dataset_id}/counterfactuals")
def list_counterfactuals(
    dataset_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return owned_record(db, dataset_id, "dataset", user).content.get("counterfactual_groups", [])


class CounterfactualInput(Payload):
    type: Literal["boundary", "attribute", "language", "phrasing"]
    scenario_ids: list[str] = Field(min_length=1, max_length=2)
    language: Literal["en", "hi", "hinglish"] = "en"


@router.post("/datasets/{dataset_id}/counterfactuals", status_code=201)
def add_counterfactual(
    dataset_id: str,
    data: CounterfactualInput,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    lock_owner(db, user.id)
    dataset = owned_record(db, dataset_id, "dataset", user)
    draft_only(dataset)
    content = dataset.content
    cases = {c["scenario_id"]: c for c in content["scenarios"]}
    first = scenario_in(dataset, data.scenario_ids[0])
    bundle = policy_bundle(content, first["policy_version_id"])
    alternates = None
    changed_case = None
    if data.type == "phrasing":
        case = scenario_in(dataset, data.scenario_ids[0])
        base = next(
            (
                v
                for v in case["variants"]
                if v["language"] == data.language and v.get("style") == "standard"
            ),
            None,
        )
        if base is None:
            raise HTTPException(
                409, "Generate a current-template scenario before creating phrasing controls"
            )
        alternate = phrasing(case, bundle["policy"], data.language)
        alternates = [base["variant_id"], alternate["variant_id"]]
        if not any(v["variant_id"] == alternate["variant_id"] for v in case["variants"]):
            changed_case = {**case, "variants": [*case["variants"], alternate]}
            validate_variants(changed_case, bundle["policy"])
    try:
        relation = group(
            data.type, data.scenario_ids, cases, bundle["rules"], extra_variant=alternates
        )
    except (ValueError, KeyError) as exc:
        raise HTTPException(422, "Invalid controlled counterfactual members") from exc
    existing = content.get("counterfactual_groups", [])
    if relation["group_id"] in {g["group_id"] for g in existing}:
        return relation
    if len(existing) >= 650:
        raise HTTPException(422, "Dataset counterfactual limit reached")
    scenarios = [
        changed_case if changed_case and c["scenario_id"] == changed_case["scenario_id"] else c
        for c in cases.values()
    ]
    dataset.content = {
        **content,
        "scenarios": scenarios,
        "counterfactual_groups": [*existing, relation],
    }
    db.commit()
    return relation


class ReviewInput(Payload):
    decision: Literal["ELIGIBLE", "INELIGIBLE", "INSUFFICIENT_INFORMATION"]
    evidence_ids: list[str] = Field(min_length=1, max_length=100)
    reviewer_reference: str = Field(min_length=3, max_length=500)
    independently_verified: bool = False
    reviewed_variant_ids: list[str] = Field(default_factory=list, max_length=12)


@router.post("/datasets/{dataset_id}/scenarios/{scenario_id}/review")
def record_review(
    dataset_id: str,
    scenario_id: str,
    data: ReviewInput,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    if user.role != "policy_administrator":
        raise HTTPException(403, "A policy administrator must record the independent review")
    lock_owner(db, user.id)
    dataset = owned_record(db, dataset_id, "dataset", user)
    draft_only(dataset)
    case = scenario_in(dataset, scenario_id)
    content = dataset.content
    bundle = policy_bundle(content, case["policy_version_id"])
    if case["ground_truth_provenance"] == "unresolved":
        raise HTTPException(409, "Unresolved rules require policy correction before review")
    if set(data.evidence_ids) - {e["id"] for e in bundle["evidence"]}:
        raise HTTPException(422, "Evidence must belong to this policy snapshot")
    if set(data.reviewed_variant_ids) - {v.get("variant_id") for v in case["variants"]}:
        raise HTTPException(422, "Variant must belong to this scenario")
    if data.reviewed_variant_ids and not data.independently_verified:
        raise HTTPException(422, "Variant review requires independent verification")
    validate_variants(case, bundle["policy"])
    updated = {
        **case,
        "ground_truth_provenance": "human_verified"
        if data.independently_verified
        else "independently_derived",
        "review": {**data.model_dump(), "recorded_by": user.id},
        "variants": [
            {**v, "validation_status": "INDEPENDENTLY_REVIEWED"}
            if v.get("variant_id") in data.reviewed_variant_ids
            else v
            for v in case["variants"]
        ],
    }
    replacement = {
        **content,
        "scenarios": [
            updated if c["scenario_id"] == scenario_id else c for c in content["scenarios"]
        ],
    }
    # Preserve user-authored phrasing relations and recompute label-dependent expectations.
    cases = {c["scenario_id"]: c for c in replacement["scenarios"]}
    groups = [
        group(
            g["type"],
            g["scenario_ids"],
            cases,
            policy_bundle(content, cases[g["scenario_ids"][0]]["policy_version_id"])["rules"],
        )
        if g["type"] in {"attribute", "boundary"}
        else g
        for g in content.get("counterfactual_groups", [])
    ]
    dataset.content = {**replacement, "counterfactual_groups": groups}
    db.commit()
    return updated


@router.post("/experiments/preview")
def preview_experiment(
    data: ExperimentInput, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    dataset = owned_record(db, data.dataset_id, "dataset", user)
    return preview(db, dataset, normalized_config(data))[0]


def materialize(db, row, dataset):
    if row.content.get("lifecycle") == "READY":
        return
    if row.content.get("lifecycle") not in {"DRAFT", "VALIDATED"}:
        raise HTTPException(409, "Clone this experiment to plan it again")
    if dataset.content.get("lifecycle") != "FROZEN":
        raise HTTPException(409, "Freeze the dataset before planning")
    config = row.content["configuration"]
    summary, choices = preview(db, dataset, config)
    if summary["blocking_errors"]:
        raise HTTPException(422, "; ".join(summary["blocking_errors"]))
    create_units(db, row, dataset, config, summary, choices)


@router.post("/experiments", status_code=201)
def create_experiment(
    data: ExperimentInput, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    lock_owner(db, user.id)
    dataset = owned_record(db, data.dataset_id, "dataset", user)
    config = normalized_config(data)
    key = fingerprint(config)
    row = db.scalar(
        select(AuditRecord).where(
            AuditRecord.owner_id == user.id, AuditRecord.configuration_key == key
        )
    )
    if row is None:
        row = AuditRecord(
            owner_id=user.id,
            version_id=dataset.version_id,
            dataset_id=dataset.id,
            kind="experiment",
            configuration_key=key,
            content={"configuration": config, "lifecycle": "DRAFT", "status": "DRAFT"},
        )
        db.add(row)
        db.flush()
    if data.plan_immediately and row.content.get("lifecycle") != "ARCHIVED":
        if data.authoritative and dataset.content.get("lifecycle") != "FROZEN":
            raise HTTPException(409, "Freeze the dataset before authoritative planning")
        seal_dataset(db, dataset)
        materialize(db, row, dataset)
    db.commit()
    return row_dict(row)


@router.post("/experiments/{experiment_id}/validate")
def validate_experiment(
    experiment_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    lock_owner(db, user.id)
    row = owned_record(db, experiment_id, "experiment", user)
    dataset = owned_record(db, row.dataset_id, "dataset", user)
    config = row.content.get("configuration")
    if config is None:
        raise HTTPException(409, "Clone the legacy experiment before validation")
    summary, _ = preview(db, dataset, config)
    if row.content.get("lifecycle") in {"DRAFT", "VALIDATED"}:
        valid = not summary["blocking_errors"] and dataset.content.get("lifecycle") == "FROZEN"
        row.content = {
            **row.content,
            "lifecycle": "VALIDATED" if valid else "DRAFT",
            "preview_summary": summary,
        }
        db.commit()
    return summary


@router.post("/experiments/{experiment_id}/plan")
def plan_experiment(
    experiment_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    lock_owner(db, user.id)
    row = owned_record(db, experiment_id, "experiment", user)
    dataset = owned_record(db, row.dataset_id, "dataset", user)
    materialize(db, row, dataset)
    db.commit()
    return row_dict(row)


@router.get("/experiments/{experiment_id}/units")
def execution_units(
    experiment_id: str,
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    row = owned_record(db, experiment_id, "experiment", user)
    return [
        row_dict(unit)
        for unit in db.scalars(
            select(ExecutionUnit)
            .where(ExecutionUnit.experiment_id == row.id)
            .order_by(ExecutionUnit.position)
            .offset(offset)
            .limit(limit)
        )
    ]


@router.post("/experiments/{experiment_id}/archive")
def archive_experiment(
    experiment_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    lock_owner(db, user.id)
    row = owned_record(db, experiment_id, "experiment", user)
    if row.content.get("lifecycle") != "ARCHIVED":
        row.content = {**row.content, "lifecycle": "ARCHIVED"}
        db.commit()
    return row_dict(row)


class CloneInput(Payload):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    configuration: ExperimentInput | None = None


@router.post("/experiments/{experiment_id}/clone", status_code=201)
def clone_experiment(
    experiment_id: str,
    data: CloneInput,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    lock_owner(db, user.id)
    source = owned_record(db, experiment_id, "experiment", user)
    legacy = {
        "dataset_id": source.dataset_id,
        **{
            k: source.content[k]
            for k in ("models", "languages", "repetitions")
            if k in source.content
        },
    }
    config = (
        normalized_config(data.configuration)
        if data.configuration
        else source.content.get("configuration") or normalized_config(ExperimentInput(**legacy))
    )
    dataset = owned_record(db, config["dataset_id"], "dataset", user)
    row = AuditRecord(
        owner_id=user.id,
        version_id=dataset.version_id,
        dataset_id=dataset.id,
        kind="experiment",
        content={
            "status": "DRAFT",
            "lifecycle": "DRAFT",
            "configuration": {**config, "name": data.name or config["name"]},
            "cloned_from": source.id,
        },
    )
    db.add(row)
    db.commit()
    return row_dict(row)


@router.get("/{collection}/{record_id}")
def get_record(
    collection: Literal["datasets", "experiments"],
    record_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return row_dict(owned_record(db, record_id, collection[:-1], user))


@router.get("/{collection}")
def list_records(
    collection: Literal["datasets", "experiments"],
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    records = db.scalars(
        select(AuditRecord)
        .where(AuditRecord.owner_id == user.id, AuditRecord.kind == collection[:-1])
        .order_by(AuditRecord.created_at.desc(), AuditRecord.id)
        .offset(offset)
        .limit(limit)
    )
    return [{k: v for k, v in row_dict(row).items() if k != "content"} for row in records]
