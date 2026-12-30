"""Admission and state transitions for runs of immutable plans."""

from datetime import timedelta

from fastapi import HTTPException
from pydantic import Field
from sqlalchemy import func, select, text, update

from app.api import Payload, row_dict
from app.arena.ai_credits import discovered_models, model_metadata
from app.arena.config import compatible_binding, endpoint_binding, resolve_model
from app.arena.providers import SYSTEM_INSTRUCTIONS
from app.audits.api import owned_record
from app.db.models import (
    AuditRecord,
    ExecutionEvent,
    ExecutionUnit,
    ExperimentRun,
    PolicyVersion,
    RunUnit,
    now,
)

ACTIVE = {"QUEUED", "RUNNING", "CANCELLING"}
IN_FLIGHT = {"CLAIMED", "RUNNING"}
TERMINAL = {"COMPLETED", "PARTIALLY_COMPLETED", "FAILED", "CANCELLED"}


class StartInput(Payload):
    rerun: bool = False
    idempotency_key: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9_.-]{1,80}$")
    confirm_live: bool = False
    max_attempts: int | None = Field(default=None, ge=1, le=6000)
    attempts_per_unit: int | None = Field(default=None, ge=1, le=10)
    max_output_tokens: int | None = Field(default=None, ge=1, le=32768)
    max_duration_seconds: int | None = Field(default=None, ge=5, le=86400)
    temperature: float | None = Field(default=None, ge=0, le=2)
    seed: int | None = Field(default=None, ge=0, le=2147483647)


def scheduler_lock(db):
    # Short-lived lock used for admissions, claims and state transitions only.
    db.execute(text("SELECT pg_advisory_xact_lock(33813, 33001)"))


def gateway_catalogue(settings):
    if settings.ai_credits_approved_models:
        return discovered_models(settings.ai_credits_base_url)
    return None


def assess(db, record, data, settings, gateway_models=None):
    if record.content.get("lifecycle") != "READY":
        raise HTTPException(409, "A ready Phase 2.1 execution plan is required")
    config = record.content["configuration"]
    units = list(
        db.scalars(
            select(ExecutionUnit)
            .where(ExecutionUnit.experiment_id == record.id)
            .order_by(ExecutionUnit.position)
        )
    )
    errors = []
    models = {}
    provider_counts = {}
    published_rates = {}
    for unit in units:
        label = unit.snapshot["model_configuration"]["model"]
        model = models.get(label) or resolve_model(label, settings)
        if not model:
            if "Model unavailable or ambiguous" not in errors:
                errors.append("Model unavailable or ambiguous")
            continue
        if not model["available"] and "Model unavailable or ambiguous" not in errors:
            errors.append("Model unavailable or ambiguous")
        models[label] = model
        if model["provider"] == "ai_credits":
            discovered = (gateway_models or {}).get(model["model"])
            if discovered is None:
                message = "AI Credits model is absent from the current text chat catalogue"
                if gateway_models is None:
                    message = "AI Credits model catalogue is unavailable"
                if message not in errors:
                    errors.append(message)
            else:
                published_rates[model["id"]] = model_metadata(discovered)["pricing_inr_per_million"]
        provider_counts[model["provider"]] = provider_counts.get(model["provider"], 0) + 1
    if any(
        data.temperature is not None
        and not m["temperature"]
        or data.seed is not None
        and not m["seed"]
        for m in models.values()
    ):
        errors.append("A model does not support the requested temperature or seed")
    live = any(m["provider"] != "mock" for m in models.values())
    if not units or len(units) > min(settings.arena_max_requests, config["max_requests"]):
        errors.append("Planned request count outside execution limits")
    attempts_per_unit = data.attempts_per_unit or settings.arena_attempts_per_unit
    if attempts_per_unit > settings.arena_attempts_per_unit:
        errors.append("Attempts per unit exceed the server maximum")
    attempts = min(settings.arena_max_attempts, len(units) * attempts_per_unit)
    if data.max_attempts is not None:
        attempts = data.max_attempts
    if attempts < len(units) or attempts > settings.arena_max_attempts:
        errors.append("Attempt cap must cover the plan and fit the configured maximum")
    if any(
        count > settings.arena_provider_request_limit.get(key, settings.arena_max_attempts)
        for key, count in provider_counts.items()
    ):
        errors.append("Planned count exceeds a provider attempt cap")
    if config["cost_budget_usd"] is not None:
        errors.append("Hard cost budgets are unavailable. Use request, attempt and output limits")
    tokens = data.max_output_tokens or settings.arena_max_output_tokens
    duration = data.max_duration_seconds or settings.arena_max_duration_seconds
    if tokens > settings.arena_max_output_tokens or duration > settings.arena_max_duration_seconds:
        errors.append("Output or duration limit exceeds the server maximum")
    reviewed = record.content.get("preview_summary", {})
    dataset = db.get(AuditRecord, record.dataset_id)
    cases = {case["scenario_id"]: case for case in dataset.content["scenarios"]}
    selected = {}
    for unit in units:
        source = unit.snapshot
        case_id = source["scenario"]["scenario_id"]
        case = cases.get(case_id, {})
        variant_id = source["variant"].get("variant_id")
        variant = next(
            (v for v in case.get("variants", []) if v.get("variant_id") == variant_id), {}
        )
        selected[unit.id] = {
            "label": case.get("ground_truth_provenance"),
            "language": variant.get("validation_status"),
            "policy": source["policy"]["status"],
        }
    if not record.content["preview"]:
        version_hashes = {
            u.snapshot["policy"]["version_id"]: u.snapshot["policy"]["content_hash"] for u in units
        }
        for version_id, expected_hash in version_hashes.items():
            version = db.get(PolicyVersion, version_id)
            if (
                version is None
                or version.status != "VERIFIED"
                or version.content_hash != expected_hash
            ):
                errors.append("Authoritative policy snapshot is no longer verified")
                break
        if any(
            value["label"] != "human_verified" or value["language"] != "INDEPENDENTLY_REVIEWED"
            for value in selected.values()
        ):
            errors.append("Authoritative labels or language reviews are missing")
    run_config = {
        "planned_requests": len(units),
        "models": models,
        "provider_counts": provider_counts,
        "published_rates_inr_per_million": published_rates,
        "ai_credits_binding": endpoint_binding("ai_credits", settings)
        if "ai_credits" in provider_counts
        else None,
        "compatible_binding": compatible_binding(settings)
        if "compatible" in provider_counts
        else None,
        "max_attempts": attempts,
        "attempts_per_unit": attempts_per_unit,
        "provider_attempt_limits": settings.arena_provider_request_limit,
        "max_concurrency": min(config["max_concurrency"], settings.arena_global_concurrency),
        "max_output_tokens": tokens,
        "max_duration_seconds": duration,
        "timeout_seconds": min(config["timeout_seconds"], settings.arena_timeout_seconds),
        "temperature": data.temperature,
        "seed": data.seed,
        "paid_provider": live,
        "prompt_strategy": config["prompt_strategy"],
        "draft_research": record.content["preview"],
        "policy_verification": reviewed.get("policy_verification_by_version", {}),
        "ground_truth_provenance": reviewed.get("ground_truth_provenance", {}),
        "language_review": "research_only"
        if record.content["preview"]
        else "independently_reviewed_selection",
        "unit_review": selected,
        "dataset_fingerprint": record.content["dataset_fingerprint"],
        "system_instructions": SYSTEM_INSTRUCTIONS,
        "pricing": {
            m["id"]: settings.arena_verified_pricing[m["id"]].model_dump(mode="json")
            for m in models.values()
            if m["id"] in settings.arena_verified_pricing
        },
    }
    return run_config, units, errors


def snapshot(db, run):
    db.flush()
    counts = dict(
        db.execute(
            select(RunUnit.state, func.count())
            .where(RunUnit.run_id == run.id)
            .group_by(RunUnit.state)
        ).all()
    )
    total = sum(counts.values())
    terminal = sum(counts.get(k, 0) for k in ("SUCCEEDED", "FAILED", "CANCELLED"))
    return {
        "experiment_id": run.experiment_id,
        "run_id": run.id,
        "state": run.state,
        "total": total,
        "pending": counts.get("PENDING", 0),
        "running": sum(counts.get(k, 0) for k in IN_FLIGHT),
        "successful": counts.get("SUCCEEDED", 0),
        "failed": counts.get("FAILED", 0),
        "cancelled": counts.get("CANCELLED", 0),
        "completion_percent": round(100 * terminal / total, 2) if total else 0,
        "timestamp": now().isoformat(),
    }


def event(db, run, kind, **fields):
    db.add(ExecutionEvent(run_id=run.id, type=kind, payload={**snapshot(db, run), **fields}))


def finish_if_terminal(db, run):
    state = snapshot(db, run)
    if state["pending"] or state["running"] or run.state in TERMINAL:
        return
    if run.state == "CANCELLING" or state["cancelled"] == state["total"]:
        run.state, label = "CANCELLED", "experiment.cancelled"
    elif state["successful"] == state["total"]:
        run.state, label = "COMPLETED", "experiment.completed"
    elif state["successful"]:
        run.state, label = "PARTIALLY_COMPLETED", "experiment.completed"
    else:
        run.state, label = "FAILED", "experiment.failed"
    run.finished_at = now()
    event(db, run, label)


def cancel(db, run, *, reason="owner_requested"):
    if run.state in ACTIVE and run.state != "CANCELLING":
        run.state = "CANCELLING"
        db.execute(
            update(RunUnit)
            .where(RunUnit.run_id == run.id, RunUnit.state.in_({"PENDING", "CLAIMED"}))
            .values(state="CANCELLED", lease_until=None, claim_token=None)
        )
        event(db, run, "experiment.cancelling", reason=reason)
    finish_if_terminal(db, run)


def start(db, experiment_id, user, data, settings):
    gateway_models = gateway_catalogue(settings)
    scheduler_lock(db)
    record = owned_record(db, experiment_id, "experiment", user)
    if data.rerun and not data.idempotency_key:
        raise HTTPException(422, "Reruns require an idempotency key")
    if not data.rerun and data.idempotency_key:
        raise HTTPException(422, "An idempotency key is used only for explicit reruns")
    key = f"rerun:{data.idempotency_key}" if data.rerun else "initial"
    request = data.model_dump(mode="json")
    existing = db.scalar(
        select(ExperimentRun).where(
            ExperimentRun.experiment_id == record.id, ExperimentRun.start_key == key
        )
    )
    if existing:
        if existing.configuration["start_request"] != request:
            raise HTTPException(409, "Start key already used with other settings")
        return row_dict(existing)
    active = select(ExperimentRun).where(ExperimentRun.state.in_(ACTIVE))
    if db.scalar(select(active.where(ExperimentRun.experiment_id == record.id).exists())):
        raise HTTPException(409, "Experiment already has an active run")
    if (
        db.scalar(select(func.count()).select_from(active.subquery()))
        >= settings.arena_global_active_runs
    ):
        raise HTTPException(409, "Global active run limit reached")
    if (
        db.scalar(
            select(func.count()).select_from(
                active.where(ExperimentRun.owner_id == user.id).subquery()
            )
        )
        >= settings.arena_user_active_runs
    ):
        raise HTTPException(409, "User active run limit reached")
    config, units, errors = assess(db, record, data, settings, gateway_models)
    if config["paid_provider"] and not data.confirm_live:
        errors.append("Live provider requests require explicit confirmation")
    if errors:
        raise HTTPException(422, ". ".join(errors))
    started = now()
    run = ExperimentRun(
        experiment_id=record.id,
        owner_id=user.id,
        start_key=key,
        state="QUEUED",
        configuration={**config, "start_request": request},
        deadline=started + timedelta(seconds=config["max_duration_seconds"]),
    )
    db.add(run)
    db.flush()
    for unit in units:
        label = unit.snapshot["model_configuration"]["model"]
        db.add(
            RunUnit(
                run_id=run.id,
                unit_id=unit.id,
                state="PENDING",
                available_at=started,
                provider=config["models"][label]["provider"],
            )
        )
    event(db, run, "experiment.queued")
    db.commit()
    return row_dict(run)
