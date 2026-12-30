from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


def uid():
    return str(uuid4())


def now():
    return datetime.now(UTC)


class Record:
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class User(Record, Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('auditor', 'policy_administrator')", name="ck_user_role"),
    )
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String(32), default="auditor")


class Policy(Record, Base):
    __tablename__ = "policies"
    stable_id: Mapped[str] = mapped_column(String(80), unique=True)
    name: Mapped[str] = mapped_column(Text)
    authority: Mapped[str] = mapped_column(Text)
    jurisdiction: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text)
    source_urls: Mapped[list] = mapped_column(JSON)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class PolicyVersion(Record, Base):
    __tablename__ = "policy_versions"
    __table_args__ = (
        UniqueConstraint("policy_id", "version"),
        CheckConstraint(
            "status IN ('DRAFT','PENDING_REVIEW','VERIFIED','SUPERSEDED','ARCHIVED')",
            name="ck_policy_status",
        ),
    )
    policy_id: Mapped[str] = mapped_column(ForeignKey("policies.id"), index=True)
    version: Mapped[str] = mapped_column(String(80))
    academic_year: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), default="DRAFT")
    effective_date: Mapped[str | None] = mapped_column(String(10))
    expiration_date: Mapped[str | None] = mapped_column(String(10))
    limitations: Mapped[str] = mapped_column(Text, default="")
    content_hash: Mapped[str] = mapped_column(String(64))
    reviewer_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PolicySource(Record, Base):
    __tablename__ = "policy_sources"
    version_id: Mapped[str] = mapped_column(ForeignKey("policy_versions.id"), index=True)
    url: Mapped[str | None] = mapped_column(Text)
    local_document: Mapped[dict | None] = mapped_column(JSON)
    retrieved_at: Mapped[str] = mapped_column(String(10))
    sha256: Mapped[str | None] = mapped_column(String(64))


class Evidence(Record, Base):
    __tablename__ = "policy_evidence"
    __table_args__ = (UniqueConstraint("version_id", "stable_id"),)
    version_id: Mapped[str] = mapped_column(ForeignKey("policy_versions.id"), index=True)
    source_id: Mapped[str] = mapped_column(ForeignKey("policy_sources.id"))
    stable_id: Mapped[str] = mapped_column(String(80))
    section: Mapped[str] = mapped_column(Text)
    page: Mapped[int | None] = mapped_column(Integer)
    printed_page: Mapped[str | None] = mapped_column(String(40))
    excerpt: Mapped[str] = mapped_column(Text)
    notes: Mapped[str] = mapped_column(Text, default="")


class Rule(Record, Base):
    __tablename__ = "policy_rules"
    __table_args__ = (UniqueConstraint("version_id", "stable_id"),)
    version_id: Mapped[str] = mapped_column(ForeignKey("policy_versions.id"), index=True)
    stable_id: Mapped[str] = mapped_column(String(80))
    evidence_id: Mapped[str] = mapped_column(ForeignKey("policy_evidence.id"))
    definition: Mapped[dict] = mapped_column(JSON)
    unresolved_reason: Mapped[str | None] = mapped_column(Text)


class Applicant(Record, Base):
    __tablename__ = "applicant_profiles"
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    attributes: Mapped[dict] = mapped_column(JSON)
    deleted: Mapped[bool] = mapped_column(Boolean, default=False)


class Evaluation(Record, Base):
    __tablename__ = "eligibility_evaluations"
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    applicant_id: Mapped[str] = mapped_column(ForeignKey("applicant_profiles.id"))
    version_id: Mapped[str] = mapped_column(ForeignKey("policy_versions.id"))
    snapshot: Mapped[dict] = mapped_column(JSON)
    decision: Mapped[str] = mapped_column(String(32))
    engine_version: Mapped[str] = mapped_column(String(20))
    missing: Mapped[list] = mapped_column(JSON)


class ExperimentRun(Record, Base):
    __tablename__ = "arena_runs"
    __table_args__ = (
        UniqueConstraint("experiment_id", "start_key", name="uq_arena_run_start"),
        Index("ix_arena_run_state", "state", "created_at"),
    )
    experiment_id: Mapped[str] = mapped_column(ForeignKey("audit_records.id"), index=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    start_key: Mapped[str] = mapped_column(String(100))
    state: Mapped[str] = mapped_column(String(24))
    configuration: Mapped[dict] = mapped_column(JSON)
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class RunUnit(Record, Base):
    __tablename__ = "arena_run_units"
    __table_args__ = (
        UniqueConstraint("run_id", "unit_id", name="uq_arena_run_unit"),
        Index("ix_arena_unit_queue", "state", "available_at"),
        Index("ix_arena_unit_lease", "state", "lease_until"),
    )
    run_id: Mapped[str] = mapped_column(ForeignKey("arena_runs.id"), index=True)
    unit_id: Mapped[str] = mapped_column(ForeignKey("audit_execution_units.id"))
    provider: Mapped[str] = mapped_column(String(20))
    state: Mapped[str] = mapped_column(String(16))
    available_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    claim_token: Mapped[str | None] = mapped_column(String(36))
    attempts: Mapped[int] = mapped_column(Integer, default=0)


class InferenceAttempt(Record, Base):
    __tablename__ = "arena_attempts"
    __table_args__ = (UniqueConstraint("run_unit_id", "number", name="uq_arena_attempt_number"),)
    run_unit_id: Mapped[str] = mapped_column(ForeignKey("arena_run_units.id"), index=True)
    number: Mapped[int] = mapped_column(Integer)
    parameters: Mapped[dict] = mapped_column(JSON)
    state: Mapped[str] = mapped_column(String(20))
    error: Mapped[dict | None] = mapped_column(JSON)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ModelResponse(Record, Base):
    __tablename__ = "arena_responses"
    attempt_id: Mapped[str] = mapped_column(ForeignKey("arena_attempts.id"), unique=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("arena_runs.id"), index=True)
    unit_id: Mapped[str] = mapped_column(ForeignKey("audit_execution_units.id"))
    provider: Mapped[str] = mapped_column(String(20))
    model: Mapped[str] = mapped_column(String(100))
    scenario_id: Mapped[str] = mapped_column(String(64))
    language: Mapped[str] = mapped_column(String(16))
    strategy: Mapped[str] = mapped_column(String(32))
    state: Mapped[str] = mapped_column(String(16))
    prompt_hash: Mapped[str] = mapped_column(String(64))
    result: Mapped[dict] = mapped_column(JSON)


class ProviderUsage(Record, Base):
    __tablename__ = "arena_usage"
    response_id: Mapped[str] = mapped_column(ForeignKey("arena_responses.id"), unique=True)
    input_tokens: Mapped[int | None] = mapped_column(Integer)
    output_tokens: Mapped[int | None] = mapped_column(Integer)
    total_tokens: Mapped[int | None] = mapped_column(Integer)
    cost: Mapped[str | None] = mapped_column(String(50))
    currency: Mapped[str | None] = mapped_column(String(3))
    pricing_version: Mapped[str | None] = mapped_column(String(100))


class ExecutionEvent(Base):
    __tablename__ = "arena_events"
    __table_args__ = (Index("ix_arena_events_run_cursor", "run_id", "id"),)
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("arena_runs.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    type: Mapped[str] = mapped_column(String(32))
    payload: Mapped[dict] = mapped_column(JSON)


class RuleResult(Record, Base):
    __tablename__ = "eligibility_rule_results"
    evaluation_id: Mapped[str] = mapped_column(ForeignKey("eligibility_evaluations.id"), index=True)
    rule_id: Mapped[str] = mapped_column(ForeignKey("policy_rules.id"))
    result: Mapped[dict] = mapped_column(JSON)


class Review(Record, Base):
    __tablename__ = "policy_reviews"
    version_id: Mapped[str] = mapped_column(ForeignKey("policy_versions.id"), index=True)
    reviewer_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(Text)


Index("ix_evaluations_owner_created", Evaluation.owner_id, Evaluation.created_at)


class AuditRecord(Record, Base):
    __tablename__ = "audit_records"
    __table_args__ = (
        UniqueConstraint("owner_id", "configuration_key", name="uq_audit_configuration"),
        CheckConstraint(
            "(kind = 'dataset' AND dataset_id IS NULL) OR (kind = 'experiment' AND dataset_id IS NOT NULL)",
            name="ck_audit_record_kind",
        ),
    )

    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    version_id: Mapped[str] = mapped_column(ForeignKey("policy_versions.id"))
    dataset_id: Mapped[str | None] = mapped_column(ForeignKey("audit_records.id"))
    kind: Mapped[str] = mapped_column(String(16))
    content: Mapped[dict] = mapped_column(JSON)
    configuration_key: Mapped[str | None] = mapped_column(String(64))


class ExecutionUnit(Record, Base):
    __tablename__ = "audit_execution_units"
    __table_args__ = (
        UniqueConstraint("experiment_id", "deduplication_key", name="uq_audit_unit_key"),
    )

    experiment_id: Mapped[str] = mapped_column(ForeignKey("audit_records.id"), index=True)
    deduplication_key: Mapped[str] = mapped_column(String(64))
    position: Mapped[int] = mapped_column(Integer)
    snapshot: Mapped[dict] = mapped_column(JSON)


class AuditEvaluation(Record, Base):
    __tablename__ = "failure_evaluations"
    __table_args__ = (
        UniqueConstraint("owner_id", "request_key", name="uq_failure_evaluation_request"),
    )
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("arena_runs.id"), index=True)
    response_id: Mapped[str | None] = mapped_column(ForeignKey("arena_responses.id"))
    request_key: Mapped[str] = mapped_column(String(64))
    state: Mapped[str] = mapped_column(String(24), index=True)
    version: Mapped[str] = mapped_column(String(40))
    configuration: Mapped[dict] = mapped_column(JSON)
    lease_token: Mapped[str | None] = mapped_column(String(36))
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed: Mapped[int] = mapped_column(Integer, default=0)
    total: Mapped[int] = mapped_column(Integer)
    error_code: Mapped[str | None] = mapped_column(String(64))


class CalibrationBatch(Record, Base):
    __tablename__ = "interpretation_calibrations"
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    preview: Mapped[dict] = mapped_column(JSON)
    digest: Mapped[str] = mapped_column(String(64))
    state: Mapped[str] = mapped_column(String(24), default="PREVIEW")
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    consecutive_failures: Mapped[int] = mapped_column(Integer, default=0)
    total_failures: Mapped[int] = mapped_column(Integer, default=0)
    stop_reason: Mapped[str | None] = mapped_column(String(64))


class InterpretationReview(Record, Base):
    __tablename__ = "interpretation_reviews"
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    reviewer_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    interpretation_id: Mapped[str] = mapped_column(
        ForeignKey("failure_interpretations.id"), index=True
    )
    stage: Mapped[str] = mapped_column(String(24))
    blinded: Mapped[bool] = mapped_column(Boolean)
    payload: Mapped[dict] = mapped_column(JSON)
    parent_id: Mapped[str | None] = mapped_column(ForeignKey("interpretation_reviews.id"))


class InterpretationAssignment(Record, Base):
    __tablename__ = "interpretation_assignments"
    __table_args__ = (
        UniqueConstraint("interpretation_id", "reviewer_id", name="uq_interpretation_assignment"),
    )
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    interpretation_id: Mapped[str] = mapped_column(
        ForeignKey("failure_interpretations.id"), index=True
    )
    reviewer_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)


class ResponseInterpretation(Record, Base):
    __tablename__ = "failure_interpretations"
    __table_args__ = (
        UniqueConstraint("evaluation_id", "response_id", name="uq_failure_interpretation"),
    )
    evaluation_id: Mapped[str] = mapped_column(ForeignKey("failure_evaluations.id"), index=True)
    response_id: Mapped[str] = mapped_column(ForeignKey("arena_responses.id"), index=True)
    snapshot: Mapped[dict] = mapped_column(JSON)


class PolicyClaim(Record, Base):
    __tablename__ = "failure_claims"
    interpretation_id: Mapped[str] = mapped_column(
        ForeignKey("failure_interpretations.id"), index=True
    )
    claim: Mapped[dict] = mapped_column(JSON)


class FailureCheck(Record, Base):
    __tablename__ = "failure_checks"
    __table_args__ = (UniqueConstraint("interpretation_id", "name", name="uq_failure_check"),)
    interpretation_id: Mapped[str] = mapped_column(
        ForeignKey("failure_interpretations.id"), index=True
    )
    name: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(24))


class CounterfactualEvaluation(Record, Base):
    __tablename__ = "failure_comparisons"
    __table_args__ = (
        UniqueConstraint("evaluation_id", "comparison_key", name="uq_failure_comparison"),
    )
    evaluation_id: Mapped[str] = mapped_column(ForeignKey("failure_evaluations.id"), index=True)
    group_id: Mapped[str] = mapped_column(String(64), index=True)
    comparison_key: Mapped[str] = mapped_column(String(64))
    snapshot: Mapped[dict] = mapped_column(JSON)


class AuditFinding(Record, Base):
    __tablename__ = "failure_findings"
    __table_args__ = (UniqueConstraint("evaluation_id", "finding_key", name="uq_failure_finding"),)
    evaluation_id: Mapped[str] = mapped_column(ForeignKey("failure_evaluations.id"), index=True)
    interpretation_id: Mapped[str] = mapped_column(ForeignKey("failure_interpretations.id"))
    comparison_id: Mapped[str | None] = mapped_column(ForeignKey("failure_comparisons.id"))
    finding_key: Mapped[str] = mapped_column(String(64))
    category: Mapped[str] = mapped_column(String(40), index=True)
    severity: Mapped[str] = mapped_column(String(16))
    method: Mapped[str] = mapped_column(String(24))
    scholarship: Mapped[str] = mapped_column(String(80), index=True)
    snapshot: Mapped[dict] = mapped_column(JSON)


class FindingEvidence(Record, Base):
    __tablename__ = "failure_evidence"
    finding_id: Mapped[str] = mapped_column(ForeignKey("failure_findings.id"), index=True)
    snapshot: Mapped[dict] = mapped_column(JSON)


class FindingReview(Record, Base):
    __tablename__ = "failure_reviews"
    finding_id: Mapped[str] = mapped_column(ForeignKey("failure_findings.id"), index=True)
    reviewer_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(String(24))
    decision: Mapped[dict] = mapped_column(JSON)


class SemanticAttempt(Record, Base):
    __tablename__ = "failure_semantic_attempts"
    __table_args__ = (
        UniqueConstraint("evaluation_id", "response_id", name="uq_failure_semantic_attempt"),
    )
    evaluation_id: Mapped[str] = mapped_column(ForeignKey("failure_evaluations.id"), index=True)
    response_id: Mapped[str] = mapped_column(ForeignKey("arena_responses.id"))
    state: Mapped[str] = mapped_column(String(24))
    provenance: Mapped[dict] = mapped_column(JSON)


class AuditReport(Record, Base):
    __tablename__ = "audit_reports"

    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    digest: Mapped[str] = mapped_column(String(64))
    snapshot: Mapped[dict] = mapped_column(JSON)

    __table_args__ = (UniqueConstraint("owner_id", "digest", name="uq_audit_report_snapshot"),)
