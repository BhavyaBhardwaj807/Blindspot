from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api import Payload, row_dict
from app.arena.runs import TERMINAL
from app.audits.scenarios import fingerprint
from app.auth.security import current_user
from app.db.models import (
    AuditEvaluation,
    AuditFinding,
    AuditRecord,
    CounterfactualEvaluation,
    ExperimentRun,
    FailureCheck,
    FindingEvidence,
    FindingReview,
    ModelResponse,
    PolicyClaim,
    ResponseInterpretation,
    SemanticAttempt,
    User,
)
from app.db.session import get_db
from app.evaluation.detect import SEVERITY
from app.evaluation.semantic import SemanticSettings, evaluator_configuration, semantic_settings
from app.evaluation.service import VERSION, parameters, take_responses

router = APIRouter(prefix="/api", tags=["Failure Evaluation"])
DB = Annotated[Session, Depends(get_db)]
Owner = Annotated[User, Depends(current_user)]
Settings = Annotated[SemanticSettings, Depends(semantic_settings)]
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]


class EvaluationInput(Payload):
    run_id: str | None = None
    response_id: str | None = None
    mode: Literal["deterministic", "mock_hybrid", "hybrid"] = "deterministic"
    confirm_paid: bool = False
    revision_key: str = Field(default="", max_length=80)
    group_id: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")


def owned_evaluation(db, key, user):
    row = db.scalar(
        select(AuditEvaluation).where(
            AuditEvaluation.id == key, AuditEvaluation.owner_id == user.id
        )
    )
    if not row:
        raise HTTPException(404, "Evaluation not found")
    return row


def job_view(row):
    return {
        k: v
        for k, v in row_dict(row).items()
        if k not in {"lease_token", "lease_until", "request_key"}
    }


@router.post("/evaluations", status_code=202)
def enqueue(data: EvaluationInput, db: DB, user: Owner, settings: Settings):
    if bool(data.run_id) == bool(data.response_id) or (data.group_id and not data.run_id):
        raise HTTPException(422, "Select one run or one response. Groups require a run")
    if data.mode == "hybrid" and not data.confirm_paid:
        raise HTTPException(422, "Paid evaluation requires explicit confirmation")
    # Serialize admission for this account. The database key also protects concurrent retries.
    db.execute(select(User.id).where(User.id == user.id).with_for_update())
    query = select(ExperimentRun).where(ExperimentRun.owner_id == user.id)
    if data.response_id:
        query = query.join(ModelResponse, ModelResponse.run_id == ExperimentRun.id).where(
            ModelResponse.id == data.response_id
        )
    else:
        query = query.where(ExperimentRun.id == data.run_id)
    run = db.scalar(query)
    if not run:
        raise HTTPException(404, "Run or response not found")
    if data.run_id and run.state not in TERMINAL:
        raise HTTPException(409, "Wait for the Arena run to finish")
    try:
        evaluator = evaluator_configuration(data.mode, settings)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    responses = take_responses(db, run.id, data.response_id)
    if data.group_id:
        experiment = db.get(AuditRecord, run.experiment_id)
        dataset = db.get(AuditRecord, experiment.dataset_id)
        group = next(
            (
                g
                for g in dataset.content.get("counterfactual_groups", [])
                if g["group_id"] == data.group_id
            ),
            None,
        )
        if not group:
            raise HTTPException(404, "Counterfactual group not found")
        responses = [row for row in responses if row.scenario_id in group["scenario_ids"]]
    if not responses:
        raise HTTPException(422, "There are no stored responses for this selection")
    if len(responses) > 2000 or (evaluator and len(responses) > settings.evaluator_max_calls):
        raise HTTPException(422, "Evaluation exceeds configured response or semantic call limits")
    config = {
        "mode": data.mode,
        "evaluator": evaluator,
        "parameters": parameters(settings) if evaluator else None,
        "response_ids": [row.id for row in responses],
        "group_id": data.group_id,
        "revision_key": data.revision_key,
    }
    key = fingerprint([VERSION, run.id, data.response_id, config])
    existing = db.scalar(
        select(AuditEvaluation).where(
            AuditEvaluation.owner_id == user.id, AuditEvaluation.request_key == key
        )
    )
    if existing:
        return job_view(existing)
    active = db.scalar(
        select(func.count())
        .select_from(AuditEvaluation)
        .where(
            AuditEvaluation.owner_id == user.id, AuditEvaluation.state.in_({"QUEUED", "RUNNING"})
        )
    )
    if active >= 10:
        raise HTTPException(409, "Too many active evaluation jobs")
    row = AuditEvaluation(
        owner_id=user.id,
        run_id=run.id,
        response_id=data.response_id,
        request_key=key,
        state="QUEUED",
        version=VERSION,
        configuration=config,
        total=len(responses),
    )
    db.add(row)
    db.commit()
    return job_view(row)


@router.get("/evaluations")
def evaluations(db: DB, user: Owner, limit: Limit = 25, offset: Offset = 0):
    return [
        job_view(row)
        for row in db.scalars(
            select(AuditEvaluation)
            .where(AuditEvaluation.owner_id == user.id)
            .order_by(AuditEvaluation.created_at.desc(), AuditEvaluation.id)
            .offset(offset)
            .limit(limit)
        )
    ]


@router.get("/evaluations/{evaluation_id}")
def evaluation(evaluation_id: str, db: DB, user: Owner):
    return job_view(owned_evaluation(db, evaluation_id, user))


@router.get("/evaluations/{evaluation_id}/progress")
def progress(evaluation_id: str, db: DB, user: Owner):
    row = owned_evaluation(db, evaluation_id, user)
    return {
        "id": row.id,
        "state": row.state,
        "completed": row.completed,
        "total": row.total,
        "percent": round(100 * row.completed / row.total, 1),
        "error_code": row.error_code,
    }


def owned_finding(db, key, user):
    row = db.execute(
        select(AuditFinding, ResponseInterpretation, AuditEvaluation)
        .join(ResponseInterpretation, ResponseInterpretation.id == AuditFinding.interpretation_id)
        .join(AuditEvaluation, AuditEvaluation.id == AuditFinding.evaluation_id)
        .where(AuditFinding.id == key, AuditEvaluation.owner_id == user.id)
    ).first()
    if not row:
        raise HTTPException(404, "Finding not found")
    return row


def latest_review(db, finding_id):
    return db.scalar(
        select(FindingReview)
        .where(FindingReview.finding_id == finding_id)
        .order_by(FindingReview.created_at.desc(), FindingReview.id.desc())
        .limit(1)
    )


def authority(interpretation, review, evidence):
    source_eligible = interpretation.snapshot["verification"]["authority_prerequisites"]
    if not source_eligible:
        return "PROVISIONAL"
    if (
        review
        and review.status == "CONFIRMED"
        and evidence
        and review.decision.get("interpretation_confirmed")
    ):
        return "AUTHORITATIVE"
    return "REVIEW_REQUIRED"


def evidence_for(db, finding_id):
    return [
        entry.snapshot
        for entry in db.scalars(
            select(FindingEvidence)
            .where(FindingEvidence.finding_id == finding_id)
            .order_by(FindingEvidence.id)
        )
    ]


def finding_view(db, row, interpretation, job, *, detail=False):
    info = interpretation.snapshot
    evidence = evidence_for(db, row.id)
    review = latest_review(db, row.id)
    state = review.status if review else "PENDING"
    decision = review.decision if review else {}
    output = {
        **row_dict(row),
        **row.snapshot,
        "category": decision.get("category") or row.category,
        "severity": decision.get("severity") or row.severity,
        "automated_category": row.category,
        "automated_severity": row.severity,
        "review_status": state,
        "authority_status": authority(interpretation, review, evidence),
        "evaluation_version": job.version,
        "experiment_id": db.get(ExperimentRun, job.run_id).experiment_id,
        "response_id": interpretation.response_id,
        "model": info["model"],
        "language": info["language"],
        "policy": info["policy"],
        "observed": info["interpretation"]["decision"],
        "expected": info["expected"],
        "verification": {
            **info["verification"],
            "finding": state,
            "interpretation": "HUMAN_REVIEWED"
            if decision.get("interpretation_confirmed")
            else "AUTOMATED",
        },
    }
    if detail:
        response = db.get(ModelResponse, interpretation.response_id)
        comparison = (
            db.get(CounterfactualEvaluation, row.comparison_id) if row.comparison_id else None
        )
        output.update(
            facts=info["facts"],
            original_question=info["question"],
            model_response=response.result,
            evidence=evidence,
            related_responses=comparison.snapshot if comparison else None,
            review_history=reviews_for(db, row.id, 100, 0),
        )
    return output


def finding_query(user, filters):
    return (
        select(AuditFinding, ResponseInterpretation, AuditEvaluation)
        .join(ResponseInterpretation, ResponseInterpretation.id == AuditFinding.interpretation_id)
        .join(AuditEvaluation, AuditEvaluation.id == AuditFinding.evaluation_id)
        .join(ExperimentRun, ExperimentRun.id == AuditEvaluation.run_id)
        .where(
            AuditEvaluation.owner_id == user.id,
            *[column == value for column, value in filters if value is not None],
        )
    )


@router.get("/findings")
@router.get("/experiments/{experiment_id}/findings")
def findings(
    db: DB,
    user: Owner,
    experiment_id: str | None = None,
    model: str | None = None,
    language: str | None = None,
    scholarship: str | None = None,
    category: str | None = None,
    severity: str | None = None,
    detection_method: str | None = None,
    review_status: str | None = None,
    authority_status: str | None = None,
    evaluation_version: str | None = None,
    limit: Limit = 25,
    offset: Offset = 0,
):
    if experiment_id:
        record = db.scalar(
            select(AuditRecord.id).where(
                AuditRecord.id == experiment_id,
                AuditRecord.owner_id == user.id,
                AuditRecord.kind == "experiment",
            )
        )
        if not record:
            raise HTTPException(404, "Experiment not found")
    query = finding_query(
        user,
        (
            (ExperimentRun.experiment_id, experiment_id),
            (ResponseInterpretation.snapshot["model"].as_string(), model),
            (ResponseInterpretation.snapshot["language"].as_string(), language),
            (AuditFinding.scholarship, scholarship),
            (AuditFinding.method, detection_method),
            (AuditEvaluation.version, evaluation_version),
        ),
    )
    latest_id = (
        select(FindingReview.id)
        .where(FindingReview.finding_id == AuditFinding.id)
        .order_by(FindingReview.created_at.desc(), FindingReview.id.desc())
        .limit(1)
        .correlate(AuditFinding)
        .scalar_subquery()
    )
    query = query.outerjoin(FindingReview, FindingReview.id == latest_id)
    status = func.coalesce(FindingReview.status, "PENDING")
    if category:
        query = query.where(
            func.coalesce(FindingReview.decision["category"].as_string(), AuditFinding.category)
            == category
        )
    if severity:
        query = query.where(
            func.coalesce(FindingReview.decision["severity"].as_string(), AuditFinding.severity)
            == severity
        )
    if review_status:
        query = query.where(status == review_status)
    if authority_status:
        from sqlalchemy import and_, case

        prerequisites = ResponseInterpretation.snapshot["verification"][
            "authority_prerequisites"
        ].as_boolean()
        evidence_present = (
            select(FindingEvidence.id).where(FindingEvidence.finding_id == AuditFinding.id).exists()
        )
        authority_expression = case(
            (func.coalesce(prerequisites, False).is_(False), "PROVISIONAL"),
            (
                and_(
                    status == "CONFIRMED",
                    evidence_present,
                    FindingReview.decision["interpretation_confirmed"].as_boolean().is_(True),
                ),
                "AUTHORITATIVE",
            ),
            else_="REVIEW_REQUIRED",
        )
        query = query.where(authority_expression == authority_status)
    return [
        finding_view(db, *row)
        for row in db.execute(
            query.order_by(AuditFinding.created_at.desc(), AuditFinding.id)
            .offset(offset)
            .limit(limit)
        )
    ]


@router.get("/findings/{finding_id}")
def finding_detail(finding_id: str, db: DB, user: Owner):
    return finding_view(db, *owned_finding(db, finding_id, user), detail=True)


@router.get("/findings/{finding_id}/evidence")
def evidence(finding_id: str, db: DB, user: Owner):
    owned_finding(db, finding_id, user)
    return evidence_for(db, finding_id)


class ReviewInput(Payload):
    action: Literal["CONFIRM", "REJECT", "INCONCLUSIVE", "REQUEST_EVIDENCE", "CORRECT"]
    rationale: str = Field(min_length=10, max_length=4000)
    evidence_ids: list[str] = Field(default_factory=list, max_length=40)
    category: str | None = Field(default=None, max_length=40)
    severity: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFORMATIONAL"] | None = None
    interpretation_confirmed: bool = False


def reviews_for(db, finding_id, limit, offset):
    return [
        row_dict(row)
        for row in db.scalars(
            select(FindingReview)
            .where(FindingReview.finding_id == finding_id)
            .order_by(FindingReview.created_at, FindingReview.id)
            .offset(offset)
            .limit(limit)
        )
    ]


@router.post("/findings/{finding_id}/review", status_code=201)
def review_finding(finding_id: str, data: ReviewInput, db: DB, user: Owner):
    finding_row, interpretation, job = owned_finding(db, finding_id, user)
    if user.role != "policy_administrator":
        raise HTTPException(403, "A policy administrator must record the review")
    if data.category and data.category not in SEVERITY:
        raise HTTPException(422, "Unknown failure category")
    if data.action == "CORRECT" and data.category is None and data.severity is None:
        raise HTTPException(422, "Provide a classification or severity correction")
    if set(data.evidence_ids) - {row["evidence_id"] for row in evidence_for(db, finding_id)}:
        raise HTTPException(422, "Review evidence must belong to this finding")
    db.execute(select(AuditFinding.id).where(AuditFinding.id == finding_id).with_for_update())
    previous = latest_review(db, finding_id)
    status = {
        "CONFIRM": "CONFIRMED",
        "REJECT": "REJECTED",
        "INCONCLUSIVE": "INCONCLUSIVE",
        "REQUEST_EVIDENCE": "EVIDENCE_REQUESTED",
        "CORRECT": "CORRECTED",
    }[data.action]
    prior_category = previous.decision["category"] if previous else finding_row.category
    prior_severity = previous.decision["severity"] if previous else finding_row.severity
    review = FindingReview(
        finding_id=finding_id,
        reviewer_id=user.id,
        status=status,
        decision={
            **data.model_dump(),
            "previous_status": previous.status if previous else "PENDING",
            "previous_category": prior_category,
            "previous_severity": prior_severity,
            "category": data.category or prior_category,
            "severity": data.severity or prior_severity,
        },
    )
    db.add(review)
    db.commit()
    return row_dict(review)


@router.get("/findings/{finding_id}/reviews")
def reviews(finding_id: str, db: DB, user: Owner, limit: Limit = 25, offset: Offset = 0):
    owned_finding(db, finding_id, user)
    return reviews_for(db, finding_id, limit, offset)


@router.get("/model-responses/{response_id}/evaluation")
def response_evaluation(
    response_id: str, db: DB, user: Owner, limit: Limit = 25, offset: Offset = 0
):
    owned = db.scalar(
        select(ModelResponse.id)
        .join(ExperimentRun)
        .where(ModelResponse.id == response_id, ExperimentRun.owner_id == user.id)
    )
    if not owned:
        raise HTTPException(404, "Response not found")
    records = db.scalars(
        select(ResponseInterpretation)
        .join(AuditEvaluation)
        .where(
            ResponseInterpretation.response_id == response_id, AuditEvaluation.owner_id == user.id
        )
        .order_by(ResponseInterpretation.created_at.desc(), ResponseInterpretation.id)
        .offset(offset)
        .limit(limit)
    )
    return [
        {
            **row_dict(row),
            "claims": [
                c.claim
                for c in db.scalars(
                    select(PolicyClaim).where(PolicyClaim.interpretation_id == row.id)
                )
            ],
            "checks": [
                row_dict(c)
                for c in db.scalars(
                    select(FailureCheck).where(FailureCheck.interpretation_id == row.id)
                )
            ],
            "semantic_attempts": [
                row_dict(a)
                for a in db.scalars(
                    select(SemanticAttempt).where(
                        SemanticAttempt.evaluation_id == row.evaluation_id,
                        SemanticAttempt.response_id == response_id,
                    )
                )
            ],
        }
        for row in records
    ]


@router.get("/counterfactuals/{group_id}/evaluation")
def get_comparisons(group_id: str, db: DB, user: Owner, limit: Limit = 25, offset: Offset = 0):
    return [
        row_dict(row)
        for row in db.scalars(
            select(CounterfactualEvaluation)
            .join(AuditEvaluation)
            .where(
                CounterfactualEvaluation.group_id == group_id, AuditEvaluation.owner_id == user.id
            )
            .order_by(CounterfactualEvaluation.created_at.desc(), CounterfactualEvaluation.id)
            .offset(offset)
            .limit(limit)
        )
    ]
