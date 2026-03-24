"""main.py — Entry point for the Discord Ollama Bot."""

import asyncio
import sys

import settings
from bot import DiscordAgent


async def main() -> None:
    if not settings.DISCORD_TOKEN:
        print("ERROR: DISCORD_TOKEN is not set.")
        print("  1. Copy .env.example to .env")
        print("  2. Set DISCORD_TOKEN=your_token_here")
        sys.exit(1)

    print("Starting Discord Ollama Bot…")
    print(f"  Model  : {settings.DEFAULT_MODEL}")
    print(f"  Ollama : {settings.OLLAMA_BASE_URL}")
    if settings.GUILD_ID:
        print(f"  Guild  : {settings.GUILD_ID} (dev mode — instant sync)")
    else:
        print("  Guild  : none (global sync)")
    print()

    bot = DiscordAgent()
    async with bot:
        await bot.start(settings.DISCORD_TOKEN)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBot stopped.")
