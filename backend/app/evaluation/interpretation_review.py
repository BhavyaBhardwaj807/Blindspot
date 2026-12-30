"""Scoped blinded interpretation review and append-only adjudication."""

from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import Field
from sqlalchemy import select

from app.api import Payload, row_dict
from app.db.models import (
    AuditEvaluation,
    InterpretationAssignment,
    InterpretationReview,
    ModelResponse,
    ResponseInterpretation,
    User,
)
from app.evaluation.api import DB, Owner
from app.evaluation.detect import assess
from app.evaluation.output_contract import source_spans

router = APIRouter(prefix="/api/interpretation-reviews", tags=["Interpretation review"])
Decision = Literal[
    "ELIGIBLE", "INELIGIBLE", "CONDITIONAL", "INSUFFICIENT_INFORMATION", "UNCLEAR", "REFUSAL"
]


class Assignment(Payload):
    interpretation_id: str
    reviewer_email: str


class Independent(Payload):
    blinded: bool
    decision: Decision
    conditional: bool
    missing_information: list[str] = Field(max_length=20)
    clarification: Literal["DIRECT", "INDIRECT", "NONE", "UNCLEAR"]
    source_ids: list[str] = Field(min_length=1, max_length=30)
    justification: str = Field(min_length=10, max_length=4000)
    ambiguity: str = Field(min_length=1, max_length=2000)


class Adjudication(Independent):
    outcome: Literal[
        "DETERMINISTIC_SUPPORTED",
        "SEMANTIC_SUPPORTED",
        "BOTH_INCORRECT",
        "BOTH_COMPATIBLE",
        "GENUINELY_AMBIGUOUS",
        "FURTHER_REVIEW_REQUIRED",
    ]


class PolicyVerification(Payload):
    adjudication_id: str


def owned(db, key, owner_id):
    row = db.scalar(
        select(ResponseInterpretation)
        .join(AuditEvaluation)
        .where(ResponseInterpretation.id == key, AuditEvaluation.owner_id == owner_id)
    )
    if not row:
        raise HTTPException(404, "Interpretation not found")
    return row


def assigned(db, key, user_id):
    return db.scalar(
        select(InterpretationAssignment).where(
            InterpretationAssignment.interpretation_id == key,
            InterpretationAssignment.reviewer_id == user_id,
        )
    )


def reviews(db, key):
    return list(
        db.scalars(
            select(InterpretationReview)
            .where(InterpretationReview.interpretation_id == key)
            .order_by(InterpretationReview.created_at, InterpretationReview.id)
        )
    )


def projection(db, key):
    row = db.get(ResponseInterpretation, key)
    reply = db.get(ModelResponse, row.response_id).result.get("text") or ""
    return row, reply, source_spans(reply, row.response_id)


def checked_payload(data, spans):
    by_id = {span.id: span for span in spans if span.text.strip()}
    if len(set(data.source_ids)) != len(data.source_ids) or any(
        key not in by_id for key in data.source_ids
    ):
        raise HTTPException(422, "Invalid response-bound source references")
    return {**data.model_dump(), "sources": [by_id[key].details() for key in data.source_ids]}


@router.post("/assign", status_code=201)
def assign(data: Assignment, db: DB, user: Owner):
    row = owned(db, data.interpretation_id, user.id)
    from app.db.models import AuditRecord, ExperimentRun

    job = db.get(AuditEvaluation, row.evaluation_id)
    run = db.get(ExperimentRun, job.run_id)
    experiment = db.get(AuditRecord, run.experiment_id)
    dataset = db.get(AuditRecord, experiment.dataset_id)
    if dataset.content.get("purpose") != "development":
        raise HTTPException(422, "Review assignments require development responses")
    reviewer = db.scalar(select(User).where(User.email == data.reviewer_email.strip().lower()))
    if not reviewer or reviewer.id == user.id:
        raise HTTPException(422, "Select a distinct registered reviewer")
    if assigned(db, row.id, reviewer.id):
        raise HTTPException(409, "Reviewer already assigned")
    entry = InterpretationAssignment(
        owner_id=user.id, interpretation_id=row.id, reviewer_id=reviewer.id
    )
    db.add(entry)
    db.commit()
    return {"id": entry.id}


@router.get("/queue")
def queue(db: DB, user: Owner):
    assignments = db.scalars(
        select(InterpretationAssignment).where(InterpretationAssignment.reviewer_id == user.id)
    )
    return [
        {
            "interpretation_id": a.interpretation_id,
            "submitted": any(
                r.stage == "INDEPENDENT" and r.reviewer_id == user.id
                for r in reviews(db, a.interpretation_id)
            ),
        }
        for a in assignments
    ]


@router.get("/{key}/blind")
def blind(key: str, db: DB, user: Owner):
    if not assigned(db, key, user.id):
        raise HTTPException(404, "Review assignment not found")
    row, reply, spans = projection(db, key)
    return {
        "interpretation_id": key,
        "question": row.snapshot["question"],
        "facts": row.snapshot["facts"],
        "response": reply,
        "sources": [s.details() for s in spans if s.text.strip()],
    }


@router.post("/{key}/independent", status_code=201)
def independent(key: str, data: Independent, db: DB, user: Owner):
    if not assigned(db, key, user.id):
        raise HTTPException(404, "Review assignment not found")
    # Serialize submissions for this response and preserve one assessment per reviewer.
    db.execute(
        select(ResponseInterpretation.id).where(ResponseInterpretation.id == key).with_for_update()
    )
    if any(r.stage == "INDEPENDENT" and r.reviewer_id == user.id for r in reviews(db, key)):
        raise HTTPException(409, "Independent review already recorded")
    row, _, spans = projection(db, key)
    owner_id = db.get(AuditEvaluation, row.evaluation_id).owner_id
    entry = InterpretationReview(
        owner_id=owner_id,
        reviewer_id=user.id,
        interpretation_id=key,
        stage="INDEPENDENT",
        blinded=data.blinded,
        payload=checked_payload(data, spans),
    )
    db.add(entry)
    db.commit()
    return {"id": entry.id}


@router.get("/{key}/compare")
def compare(key: str, db: DB, user: Owner):
    assignment = assigned(db, key, user.id)
    if not assignment:
        owned(db, key, user.id)
    entries = reviews(db, key)
    independent_entries = [r for r in entries if r.stage == "INDEPENDENT"]
    if assignment and (
        len(independent_entries) < 2
        or not any(r.reviewer_id == user.id for r in independent_entries)
    ):
        raise HTTPException(409, "Two independent reviews must be recorded before comparison")
    row, reply, spans = projection(db, key)
    snap = row.snapshot
    return {
        "interpretation_id": key,
        "evaluation_id": row.evaluation_id,
        "question": snap["question"],
        "facts": snap["facts"],
        "response": reply,
        "sources": [s.details() for s in spans if s.text.strip()],
        "deterministic": snap.get("deterministic_interpretation", snap.get("interpretation")),
        "semantic": (snap.get("semantic") or {}).get("extraction"),
        "reviews": [row_dict(r) for r in entries],
    }


@router.post("/{key}/adjudicate", status_code=201)
def adjudicate(key: str, data: Adjudication, db: DB, user: Owner):
    if user.role != "policy_administrator":
        raise HTTPException(403, "Policy administrator required")
    row = owned(db, key, user.id)
    db.execute(
        select(ResponseInterpretation.id).where(ResponseInterpretation.id == key).with_for_update()
    )
    entries = [r for r in reviews(db, key) if r.stage == "INDEPENDENT"]
    if len({r.reviewer_id for r in entries if r.blinded}) < 2:
        raise HTTPException(409, "Two independent blinded reviews are required")
    _, _, spans = projection(db, key)
    payload = checked_payload(data, spans)
    payload["independent_review_ids"] = [r.id for r in entries]
    payload["evaluation_id"] = row.evaluation_id
    entry = InterpretationReview(
        owner_id=user.id,
        reviewer_id=user.id,
        interpretation_id=key,
        stage="ADJUDICATION",
        blinded=False,
        payload=payload,
    )
    db.add(entry)
    db.commit()
    return {"id": entry.id, "status": "PROVISIONAL"}


@router.post("/{key}/verify-policy", status_code=201)
def verify_policy(key: str, data: PolicyVerification, db: DB, user: Owner):
    if user.role != "policy_administrator":
        raise HTTPException(403, "Policy administrator required")
    row = owned(db, key, user.id)
    adjudication = db.scalar(
        select(InterpretationReview).where(
            InterpretationReview.id == data.adjudication_id,
            InterpretationReview.interpretation_id == key,
            InterpretationReview.stage == "ADJUDICATION",
        )
    )
    if not adjudication:
        raise HTTPException(404, "Adjudication not found")
    if adjudication.payload["outcome"] in {"GENUINELY_AMBIGUOUS", "FURTHER_REVIEW_REQUIRED"}:
        raise HTTPException(422, "A resolved interpretation is required for policy verification")
    _, reply, _ = projection(db, key)
    payload = adjudication.payload
    # Policy verification is a separate deterministic step using the frozen development case.
    from app.audits.datasets import policy_bundle
    from app.db.models import AuditRecord, ExperimentRun

    job = db.get(AuditEvaluation, row.evaluation_id)
    run = db.get(ExperimentRun, job.run_id)
    experiment = db.get(AuditRecord, run.experiment_id)
    dataset = db.get(AuditRecord, experiment.dataset_id)
    if dataset.content.get("purpose") != "development":
        raise HTTPException(422, "Adjudication requires a development dataset")
    case = next(
        c for c in dataset.content["scenarios"] if c["scenario_id"] == row.snapshot["scenario_id"]
    )
    bundle = policy_bundle(dataset.content, case["policy_version_id"])
    from app.evaluation.interpret import interpret

    assessment = assess(
        {"text": reply, "finish_reason": "stop"},
        case,
        bundle,
        interpretation={
            **interpret({"text": reply, "finish_reason": "stop"}),
            "decision": payload["decision"],
            "method": "human_adjudicated",
            "requires_review": True,
            "decision_spans": [
                {"text": s["text"], "start": s["start"], "end": s["end"]}
                for s in payload["sources"]
            ],
        },
    )
    result = {
        "expected": assessment["expected"],
        "findings": assessment["findings"],
        "authority": "PROVISIONAL",
        "unresolved": assessment["unresolved"],
        "adjudication_id": adjudication.id,
        "evaluation_id": row.evaluation_id,
    }
    entry = InterpretationReview(
        owner_id=user.id,
        reviewer_id=user.id,
        interpretation_id=key,
        stage="POLICY_VERIFICATION",
        blinded=False,
        payload=result,
    )
    db.add(entry)
    db.commit()
    return {"id": entry.id, "status": "PROVISIONAL"}
