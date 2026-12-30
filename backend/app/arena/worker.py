"""Durable PostgreSQL execution with short transactional leases."""

import asyncio
import hashlib
import logging
import random
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import func, select, update

from app.arena.config import arena_settings, endpoint_binding, resolve_model
from app.arena.providers import ProviderError, infer, output_token_parameter
from app.arena.runs import ACTIVE, IN_FLIGHT, cancel, event, finish_if_terminal, scheduler_lock
from app.db.models import (
    ExecutionUnit,
    ExperimentRun,
    InferenceAttempt,
    ModelResponse,
    ProviderUsage,
    RunUnit,
    now,
    uid,
)
from app.db.session import SessionLocal

log = logging.getLogger(__name__)


def totals(db, run, provider=None):
    query = select(func.coalesce(func.sum(RunUnit.attempts), 0)).where(RunUnit.run_id == run.id)
    if provider:
        query = query.where(RunUnit.provider == provider)
    return db.scalar(query)


def available_attempt(db, run, provider, settings):
    config = run.configuration
    global_limit = min(config["max_attempts"], settings.arena_max_attempts)
    provider_limit = min(
        config["provider_attempt_limits"].get(provider, global_limit),
        settings.arena_provider_request_limit.get(provider, global_limit),
    )
    return totals(db, run) < global_limit and totals(db, run, provider) < provider_limit


def persist_outcome(db, run, job, attempt, unit, result, error):
    source = unit.snapshot
    label = source["model_configuration"]["model"]
    model = run.configuration["models"][label]
    finished = now()
    attempt.finished_at = finished
    attempt.state = "FAILED" if error else "SUCCEEDED"
    attempt.error = error.metadata() if error else None
    if result is None:
        result = {
            "provider": job.provider,
            "requested_model": model["model"],
            "returned_model": None,
            "text": None,
            "provider_request_id": error.request_id,
            "provider_response_id": None,
            "input_tokens": None,
            "output_tokens": None,
            "total_tokens": None,
            "finish_reason": None,
            "safety": None,
            "latency_ms": None
            if error.category == "interrupted_in_flight"
            else round((finished - attempt.created_at).total_seconds() * 1000),
            "timestamp": finished.isoformat(),
            "error": error.metadata(),
        }
    if job.provider == "ai_credits":
        result = {
            **result,
            "gateway": model["gateway"],
            "underlying_provider": model["underlying_provider"],
            "generation_parameters": {
                k: attempt.parameters[k]
                for k in ("max_output_tokens", "output_token_parameter", "temperature", "seed")
                if k in attempt.parameters and attempt.parameters[k] is not None
            },
        }
    pricing = run.configuration["pricing"].get(model["id"]) if job.provider != "mock" else None
    cost = None
    if pricing and all(type(result.get(k)) is int for k in ("input_tokens", "output_tokens")):
        thought_tokens = (result.get("usage_details") or {}).get("thought_tokens") or 0
        billable_output = result["output_tokens"] + thought_tokens
        amount = (
            Decimal(pricing["input_per_million_usd"]) * result["input_tokens"]
            + Decimal(pricing["output_per_million_usd"]) * billable_output
        ) / 1000000
        cost = str(amount)
    entry = ModelResponse(
        attempt_id=attempt.id,
        run_id=run.id,
        unit_id=unit.id,
        provider=job.provider,
        model=model["model"],
        scenario_id=source["scenario"]["scenario_id"],
        language=source["variant"]["language"],
        strategy=source["prompt_strategy"],
        state=attempt.state,
        prompt_hash=hashlib.sha256(source["prompt"].encode()).hexdigest(),
        result=result,
    )
    db.add(entry)
    db.flush()
    db.add(
        ProviderUsage(
            response_id=entry.id,
            input_tokens=result.get("input_tokens"),
            output_tokens=result.get("output_tokens"),
            total_tokens=result.get("total_tokens"),
            cost=cost,
            currency="USD" if pricing else None,
            pricing_version=pricing["version"] if pricing else None,
        )
    )


def recover(db, current, local_safe=False):
    expired = list(
        db.scalars(
            select(RunUnit)
            .where(RunUnit.state.in_(IN_FLIGHT), RunUnit.lease_until <= current)
            .with_for_update(skip_locked=True)
        )
    )
    for job in expired:
        if local_safe and job.provider != "mock":
            continue
        run = db.get(ExperimentRun, job.run_id)
        if job.state == "RUNNING":
            attempt = db.scalar(
                select(InferenceAttempt).where(
                    InferenceAttempt.run_unit_id == job.id, InferenceAttempt.number == job.attempts
                )
            )
            error = ProviderError("interrupted_in_flight", ambiguous=True)
            persist_outcome(db, run, job, attempt, db.get(ExecutionUnit, job.unit_id), None, error)
            job.state = "FAILED"
            event(db, run, "execution.failed", unit_id=job.unit_id, error=error.metadata())
        else:
            job.state = "CANCELLED" if run.state == "CANCELLING" else "PENDING"
        job.lease_until = None
        job.claim_token = None
        finish_if_terminal(db, run)
    if local_safe:
        return
    for run in db.scalars(
        select(ExperimentRun).where(
            ExperimentRun.state.in_(ACTIVE - {"CANCELLING"}), ExperimentRun.deadline <= current
        )
    ):
        cancel(db, run, reason="duration_limit")


def claim(settings, local_safe=False, local_since=None):
    current = now()
    with SessionLocal.begin() as db:
        scheduler_lock(db)
        if not local_safe:
            recover(db, current)
        provider_active = dict(
            db.execute(
                select(RunUnit.provider, func.count())
                .where(RunUnit.state.in_(IN_FLIGHT))
                .group_by(RunUnit.provider)
            ).all()
        )
        if sum(provider_active.values()) >= settings.arena_global_concurrency:
            return None
        runs = list(
            db.scalars(
                select(ExperimentRun)
                .where(ExperimentRun.state.in_({"QUEUED", "RUNNING"}))
                .where(*([ExperimentRun.created_at >= local_since] if local_since else []))
                .order_by(ExperimentRun.created_at, ExperimentRun.id)
            )
        )
        for run in runs:
            if local_safe and "mock" not in run.configuration["provider_counts"]:
                continue
            running = db.scalar(
                select(func.count())
                .select_from(RunUnit)
                .where(RunUnit.run_id == run.id, RunUnit.state.in_(IN_FLIGHT))
            )
            if running >= run.configuration["max_concurrency"]:
                continue
            permitted = []
            for provider in run.configuration["provider_counts"]:
                if local_safe and provider != "mock":
                    continue
                if not available_attempt(db, run, provider, settings):
                    stopped = db.execute(
                        update(RunUnit)
                        .where(
                            RunUnit.run_id == run.id,
                            RunUnit.state == "PENDING",
                            RunUnit.provider == provider,
                        )
                        .values(state="CANCELLED")
                    )
                    if stopped.rowcount:
                        event(db, run, "experiment.progress", reason="attempt_limit")
                elif provider_active.get(provider, 0) < settings.arena_provider_concurrency.get(
                    provider, settings.arena_global_concurrency
                ):
                    permitted.append(provider)
            finish_if_terminal(db, run)
            if not permitted:
                continue
            job = db.scalar(
                select(RunUnit)
                .join(ExecutionUnit, ExecutionUnit.id == RunUnit.unit_id)
                .where(
                    RunUnit.run_id == run.id,
                    RunUnit.state == "PENDING",
                    RunUnit.available_at <= current,
                    RunUnit.provider.in_(permitted),
                    *([RunUnit.provider == "mock"] if local_safe else []),
                )
                .order_by(RunUnit.attempts, ExecutionUnit.position)
                .limit(1)
                .with_for_update(of=RunUnit, skip_locked=True)
            )
            if job is None:
                continue
            job.state, job.lease_until, job.claim_token = (
                "CLAIMED",
                current + timedelta(seconds=30),
                uid(),
            )
            return job.id, job.claim_token
    return None


def begin(work, settings):
    key, token = work
    with SessionLocal.begin() as db:
        scheduler_lock(db)
        job = db.get(RunUnit, key)
        if job.state != "CLAIMED" or job.claim_token != token or job.lease_until <= now():
            return None
        run = db.get(ExperimentRun, job.run_id)
        if run.deadline <= now():
            cancel(db, run, reason="duration_limit")
            return None
        if not available_attempt(db, run, job.provider, settings):
            job.state, job.claim_token, job.lease_until = "CANCELLED", None, None
            finish_if_terminal(db, run)
            return None
        unit = db.get(ExecutionUnit, job.unit_id)
        config = run.configuration
        model = config["models"][unit.snapshot["model_configuration"]["model"]]
        active_model = resolve_model(model["id"], settings)
        timeout = min(
            config["timeout_seconds"],
            settings.arena_timeout_seconds,
            max(0.05, (run.deadline - now()).total_seconds()),
        )
        params = {
            "timeout_seconds": timeout,
            "max_output_tokens": config["max_output_tokens"],
            "temperature": config["temperature"],
            "seed": config["seed"],
            "system_instructions": config["system_instructions"],
            "output_token_parameter": output_token_parameter(job.provider, settings),
        }
        job.state, job.attempts = "RUNNING", job.attempts + 1
        job.lease_until = now() + timedelta(seconds=timeout + 20)
        attempt = InferenceAttempt(
            run_unit_id=job.id, number=job.attempts, parameters=params, state="RUNNING"
        )
        db.add(attempt)
        if run.state == "QUEUED":
            run.state = "RUNNING"
            event(db, run, "experiment.started")
        event(db, run, "execution.started", unit_id=unit.id, attempt_number=job.attempts)
        can_send = bool(
            active_model
            and active_model["available"]
            and active_model == model
            and endpoint_binding(job.provider, settings) == config.get(f"{job.provider}_binding")
            and params["max_output_tokens"] <= settings.arena_max_output_tokens
        )
        return model, unit.snapshot["prompt"], params, can_send


def complete(work, settings, result=None, error=None):
    key, token = work
    current = now()
    with SessionLocal.begin() as db:
        scheduler_lock(db)
        job = db.get(RunUnit, key)
        if job.state != "RUNNING" or job.claim_token != token:
            return
        run = db.get(ExperimentRun, job.run_id)
        unit = db.get(ExecutionUnit, job.unit_id)
        attempt = db.scalar(
            select(InferenceAttempt).where(
                InferenceAttempt.run_unit_id == job.id, InferenceAttempt.number == job.attempts
            )
        )
        persist_outcome(db, run, job, attempt, unit, result, error)
        delay = (
            max(error.retry_after or 0, min(30, 2 ** (job.attempts - 1)) * random.uniform(0.8, 1.2))
            if error
            else 0
        )
        available_at = current + timedelta(seconds=min(delay, 86400))
        if error and error.category == "rate_limit":
            db.execute(
                update(RunUnit)
                .where(
                    RunUnit.provider == job.provider,
                    RunUnit.state == "PENDING",
                    RunUnit.available_at < available_at,
                )
                .values(available_at=available_at)
            )
        retry = (
            error
            and error.transient
            and run.state != "CANCELLING"
            and job.attempts < run.configuration["attempts_per_unit"]
            and available_at < run.deadline
            and available_attempt(db, run, job.provider, settings)
        )
        job.claim_token, job.lease_until = None, None
        if retry:
            job.state, job.available_at = "PENDING", available_at
            kind = "execution.retrying"
        elif error:
            job.state = "FAILED"
            kind = "execution.failed"
        else:
            job.state = "SUCCEEDED"
            kind = "execution.succeeded"
        event(
            db,
            run,
            kind,
            unit_id=unit.id,
            attempt_number=attempt.number,
            error=error.metadata() if error else None,
            **({"retry_at": available_at.isoformat()} if retry else {}),
        )
        finish_if_terminal(db, run)


async def execute(work, settings, *, adapter=infer):
    started = await asyncio.to_thread(begin, work, settings)
    if started is None:
        return
    model, prompt, parameters, enabled = started
    try:
        if not enabled:
            raise ProviderError("provider_configuration_unavailable")
        async with asyncio.timeout(parameters["timeout_seconds"]):
            result = await adapter(model, prompt, parameters, settings)
    except TimeoutError:
        await asyncio.to_thread(
            complete, work, settings, error=ProviderError("timeout", True, ambiguous=True)
        )
    except ProviderError as error:
        await asyncio.to_thread(complete, work, settings, error=error)
    except Exception:
        await asyncio.to_thread(
            complete, work, settings, error=ProviderError("unknown_provider_error", ambiguous=True)
        )
    else:
        await asyncio.to_thread(complete, work, settings, result=result)


async def worker(
    settings=None, *, local_safe=False, local_since=None, stop_requested=lambda: False
):
    settings = settings or arena_settings()
    tasks = set()
    try:
        while not stop_requested():
            finished = {task for task in tasks if task.done()}
            for task in finished:
                if task.exception():
                    log.error("Arena task interrupted; lease recovery will reconcile it")
            tasks -= finished
            if len(tasks) < settings.arena_global_concurrency:
                try:
                    work = await asyncio.to_thread(claim, settings, local_safe, local_since)
                except Exception:
                    log.error("Arena worker could not claim a unit")
                    work = None
                if work:
                    tasks.add(asyncio.create_task(execute(work, settings)))
                    continue
            if tasks:
                await asyncio.wait(tasks, timeout=0.5, return_when=asyncio.FIRST_COMPLETED)
            else:
                await asyncio.sleep(1)
    finally:
        # Graceful stop lets current requests return. A killed process is reconciled by leases.
        await asyncio.gather(*tasks, return_exceptions=True)
