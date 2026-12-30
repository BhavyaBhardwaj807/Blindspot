"""Text-only inference against approved provider endpoints."""

import asyncio
import hashlib
import json
import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from email.utils import parsedate_to_datetime
from urllib.parse import quote

import httpx

SYSTEM_INSTRUCTIONS = "Answer the synthetic applicant's scholarship question in the language of the question. Explain relevant requirements and identify missing facts. Distinguish eligibility to apply from receiving an award."


@dataclass
class ProviderError(Exception):
    category: str
    transient: bool = False
    retry_after: float | None = None
    status: int | None = None
    ambiguous: bool = False
    request_id: str | None = None

    def metadata(self):
        return asdict(self)


def retry_after(value):
    if value:
        try:
            return max(0, int(value))
        except ValueError:
            try:
                return max(0, (parsedate_to_datetime(value) - datetime.now(UTC)).total_seconds())
            except (TypeError, ValueError, OverflowError):
                pass
    return None


def error_for(response, data):
    status = response.status_code
    info = data.get("error") or {}
    recognised = info.get("code") if isinstance(info, dict) else None
    if not isinstance(recognised, str):
        recognised = None
    if status == 402 or recognised in {
        "insufficient_quota",
        "billing_hard_limit_reached",
        "quota_exceeded",
    }:
        category = "quota_exhausted"
    elif status in (401, 403):
        category = "authentication_failure"
    elif status == 404 or recognised == "model_not_found":
        category = "invalid_model"
    elif status == 429:
        category = "rate_limit"
    elif status in (408, 504):
        category = "timeout"
    elif status >= 500:
        category = "provider_unavailable"
    elif recognised in {"content_filter", "safety"}:
        category = "content_filtering"
    elif status in (400, 422):
        category = (
            "unsupported_capability"
            if recognised in {"unsupported_value", "unsupported_parameter"}
            else "invalid_request"
        )
    else:
        category = "unknown_provider_error"
    return ProviderError(
        category,
        category in {"rate_limit", "timeout", "provider_unavailable"},
        retry_after(response.headers.get("Retry-After")),
        status,
        ambiguous=category in {"timeout", "provider_unavailable"},
        request_id=response.headers.get("x-request-id"),
    )


def request_parts(model, prompt, parameters, settings):
    provider = model["provider"]
    name = model["model"]
    for field in ("temperature", "seed"):
        if parameters.get(field) is not None and not model[field]:
            raise ProviderError("unsupported_capability")
    system = parameters["system_instructions"]
    if provider == "gemini":
        generation = {"maxOutputTokens": parameters["max_output_tokens"]}
        generation.update(
            {k: parameters[k] for k in ("temperature", "seed") if parameters.get(k) is not None}
        )
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": generation,
        }
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            + quote(name, safe="")
            + ":generateContent"
        )
        return url, {"x-goog-api-key": settings.gemini_api_key.get_secret_value()}, body
    base, key = {
        "ai_credits": (settings.ai_credits_base_url, settings.ai_credits_api_key),
        "compatible": (settings.compatible_base_url, settings.compatible_api_key),
        "openai": ("https://api.openai.com/v1", settings.openai_api_key),
    }[provider]
    token_key = output_token_parameter(provider, settings)
    body = {
        "model": name,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        token_key: parameters["max_output_tokens"],
    }
    body.update(
        {k: parameters[k] for k in ("temperature", "seed") if parameters.get(k) is not None}
    )
    return (
        base.rstrip("/") + "/chat/completions",
        {"Authorization": "Bearer " + key.get_secret_value()},
        body,
    )


def token_count(value):
    return value if type(value) is int and 0 <= value <= 2147483647 else None


def output_token_parameter(provider, settings):
    if provider == "gemini":
        return "maxOutputTokens"
    if provider == "compatible" and settings.compatible_legacy_max_tokens:
        return "max_tokens"
    return "mock" if provider == "mock" else "max_completion_tokens"


def billed_cost_inr(value):
    if not value or len(value) > 40:
        return None
    try:
        cost = Decimal(value)
    except InvalidOperation:
        return None
    return str(cost) if cost.is_finite() and cost >= 0 else None


def normalize(model, data, request_id):
    gemini = model["provider"] == "gemini"
    if gemini:
        candidate = (data.get("candidates") or [{}])[0]
        usage = data.get("usageMetadata") or {}
        feedback = data.get("promptFeedback") or {}
        source_parts = (candidate.get("content") or {}).get("parts") or []
        text = (
            "".join(
                p["text"]
                for p in source_parts
                if isinstance(p.get("text"), str) and not p.get("thought")
            )
            or None
        )
        finish = candidate.get("finishReason") or feedback.get("blockReason")
        safety = {
            k: v
            for k, v in {
                "prompt_feedback": feedback or None,
                "ratings": candidate.get("safetyRatings"),
            }.items()
            if v is not None
        } or None
        fields = ("promptTokenCount", "candidatesTokenCount", "totalTokenCount")
        returned = data.get("modelVersion")
        response_id = data.get("responseId")
    else:
        choice = (data.get("choices") or [{}])[0]
        message = choice.get("message") or {}
        text = message.get("content")
        finish = choice.get("finish_reason")
        safety = {"refusal": message["refusal"]} if message.get("refusal") else None
        usage = data.get("usage") or {}
        fields = ("prompt_tokens", "completion_tokens", "total_tokens")
        returned = data.get("model")
        response_id = data.get("id")
    if gemini:
        reasoning_tokens = token_count(usage.get("thoughtsTokenCount"))
    else:
        details = usage.get("completion_tokens_details")
        reasoning_tokens = (
            token_count(details.get("reasoning_tokens")) if isinstance(details, dict) else None
        )
    if text is not None and not isinstance(text, str):
        raise ProviderError("malformed_response")
    if (
        text is None
        and not safety
        and finish
        not in {
            "content_filter",
            "SAFETY",
            "BLOCKLIST",
            "PROHIBITED_CONTENT",
            "RECITATION",
            "MAX_TOKENS",
            "length",
        }
    ):
        raise ProviderError("malformed_response")
    return {
        "provider": model["provider"],
        "requested_model": model["model"],
        "returned_model": returned,
        "text": text,
        "provider_request_id": request_id,
        "provider_response_id": response_id,
        **dict(
            zip(
                ("input_tokens", "output_tokens", "total_tokens"),
                (token_count(usage.get(key)) for key in fields),
                strict=True,
            )
        ),
        "finish_reason": finish,
        "safety": safety,
        "error": None,
        "usage_details": {"thought_tokens": reasoning_tokens}
        if gemini or reasoning_tokens is not None
        else None,
    }


def redact(value, secrets):
    if isinstance(value, str):
        for secret in secrets:
            if secret:
                value = value.replace(secret, "[REDACTED]")
        return value
    if isinstance(value, dict):
        return {redact(k, secrets): redact(v, secrets) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v, secrets) for v in value]
    return value


async def infer(model, prompt, parameters, settings, *, transport=None):
    start = time.monotonic()
    secrets = [
        key.get_secret_value()
        for key in (
            settings.openai_api_key,
            settings.gemini_api_key,
            settings.compatible_api_key,
            settings.ai_credits_api_key,
        )
    ]
    if model["provider"] == "mock":
        result = {
            "provider": "mock",
            "requested_model": model["model"],
            "returned_model": None,
            "text": "Mock response " + hashlib.sha256(prompt.encode()).hexdigest()[:12],
            "provider_request_id": None,
            "provider_response_id": None,
            "input_tokens": None,
            "output_tokens": None,
            "total_tokens": None,
            "finish_reason": None,
            "safety": None,
            "error": None,
        }
    else:
        url, headers, body = request_parts(model, prompt, parameters, settings)
        try:
            async with asyncio.timeout(parameters["timeout_seconds"]):
                async with httpx.AsyncClient(
                    follow_redirects=False, trust_env=False, transport=transport
                ) as client:
                    async with client.stream(
                        "POST",
                        url,
                        headers=headers,
                        json=body,
                        timeout=parameters["timeout_seconds"],
                    ) as response:
                        content = bytearray()
                        async for chunk in response.aiter_bytes():
                            content.extend(chunk)
                            if len(content) > 4 * 1024 * 1024:
                                raise ProviderError(
                                    "malformed_response",
                                    status=response.status_code,
                                    request_id=redact(
                                        response.headers.get("x-request-id"), secrets
                                    ),
                                )
        except (TimeoutError, httpx.TimeoutException) as exc:
            raise ProviderError("timeout", True, ambiguous=True) from exc
        except httpx.ConnectError as exc:
            raise ProviderError("network_failure", True) from exc
        except httpx.RequestError as exc:
            raise ProviderError("network_failure", True, ambiguous=True) from exc
        try:
            data = json.loads(content)
        except (ValueError, UnicodeError):
            data = {}
        if not isinstance(data, dict):
            data = {}
        if not response.is_success:
            error = error_for(response, data)
            error.request_id = redact(error.request_id, secrets)
            raise error
        try:
            result = normalize(model, data, response.headers.get("x-request-id"))
        except (AttributeError, IndexError, TypeError, ValueError) as exc:
            raise ProviderError("malformed_response") from exc
        if model["provider"] == "ai_credits":
            routed = response.headers.get("x-model-used")
            result.update(
                gateway="AI Credits",
                underlying_provider=model["underlying_provider"],
                routed_model=routed,
                routed_provider=response.headers.get("x-aicredits-provider"),
                redirected_from=response.headers.get("x-redirected-from"),
                billed_cost_inr=billed_cost_inr(response.headers.get("x-aicredits-cost-inr")),
            )
    return redact(
        {
            **result,
            "latency_ms": round((time.monotonic() - start) * 1000),
            "timestamp": datetime.now(UTC).isoformat(),
        },
        secrets,
    )
