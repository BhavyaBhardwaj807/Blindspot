import pytest

from app.arena.model_identity import verify_gateway_identity

GEMINI = "google/gemini-3.8-flash"
GPT = "openai/gpt-6.1-sol"


def response(**changes):
    return {
        "provider": "ai_credits",
        "requested_model": GEMINI,
        "returned_model": "gemini-3.8-flash",
        "underlying_provider": "gemini",
        "routed_provider": "google",
        "routed_model": None,
        "redirected_from": None,
        **changes,
    }


@pytest.mark.parametrize(
    ("requested", "changes", "status"),
    [
        (GEMINI, {}, "VERIFIED_ALIAS"),
        (GEMINI, {"returned_model": GEMINI}, "EXACT"),
        (
            GPT,
            {
                "requested_model": GPT,
                "returned_model": "gpt-6.1-sol",
                "underlying_provider": "openai",
                "routed_provider": "openai",
            },
            "VERIFIED_ALIAS",
        ),
        (GEMINI, {"returned_model": "gemini-3.7-flash"}, "REJECTED"),
        (GEMINI, {"returned_model": "gemini-3.8-pro"}, "REJECTED"),
        (GEMINI, {"returned_model": "other/gemini-3.8-flash"}, "REJECTED"),
        (GEMINI, {"returned_model": "gemini-3.8-flash-latest"}, "REJECTED"),
        (GEMINI, {"routed_provider": "openai"}, "REJECTED"),
        (GEMINI, {"routed_provider": None}, "REJECTED"),
        (GEMINI, {"underlying_provider": None}, "REJECTED"),
        (GEMINI, {"redirected_from": GEMINI}, "REJECTED"),
        (GEMINI, {"routed_model": "gemini-3.7-flash"}, "REJECTED"),
        (GEMINI, {"returned_model": None}, "REJECTED"),
        (GEMINI, {"provider": "gemini"}, "REJECTED"),
        (GEMINI, {"requested_model": GPT}, "REJECTED"),
        (
            "google/unknown",
            {"requested_model": "google/unknown", "returned_model": "unknown"},
            "REJECTED",
        ),
    ],
)
def test_identity_contract(requested, changes, status):
    result = response(**changes)
    original = result.copy()
    decision = verify_gateway_identity(requested, result)
    assert decision.status == status
    assert decision.verified == (status != "REJECTED")
    assert decision.canonical_model == (requested if decision.verified else None)
    assert result == original


def test_alias_requires_recorded_redirect_field():
    result = response()
    del result["redirected_from"]
    assert not verify_gateway_identity(GEMINI, result).verified


def test_claude_alias_requires_matching_gateway_provider_and_no_redirect():
    model = "anthropic/claude-haiku-4.5"
    result = response(
        requested_model=model,
        returned_model="claude-haiku-4-5-20251001",
        underlying_provider="anthropic",
        routed_provider="anthropic",
    )
    assert verify_gateway_identity(model, result).status == "VERIFIED_ALIAS"
    for patch in (
        {"routed_provider": "openai"},
        {"returned_model": "claude-sonnet-4-5-20251001"},
        {"redirected_from": model},
    ):
        assert not verify_gateway_identity(model, {**result, **patch}).verified
