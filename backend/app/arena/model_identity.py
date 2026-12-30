"""Conservative AI Credits identity checks for the approved pilot models.

Aliases are explicitly reviewed gateway spellings. They do not attest to the
gateway's underlying infrastructure.
"""

from dataclasses import asdict, dataclass

ALIAS_EVIDENCE = "phase721:model-identity-audit"
VERIFIED_ALIASES = {
    "google/gemini-3.8-flash": ("google", "gemini", "gemini-3.8-flash"),
    "openai/gpt-6.1-sol": ("openai", "openai", "gpt-6.1-sol"),
    # Observed in the preserved Phase 7.1.1 Claude gateway responses.
    "anthropic/claude-haiku-4.5": ("anthropic", "anthropic", "claude-haiku-4-5-20251001"),
}


@dataclass(frozen=True)
class IdentityDecision:
    gateway: str
    requested_model: str
    returned_model: str | None
    canonical_model: str | None
    provider: str | None
    underlying_provider: str | None
    routed_model: str | None
    redirected_from: str | None
    evidence: str | None
    status: str
    reason: str

    def as_dict(self):
        return asdict(self)

    @property
    def verified(self):
        return self.status in {"EXACT", "VERIFIED_ALIAS"}


def verify_gateway_identity(requested: str, result: dict) -> IdentityDecision:
    returned = result.get("returned_model")
    provider = result.get("routed_provider")
    routed = result.get("routed_model")
    redirect = result.get("redirected_from")

    def decision(status, reason, canonical=None, evidence=None):
        return IdentityDecision(
            "AI Credits",
            requested,
            returned,
            canonical,
            provider,
            result.get("underlying_provider"),
            routed,
            redirect,
            evidence,
            status,
            reason,
        )

    if result.get("provider") != "ai_credits" or result.get("requested_model") != requested:
        return decision("REJECTED", "gateway_or_request_mismatch")
    if redirect:
        return decision("REJECTED", "unexpected_redirect")
    entry = VERIFIED_ALIASES.get(requested)
    if entry is None:
        return decision("REJECTED", "unreviewed_model")
    expected_provider, family, alias = entry
    if provider != expected_provider or result.get("underlying_provider") != family:
        return decision("REJECTED", "missing_or_conflicting_provider")
    # A missing routing model is permitted for these observed gateway formats
    # only with the separately recorded matching provider and returned ID.
    if routed not in (None, requested, alias):
        return decision("REJECTED", "conflicting_routed_model")
    if returned == requested:
        return decision("EXACT", "exact_identifier_and_provider", requested)
    if returned == alias and "redirected_from" in result:
        evidence = (
            "phase711:v4-live-interpreter-metadata"
            if requested.startswith("anthropic/")
            else ALIAS_EVIDENCE
        )
        return decision("VERIFIED_ALIAS", "reviewed_gateway_spelling", requested, evidence)
    return decision("REJECTED", "unrecognized_or_insufficient_identity")
