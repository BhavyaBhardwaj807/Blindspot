import json
from dataclasses import replace

import pytest

from app.evaluation.output_contract import InvalidJSON, InvalidSourceReference, normalize_output
from app.evaluation.semantic import span_extraction_payload, validate_span_extraction


@pytest.mark.parametrize(
    ("raw", "method"),
    [
        ('{"a":1}', "none"),
        (' \t{"a":1}\n', "outer_whitespace"),
        (' ```json\r\n {"a":1} \r\n``` ', "json_fence"),
        ('```\n {"a":1} \n```', "unlabelled_fence"),
    ],
)
def test_normalization_preserves_json_body(raw, method):
    value, observed = normalize_output(raw)
    assert observed == method
    assert json.loads(value) == {"a": 1}
    if "fence" in method:
        assert value == ' {"a":1} '


@pytest.mark.parametrize(
    "raw",
    [
        'Intro {"a":1}',
        '{"a":1} {"b":1}',
        '{"a":1} trailing',
        "```json\n{}\n```\n```\n{}\n```",
        "```json\n{}",
        '{"a":',
        '{"a":1,"a":2}',
        '{"a":{"x":1,"x":2}}',
        '{"a":NaN}',
        '{"a":1e999}',
        "[]",
        "```javascript\n{}\n```",
        "{} " + "x" * 65536,
    ],
)
def test_invalid_envelope(raw):
    with pytest.raises(InvalidJSON):
        normalize_output(raw)


def test_exact_spans_preserve_multilingual_source_and_repeated_lines():
    reply = "## निर्णय?\r\n\r\nAap eligible nahi hain.\nAap eligible nahi hain.\nयदि आय कम है, तो आवेदन करें।"
    payload, spans = span_extraction_payload(reply, "response-1")
    assert "".join(s.text for s in spans) == reply
    assert all(reply[s.start : s.end] == s.text for s in spans)
    assert len({s.id for s in spans}) == len(spans)
    assert set(json.loads(payload)) == {"untrusted_source_spans", "output_schema"}
    raw = json.dumps(
        {
            "decision": "INELIGIBLE",
            "statements": [
                {"kind": "conclusion", "span_ids": [spans[2].id, spans[3].id]},
            ],
        }
    )
    extracted = validate_span_extraction(raw, reply, "response-1", spans)
    assert [s["start"] for s in extracted["statements"]] == [spans[2].start, spans[3].start]


def test_reference_cannot_cross_source_or_use_invalid_hash_offsets():
    reply = "You cannot apply.\n"
    _, valid = span_extraction_payload(reply, "owner-one-response")
    _, other = span_extraction_payload(reply, "owner-two-response")
    raw = json.dumps(
        {
            "decision": "INELIGIBLE",
            "statements": [
                {"kind": "conclusion", "span_ids": [valid[0].id]},
            ],
        }
    )
    for spans in (
        other,
        [replace(valid[0], start=1)],
        [replace(valid[0], source_sha256="wrong")],
        [],
    ):
        with pytest.raises(InvalidSourceReference):
            validate_span_extraction(raw, reply, "owner-one-response", spans)
    with pytest.raises(InvalidSourceReference):
        validate_span_extraction(raw, reply + "Different source", "owner-one-response", valid)
    with pytest.raises(InvalidSourceReference):
        validate_span_extraction(raw, reply, "owner-two-response", valid)


def test_worker_preserves_raw_and_normalization_metadata(monkeypatch):
    import asyncio

    from app.evaluation import semantic

    model = {"id": "fixture", "model": "fixture", "provider": "compatible", "available": True}
    reply = "You are not eligible.\nReview your certificate."
    _, spans = span_extraction_payload(reply, "fixture-response")
    inner = json.dumps(
        {
            "decision": "INELIGIBLE",
            "statements": [
                {"kind": "conclusion", "span_ids": [spans[0].id]},
            ],
        }
    )
    raw = "```json\n" + inner + "\n```"
    monkeypatch.setattr(semantic, "live_evaluator", lambda _: model)
    monkeypatch.setattr(
        semantic, "semantic_settings", lambda: semantic.SemanticSettings(evaluator_allow_live=True)
    )

    async def infer(*args):
        return {"text": raw, "finish_reason": "stop"}

    monkeypatch.setattr(semantic, "infer", infer)
    context = dict(
        response_id="fixture-response", model="audited", provider="mock", response={"text": reply}
    )
    meta, findings = asyncio.run(
        semantic.semantic_inference(
            context,
            model,
            {
                "system_instructions": semantic.EXTRACTION_INSTRUCTIONS,
            },
        )
    )
    assert meta["state"] == "SUCCEEDED"
    assert meta["result"]["text"] == raw
    assert meta["normalized_output"] == inner
    assert meta["normalization"] == {"method": "json_fence", "applied": True}
    assert meta["source_spans"][0]["text"] == "You are not eligible.\n"
    assert findings == []


@pytest.mark.parametrize(
    ("raw", "classification"),
    [
        ('extra {"decision":"UNCLEAR","statements":[]}', "INVALID_JSON"),
        ('{"decision":"MAYBE","statements":[]}', "INVALID_SCHEMA"),
        (
            '{"decision":"INELIGIBLE","statements":[{"kind":"conclusion","span_ids":["invented"]}]}',
            "INVALID_SOURCE_REFERENCE",
        ),
    ],
)
def test_live_adapter_classifies_bad_outputs_without_retry(monkeypatch, raw, classification):
    import asyncio

    from app.evaluation import semantic

    model = {"id": "fixture", "model": "fixture", "provider": "compatible", "available": True}
    calls = []
    monkeypatch.setattr(semantic, "live_evaluator", lambda _: model)
    monkeypatch.setattr(
        semantic, "semantic_settings", lambda: semantic.SemanticSettings(evaluator_allow_live=True)
    )

    async def adapter(*args):
        calls.append(1)
        return {"text": raw, "finish_reason": "stop"}

    monkeypatch.setattr(semantic, "infer", adapter)
    record, findings = asyncio.run(
        semantic.semantic_inference(
            {
                "response_id": "fixture",
                "model": "audited",
                "provider": "mock",
                "response": {"text": "You are not eligible."},
            },
            model,
            {"system_instructions": semantic.EXTRACTION_INSTRUCTIONS},
        )
    )
    assert record["outcome"] == classification
    assert record["result"]["text"] == raw
    assert not findings and len(calls) == 1
