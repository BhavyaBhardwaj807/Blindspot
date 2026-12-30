"""Bounded, opt-in calibration policy shared by all jobs in a batch."""

POLICY = {
    "version": "failure-tolerant-v1",
    "max_attempts": 8,
    "consecutive_failure_threshold": 2,
    "total_failure_threshold": 3,
    "concurrency": 1,
    "retries": 0,
    "max_output_tokens": 1200,
    "timeout_seconds": 45,
}

LOCAL = {
    "INVALID_JSON",
    "INVALID_SCHEMA",
    "TRUNCATED_INTERPRETATION",
    "INVALID_EXCERPT",
    "MISSING_OUTCOME_EVIDENCE",
    "MISSING_ABSTENTION_REASON",
    "NO_RESPONSE_REQUIRES_OPERATIONAL_PIPELINE",
    "REFUSAL_WITH_ELIGIBILITY_CONCLUSION",
}


def record_result(batch, result):
    """Unknown failures stop safely. Successful abstentions and disagreements are successes."""
    if result.get("state") == "SUCCEEDED":
        batch.consecutive_failures = 0
        return None
    outcome = result.get("outcome") or "PROVIDER_ERROR"
    if outcome not in LOCAL:
        return outcome
    batch.consecutive_failures += 1
    batch.total_failures += 1
    if batch.consecutive_failures >= POLICY["consecutive_failure_threshold"]:
        return "CONSECUTIVE_FAILURE_LIMIT"
    if batch.total_failures >= POLICY["total_failure_threshold"]:
        return "TOTAL_FAILURE_LIMIT"
    return None
