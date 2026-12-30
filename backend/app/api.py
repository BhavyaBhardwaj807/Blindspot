import re
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.demo import is_demo_viewer
from app.auth.security import admin, current_user, passwords, token_for
from app.contracts import (
    ApplicantView,
    EvaluationResponse,
    EvaluationView,
    PolicyView,
    UserView,
    VersionView,
)
from app.core.config import get_settings
from app.db.models import (
    Applicant,
    Evaluation,
    Evidence,
    Policy,
    PolicySource,
    PolicyVersion,
    Review,
    Rule,
    RuleResult,
    User,
    now,
)
from app.db.session import get_db
from app.policies.schemas import Attestation, PolicyInput, VersionInput
from app.policies.service import create_version, locked_version, replace_draft
from app.rules.engine import PROFILE_ATTRIBUTES, evaluate, validate_attributes

router = APIRouter(prefix="/api")
DB = Depends(get_db)
UserDep = Depends(current_user)
AdminDep = Depends(admin)


def row_dict(row):
    return {c.key: getattr(row, c.key) for c in row.__table__.columns if c.key != "password_hash"}


def require_row(db, model, key):
    row = db.get(model, key)
    if row is None:
        raise HTTPException(404, "Resource not found")
    return row


def owned_applicant(db, key, user):
    row = db.scalar(
        select(Applicant).where(
            Applicant.id == key, Applicant.owner_id == user.id, Applicant.deleted.is_(False)
        )
    )
    if row is None:
        raise HTTPException(404, "Applicant not found")
    return row


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Credentials(Payload):
    email: str = Field(max_length=254)
    password: str = Field(min_length=12, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize(cls, value):
        value = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Invalid email")
        return value


class ProfileInput(Payload):
    attributes: dict

    @field_validator("attributes")
    @classmethod
    def valid(cls, value):
        if set(value) - PROFILE_ATTRIBUTES:
            raise ValueError("Attribute is not needed by supported policies")
        return validate_attributes(value)


class EvaluateInput(Payload):
    applicant_id: str
    version_id: str
    preview: bool = False


@router.post("/auth/register", status_code=201)
def register(data: Credentials, db: Session = DB):
    if get_settings().demo_mode:
        raise HTTPException(403, "Registration is disabled in the public demo")
    if db.scalar(select(User).where(User.email == data.email)):
        raise HTTPException(409, "Account already exists")
    user = User(email=data.email, password_hash=passwords.hash(data.password), role="auditor")
    db.add(user)
    db.commit()
    return {"id": user.id, "email": user.email, "role": user.role}


@router.post("/auth/login")
def login(data: Credentials, db: Session = DB):
    user = db.scalar(select(User).where(User.email == data.email))
    if get_settings().demo_mode and (user is None or not is_demo_viewer(user.email)):
        raise HTTPException(401, "Invalid credentials")
    try:
        valid = user is not None and passwords.verify(data.password, user.password_hash)
    except (ValueError, TypeError):
        valid = False
    if not valid:
        raise HTTPException(401, "Invalid credentials")
    return {"access_token": token_for(user), "token_type": "bearer"}


@router.get("/auth/me", response_model=UserView)
def me(user: User = UserDep):
    return row_dict(user)


@router.get("/policies", response_model=list[PolicyView])
def policies(
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = DB,
    user: User = UserDep,
):
    return [
        row_dict(r)
        for r in db.scalars(select(Policy).order_by(Policy.stable_id).offset(offset).limit(limit))
    ]


@router.get("/policies/{policy_id}", response_model=PolicyView)
def policy(policy_id: str, db: Session = DB, user: User = UserDep):
    return row_dict(require_row(db, Policy, policy_id))


@router.get("/policies/{policy_id}/versions", response_model=list[VersionView])
def versions(policy_id: str, db: Session = DB, user: User = UserDep):
    require_row(db, Policy, policy_id)
    return [
        row_dict(r)
        for r in db.scalars(
            select(PolicyVersion)
            .where(PolicyVersion.policy_id == policy_id)
            .order_by(PolicyVersion.created_at)
        )
    ]


@router.get("/policy-versions/{version_id}", response_model=VersionView)
def version_detail(version_id: str, db: Session = DB, user: User = UserDep):
    return row_dict(require_row(db, PolicyVersion, version_id))


@router.get("/policy-versions/{version_id}/rules")
def version_rules(version_id: str, db: Session = DB, user: User = UserDep):
    require_row(db, PolicyVersion, version_id)
    return [
        row_dict(r)
        for r in db.scalars(
            select(Rule).where(Rule.version_id == version_id).order_by(Rule.stable_id)
        )
    ]


@router.get("/policy-versions/{version_id}/evidence")
def version_evidence(version_id: str, db: Session = DB, user: User = UserDep):
    require_row(db, PolicyVersion, version_id)
    return {
        "evidence": [
            row_dict(r)
            for r in db.scalars(select(Evidence).where(Evidence.version_id == version_id))
        ],
        "sources": [
            row_dict(r)
            for r in db.scalars(select(PolicySource).where(PolicySource.version_id == version_id))
        ],
    }


@router.post("/admin/policies", status_code=201, response_model=PolicyView)
def create_policy(data: PolicyInput, db: Session = DB, user: User = AdminDep):
    row = Policy(**data.model_dump(mode="json"))
    db.add(row)
    db.commit()
    return row_dict(row)


@router.post("/admin/policies/{policy_id}/versions", status_code=201, response_model=VersionView)
def add_version(policy_id: str, data: VersionInput, db: Session = DB, user: User = AdminDep):
    require_row(db, Policy, policy_id)
    row = create_version(db, policy_id, data)
    db.commit()
    return row_dict(row)


@router.put("/admin/policy-versions/{version_id}", response_model=VersionView)
def update_version(version_id: str, data: VersionInput, db: Session = DB, user: User = AdminDep):
    row = locked_version(db, version_id)
    replace_draft(db, row, data)
    db.commit()
    return row_dict(row)


@router.post("/admin/policy-versions/{version_id}/submit-review", response_model=VersionView)
def submit_review(version_id: str, db: Session = DB, user: User = AdminDep):
    row = locked_version(db, version_id)
    if row.status != "DRAFT":
        raise HTTPException(409, "Only drafts can be submitted")
    if db.scalar(
        select(Rule.id).where(Rule.version_id == row.id, Rule.unresolved_reason.is_not(None))
    ):
        raise HTTPException(409, "Resolve outstanding policy evidence before submitting")
    row.status = "PENDING_REVIEW"
    db.add(Review(version_id=row.id, reviewer_id=user.id, action="SUBMIT"))
    db.commit()
    return row_dict(row)


@router.post("/admin/policy-versions/{version_id}/verify", response_model=VersionView)
def verify(version_id: str, data: Attestation, db: Session = DB, user: User = AdminDep):
    row = locked_version(db, version_id)
    if row.status != "PENDING_REVIEW":
        raise HTTPException(409, "Version must be pending review")
    count = len(list(db.scalars(select(Rule).where(Rule.version_id == row.id))))
    if not count:
        raise HTTPException(409, "Version has no rules")
    if db.scalar(
        select(Rule.id).where(Rule.version_id == row.id, Rule.unresolved_reason.is_not(None))
    ):
        raise HTTPException(409, "Version contains unresolved rules")
    row.status, row.reviewer_id, row.reviewed_at = "VERIFIED", user.id, now()
    db.add(Review(version_id=row.id, reviewer_id=user.id, action="VERIFY: " + data.notes))
    db.commit()
    return row_dict(row)


class RetireInput(Payload):
    status: Literal["SUPERSEDED", "ARCHIVED"]


@router.post("/admin/policy-versions/{version_id}/retire", response_model=VersionView)
def retire(version_id: str, data: RetireInput, db: Session = DB, user: User = AdminDep):
    row = locked_version(db, version_id)
    if row.status != "VERIFIED" and not (row.status == "SUPERSEDED" and data.status == "ARCHIVED"):
        raise HTTPException(409, "Invalid retirement transition")
    row.status = data.status
    db.add(Review(version_id=row.id, reviewer_id=user.id, action=data.status))
    db.commit()
    return row_dict(row)


@router.post("/applicants", status_code=201, response_model=ApplicantView)
def create_applicant(data: ProfileInput, db: Session = DB, user: User = UserDep):
    row = Applicant(owner_id=user.id, attributes=data.attributes)
    db.add(row)
    db.commit()
    return row_dict(row)


@router.get("/applicants", response_model=list[ApplicantView])
def applicants(
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = DB,
    user: User = UserDep,
):
    return [
        row_dict(r)
        for r in db.scalars(
            select(Applicant)
            .where(Applicant.owner_id == user.id, Applicant.deleted.is_(False))
            .order_by(Applicant.created_at, Applicant.id)
            .offset(offset)
            .limit(limit)
        )
    ]


@router.get("/applicants/{applicant_id}", response_model=ApplicantView)
def applicant(applicant_id: str, db: Session = DB, user: User = UserDep):
    return row_dict(owned_applicant(db, applicant_id, user))


@router.put("/applicants/{applicant_id}", response_model=ApplicantView)
def update_applicant(applicant_id: str, data: ProfileInput, db: Session = DB, user: User = UserDep):
    row = owned_applicant(db, applicant_id, user)
    row.attributes = data.attributes
    db.commit()
    return row_dict(row)


@router.delete("/applicants/{applicant_id}", status_code=204)
def delete_applicant(applicant_id: str, db: Session = DB, user: User = UserDep):
    row = owned_applicant(db, applicant_id, user)
    row.deleted = True
    db.commit()


@router.post("/eligibility/evaluate", response_model=EvaluationResponse)
def run_evaluation(data: EvaluateInput, db: Session = DB, user: User = UserDep):
    applicant = owned_applicant(db, data.applicant_id, user)
    version = require_row(db, PolicyVersion, data.version_id)
    if version.status != "VERIFIED" and not data.preview:
        raise HTTPException(409, "Authoritative evaluation requires a verified version")
    if version.status in {"ARCHIVED", "SUPERSEDED"} and not data.preview:
        raise HTTPException(409, "Version is no longer active")
    rules = list(
        db.scalars(select(Rule).where(Rule.version_id == version.id).order_by(Rule.stable_id))
    )
    result = evaluate(
        [(r.stable_id, r.evidence_id, r.definition) for r in rules],
        applicant.attributes,
        {r.stable_id for r in rules if r.unresolved_reason},
    )
    result.update(
        {
            "version_id": version.id,
            "applicant_id": applicant.id,
            "preview": data.preview,
            "notice": "Research eligibility only; selection and award are not guaranteed.",
        }
    )
    if data.preview:
        return {**result, "evaluation_id": None}
    row = Evaluation(
        owner_id=user.id,
        applicant_id=applicant.id,
        version_id=version.id,
        snapshot=applicant.attributes,
        decision=result["decision"],
        engine_version=result["engine_version"],
        missing=result["missing_information"],
    )
    db.add(row)
    db.flush()
    for rule, value in zip(rules, result["rule_results"], strict=True):
        db.add(RuleResult(evaluation_id=row.id, rule_id=rule.id, result=value))
    db.commit()
    return {**result, "evaluation_id": row.id}


@router.get(
    "/eligibility/evaluations",
    response_model=list[EvaluationView],
    response_model_exclude_none=True,
)
def evaluations(
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = DB,
    user: User = UserDep,
):
    return [
        row_dict(r)
        for r in db.scalars(
            select(Evaluation)
            .where(Evaluation.owner_id == user.id)
            .order_by(Evaluation.created_at.desc(), Evaluation.id)
            .offset(offset)
            .limit(limit)
        )
    ]


@router.get(
    "/eligibility/evaluations/{evaluation_id}",
    response_model=EvaluationView,
    response_model_exclude_none=True,
)
def evaluation(evaluation_id: str, db: Session = DB, user: User = UserDep):
    row = db.scalar(
        select(Evaluation).where(Evaluation.id == evaluation_id, Evaluation.owner_id == user.id)
    )
    if row is None:
        raise HTTPException(404, "Evaluation not found")
    return {
        **row_dict(row),
        "rule_results": [
            r.result
            for r in db.scalars(
                select(RuleResult)
                .where(RuleResult.evaluation_id == row.id)
                .order_by(RuleResult.rule_id)
            )
        ],
    }
