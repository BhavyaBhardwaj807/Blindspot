"""Evaluate immutable Arena history in a separate leased worker."""

import asyncio
import logging
from datetime import timedelta

from sqlalchemy import func, select, text

from app.audits.datasets import policy_bundle
from app.audits.scenarios import fingerprint
from app.db.models import (
    AuditEvaluation,
    AuditFinding,
    AuditRecord,
    CalibrationBatch,
    CounterfactualEvaluation,
    ExecutionUnit,
    ExperimentRun,
    FailureCheck,
    FindingEvidence,
    ModelResponse,
    PolicyClaim,
    ResponseInterpretation,
    SemanticAttempt,
    now,
    uid,
)
from app.db.session import SessionLocal
from app.evaluation.calibration_policy import POLICY, record_result
from app.evaluation.compare import compare_groups
from app.evaluation.detect import assess
from app.evaluation.semantic import INSTRUCTIONS, semantic_inference, semantic_settings

VERSION = "4.2.0"
LEASE = timedelta(seconds=180)
log = logging.getLogger(__name__)


def take_responses(db, run_id, response_id=None):
    query = select(ModelResponse).where(ModelResponse.run_id == run_id)
    if response_id:
        return list(db.scalars(query.where(ModelResponse.id == response_id)))
    ordered = db.scalars(
        query.order_by(ModelResponse.unit_id, ModelResponse.created_at.desc(), ModelResponse.id)
    )
    latest = {}
    for row in ordered:
        latest.setdefault(row.unit_id, row)
    return list(latest.values())


def claim(settings, local_safe=False, local_since=None):
    with SessionLocal.begin() as db:
        db.execute(text("SELECT pg_advisory_xact_lock(33813, 44001)"))
        expired = db.scalars(
            select(AuditEvaluation)
            .where(AuditEvaluation.state == "RUNNING", AuditEvaluation.lease_until <= now())
            .with_for_update(skip_locked=True)
        )
        for job in expired:
            if local_safe:
                continue
            job.lease_token, job.lease_until = None, None
            if job.configuration["mode"] in {"hybrid", "hybrid_extract"}:
                job.state, job.error_code = "FAILED", "SEMANTIC_DISPATCH_AMBIGUOUS"
                if batch_id := job.configuration.get("calibration_id"):
                    batch = db.get(CalibrationBatch, batch_id, with_for_update=True)
                    batch.state, batch.stop_reason = "STOPPED", "SEMANTIC_DISPATCH_AMBIGUOUS"
                for attempt in db.scalars(
                    select(SemanticAttempt).where(
                        SemanticAttempt.evaluation_id == job.id, SemanticAttempt.state == "RUNNING"
                    )
                ):
                    attempt.state = "FAILED"
                    attempt.provenance = {
                        **attempt.provenance,
                        "error": {"category": "interrupted_in_flight", "billing_unknown": True},
                    }
            else:
                job.state = "QUEUED"
        db.flush()
        active = db.scalar(
            select(func.count())
            .select_from(AuditEvaluation)
            .where(AuditEvaluation.state == "RUNNING")
        )
        if active >= settings.evaluator_concurrency:
            return None
        queued = db.scalars(
            select(AuditEvaluation)
            .where(AuditEvaluation.state == "QUEUED", AuditEvaluation.version == VERSION)
            .where(*([AuditEvaluation.created_at >= local_since] if local_since else []))
            .with_for_update(skip_locked=True)
            .order_by(AuditEvaluation.created_at, AuditEvaluation.id)
        )
        running_batches = {
            j.configuration.get("calibration_id")
            for j in db.scalars(select(AuditEvaluation).where(AuditEvaluation.state == "RUNNING"))
        }
        job = None
        for candidate in queued:
            if local_safe and candidate.configuration.get("mode") != "deterministic":
                continue
            batch_id = candidate.configuration.get("calibration_id")
            if batch_id:
                batch = db.get(CalibrationBatch, batch_id)
                if not batch or batch.state != "APPROVED":
                    candidate.state, candidate.error_code = "FAILED", "CALIBRATION_STOPPED"
                    continue
                if batch_id in running_batches:
                    continue
            job = candidate
            break
        if not job:
            return None
        job.state, job.lease_token, job.lease_until = "RUNNING", uid(), now() + LEASE
        return job.id, job.lease_token


def locked(db, work):
    identifier, token = work
    job = db.scalar(
        select(AuditEvaluation).where(AuditEvaluation.id == identifier).with_for_update()
    )
    return job if job and job.state == "RUNNING" and job.lease_token == token else None


def preparation(db, job, response, run, dataset, cases):
    unit = db.get(ExecutionUnit, response.unit_id).snapshot
    case = cases[response.scenario_id]
    bundle = policy_bundle(dataset.content, case["policy_version_id"])
    review = run.configuration.get("unit_review", {}).get(response.unit_id, {})
    policy_review = review.get("policy", unit["policy"]["status"])
    language_review = review.get("language")
    result = assess(response.result, case, bundle)
    authoritative = (
        not run.configuration["draft_research"]
        and policy_review == "VERIFIED"
        and case["ground_truth_provenance"] == "human_verified"
        and language_review == "INDEPENDENTLY_REVIEWED"
        and not result["unresolved"]
    )
    return {
        "response_id": response.id,
        "provider": response.provider,
        "model": response.model,
        "language": response.language,
        "strategy": response.strategy,
        "scenario_id": response.scenario_id,
        "unit": unit,
        "case": case,
        "bundle": bundle,
        "response": response.result,
        "assessment": result,
        "review": {
            "policy": policy_review,
            "label": case["ground_truth_provenance"],
            "language": language_review,
            "interpretation": "AUTOMATED",
            "finding": "PENDING",
            "authority_prerequisites": authoritative,
        },
    }


def persist_finding(db, job, interpretation, classification, context, comparison_id=None):
    key = fingerprint([interpretation.response_id, classification["issue_key"], comparison_id])
    existing = db.scalar(
        select(AuditFinding.id).where(
            AuditFinding.evaluation_id == job.id, AuditFinding.finding_key == key
        )
    )
    if existing:
        return
    row = AuditFinding(
        evaluation_id=job.id,
        interpretation_id=interpretation.id,
        comparison_id=comparison_id,
        finding_key=key,
        category=classification["category"],
        severity=classification["severity"],
        method=classification["method"],
        scholarship=context["policy"]["stable_id"],
        snapshot={k: v for k, v in classification.items() if k != "evidence"},
    )
    db.add(row)
    db.flush()
    db.add_all(FindingEvidence(finding_id=row.id, snapshot=e) for e in classification["evidence"])


def persist_response(db, job, context, semantic, proposals):
    assessment, unit = context["assessment"], context["unit"]
    # Keep distinct cited issues. Merge semantic corroboration using class plus overlapping quote.
    findings = list(assessment["findings"])
    for item in proposals:
        corroborated = next(
            (
                other
                for other in findings
                if other["category"] == item["category"]
                and other["excerpt"]
                and item["excerpt"]["start"] < other["excerpt"]["end"]
                and other["excerpt"]["start"] < item["excerpt"]["end"]
            ),
            None,
        )
        if corroborated:
            corroborated["method"] = "HYBRID"
        elif not any(other["issue_key"] == item["issue_key"] for other in findings):
            findings.append(item)
    info = {
        "scenario_id": context["scenario_id"],
        "language": context["language"],
        "provider": context["provider"],
        "model": context["model"],
        "returned_model": context["response"].get("returned_model"),
        "strategy": context["strategy"],
        "repetition": unit["repetition"],
        "variant_id": unit["variant"].get("variant_id"),
        "style": unit["variant"].get("style") or "standard",
        "policy_version_id": unit["scenario"]["policy_version_id"],
        "policy": unit["policy"],
        "facts": context["case"]["attributes"],
        "question": unit["variant"]["query"],
        "interpretation": {k: v for k, v in assessment["interpretation"].items() if k != "claims"},
        "expected_detail": assessment["expected"],
        "expected": assessment["expected"]["decision"],
        "verification": context["review"],
        "language_review": context["review"]["language"],
        "unresolved": assessment["unresolved"],
        "semantic": {
            k: v for k, v in (semantic or {}).items() if k not in {"result", "normalized_output"}
        },
    }
    if "routing" in context:
        info["routing"] = context["routing"]
        info["deterministic_interpretation"] = context["deterministic_interpretation"]
        result = (semantic or {}).get("result") or {}
        info["semantic_usage"] = (
            {
                key: result.get(key)
                for key in (
                    "input_tokens",
                    "output_tokens",
                    "total_tokens",
                    "usage_details",
                    "returned_model",
                    "gateway",
                    "latency_ms",
                    "finish_reason",
                    "billed_cost_inr",
                )
            }
            if result
            else None
        )
    record = ResponseInterpretation(
        evaluation_id=job.id, response_id=context["response_id"], snapshot=info
    )
    db.add(record)
    db.flush()
    db.add_all(PolicyClaim(interpretation_id=record.id, claim=c) for c in assessment["claims"])
    db.add_all(
        FailureCheck(interpretation_id=record.id, name=c["check"], status=c["status"])
        for c in assessment["checks"]
    )
    for item in findings:
        persist_finding(db, job, record, item, info)
    job.completed += 1
    job.lease_until = now() + LEASE


def extraction_route(parsed, response_id, sample_ids):
    if parsed["operational"] not in {None, "UNINTERPRETABLE_RESPONSE"}:
        return "operational_skip"
    if parsed["decision"] in {"UNCLEAR", "CONDITIONAL"} or parsed.get("conflicting_conclusions"):
        return "ambiguous"
    if response_id in sample_ids:
        return "audit_sample"
    if not parsed["decision_spans"]:
        return "missing_conclusion_excerpt"
    return "deterministic_only"


def apply_extraction(context, semantic):
    deterministic = context["deterministic_interpretation"]
    extraction = (semantic or {}).get("extraction")
    if not extraction:
        return
    observed = extraction["decision"]
    original = deterministic["decision"]
    if observed in {"UNCLEAR", "NO_RESPONSE", "REFUSAL"}:
        semantic["outcome"] = "INTERPRETATION_UNCERTAIN"
        return
    if original == observed:
        semantic["outcome"] = "AGREEMENT"
        return
    context["review"]["authority_prerequisites"] = False
    if original not in {"UNCLEAR", "CONDITIONAL"}:
        semantic["outcome"] = "INTERPRETER_DISAGREEMENT"
        context["assessment"] = assess(
            context["response"],
            context["case"],
            context["bundle"],
            interpretation={**deterministic, "decision": "UNCLEAR", "requires_review": True},
        )
        context["assessment"]["findings"] = []
        return
    statements = extraction["statements"]
    semantic["outcome"] = "SEMANTIC_ASSISTED"
    context["assessment"] = assess(
        context["response"],
        context["case"],
        context["bundle"],
        interpretation={
            **deterministic,
            "decision": observed,
            "operational": None,
            "method": "semantic_assisted",
            "requires_review": True,
            "decision_spans": [
                s for s in statements if s["kind"] in {"conclusion", "conditional_conclusion"}
            ],
            "conditions": [s for s in statements if s["kind"] == "condition"],
            "clarification_questions": [
                s for s in statements if s["kind"] in {"clarification", "indirect_request"}
            ],
        },
    )
    context["assessment"]["findings"] = [
        {**f, "method": "HYBRID"}
        for f in context["assessment"]["findings"]
        if f["evidence"] and f["excerpt"]
    ]


def prepare_next(work):
    with SessionLocal.begin() as db:
        job = locked(db, work)
        if job is None:
            return None
        batch = None
        if batch_id := job.configuration.get("calibration_id"):
            batch = db.get(CalibrationBatch, batch_id, with_for_update=True)
            if (
                not batch
                or batch.state != "APPROVED"
                or batch.digest != job.configuration.get("calibration_digest")
            ):
                job.state, job.error_code = "FAILED", "CALIBRATION_STOPPED"
                job.lease_token, job.lease_until = None, None
                return None
        done = set(
            db.scalars(
                select(ResponseInterpretation.response_id).where(
                    ResponseInterpretation.evaluation_id == job.id
                )
            )
        )
        key = next((key for key in job.configuration["response_ids"] if key not in done), None)
        if key is None:
            return None
        run = db.get(ExperimentRun, job.run_id)
        experiment = db.get(AuditRecord, run.experiment_id)
        dataset = db.get(AuditRecord, experiment.dataset_id)
        cases = {case["scenario_id"]: case for case in dataset.content["scenarios"]}
        context = preparation(db, job, db.get(ModelResponse, key), run, dataset, cases)
        do_semantic = (
            job.configuration["evaluator"]
            and not context["assessment"]["interpretation"]["operational"]
            and bool(context["response"].get("text"))
            and not context["assessment"]["unresolved"]
        )
        if job.configuration.get("extraction_prompt_version"):
            parsed = context["assessment"]["interpretation"]
            reason = extraction_route(parsed, key, job.configuration["audit_sample_ids"])
            if batch and reason != "operational_skip":
                reason = "approved_calibration"
            context["deterministic_interpretation"] = parsed
            context["routing"] = reason
            do_semantic = reason not in {"operational_skip", "deterministic_only"} and bool(
                context["response"].get("text")
            )
            if job.configuration.get("phase73_combined"):
                selected = job.configuration["semantic_response_ids"]
                do_semantic = key in selected
                context["routing"] = "approved_selection" if do_semantic else "deterministic_only"
        attempt = None
        if do_semantic:
            if batch:
                if batch.attempts >= POLICY["max_attempts"]:
                    batch.state, batch.stop_reason = "STOPPED", "ATTEMPT_LIMIT"
                    job.state, job.error_code = "FAILED", "ATTEMPT_LIMIT"
                    job.lease_token, job.lease_until = None, None
                    return None
                batch.attempts += 1
            attempt = SemanticAttempt(
                evaluation_id=job.id,
                response_id=key,
                state="RUNNING",
                provenance={
                    "evaluator": job.configuration["evaluator"],
                    "parameters": job.configuration["parameters"],
                },
            )
            db.add(attempt)
            db.flush()
        job.lease_until = now() + LEASE
        return context, job.configuration if do_semantic else None, attempt.id if attempt else None


def save(work, context, semantic, proposals, attempt_id):
    with SessionLocal.begin() as db:
        job = locked(db, work)
        if job is None:
            return
        if "routing" in context:
            apply_extraction(context, semantic)
        if attempt_id:
            attempt = db.get(SemanticAttempt, attempt_id)
            attempt.state, attempt.provenance = semantic["state"], semantic
        if batch_id := job.configuration.get("calibration_id"):
            batch = db.get(CalibrationBatch, batch_id, with_for_update=True)
            stop = record_result(batch, semantic) if semantic else None
            if semantic and semantic["state"] != "SUCCEEDED":
                context["assessment"]["interpretation"] = {
                    **context["assessment"]["interpretation"],
                    "decision": "UNCLEAR",
                    "requires_review": True,
                }
                context["assessment"]["findings"] = []
            persist_response(db, job, context, semantic, proposals)
            if stop:
                batch.state, batch.stop_reason = "STOPPED", stop
                job.state, job.error_code = "FAILED", stop
                job.lease_token, job.lease_until = None, None
            return
        persist_response(db, job, context, semantic, proposals)
        if (
            job.configuration.get("extraction_prompt_version")
            and semantic
            and semantic["state"] != "SUCCEEDED"
            and not job.configuration.get("phase73_combined")
        ):
            job.state = "FAILED"
            job.error_code = semantic.get("outcome") or "PROVIDER_ERROR"
            job.lease_token = None
            job.lease_until = None


def compare_and_finish(work):
    with SessionLocal.begin() as db:
        job = locked(db, work)
        if job is None:
            return
        if job.completed != job.total:
            return
        run = db.get(ExperimentRun, job.run_id)
        record = db.get(AuditRecord, run.experiment_id)
        dataset = db.get(AuditRecord, record.dataset_id)
        if job.response_id is None and (
            not job.configuration.get("extraction_prompt_version")
            or job.configuration.get("phase73_combined")
        ):
            entries, originals = [], {}
            for row in db.scalars(
                select(ResponseInterpretation)
                .where(ResponseInterpretation.evaluation_id == job.id)
                .order_by(ResponseInterpretation.response_id)
            ):
                originals[row.response_id] = row
                entries.append(
                    {
                        **row.snapshot,
                        "response_id": row.response_id,
                        "claims": [
                            c.claim
                            for c in db.scalars(
                                select(PolicyClaim).where(PolicyClaim.interpretation_id == row.id)
                            )
                        ],
                        "findings": [
                            {"category": f.category}
                            for f in db.scalars(
                                select(AuditFinding).where(AuditFinding.interpretation_id == row.id)
                            )
                        ],
                    }
                )
            bundles = {
                entry["policy_version_id"]: policy_bundle(
                    dataset.content, entry["policy_version_id"]
                )
                for entry in entries
            }
            groups = dataset.content.get("counterfactual_groups", [])
            if job.configuration.get("group_id"):
                groups = [g for g in groups if g["group_id"] == job.configuration["group_id"]]
            for result in compare_groups(groups, entries, bundles):
                item, anchor = result.pop("finding"), result.pop("anchor")
                row = CounterfactualEvaluation(
                    evaluation_id=job.id,
                    group_id=result["group"]["group_id"],
                    comparison_key=fingerprint([result["group"]["group_id"], result["key"]]),
                    snapshot=result,
                )
                db.add(row)
                db.flush()
                if item:
                    persist_finding(db, job, originals[anchor["response_id"]], item, anchor, row.id)
        job.state, job.lease_token, job.lease_until = "COMPLETED", None, None


def fail(work):
    with SessionLocal.begin() as db:
        job = locked(db, work)
        if job:
            if batch_id := job.configuration.get("calibration_id"):
                batch = db.get(CalibrationBatch, batch_id, with_for_update=True)
                if batch:
                    batch.state, batch.stop_reason = "STOPPED", "EVALUATION_WORKER_ERROR"
            job.state, job.error_code = "FAILED", "EVALUATION_WORKER_ERROR"
            job.lease_token, job.lease_until = None, None
            for attempt in db.scalars(
                select(SemanticAttempt).where(
                    SemanticAttempt.evaluation_id == job.id, SemanticAttempt.state == "RUNNING"
                )
            ):
                attempt.state = "FAILED"
                attempt.provenance = {
                    **attempt.provenance,
                    "error": {"category": "worker_error", "billing_unknown": True},
                }


async def execute(work, *, adapter=semantic_inference):
    try:
        while prepared := await asyncio.to_thread(prepare_next, work):
            context, config, attempt_id = prepared
            semantic, candidates = (None, [])
            if config:
                semantic, candidates = await adapter(
                    context, config["evaluator"], config["parameters"]
                )
            await asyncio.to_thread(save, work, context, semantic, candidates, attempt_id)
        await asyncio.to_thread(compare_and_finish, work)
    except Exception:
        log.error("Evaluation worker interrupted")
        await asyncio.to_thread(fail, work)


async def worker(*, local_safe=False, local_since=None, stop_requested=lambda: False):
    settings = semantic_settings()
    while not stop_requested():
        work = await asyncio.to_thread(claim, settings, local_safe, local_since)
        if work:
            await execute(work)
        else:
            await asyncio.sleep(1)


def parameters(settings):
    return {
        "system_instructions": INSTRUCTIONS,
        "temperature": None,
        "seed": None,
        "timeout_seconds": settings.evaluator_timeout_seconds,
        "max_output_tokens": settings.evaluator_max_tokens,
    }
