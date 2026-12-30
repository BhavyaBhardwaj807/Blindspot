"""Small authenticated workspace projections for the dashboard and dataset browser."""

import json
from collections import Counter
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api import row_dict
from app.audits.api import owned_record
from app.audits.scenarios import fingerprint
from app.auth.security import current_user
from app.db.models import (
    Applicant,
    AuditEvaluation,
    AuditFinding,
    AuditRecord,
    Evidence,
    ExperimentRun,
    FindingReview,
    Policy,
    PolicyVersion,
    Rule,
    User,
)
from app.db.session import get_db
from app.evaluation.semantic import evaluator_configuration, semantic_settings

router = APIRouter(prefix="/api/workspace", tags=["Workspace"])
PILOT_PREVIEW_PATH = Path(__file__).resolve().parent / "data/pilot-preview-summary.json"


@router.get("/pilot-preview")
def pilot_preview(_user: User = Depends(current_user)):
    """Read-only development pilot proposal. This endpoint cannot dispatch work."""
    try:
        data = json.loads(PILOT_PREVIEW_PATH.read_text(encoding="utf-8"))
        signature = data.pop("fingerprint")
        if fingerprint(data) != signature or data["executed"] or data["purpose"] != "development":
            raise ValueError("Invalid preview")
    except (OSError, ValueError, KeyError) as exc:
        raise HTTPException(503, "Development pilot preview unavailable") from exc
    data["fingerprint"] = signature
    return {
        key: data[key]
        for key in (
            "status",
            "purpose",
            "policy_version",
            "policy_status",
            "independent_review",
            "models",
            "profiles",
            "languages",
            "strategy",
            "repetitions",
            "requests",
            "max_attempts",
            "attempts_per_unit",
            "automatic_retries",
            "max_completion_tokens",
            "timeout_seconds",
            "concurrency",
            "run_timeout_seconds",
            "semantic_enabled",
            "executed",
            "fingerprint",
        )
    }


def dataset_summary(content):
    cases = content.get("scenarios", [])
    return {
        "name": content.get("name") or content.get("policy", {}).get("name") or "Benchmark dataset",
        "purpose": content.get("purpose", "development"),
        "lifecycle": content.get("lifecycle", "DRAFT"),
        "policies": (
            [bundle["policy"] for bundle in content["policy_bundles"].values()]
            if "policy_bundles" in content
            else [content.get("policy", {})]
        ),
        "preview": content.get("preview", True),
        "fingerprint": content.get("fingerprint"),
        "parent_version_id": content.get("parent_version_id"),
        "base_count": len({c.get("applicant_fingerprint") or c["scenario_id"] for c in cases}),
        "variants": sum(len(c["variants"]) for c in cases),
        "groups": len(content.get("counterfactual_groups", [])),
    }


def experiment_summary(content):
    config = content.get("configuration", {})
    return {
        "name": config.get("name", "Scholarship audit"),
        "lifecycle": content.get("lifecycle", content.get("status", "DRAFT")),
        "models": config.get("models", content.get("models", [])),
        "prompt_strategy": config.get("prompt_strategy"),
        "jobs": content.get("job_count", 0),
        "preview": content.get("preview", True),
    }


@router.get("/summary")
def summary(db: Session = Depends(get_db), user: User = Depends(current_user)):
    policy = dict(
        db.execute(select(PolicyVersion.status, func.count()).group_by(PolicyVersion.status)).all()
    )
    counts = dict(
        db.execute(
            select(AuditRecord.kind, func.count())
            .where(AuditRecord.owner_id == user.id)
            .group_by(AuditRecord.kind)
        ).all()
    )
    run_counts = dict(
        db.execute(
            select(ExperimentRun.state, func.count())
            .where(ExperimentRun.owner_id == user.id)
            .group_by(ExperimentRun.state)
        ).all()
    )
    applicant_count = db.scalar(
        select(func.count())
        .select_from(Applicant)
        .where(Applicant.owner_id == user.id, Applicant.deleted.is_(False))
    )
    finding_count, reviewed_count = db.execute(
        select(
            func.count(AuditFinding.id),
            func.count(AuditFinding.id).filter(
                select(FindingReview.id).where(FindingReview.finding_id == AuditFinding.id).exists()
            ),
        )
        .join(AuditEvaluation, AuditEvaluation.id == AuditFinding.evaluation_id)
        .where(AuditEvaluation.owner_id == user.id)
    ).one()
    recent = list(
        db.scalars(
            select(AuditRecord)
            .where(AuditRecord.owner_id == user.id, AuditRecord.kind == "experiment")
            .order_by(AuditRecord.created_at.desc(), AuditRecord.id)
            .limit(6)
        )
    )
    latest_runs = {
        r.experiment_id: r
        for r in db.scalars(
            select(ExperimentRun)
            .where(
                ExperimentRun.experiment_id.in_([row.id for row in recent]),
                ExperimentRun.owner_id == user.id,
            )
            .distinct(ExperimentRun.experiment_id)
            .order_by(
                ExperimentRun.experiment_id,
                ExperimentRun.created_at.desc(),
                ExperimentRun.id.desc(),
            )
        )
    }
    sampled = db.scalars(
        select(AuditRecord)
        .where(AuditRecord.owner_id == user.id, AuditRecord.kind == "dataset")
        .order_by(AuditRecord.created_at.desc(), AuditRecord.id)
        .limit(10)
    ).all()
    by_language, by_category, by_scholarship = Counter(), Counter(), Counter()
    for ds in sampled:
        if ds.content.get("purpose") == "held_out":
            continue
        policies = {
            p.get("version_id"): p.get("name") for p in dataset_summary(ds.content)["policies"]
        }
        for c in ds.content["scenarios"]:
            by_language.update(v["language"] for v in c["variants"])
            by_category[c["category"]] += 1
            by_scholarship[policies.get(c["policy_version_id"]) or "Archived policy"] += 1
    return {
        "policies": policy,
        "datasets": counts.get("dataset", 0),
        "experiments": counts.get("experiment", 0),
        "runs": run_counts,
        "applicants": applicant_count,
        "findings": finding_count,
        "reviewed": reviewed_count,
        "recent": [
            {
                "id": row.id,
                "created_at": row.created_at,
                **experiment_summary(row.content),
                "run_state": latest_runs[row.id].state if row.id in latest_runs else None,
            }
            for row in recent
        ],
        "coverage": {
            "languages": by_language,
            "categories": by_category,
            "scholarships": by_scholarship,
            "sample_limit": 10,
            "sampled": len(sampled),
        },
    }


@router.get("/policy-index")
def policy_index(db: Session = Depends(get_db), user: User = Depends(current_user)):
    policies = db.scalars(select(Policy).order_by(Policy.stable_id).limit(100)).all()
    grouped = {p.id: {**row_dict(p), "versions": []} for p in policies}
    details = db.execute(
        select(
            PolicyVersion,
            select(func.count())
            .select_from(Rule)
            .where(Rule.version_id == PolicyVersion.id)
            .scalar_subquery(),
            select(func.count())
            .select_from(Evidence)
            .where(Evidence.version_id == PolicyVersion.id)
            .scalar_subquery(),
        )
        .where(PolicyVersion.policy_id.in_(grouped))
        .order_by(PolicyVersion.created_at.desc(), PolicyVersion.id)
    )
    for version, rules, evidence in details:
        grouped[version.policy_id]["versions"].append(
            {**row_dict(version), "rule_count": rules, "evidence_count": evidence}
        )
    return list(grouped.values())


@router.get("/evaluation-options")
def evaluation_options(user: User = Depends(current_user)):
    settings = semantic_settings()
    available = False
    try:
        available = evaluator_configuration("hybrid", settings) is not None
    except ValueError:
        pass
    extraction = False
    try:
        extraction = evaluator_configuration("hybrid_extract", settings) is not None
    except ValueError:
        pass
    return {
        "deterministic": True,
        "mock_hybrid": settings.evaluator_enable_mock,
        "hybrid": available,
        "hybrid_extract": extraction,
    }


@router.get("/{kind}")
def workspace_records(
    kind: str,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    limit: int = 25,
    offset: int = 0,
    frozen: bool = False,
):
    from fastapi import HTTPException

    if kind not in {"datasets", "experiments"} or not 1 <= limit <= 100 or offset < 0:
        raise HTTPException(422, "Invalid record list parameters")
    query = select(AuditRecord).where(
        AuditRecord.owner_id == user.id, AuditRecord.kind == kind[:-1]
    )
    if kind == "datasets" and frozen:
        query = query.where(AuditRecord.content["lifecycle"].as_string() == "FROZEN")
    summarize = dataset_summary if kind == "datasets" else experiment_summary
    records = db.scalars(
        query.order_by(AuditRecord.created_at.desc(), AuditRecord.id).offset(offset).limit(limit)
    )
    return [
        {"id": r.id, "created_at": r.created_at, "version_id": r.version_id, **summarize(r.content)}
        for r in records
    ]


@router.get("/datasets/{dataset_id}")
def dataset(dataset_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    row = owned_record(db, dataset_id, "dataset", user)
    content = row.content
    held = content.get("purpose") == "held_out"
    cases = [
        {
            **{
                k: c.get(k)
                for k in (
                    "scenario_id",
                    "policy_version_id",
                    "category",
                    "attributes",
                    "ground_truth_provenance",
                )
            },
            "expected": None if held else c.get("expected", {}).get("decision"),
            "variants": [
                {
                    k: v.get(k)
                    for k in ("variant_id", "language", "query", "style", "validation_status")
                }
                for v in c["variants"]
            ],
        }
        for c in content["scenarios"]
    ]
    groups = [
        {k: v for k, v in g.items() if not held or k != "expected_behavior"}
        for g in content.get("counterfactual_groups", [])
    ]
    return {
        **{k: v for k, v in row_dict(row).items() if k != "content"},
        **dataset_summary(content),
        "scenarios": cases,
        "counterfactual_groups": groups,
    }
