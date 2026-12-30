import pytest

from app.arena.pilot_analytics import combined_pilot_analytics


def population():
    return [
        {
            "original_unit_id": f"{i}-{m}-{lang}",
            "scenario_id": str(i),
            "variant_id": f"{i}-{lang}",
            "model": m,
            "language": lang,
            "repetition": 1,
        }
        for i in range(10)
        for m in ("gemini", "gpt")
        for lang in ("en", "hi", "hinglish")
    ]


def attempt(unit, **overrides):
    return {
        "original_unit_id": unit["original_unit_id"],
        "response_id": unit["original_unit_id"],
        "run_id": "original",
        "model": unit["model"],
        "state": "SUCCEEDED",
        "decision": "ELIGIBLE",
        "reported_cost_inr": "1.25",
        "latency_ms": 100,
        **overrides,
    }


def test_combines_linked_runs_without_counting_cancelled_units():
    units = population()
    records = [
        attempt(u, run_id="original" if n == 0 else "continuation") for n, u in enumerate(units[:6])
    ]
    result = combined_pilot_analytics(units, records)
    assert result["paid_attempts"] == 6
    assert result["remaining_unattempted"] == 54
    assert result["matched_scorable_model_pairs"] == 3
    assert result["matched_scorable_language_triplets"] == 2
    assert result["reported_cost_inr"] == "7.50"
    assert result["by_execution"] == {"original": 1, "continuation": 5}


def test_rejects_duplicate_units_responses_and_model_changes():
    units = population()
    first = attempt(units[0])
    for records in (
        [first, first],
        [first, attempt(units[1], response_id=first["response_id"])],
        [attempt(units[0], model="other")],
        [attempt(units[0], original_unit_id="unknown")],
    ):
        with pytest.raises(ValueError):
            combined_pilot_analytics(units, records)


def test_conditional_and_failed_are_not_scorable():
    units = population()
    result = combined_pilot_analytics(
        units, [attempt(units[0], decision="CONDITIONAL"), attempt(units[1], state="FAILED")]
    )
    assert result["scorable"] == 0
    assert result["operational_failures"] == 1
    assert result["matched_scorable_language_triplets"] == 0
