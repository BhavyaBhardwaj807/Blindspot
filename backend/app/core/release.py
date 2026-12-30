"""Production release guards for the frozen, read-only demonstration."""

from app.arena.config import arena_settings
from app.core.config import get_settings
from app.evaluation.semantic import semantic_settings


def validate_release():
    settings = get_settings()
    settings.validate_deployment()
    if settings.app_env != "production":
        return
    arena = arena_settings()
    evaluation = semantic_settings()
    if (
        arena.arena_allow_live
        or evaluation.evaluator_allow_live
        or evaluation.evaluator_extraction_enabled
        or arena.arena_enable_mock
        or evaluation.evaluator_enable_mock
    ):
        raise RuntimeError("Production demo requires inference and mock dispatch disabled")
    if any(
        key.get_secret_value()
        for key in (
            arena.ai_credits_api_key,
            arena.openai_api_key,
            arena.gemini_api_key,
            arena.compatible_api_key,
        )
    ):
        raise RuntimeError("Production demo must not contain provider credentials")
