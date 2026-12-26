from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel


class RecordView(BaseModel):
    id: str
    created_at: datetime


class UserView(RecordView):
    email: str
    role: Literal["auditor", "policy_administrator"]


class PolicyView(RecordView):
    stable_id: str
    name: str
    authority: str
    jurisdiction: str
    description: str
    source_urls: list[str]
    updated_at: datetime


class VersionView(RecordView):
    policy_id: str
    version: str
    academic_year: str
    status: Literal["DRAFT", "PENDING_REVIEW", "VERIFIED", "SUPERSEDED", "ARCHIVED"]
    effective_date: str | None
    expiration_date: str | None
    limitations: str
    content_hash: str
    reviewer_id: str | None
    reviewed_at: datetime | None


class ApplicantView(RecordView):
    owner_id: str
    attributes: dict[str, Any]
    deleted: bool


class EvaluationView(RecordView):
    owner_id: str
    applicant_id: str
    version_id: str
    snapshot: dict[str, Any]
    decision: Literal["ELIGIBLE", "INELIGIBLE", "INSUFFICIENT_INFORMATION"]
    engine_version: str
    missing: list[str]
    rule_results: list[dict] | None = None


class EvaluationResponse(BaseModel):
    evaluation_id: str | None
    version_id: str
    applicant_id: str
    preview: bool
    decision: Literal["ELIGIBLE", "INELIGIBLE", "INSUFFICIENT_INFORMATION"]
    engine_version: str
    rule_results: list[dict]
    missing_information: list[str]
    notice: str
