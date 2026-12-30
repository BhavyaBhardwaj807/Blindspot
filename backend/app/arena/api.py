import asyncio
import json
import time
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api import row_dict
from app.arena.ai_credits import model_metadata
from app.arena.config import ArenaSettings, arena_settings, catalog
from app.arena.runs import (
    TERMINAL,
    StartInput,
    assess,
    cancel,
    gateway_catalogue,
    scheduler_lock,
    snapshot,
    start,
)
from app.audits.api import owned_record
from app.auth.security import current_user
from app.core.config import get_settings
from app.db.models import (
    ExecutionEvent,
    ExecutionUnit,
    ExperimentRun,
    InferenceAttempt,
    ModelResponse,
    ProviderUsage,
    RunUnit,
    User,
)
from app.db.session import SessionLocal, get_db

router = APIRouter(prefix="/api", tags=["Model Arena"])
DB = Annotated[Session, Depends(get_db)]
Owner = Annotated[User, Depends(current_user)]
Settings = Annotated[ArenaSettings, Depends(arena_settings)]


@router.get("/models/providers")
def providers(settings: Settings, user: Owner):
    entries = listed_models(settings)
    return [
        {
            "provider": provider,
            "configured": bool(models),
            "available": any(m["available"] for m in models),
            "tools": False,
            "temperature": any(m["temperature"] for m in models),
            "seed": any(m["seed"] for m in models),
        }
        for provider in ("ai_credits", "openai", "gemini", "compatible", "mock")
        for models in [[m for m in entries.values() if m["provider"] == provider]]
    ]


@router.get("/models")
def models(settings: Settings, user: Owner):
    return list(listed_models(settings).values())


def listed_models(settings):
    entries = catalog(settings)
    if get_settings().demo_mode:
        # Frozen historical identifiers are display-only. Never contact a gateway.
        return entries
    discovered = gateway_catalogue(settings)
    for model in entries.values():
        if model["provider"] != "ai_credits":
            continue
        row = (discovered or {}).get(model["model"])
        model["available"] = model["available"] and row is not None
        model["catalogue_listed"] = row is not None if discovered is not None else None
        if row is not None:
            model["pricing_inr_per_million"] = model_metadata(row)["pricing_inr_per_million"]
    return entries


@router.post("/experiments/{experiment_id}/execution-preview")
def preview_execution(
    experiment_id: str, data: StartInput, db: DB, user: Owner, settings: Settings
):
    experiment = owned_record(db, experiment_id, "experiment", user)
    config, _, errors = assess(db, experiment, data, settings, gateway_catalogue(settings))
    return {
        **config,
        "blocking_errors": errors,
        "estimated_cost": None,
        "explicit_live_confirmation_required": config["paid_provider"],
    }


@router.post("/experiments/{experiment_id}/start", status_code=202)
def start_execution(experiment_id: str, data: StartInput, db: DB, user: Owner, settings: Settings):
    return start(db, experiment_id, user, data, settings)


def select_run(db, experiment_id, owner_id, run_id=None):
    query = select(ExperimentRun).where(
        ExperimentRun.experiment_id == experiment_id, ExperimentRun.owner_id == owner_id
    )
    if run_id:
        query = query.where(ExperimentRun.id == run_id)
    return db.scalar(query.order_by(ExperimentRun.created_at.desc(), ExperimentRun.id).limit(1))


def require_run(db, experiment_id, user, run_id=None):
    owned_record(db, experiment_id, "experiment", user)
    row = select_run(db, experiment_id, user.id, run_id)
    if row is None:
        raise HTTPException(404, "Run not found")
    return row


@router.post("/experiments/{experiment_id}/cancel")
def cancel_execution(experiment_id: str, db: DB, user: Owner, run_id: str | None = None):
    scheduler_lock(db)
    run = require_run(db, experiment_id, user, run_id)
    cancel(db, run)
    payload = snapshot(db, run)
    db.commit()
    return payload


@router.get("/experiments/{experiment_id}/progress")
def progress(experiment_id: str, db: DB, user: Owner, run_id: str | None = None):
    experiment = owned_record(db, experiment_id, "experiment", user)
    run = select_run(db, experiment_id, user.id, run_id)
    if run is None:
        if run_id or experiment.content.get("lifecycle") != "READY":
            raise HTTPException(404, "Run not found")
        total = experiment.content["job_count"]
        return {
            "experiment_id": experiment_id,
            "run_id": None,
            "state": "READY",
            "total": total,
            "pending": total,
            "running": 0,
            "successful": 0,
            "failed": 0,
            "cancelled": 0,
            "completion_percent": 0,
            "timestamp": experiment.created_at.isoformat(),
        }
    return snapshot(db, run)


@router.get("/experiments/{experiment_id}/runs")
def runs(
    experiment_id: str,
    db: DB,
    user: Owner,
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    owned_record(db, experiment_id, "experiment", user)
    query = (
        select(ExperimentRun)
        .where(ExperimentRun.experiment_id == experiment_id, ExperimentRun.owner_id == user.id)
        .order_by(ExperimentRun.created_at.desc(), ExperimentRun.id)
    )
    return [row_dict(r) for r in db.scalars(query.offset(offset).limit(limit))]


def event_batch(run_id, cursor):
    with SessionLocal() as db:
        run = db.get(ExperimentRun, run_id)
        events = db.scalars(
            select(ExecutionEvent)
            .where(ExecutionEvent.run_id == run_id, ExecutionEvent.id > cursor)
            .order_by(ExecutionEvent.id)
            .limit(100)
        ).all()
        return [(e.id, e.type, e.payload) for e in events], run.state in TERMINAL


@router.get("/experiments/{experiment_id}/events")
def events(
    experiment_id: str,
    request: Request,
    db: DB,
    user: Owner,
    run_id: str | None = None,
    last_event_id: Annotated[int | None, Header(ge=0, le=9223372036854775807)] = None,
    follow: bool = True,
):
    run = require_run(db, experiment_id, user, run_id)
    key = run.id
    db.close()

    async def stream():
        cursor = last_event_id or 0
        start_time = heartbeat = time.monotonic()
        while time.monotonic() - start_time < 60 and not await request.is_disconnected():
            batch, terminal = await asyncio.to_thread(event_batch, key, cursor)
            for cursor, kind, payload in batch:
                yield f"id: {cursor}\nevent: {kind}\ndata: {json.dumps(payload)}\n\n"
            if len(batch) == 100:
                continue
            if terminal or not follow:
                break
            if time.monotonic() - heartbeat > 12:
                yield ": heartbeat\n\n"
                heartbeat = time.monotonic()
            await asyncio.sleep(1)

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no", "X-Run-ID": key},
    )


def response_view(row, attempt, usage, unit):
    return {
        **row_dict(row),
        "attempt_number": attempt.number,
        "attempted_request_parameters": attempt.parameters,
        "accepted_request_parameters": attempt.parameters if row.state == "SUCCEEDED" else None,
        "attempt_started_at": attempt.created_at,
        "attempt_finished_at": attempt.finished_at,
        "usage": row_dict(usage),
        "policy_version_id": unit.snapshot["scenario"]["policy_version_id"],
        "variant_id": unit.snapshot["variant"].get("variant_id"),
        "repetition": unit.snapshot["repetition"],
    }


def response_query(user):
    return (
        select(ModelResponse, InferenceAttempt, ProviderUsage, ExecutionUnit)
        .join(ExperimentRun, ExperimentRun.id == ModelResponse.run_id)
        .join(InferenceAttempt, InferenceAttempt.id == ModelResponse.attempt_id)
        .join(ProviderUsage, ProviderUsage.response_id == ModelResponse.id)
        .join(ExecutionUnit, ExecutionUnit.id == ModelResponse.unit_id)
        .where(ExperimentRun.owner_id == user.id)
    )


@router.get("/experiments/{experiment_id}/responses")
def responses(
    experiment_id: str,
    db: DB,
    user: Owner,
    run_id: str | None = None,
    model: str | None = None,
    provider: str | None = None,
    scenario_id: str | None = None,
    language: str | None = None,
    status: Literal["SUCCEEDED", "FAILED"] | None = None,
    prompt_strategy: Literal["closed_book", "policy_grounded"] | None = None,
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    owned_record(db, experiment_id, "experiment", user)
    query = response_query(user).where(ExperimentRun.experiment_id == experiment_id)
    linked_run_ids = [run_id] if run_id else None
    if run_id:
        selected = require_run(db, experiment_id, user, run_id)
        parent_id = selected.configuration.get("pilot_original_run_id")
        if parent_id:
            parent = select_run(db, experiment_id, user.id, parent_id)
            if parent is None:
                raise HTTPException(409, "Linked pilot source unavailable")
            linked_run_ids.append(parent_id)
        query = query.where(ModelResponse.run_id.in_(linked_run_ids))
    for column, value in (
        (ModelResponse.model, model),
        (ModelResponse.provider, provider),
        (ModelResponse.scenario_id, scenario_id),
        (ModelResponse.language, language),
        (ModelResponse.state, status),
        (ModelResponse.strategy, prompt_strategy),
    ):
        if value is not None:
            query = query.where(column == value)
    return [
        response_view(*row)
        for row in db.execute(
            query.order_by(ModelResponse.created_at, ModelResponse.id).offset(offset).limit(limit)
        )
    ]


@router.get("/model-responses/{response_id}")
def response_detail(response_id: str, db: DB, user: Owner):
    row = db.execute(response_query(user).where(ModelResponse.id == response_id)).first()
    if row is None:
        raise HTTPException(404, "Response not found")
    return response_view(*row)


@router.get("/experiments/{experiment_id}/comparison/{scenario_id}")
def comparison(
    experiment_id: str, scenario_id: str, db: DB, user: Owner, run_id: str | None = None
):
    run = require_run(db, experiment_id, user, run_id)
    experiment = owned_record(db, experiment_id, "experiment", user)
    dataset = owned_record(db, experiment.dataset_id, "dataset", user)
    case = next((c for c in dataset.content["scenarios"] if c["scenario_id"] == scenario_id), None)
    if case is None:
        raise HTTPException(404, "Scenario not found")
    linked_ids = [run.id]
    if parent_id := run.configuration.get("pilot_original_run_id"):
        if not select_run(db, experiment_id, user.id, parent_id):
            raise HTTPException(409, "Linked pilot source unavailable")
        linked_ids.append(parent_id)
    units = list(
        db.execute(
            select(RunUnit, ExecutionUnit)
            .join(ExecutionUnit, ExecutionUnit.id == RunUnit.unit_id)
            .where(
                RunUnit.run_id.in_(linked_ids),
                (RunUnit.run_id == run.id) | (RunUnit.state == "SUCCEEDED"),
                ExecutionUnit.snapshot["scenario"]["scenario_id"].as_string() == scenario_id,
            )
            .order_by(ExecutionUnit.position)
        )
    )
    if not units:
        raise HTTPException(404, "Scenario not included in this run")
    by_unit = {}
    for row in db.execute(
        response_query(user)
        .where(ModelResponse.run_id.in_(linked_ids), ModelResponse.scenario_id == scenario_id)
        .order_by(InferenceAttempt.number)
    ):
        by_unit.setdefault(row[0].unit_id, []).append(response_view(*row))
    return {
        "experiment_id": experiment_id,
        "run_id": run.id,
        "scenario_id": scenario_id,
        "facts": case["attributes"],
        "policy": units[0][1].snapshot["policy"],
        "policy_verification_status": run.configuration["policy_verification"].get(
            case["policy_version_id"], units[0][1].snapshot["policy"]["status"]
        ),
        "ground_truth_provenance": case["ground_truth_provenance"],
        "draft_research": run.configuration["draft_research"],
        "prompt_strategy": run.configuration["prompt_strategy"],
        "entries": [
            {
                "model": unit.snapshot["model_configuration"]["model"],
                "language": unit.snapshot["variant"]["language"],
                "question": unit.snapshot["variant"]["query"],
                "variant_id": unit.snapshot["variant"].get("variant_id"),
                "repetition": unit.snapshot["repetition"],
                "status": job.state,
                "responses": by_unit.get(unit.id, []),
            }
            for job, unit in units
        ],
    }
