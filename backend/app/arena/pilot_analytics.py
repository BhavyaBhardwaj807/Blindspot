"""Combine linked pilot attempts by original unit identity without double counting."""

from collections import Counter, defaultdict
from decimal import Decimal
from statistics import median

SCORABLE = {"ELIGIBLE", "INELIGIBLE", "INSUFFICIENT_INFORMATION"}


def combined_pilot_analytics(units: list[dict], attempts: list[dict]) -> dict:
    """Units are the frozen 60 original units. Each attempt carries original_unit_id.

    Callers must verify the linked continuation and identity before supplying
    records. An attempted unit can occur only once across both executions.
    """
    by_id = {u["original_unit_id"]: u for u in units}
    if len(units) != 60 or len(by_id) != 60 or len(attempts) > 60:
        raise ValueError("Invalid frozen population")
    seen_units, seen_responses = set(), set()
    rows = []
    for attempt in attempts:
        unit_id = attempt["original_unit_id"]
        response_id = attempt["response_id"]
        if unit_id not in by_id or unit_id in seen_units:
            raise ValueError("Unknown or duplicate original unit")
        if response_id and response_id in seen_responses:
            raise ValueError("Duplicate response")
        seen_units.add(unit_id)
        if response_id:
            seen_responses.add(response_id)
        unit = by_id[unit_id]
        if attempt["model"] != unit["model"] or attempt["state"] not in {"SUCCEEDED", "FAILED"}:
            raise ValueError("Attempt does not match frozen unit")
        rows.append({**attempt, **unit})
    scored = [r for r in rows if r["state"] == "SUCCEEDED" and r.get("decision") in SCORABLE]
    model_groups, language_groups = defaultdict(dict), defaultdict(dict)
    for row in scored:
        model_groups[(row["scenario_id"], row["variant_id"], row["repetition"])][row["model"]] = (
            row["decision"]
        )
        language_groups[(row["scenario_id"], row["model"], row["repetition"])][row["language"]] = (
            row["decision"]
        )
    models = {u["model"] for u in units}
    pairs = [v for v in model_groups.values() if set(v) == models and len(models) == 2]
    triplets = [v for v in language_groups.values() if set(v) == {"en", "hi", "hinglish"}]
    costs = [
        Decimal(r["reported_cost_inr"]) for r in rows if r.get("reported_cost_inr") is not None
    ]
    latencies = [r["latency_ms"] for r in rows if r.get("latency_ms") is not None]
    return {
        "planned": 60,
        "paid_attempts": len(rows),
        "remaining_unattempted": 60 - len(rows),
        "successful": sum(r["state"] == "SUCCEEDED" for r in rows),
        "operational_failures": sum(r["state"] == "FAILED" for r in rows),
        "scorable": len(scored),
        "by_execution": dict(Counter(r["run_id"] for r in rows)),
        "by_model": dict(Counter(r["model"] for r in rows)),
        "by_language": dict(Counter(r["language"] for r in rows)),
        "provisional_findings": sum(r.get("finding_count", 0) for r in rows),
        "matched_scorable_model_pairs": len(pairs),
        "matched_scorable_language_triplets": len(triplets),
        "language_disagreements": sum(len(set(v.values())) > 1 for v in triplets),
        "model_disagreements": sum(len(set(v.values())) > 1 for v in pairs),
        "reported_cost_inr": str(sum(costs)) if costs else None,
        "cost_coverage": [len(costs), len(rows)],
        "median_latency_ms": median(latencies) if latencies else None,
        "token_usage": {
            key: {
                "sum_known": sum(r[key] for r in rows if r.get(key) is not None),
                "coverage": sum(r.get(key) is not None for r in rows),
            }
            for key in ("input_tokens", "output_tokens", "total_tokens")
        },
    }
