"""Read-only AI Credits catalogue and optional account authentication check."""

import argparse
import json

import httpx

from app.arena.ai_credits import CatalogueUnavailable, fetch_catalogue, model_metadata
from app.arena.config import arena_settings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", nargs="*", help="Full catalogue model identifiers")
    parser.add_argument(
        "--check-key", action="store_true", help="Call GET /v1/key without inference"
    )
    args = parser.parse_args()
    settings = arena_settings()
    try:
        catalogue = fetch_catalogue(settings.ai_credits_base_url)
    except CatalogueUnavailable as error:
        raise SystemExit(str(error)) from None
    wanted = args.models or settings.ai_credits_approved_models
    print(
        json.dumps(
            {
                "text_chat_models": len(catalogue),
                "selected": [
                    model_metadata(catalogue[name]) for name in wanted if name in catalogue
                ],
                "missing": [name for name in wanted if name not in catalogue],
                **(
                    {}
                    if wanted
                    else {"models": [model_metadata(row) for row in catalogue.values()]}
                ),
            },
            indent=2,
        )
    )
    if args.check_key:
        key = settings.ai_credits_api_key.get_secret_value().strip()
        if not key:
            raise SystemExit("AI_CREDITS_API_KEY is missing in this backend environment.")
        try:
            response = httpx.get(
                settings.ai_credits_base_url.rstrip("/") + "/key",
                headers={"Authorization": "Bearer " + key},
                timeout=5,
                follow_redirects=False,
                trust_env=False,
            )
        except (httpx.HTTPError, UnicodeError):
            raise SystemExit(
                "AI Credits authentication check could not reach the gateway."
            ) from None
        print(f"AI Credits key check: HTTP {response.status_code}")
        if not response.is_success:
            raise SystemExit(1)
        try:
            payload = response.json()
        except ValueError:
            payload = None
        if not isinstance(payload, dict) or not isinstance(payload.get("data"), dict):
            raise SystemExit("AI Credits returned an unexpected key-check response.")
    if any(name not in catalogue for name in wanted):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
