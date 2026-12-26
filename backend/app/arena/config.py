import re
from decimal import Decimal
from functools import lru_cache
from hashlib import sha256
from typing import Annotated
from urllib.parse import urlsplit

from pydantic import BaseModel, Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Limit = Annotated[int, Field(ge=1, le=64)]
AI_CREDITS_URLS = {"https://aicredits.in/v1", "https://api.aicredits.in/v1"}
GATEWAY_MODEL_ID = re.compile(r"[a-z0-9][a-z0-9_-]*/[A-Za-z0-9][A-Za-z0-9_.-]{0,80}")


class Pricing(BaseModel):
    version: str = Field(min_length=1, max_length=100)
    input_per_million_usd: Decimal = Field(ge=0)
    output_per_million_usd: Decimal = Field(ge=0)


class ArenaSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)
    openai_api_key: SecretStr = SecretStr("")
    openai_model: str = ""
    gemini_api_key: SecretStr = SecretStr("")
    gemini_model: str = ""
    compatible_api_key: SecretStr = SecretStr("")
    compatible_model: str = ""
    compatible_base_url: str = ""
    compatible_legacy_max_tokens: bool = False
    ai_credits_api_key: SecretStr = SecretStr("")
    ai_credits_base_url: str = "https://aicredits.in/v1"
    ai_credits_approved_models: list[str] = Field(default_factory=list)
    arena_allow_live: bool = False
    arena_enable_mock: bool = False
    arena_global_concurrency: Limit = 8
    arena_provider_concurrency: dict[str, Limit] = Field(default_factory=dict)
    arena_provider_request_limit: dict[str, Annotated[int, Field(ge=1, le=6000)]] = Field(
        default_factory=dict
    )
    arena_temperature_models: list[str] = Field(default_factory=list)
    arena_seed_models: list[str] = Field(default_factory=list)
    arena_verified_pricing: dict[str, Pricing] = Field(default_factory=dict)
    arena_user_active_runs: Limit = 2
    arena_global_active_runs: int = Field(default=12, ge=1, le=200)
    arena_max_requests: int = Field(default=200, ge=1, le=2000)
    arena_max_attempts: int = Field(default=400, ge=1, le=6000)
    arena_attempts_per_unit: int = Field(default=3, ge=1, le=5)
    arena_timeout_seconds: int = Field(default=60, ge=1, le=600)
    arena_max_output_tokens: int = Field(default=1024, ge=1, le=32768)
    arena_max_duration_seconds: int = Field(default=1800, ge=5, le=86400)

    @model_validator(mode="after")
    def approved_compatible_endpoint(self):
        if self.ai_credits_base_url.rstrip("/") not in AI_CREDITS_URLS:
            raise ValueError("AI Credits endpoint must be an approved HTTPS /v1 URL")
        if any(
            len(name) > 89 or not GATEWAY_MODEL_ID.fullmatch(name)
            for name in self.ai_credits_approved_models
        ):
            raise ValueError("AI Credits approved models require full catalogue IDs")
        if self.compatible_base_url:
            url = urlsplit(self.compatible_base_url)
            if (
                url.scheme != "https"
                or not url.hostname
                or url.username
                or url.password
                or url.query
                or url.fragment
                or any(c in self.compatible_base_url for c in "\\ \n\r\t")
            ):
                raise ValueError("Compatible endpoint must be an operator-approved HTTPS base URL")
        return self


@lru_cache
def arena_settings():
    return ArenaSettings()


def catalog(settings):
    rows = {}
    for name in settings.ai_credits_approved_models:
        key = f"ai_credits:{name}"
        rows[key] = {
            "id": key,
            "provider": "ai_credits",
            "gateway": "AI Credits",
            "underlying_provider": underlying_provider(name),
            "model": name,
            "available": bool(settings.ai_credits_api_key.get_secret_value())
            and settings.arena_allow_live,
            "temperature": key in settings.arena_temperature_models,
            "seed": key in settings.arena_seed_models,
        }
    for provider, model, ready in (
        ("openai", settings.openai_model, bool(settings.openai_api_key.get_secret_value())),
        ("gemini", settings.gemini_model, bool(settings.gemini_api_key.get_secret_value())),
        (
            "compatible",
            settings.compatible_model,
            bool(settings.compatible_api_key.get_secret_value() and settings.compatible_base_url),
        ),
        ("mock", "deterministic", settings.arena_enable_mock),
    ):
        if model:
            key = f"{provider}:{model}"
            rows[key] = {
                "id": key,
                "provider": provider,
                "model": model,
                "available": ready and (provider == "mock" or settings.arena_allow_live),
                "temperature": provider != "mock" and key in settings.arena_temperature_models,
                "seed": provider in {"gemini", "compatible"} and key in settings.arena_seed_models,
            }
    return rows


def resolve_model(model, settings):
    entries = catalog(settings)
    aliases = [row for row in entries.values() if row["model"] == model]
    return entries.get(model) or (aliases[0] if len(aliases) == 1 else None)


def compatible_binding(settings):
    configuration = (
        f"{settings.compatible_base_url.rstrip('/')}|{settings.compatible_legacy_max_tokens}"
    )
    return sha256(configuration.encode()).hexdigest()


def underlying_provider(model: str):
    prefix = model.split("/", 1)[0]
    return {"google": "gemini", "gemini": "gemini"}.get(prefix, prefix)


def endpoint_binding(provider, settings):
    if provider == "ai_credits":
        return sha256(settings.ai_credits_base_url.rstrip("/").encode()).hexdigest()
    if provider == "compatible":
        return compatible_binding(settings)
    return None
