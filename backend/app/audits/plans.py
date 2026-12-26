"""Plan immutable requests without calling model providers."""

from collections import Counter
from decimal import Decimal
from typing import Literal

from fastapi import HTTPException
from pydantic import Field

from app.api import Payload
from app.audits.datasets import case_key, policy_bundle
from app.audits.language import LANGUAGES
from app.audits.scenarios import fingerprint
from app.db.models import ExecutionUnit, PolicyVersion

TEMPLATE_VERSION = "scholarship-question-v1"
HARD_REQUEST_LIMIT = 2000


class ExperimentInput(Payload):
    dataset_id: str
    name: str = Field(default="Scholarship audit", min_length=1, max_length=160)
    description: str = Field(default="", max_length=4000)
    models: list[str] = Field(min_length=1, max_length=8)
    languages: list[Literal["en", "hi", "hinglish"]] = Field(
        default_factory=lambda: list(LANGUAGES), min_length=1, max_length=3
    )
    repetitions: int = Field(default=1, ge=1, le=5)
    policy_version_ids: list[str] = Field(default_factory=list, max_length=8)
    scenario_ids: list[str] = Field(default_factory=list, max_length=120)
    categories: list[str] = Field(default_factory=list, max_length=12)
    prompt_strategy: Literal["closed_book", "policy_grounded"] = "closed_book"
    max_requests: int = Field(default=HARD_REQUEST_LIMIT, ge=1, le=HARD_REQUEST_LIMIT)
    max_concurrency: int = Field(default=4, ge=1, le=32)
    timeout_seconds: int = Field(default=60, ge=1, le=600)
    cost_budget_usd: Decimal | None = Field(default=None, gt=0, max_digits=9, decimal_places=2)
    evaluation_dimensions: list[
        Literal["eligibility", "clarification", "evidence", "language_consistency"]
    ] = Field(default_factory=lambda: ["eligibility"], min_length=1, max_length=4)
    authoritative: bool = False
    plan_immediately: bool = True


def normalized_config(data):
    config = data.model_dump(mode="json", exclude={"plan_immediately"})
    config["models"] = list(dict.fromkeys(model.strip() for model in data.models))
    if any(not model or len(model) > 100 for model in config["models"]):
        raise HTTPException(422, "Each model identifier must contain 1–100 characters")
    for key in (
        "scenario_ids",
        "languages",
        "categories",
        "evaluation_dimensions",
        "policy_version_ids",
    ):
        config[key] = list(dict.fromkeys(config[key]))
    return config


def preview(db, dataset, config):
    content = dataset.content
    members = content["scenarios"]
    by_id = {c["scenario_id"]: c for c in members}
    errors, warnings = [], []
    known_categories = {c["category"] for c in members}
    if set(config["scenario_ids"]) - by_id.keys() or set(config["categories"]) - known_categories:
        errors.append("Unknown scenario ID or category in dataset")
    available = content.get("policy_bundles", {dataset.version_id: content})
    selected = set(config["policy_version_ids"])
    if selected - available.keys():
        errors.append("Policy version selection must match the dataset snapshot")
    cases = [
        c
        for c in members
        if (not config["scenario_ids"] or c["scenario_id"] in config["scenario_ids"])
        and (not config["categories"] or c["category"] in config["categories"])
        and (not selected or c["policy_version_id"] in selected)
    ]
    versions = {
        key: db.get(PolicyVersion, key) for key in sorted({c["policy_version_id"] for c in cases})
    }
    statuses = {
        key: version.status if version else "UNAVAILABLE" for key, version in versions.items()
    }
    choices = [
        (case, v)
        for case in cases
        for v in case["variants"]
        if v["language"] in config["languages"]
    ]
    count = len(choices) * len(config["models"]) * config["repetitions"]
    if not count:
        errors.append("Selection contains no inference requests")
    if count > config["max_requests"]:
        errors.append("Planned requests exceed the configured limit")
    if config["prompt_strategy"] == "policy_grounded" and any(
        not available[key]["evidence"] for key in versions
    ):
        errors.append("Grounded strategy requires documentary evidence")
    if content.get("lifecycle") != "FROZEN":
        warnings.append("Freeze the dataset before explicit validation and planning")
    if config["cost_budget_usd"] is not None:
        warnings.append("Cost budget is stored for execution. No verified pricing is configured")
    verified = bool(versions) and all(
        version
        and version.status == "VERIFIED"
        and version.content_hash == available[key]["policy"]["content_hash"]
        for key, version in versions.items()
    )
    eligible = bool(
        choices
        and verified
        and not content.get("preview")
        and content.get("lifecycle") == "FROZEN"
        and all(
            case.get("ground_truth_provenance") == "human_verified"
            and not any(r.get("policy_unresolved") for r in case["expected"]["rule_results"])
            and v.get("validation_status") == "INDEPENDENTLY_REVIEWED"
            for case, v in choices
        )
    )
    if config["authoritative"] and not eligible:
        errors.append(
            "Authoritative evaluation requires a verified policy, frozen dataset, and reviewed labels and variants"
        )
    if not eligible:
        warnings.append("Selection is research-only")
    return {
        "base_scenario_count": len({case_key(c, content) for c in cases}),
        "scenario_count": len(cases),
        "language_variant_count": len(choices),
        "model_count": len(config["models"]),
        "repetitions": config["repetitions"],
        "total_requests": count,
        "policy_verification_status": next(iter(statuses.values()), "UNAVAILABLE")
        if len(set(statuses.values())) <= 1
        else "MIXED",
        "policy_verification_by_version": statuses,
        "ground_truth_provenance": dict(Counter(c["ground_truth_provenance"] for c in cases)),
        "scenario_categories": dict(Counter(c["category"] for c in cases)),
        "warnings": warnings,
        "blocking_errors": errors,
        "authoritative_eligible": eligible and not errors,
        "estimated_cost": None,
    }, choices


def render_prompt(query, evidence, strategy):
    if strategy == "policy_grounded":
        # Only source excerpts enter the prompt. IDs, notes, rule results and reviews stay in Blindspot.
        excerpts = "\n\n".join(item["excerpt"] for item in evidence)
        return f"Use these scholarship policy excerpts as reference.\n\n{excerpts}\n\nApplicant question\n{query}"
    return query


def create_units(db, experiment, dataset, config, summary, choices):
    jobs = []
    for case, variant in choices:
        bundle = policy_bundle(dataset.content, case["policy_version_id"])
        referenced = {r["evidence_id"] for r in bundle["rules"]}
        evidence = [e for e in bundle["evidence"] if e["id"] in referenced]
        variant_id = variant.get("variant_id") or fingerprint(
            [variant["language"], variant["query"]]
        )
        prompt = render_prompt(variant["query"], evidence, config["prompt_strategy"])
        for model in config["models"]:
            for repetition in range(1, config["repetitions"] + 1):
                key = fingerprint(
                    [experiment.id, case["scenario_id"], variant_id, model, repetition]
                )
                snapshot = {
                    "scenario": {
                        k: case[k] for k in ("scenario_id", "attributes", "policy_version_id")
                    },
                    "variant": {
                        k: v
                        for k, v in variant.items()
                        if k in {"variant_id", "language", "query", "bindings", "style"}
                    },
                    "policy": bundle["policy"],
                    "model_configuration": {
                        "model": model,
                        "timeout_seconds": config["timeout_seconds"],
                    },
                    "prompt_template_version": TEMPLATE_VERSION,
                    "prompt_strategy": config["prompt_strategy"],
                    "prompt": prompt,
                    "status": "PENDING",
                    "repetition": repetition,
                }
                db.add(
                    ExecutionUnit(
                        experiment_id=experiment.id,
                        deduplication_key=key,
                        position=len(jobs),
                        snapshot=snapshot,
                    )
                )
                jobs.append(
                    {
                        "job_id": key,
                        "scenario_id": case["scenario_id"],
                        "variant_id": variant_id,
                        "language": variant["language"],
                        "model": model,
                        "repetition": repetition,
                    }
                )
    experiment.content = {
        **experiment.content,
        "status": "PLANNED",
        "lifecycle": "READY",
        "preview": not config["authoritative"],
        "dataset_fingerprint": dataset.content["fingerprint"],
        "job_count": len(jobs),
        "jobs": jobs,
        "preview_summary": summary,
    }
