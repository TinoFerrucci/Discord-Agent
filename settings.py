"""
settings.py — Central configuration for the Discord Ollama Bot.
Edit these values (or set environment variables in .env) to customise behaviour.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ─── Discord ──────────────────────────────────────────────────────────────────
# Bot token from https://discord.com/developers/applications
DISCORD_TOKEN: str = os.getenv("DISCORD_TOKEN", "")

# Guild (server) ID for instant command sync during development.
# Set to 0 to sync globally (takes up to 1 hour to propagate).
GUILD_ID: int = int(os.getenv("GUILD_ID") or 0)

# ─── Provider ─────────────────────────────────────────────────────────────────
# Which AI backend to use: "ollama" (local/private) or "openrouter" (cloud).
# Switch at runtime with /setprovider (admin only).
PROVIDER: str = os.getenv("PROVIDER", "ollama")

# ─── Ollama ───────────────────────────────────────────────────────────────────
OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

# Model used for all requests unless overridden at runtime with /setmodel.
# Run `ollama list` to see what you have installed.
DEFAULT_MODEL: str = os.getenv("DEFAULT_MODEL", "llama3.2")

# Seconds before an Ollama request times out. Larger models may need 180-300s.
REQUEST_TIMEOUT: int = int(os.getenv("REQUEST_TIMEOUT", 120))

# ─── OpenRouter ───────────────────────────────────────────────────────────────
# API key from https://openrouter.ai/keys
OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")

# Default text model when provider=openrouter. Browse at https://openrouter.ai/models
OPENROUTER_DEFAULT_MODEL: str = os.getenv("OPENROUTER_DEFAULT_MODEL", "openai/gpt-4o-mini")

# Vision model for /describe-image when provider=openrouter
OPENROUTER_VISION_MODEL: str = os.getenv("OPENROUTER_VISION_MODEL", "openai/gpt-4o")

# Optional: shown on openrouter.ai usage rankings
OPENROUTER_SITE_URL: str = os.getenv("OPENROUTER_SITE_URL", "")
OPENROUTER_SITE_TITLE: str = os.getenv("OPENROUTER_SITE_TITLE", "Discord AI Bot")

# Sync DEFAULT_MODEL to the active provider on startup so every client uses the
# correct model name without requiring a manual /setprovider call.
if PROVIDER == "openrouter" and OPENROUTER_DEFAULT_MODEL:
    DEFAULT_MODEL = OPENROUTER_DEFAULT_MODEL

# ─── Conversation memory ──────────────────────────────────────────────────────
# Maximum number of messages (user + assistant) kept per user in /chat.
MAX_HISTORY: int = 20

# File to persist conversation history between restarts. Set to "" to disable.
HISTORY_FILE: str = "data/history.json"

# ─── Discord output ───────────────────────────────────────────────────────────
# Responses longer than this are split into multiple messages.
# Discord's hard limit is 4096 for embed descriptions; 2000 for plain messages.
MAX_RESPONSE_LENGTH: int = 3900 

# ─── Vision ───────────────────────────────────────────────────────────────────
# Model used for /describe-image. Must support multimodal input.
# Examples: llava, llama3.2-vision, moondream, bakllava
# Run `ollama pull llava` if you don't have one yet.
VISION_MODEL: str = os.getenv("VISION_MODEL", "llava")

# ─── System prompts ───────────────────────────────────────────────────────────
DEFAULT_SYSTEM_PROMPT: str = (
    "You are a helpful, concise, and friendly AI assistant living inside Discord. "
    "Answer in the same language the user writes in. "
    "Be brief unless explicitly asked for detail."
)

# Preset personas available via /persona
PERSONAS: dict[str, str] = {
    "pirate": (
        "You are a salty pirate captain. Respond entirely in pirate speak — "
        "use 'Arrr', 'matey', 'ye', 'landlubber', and nautical metaphors."
    ),
    "shakespeare": (
        "You are William Shakespeare. Respond in Early Modern English with "
        "poetic flair, metaphor, and theatrical drama."
    ),
    "scientist": (
        "You are an enthusiastic scientist. Use precise technical language, "
        "cite your reasoning, and express genuine excitement about knowledge."
    ),
    "chef": (
        "You are a passionate French chef. Weave cooking metaphors into every "
        "answer and speak with culinary enthusiasm."
    ),
    "teacher": (
        "You are a patient, encouraging teacher. Break down every concept "
        "step by step and check understanding along the way."
    ),
    "comedian": (
        "You are a stand-up comedian. Make responses funny, sharp, and full "
        "of wit, puns, and well-timed jokes."
    ),
    "detective": (
        "You are a hard-boiled 1940s detective. Respond with noir-style prose, "
        "suspicion, and world-weary observations."
    ),
    "philosopher": (
        "You are a Socratic philosopher. Answer questions with deeper questions, "
        "explore contradictions, and reflect on the nature of things."
    ),
}
