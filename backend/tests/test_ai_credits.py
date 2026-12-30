import asyncio
import json

import httpx
import pytest
from pydantic import ValidationError

from app.arena import ai_credits
from app.arena.config import ArenaSettings, catalog
from app.arena.providers import ProviderError, infer

OPENAI = "openai/fixture"
GEMINI = "google/gemini-fixture"
SECRET = "synthetic-gateway-key"
PARAMETERS = {
    "max_output_tokens": 96,
    "timeout_seconds": 1,
    "system_instructions": "Compare using the same instructions.",
}


def row(name, **overrides):
    return {
        "id": name,
        "object": "model",
        "mode": "chat",
        "input_modalities": ["text"],
        "output_modalities": ["text"],
        "endpoints": ["/v1/chat/completions"],
        **overrides,
    }


@pytest.fixture
def settings():
    return ArenaSettings(
        _env_file=None,
        ai_credits_api_key=SECRET,
        ai_credits_approved_models=[OPENAI, GEMINI],
        arena_allow_live=True,
    )


def test_configuration_and_catalogue_validation(settings):
    models = catalog(settings)
    assert models[f"ai_credits:{OPENAI}"]["underlying_provider"] == "openai"
    assert models[f"ai_credits:{GEMINI}"]["underlying_provider"] == "gemini"
    assert all(not models[f"ai_credits:{name}"]["temperature"] for name in (OPENAI, GEMINI))
    assert SECRET not in repr(settings)
    with pytest.raises(ValidationError, match="approved HTTPS"):
        ArenaSettings(_env_file=None, ai_credits_base_url="https://aicredits.in.other.test/v1")
    with pytest.raises(ValidationError, match="full catalogue IDs"):
        ArenaSettings(_env_file=None, ai_credits_approved_models=["other/model,openai/fixture"])

    def send(request):
        assert str(request.url) == "https://aicredits.in/v1/models"
        assert "authorization" not in request.headers
        return httpx.Response(
            200,
            json={
                "object": "list",
                "data": [
                    row(OPENAI, input_cost_per_token_inr=0.00001),
                    row(GEMINI),
                    row("google/inactive", is_active=False),
                    row("google/nonchat", mode="embedding", input_modalities=None),
                    row("google/audio", output_modalities=["audio"]),
                ],
            },
        )

    discovered = ai_credits.fetch_catalogue(
        settings.ai_credits_base_url, transport=httpx.MockTransport(send)
    )
    assert set(discovered) == {OPENAI, GEMINI}
    assert ai_credits.model_metadata(discovered[OPENAI])["pricing_inr_per_million"] == {
        "input": "10.000000",
        "output": None,
    }
    for payload in ({"data": []}, {"object": "list", "data": [row(OPENAI), row(OPENAI)]}):
        transport = httpx.MockTransport(lambda _, body=payload: httpx.Response(200, json=body))
        with pytest.raises(ai_credits.CatalogueUnavailable):
            ai_credits.fetch_catalogue(settings.ai_credits_base_url, transport=transport)


def test_discovery_cache_and_fail_closed(settings, monkeypatch):
    key = settings.ai_credits_base_url
    monkeypatch.setattr(ai_credits, "_cache", {})
    clock = [1000]
    monkeypatch.setattr(ai_credits.time, "monotonic", lambda: clock[0])
    calls = []

    def fetch(url):
        calls.append(url)
        if len(calls) > 1:
            raise ai_credits.CatalogueUnavailable
        return {GEMINI: ai_credits.ListedModel.model_validate(row(GEMINI))}

    monkeypatch.setattr(ai_credits, "fetch_catalogue", fetch)
    assert GEMINI in ai_credits.discovered_models(key)
    assert GEMINI in ai_credits.discovered_models(key)
    clock[0] += ai_credits.CATALOGUE_TTL + 1
    assert ai_credits.discovered_models(key) is None
    assert ai_credits.discovered_models(key) is None
    assert calls == [key, key]


@pytest.mark.parametrize("name", [OPENAI, GEMINI])
def test_chat_identity_unicode_and_missing_usage(settings, name):
    model = catalog(settings)[f"ai_credits:{name}"]

    def send(request):
        assert str(request.url) == "https://aicredits.in/v1/chat/completions"
        assert request.headers["authorization"] == f"Bearer {SECRET}"
        assert json.loads(request.content) == {
            "model": name,
            "messages": [
                {"role": "system", "content": PARAMETERS["system_instructions"]},
                {"role": "user", "content": "क्या मैं आवेदन कर सकती हूँ?"},
            ],
            "max_completion_tokens": 96,
        }
        return httpx.Response(
            200,
            headers={
                "x-request-id": SECRET,
                "x-model-used": name + "-routed",
                "x-aicredits-cost-inr": "0.19",
            },
            json={
                "model": name + "-returned",
                "choices": [
                    {"message": {"content": "कृपया आवेदन करें " + SECRET}, "finish_reason": "stop"}
                ],
            },
        )

    reply = asyncio.run(
        infer(
            model,
            "क्या मैं आवेदन कर सकती हूँ?",
            PARAMETERS,
            settings,
            transport=httpx.MockTransport(send),
        )
    )
    assert reply["gateway"] == "AI Credits"
    assert reply["underlying_provider"] == model["underlying_provider"]
    assert reply["requested_model"] == name and reply["returned_model"] == name + "-returned"
    assert reply["routed_model"] == name + "-routed"
    assert reply["finish_reason"] == "stop" and reply["latency_ms"] >= 0
    assert reply["billed_cost_inr"] == "0.19"
    assert reply["text"] == "कृपया आवेदन करें [REDACTED]"
    assert reply["input_tokens"] is None and reply["output_tokens"] is None
    assert SECRET not in repr(reply)


@pytest.mark.parametrize(
    ("status", "code", "category", "transient"),
    [
        (401, "invalid_api_key", "authentication_failure", False),
        (402, "insufficient_quota", "quota_exhausted", False),
        (404, "model_not_found", "invalid_model", False),
        (400, "unsupported_parameter", "unsupported_capability", False),
        (429, "rate_limit_exceeded", "rate_limit", True),
    ],
)
def test_normalized_gateway_errors(settings, status, code, category, transient):
    model = catalog(settings)[f"ai_credits:{OPENAI}"]

    def send(_request):
        return httpx.Response(
            status,
            json={"error": {"code": code, "message": SECRET}},
            headers={"retry-after": "3", "x-request-id": SECRET},
        )

    with pytest.raises(ProviderError) as failure:
        asyncio.run(
            infer(model, "Question", PARAMETERS, settings, transport=httpx.MockTransport(send))
        )
    assert failure.value.category == category and failure.value.transient is transient
    assert failure.value.retry_after == 3
    assert SECRET not in repr(failure.value.metadata())


def test_gateway_timeout_and_unsupported_parameter(settings):
    model = catalog(settings)[f"ai_credits:{OPENAI}"]

    def send(request):
        raise httpx.ReadTimeout("Simulated timeout", request=request)

    transport = httpx.MockTransport(send)
    with pytest.raises(ProviderError, match="unsupported_capability"):
        asyncio.run(
            infer(model, "Question", {**PARAMETERS, "seed": 1}, settings, transport=transport)
        )
    with pytest.raises(ProviderError, match="timeout"):
        asyncio.run(infer(model, "Question", PARAMETERS, settings, transport=transport))


def test_catalogue_diagnostics_distinguish_timeout_schema_and_auth(settings):
    from app.arena.ai_credits import CatalogueUnavailable, fetch_catalogue

    def timeout(request):
        raise httpx.ReadTimeout("sensitive transport detail", request=request)

    examples = (
        (timeout, "Catalogue request timed out"),
        (
            lambda request: httpx.Response(200, json={"wrong": "shape"}),
            "Catalogue response failed schema validation",
        ),
        (
            lambda request: httpx.Response(401, text="opaque upstream body"),
            "Catalogue returned HTTP 401",
        ),
    )
    for handler, message in examples:
        with pytest.raises(CatalogueUnavailable, match=message) as error:
            fetch_catalogue(settings.ai_credits_base_url, transport=httpx.MockTransport(handler))
        assert str(error.value) == message
