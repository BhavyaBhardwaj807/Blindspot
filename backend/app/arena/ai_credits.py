"""Public model discovery. Catalogue metadata and operator approval are separate."""

import time
from decimal import Decimal
from threading import Lock
from typing import Literal

import httpx
from pydantic import BaseModel, Field, ValidationError

from app.arena.config import AI_CREDITS_URLS, GATEWAY_MODEL_ID, underlying_provider

CATALOGUE_TTL = 300
FAILURE_TTL = 30
MAX_CATALOGUE_BYTES = 4 * 1024 * 1024


class ListedModel(BaseModel):
    object: Literal["model"]
    id: str = Field(min_length=1, max_length=256)
    mode: str | None = None
    is_active: bool = True
    endpoints: list[str] = Field(default_factory=list)
    input_modalities: list[str] | None = None
    output_modalities: list[str] | None = None
    input_cost_per_token_inr: Decimal | None = Field(default=None, ge=0)
    output_cost_per_token_inr: Decimal | None = Field(default=None, ge=0)

    def supports_text_chat(self):
        return (
            self.is_active
            and self.mode == "chat"
            and "/v1/chat/completions" in self.endpoints
            and "text" in (self.input_modalities or [])
            and "text" in (self.output_modalities or [])
            and len(self.id) <= 89
            and bool(GATEWAY_MODEL_ID.fullmatch(self.id))
        )


class Catalogue(BaseModel):
    object: Literal["list"]
    data: list[ListedModel] = Field(max_length=5000)


class CatalogueUnavailable(Exception):
    pass


def fetch_catalogue(base_url, *, transport=None):
    base_url = base_url.rstrip("/")
    if base_url not in AI_CREDITS_URLS:
        raise CatalogueUnavailable("Unapproved AI Credits URL")
    try:
        with (
            httpx.Client(
                timeout=12, follow_redirects=False, trust_env=False, transport=transport
            ) as client,
            client.stream("GET", base_url + "/models") as response,
        ):
            if not response.is_success:
                raise CatalogueUnavailable(f"Catalogue returned HTTP {response.status_code}")
            content = bytearray()
            for chunk in response.iter_bytes():
                content.extend(chunk)
                if len(content) > MAX_CATALOGUE_BYTES:
                    raise CatalogueUnavailable("Catalogue exceeded the response limit")
        data = Catalogue.model_validate_json(bytes(content)).data
        if len({row.id for row in data}) != len(data):
            raise CatalogueUnavailable("Catalogue has duplicate model identifiers")
    except httpx.TimeoutException:
        raise CatalogueUnavailable("Catalogue request timed out") from None
    except httpx.HTTPError as error:
        raise CatalogueUnavailable(f"Catalogue transport error ({type(error).__name__})") from None
    except ValidationError:
        raise CatalogueUnavailable("Catalogue response failed schema validation") from None
    return {row.id: row for row in data if row.supports_text_chat()}


_lock = Lock()
_cache: dict[str, tuple[float, dict[str, ListedModel] | None]] = {}


def discovered_models(base_url):
    key = base_url.rstrip("/")
    with _lock:
        expires, models = _cache.get(key, (0, None))
        if expires > time.monotonic():
            return models
        try:
            models = fetch_catalogue(key)
        except CatalogueUnavailable:
            models = None
        ttl = FAILURE_TTL if models is None else CATALOGUE_TTL
        _cache[key] = time.monotonic() + ttl, models
        return models


def model_metadata(row):
    def per_million(value):
        return format(value * 1_000_000, ".6f") if value is not None else None

    return {
        "id": row.id,
        "underlying_provider": underlying_provider(row.id),
        "pricing_inr_per_million": {
            "input": per_million(row.input_cost_per_token_inr),
            "output": per_million(row.output_cost_per_token_inr),
        },
    }
