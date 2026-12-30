from datetime import timedelta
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
    CalibrationBatch,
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
    now,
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
    mode: Literal["deterministic", "mock_hybrid", "hybrid", "hybrid_extract", "mock_extract"] = (
        "deterministic"
    )
    selected_response_ids: list[str] | None = Field(default=None, min_length=1, max_length=12)
    audit_sample: int = Field(default=0, ge=0, le=2)
    preview_only: bool = False
    confirm_paid: bool = False
    revision_key: str = Field(default="", max_length=80)
    group_id: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    extraction_contract: Literal["v3", "v4"] = "v3"
    calibration_id: str | None = None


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
    if (data.extraction_contract != "v3" or data.calibration_id) and data.mode not in {
        "hybrid_extract",
        "mock_extract",
    }:
        raise HTTPException(422, "Outcome contracts require extraction mode")
    if data.extraction_contract == "v4" and not (data.preview_only or data.calibration_id):
        raise HTTPException(422, "Outcome calibration requires an approved batch")
    if data.calibration_id and (data.extraction_contract != "v4" or data.mode != "hybrid_extract"):
        raise HTTPException(422, "Approved calibration requires the v4 live extraction mode")
    if bool(data.run_id) == bool(data.response_id) or (data.group_id and not data.run_id):
        raise HTTPException(422, "Select one run or one response. Groups require a run")
    extraction = data.mode in {"hybrid_extract", "mock_extract"}
    if data.preview_only and not extraction:
        raise HTTPException(422, "Preview is available for extraction modes")
    if data.mode in {"hybrid", "hybrid_extract"} and not (data.confirm_paid or data.preview_only):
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
    if extraction:
        selected = set(data.selected_response_ids or [])
        if (
            not data.run_id
            or data.group_id
            or not selected
            or len(selected) != len(data.selected_response_ids or [])
        ):
            raise HTTPException(422, "Choose a run and distinct stored response IDs")
        responses = [row for row in responses if row.id in selected]
        if len(responses) != len(selected):
            raise HTTPException(422, "Every response must belong to the selected run")
        experiment = db.get(AuditRecord, run.experiment_id)
        dataset = db.get(AuditRecord, experiment.dataset_id)
        if dataset.content.get("purpose") != "development":
            raise HTTPException(422, "Extraction calibration requires development responses")
    elif data.selected_response_ids is not None or data.audit_sample:
        raise HTTPException(422, "Selection and audit sampling require extraction mode")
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
    if extraction:
        from app.evaluation import conditional_contract
        from app.evaluation.semantic import EXTRACTION_INSTRUCTIONS, EXTRACTION_PROMPT_VERSION

        instructions = (
            conditional_contract.INSTRUCTIONS
            if data.extraction_contract == "v4"
            else EXTRACTION_INSTRUCTIONS
        )
        prompt_version = (
            conditional_contract.PROMPT_VERSION
            if data.extraction_contract == "v4"
            else EXTRACTION_PROMPT_VERSION
        )

        config["parameters"]["system_instructions"] = instructions
        config["extraction_prompt_version"] = prompt_version
        if data.calibration_id:
            batch = db.scalar(
                select(CalibrationBatch)
                .where(
                    CalibrationBatch.id == data.calibration_id, CalibrationBatch.owner_id == user.id
                )
                .with_for_update()
            )
            if not batch or batch.state != "APPROVED":
                raise HTTPException(409, "Approved calibration not available")
            group = next((g for g in batch.preview["groups"] if g["run_id"] == run.id), None)
            if (
                not group
                or set(group["response_ids"]) != selected
                or data.extraction_contract != "v4"
                or evaluator["model"] != batch.preview["interpreter"]
                or config["parameters"]["max_output_tokens"] != 1200
                or config["parameters"]["timeout_seconds"] != 45
            ):
                raise HTTPException(422, "Selection or settings differ from approved preview")
            config["calibration_id"] = batch.id
            config["calibration_digest"] = batch.digest
            previous = db.scalar(
                select(AuditEvaluation.id).where(
                    AuditEvaluation.owner_id == user.id,
                    AuditEvaluation.run_id == run.id,
                    AuditEvaluation.configuration["calibration_id"].as_string() == batch.id,
                )
            )
            if previous:
                raise HTTPException(409, "Calibration group already queued")
        from app.evaluation.interpret import interpret
        from app.evaluation.service import extraction_route

        config["audit_sample_ids"] = sorted(
            row.id
            for row in responses
            if extraction_route(interpret(row.result), row.id, []) == "deterministic_only"
        )[: data.audit_sample]
        if data.preview_only:
            from decimal import Decimal

            from app.evaluation.semantic import span_extraction_payload

            builder = (
                conditional_contract.payload
                if data.extraction_contract == "v4"
                else span_extraction_payload
            )

            input_estimate = sum(
                (
                    len(builder(row.result.get("text") or "", row.id)[0].encode())
                    + len(instructions.encode())
                    + 2
                )
                // 3
                for row in responses
            )
            rates = evaluator.get("published_rates_inr_per_million", {})
            output_limit = config["parameters"]["max_output_tokens"]
            estimate = None
            if rates.get("input") is not None and rates.get("output") is not None:
                estimate = round(
                    (
                        input_estimate * Decimal(rates["input"])
                        + len(responses) * output_limit * Decimal(rates["output"])
                    )
                    / 1_000_000,
                    2,
                )
            return {
                "interpreter": evaluator["model"],
                "response_ids": config["response_ids"],
                "audit_sample_ids": config["audit_sample_ids"],
                "max_attempts": len(responses),
                "max_output_tokens": output_limit,
                "timeout_seconds": config["parameters"]["timeout_seconds"],
                "estimated_input_tokens": input_estimate,
                "estimated_cost_inr": float(estimate) if estimate is not None else None,
                "published_rates_inr_per_million": rates,
                "prompt_version": prompt_version,
                "retries": 0,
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
            evaluation_id=job.id,
            evaluation_mode=job.configuration["mode"],
            routing=info.get("routing"),
            deterministic_interpretation=info.get("deterministic_interpretation"),
            semantic_interpretation=info.get("semantic") if info.get("routing") else None,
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


def next_review_time(previous):
    timestamp = now()
    return (
        max(timestamp, previous.created_at + timedelta(microseconds=1)) if previous else timestamp
    )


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
        created_at=next_review_time(previous),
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
    response_id: str,
    db: DB,
    user: Owner,
    limit: Limit = 25,
    offset: Offset = 0,
    evaluation_id: str | None = None,
):
    owned = db.scalar(
        select(ModelResponse.id)
        .join(ExperimentRun)
        .where(ModelResponse.id == response_id, ExperimentRun.owner_id == user.id)
    )
    if not owned:
        raise HTTPException(404, "Response not found")
    query = (
        select(ResponseInterpretation)
        .join(AuditEvaluation)
        .where(
            ResponseInterpretation.response_id == response_id, AuditEvaluation.owner_id == user.id
        )
    )
    if evaluation_id:
        query = query.where(AuditEvaluation.id == evaluation_id)
    records = db.scalars(
        query.order_by(ResponseInterpretation.created_at.desc(), ResponseInterpretation.id)
        .offset(offset)
        .limit(limit)
    )
    return [
        {
            **row_dict(row),
            "finding_reviews": [
                {
                    "id": finding.id,
                    "category": finding.category,
                    "status": review.status
                    if (review := latest_review(db, finding.id))
                    else "PENDING",
                }
                for finding in db.scalars(
                    select(AuditFinding).where(AuditFinding.interpretation_id == row.id)
                )
            ]
            if evaluation_id
            else [],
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
