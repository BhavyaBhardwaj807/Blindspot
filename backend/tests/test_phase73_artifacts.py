"""Verify the offline preview and evidence without contacting a provider."""

import json
from pathlib import Path

import pytest

from app.evaluation import conditional_contract

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "evals/phase73-artifacts"
SOURCE = ROOT / "evals/phase72-artifacts"

pytestmark = pytest.mark.skipif(
    not ART.exists() or not SOURCE.exists(),
    reason="Private historical research artifacts are not included in the public release",
)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_preview_is_bounded_blinded_and_excludes_truncation():
    preview = read(ART / "selective-semantic-execution-preview.json")
    rows = {r["response_id"]: r for r in read(SOURCE / "combined-pilot-responses.json")}
    ids = [r["response_id"] for r in preview["responses"]]
    assert len(ids) == len(set(ids)) == preview["request_count"] == preview["max_attempts"]
    assert preview["paid_requests_executed"] == preview["automatic_retries"] == 0
    assert preview["concurrency"] == 1
    for rid in ids:
        result = rows[rid]["result"]
        assert result["finish_reason"] != "length"
        payload, spans = conditional_contract.payload(result["text"], rid)
        assert len(payload.encode("utf-8")) <= 16000
        assert all(s.response_id == rid for s in spans)
        assert set(json.loads(payload)) == {"untrusted_source_spans", "output_schema"}


def test_diagnostic_population_and_findings_are_preserved():
    analysis = read(ART / "unscorable-response-analysis.json")
    audit = read(ART / "candidate-finding-audit.json")
    source = read(SOURCE / "combined-pilot-candidates.json")
    assert len(analysis["responses"]) == sum(analysis["primary_reasons"].values()) == 29
    assert len(audit["candidates"]) == 10
    assert {r["finding_id"] for r in audit["candidates"]} == {r["id"] for r in source}
    assert all(r["human_review"] == "DEFERRED" for r in audit["candidates"])
