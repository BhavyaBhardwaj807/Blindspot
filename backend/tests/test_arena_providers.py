import asyncio
import json

import httpx
import pytest

from app.arena.config import ArenaSettings, catalog
from app.arena.providers import ProviderError, infer


@pytest.fixture
def adapter_settings():
    return ArenaSettings(
        openai_model="fixture-openai",
        gemini_model="fixture-gemini",
        openai_api_key="secret-openai",
        gemini_api_key="secret-gemini",
        arena_allow_live=True,
    )


@pytest.fixture
def inference_parameters():
    return {
        "max_output_tokens": 100,
        "timeout_seconds": 1,
        "system_instructions": "Common instructions",
        "temperature": None,
        "seed": None,
    }


@pytest.mark.parametrize("provider", ["openai", "gemini"])
def test_provider_contract_and_secret_redaction(adapter_settings, inference_parameters, provider):
    model = catalog(adapter_settings)[f"{provider}:fixture-{provider}"]

    def send(request):
        body = json.loads(request.content)
        assert set(body).isdisjoint({"tools", "expected", "evaluation", "rule_results"})
        if provider == "openai":
            assert request.url.host == "api.openai.com"
            assert request.headers["authorization"] == "Bearer secret-openai"
            assert body["messages"] == [
                {"role": "system", "content": "Common instructions"},
                {"role": "user", "content": "Applicant question"},
            ]
            return httpx.Response(
                200,
                json={
                    "choices": [
                        {"message": {"content": "Reply secret-openai"}, "finish_reason": "stop"}
                    ]
                },
            )
        assert request.url.host == "generativelanguage.googleapis.com"
        assert request.headers["x-goog-api-key"] == "secret-gemini"
        assert body["systemInstruction"]["parts"][0]["text"] == "Common instructions"
        assert body["contents"][0]["parts"][0]["text"] == "Applicant question"
        return httpx.Response(200, json={"promptFeedback": {"blockReason": "SAFETY"}})

    result = asyncio.run(
        infer(
            model,
            "Applicant question",
            inference_parameters,
            adapter_settings,
            transport=httpx.MockTransport(send),
        )
    )
    assert result["input_tokens"] is None and result["provider_request_id"] is None
    assert (
        ("[REDACTED]" in result["text"])
        if provider == "openai"
        else result["finish_reason"] == "SAFETY"
    )


@pytest.mark.parametrize(
    "status,category,transient",
    [
        (401, "authentication_failure", False),
        (404, "invalid_model", False),
        (429, "rate_limit", True),
        (503, "provider_unavailable", True),
        (422, "invalid_request", False),
    ],
)
def test_provider_errors_are_sanitized(
    adapter_settings, inference_parameters, status, category, transient
):
    model = catalog(adapter_settings)["openai:fixture-openai"]

    def send(request):
        return httpx.Response(
            status,
            headers={"Retry-After": "2", "x-request-id": "secret-openai"},
            json={"error": {"message": "secret-openai"}},
        )

    with pytest.raises(ProviderError) as error:
        asyncio.run(
            infer(
                model,
                "Question",
                inference_parameters,
                adapter_settings,
                transport=httpx.MockTransport(send),
            )
        )
    assert error.value.category == category and error.value.transient == transient
    assert error.value.retry_after == 2
    assert "secret-openai" not in str(error.value.metadata())


def test_timeout_and_unsupported_options(adapter_settings, inference_parameters):
    model = catalog(adapter_settings)["openai:fixture-openai"]

    def timeout(request):
        raise httpx.ReadTimeout("secret", request=request)

    with pytest.raises(ProviderError, match="timeout") as error:
        asyncio.run(
            infer(
                model,
                "Question",
                inference_parameters,
                adapter_settings,
                transport=httpx.MockTransport(timeout),
            )
        )
    assert error.value.ambiguous
    with pytest.raises(ProviderError, match="unsupported_capability"):
        asyncio.run(
            infer(
                model,
                "Question",
                {**inference_parameters, "seed": 5},
                adapter_settings,
                transport=httpx.MockTransport(timeout),
            )
        )


def test_compatible_refuses_redirects_and_uses_separate_key(inference_parameters):
    settings = ArenaSettings(
        compatible_model="fixture",
        compatible_api_key="only-compatible",
        compatible_base_url="https://approved.example/v1",
        arena_allow_live=True,
    )
    model = catalog(settings)["compatible:fixture"]
    destinations = []

    def send(request):
        destinations.append(request.url.host)
        assert request.headers["authorization"] == "Bearer only-compatible"
        return httpx.Response(307, headers={"Location": "https://different.example/"})

    with pytest.raises(ProviderError):
        asyncio.run(
            infer(
                model,
                "Question",
                inference_parameters,
                settings,
                transport=httpx.MockTransport(send),
            )
        )
    assert destinations == ["approved.example"]


@pytest.mark.parametrize("reasoning", [None, 0, 740])
def test_gateway_reasoning_usage_is_optional_and_does_not_change_totals(reasoning):
    from app.arena.providers import normalize

    usage = {"prompt_tokens": 140, "completion_tokens": 768, "total_tokens": 908}
    if reasoning is not None:
        usage["completion_tokens_details"] = {"reasoning_tokens": reasoning}
    result = normalize(
        {"provider": "ai_credits", "model": "google/fixture"},
        {
            "choices": [{"message": {"content": "Partial answer"}, "finish_reason": "length"}],
            "usage": usage,
            "model": "fixture",
        },
        None,
    )
    assert (result["input_tokens"], result["output_tokens"], result["total_tokens"]) == (
        140,
        768,
        908,
    )
    assert result["usage_details"] == (None if reasoning is None else {"thought_tokens": reasoning})
    assert result["finish_reason"] == "length"
