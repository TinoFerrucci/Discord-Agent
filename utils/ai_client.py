"""utils/ai_client.py — Factory that returns the active AI backend."""

from __future__ import annotations

import settings


def get_client():
    """Return the active AI client based on settings.PROVIDER.

    Reads settings.PROVIDER on every call, so switching providers at runtime
    (via /setprovider) takes effect immediately on the next command.
    """
    if settings.PROVIDER == "openrouter":
        from utils.openrouter_client import OpenRouterClient
        return OpenRouterClient()
    from utils.ollama_client import OllamaClient
    return OllamaClient()


def get_vision_model() -> str:
    """Return the vision model name for the active provider."""
    if settings.PROVIDER == "openrouter":
        return settings.OPENROUTER_VISION_MODEL or settings.DEFAULT_MODEL
    return settings.VISION_MODEL
