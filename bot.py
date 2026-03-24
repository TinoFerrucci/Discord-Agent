"""bot.py — Bot class and startup hooks."""

from __future__ import annotations

import discord
from discord.ext import commands

import settings


class DiscordAgent(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents, help_command=None)

    async def setup_hook(self) -> None:
        """Load cogs and sync slash commands."""
        for ext in ("cogs.ai_commands", "cogs.chat", "cogs.admin", "cogs.polls"):
            await self.load_extension(ext)
            print(f"  ✓ Loaded {ext}")

        if settings.GUILD_ID:
            guild = discord.Object(id=settings.GUILD_ID)
            self.tree.copy_global_to(guild=guild)
            synced = await self.tree.sync(guild=guild)
            print(f"  ✓ Synced {len(synced)} command(s) to guild {settings.GUILD_ID} (instant)")
            # Wipe any global commands left over from a previous run without GUILD_ID.
            # Without this, Discord shows both global + guild commands = duplicates.
            self.tree.clear_commands(guild=None)
            await self.tree.sync()
            print("  ✓ Cleared global commands (no more duplicates)")
        else:
            synced = await self.tree.sync()
            print(f"  ✓ Synced {len(synced)} command(s) globally (may take up to 1 hour)")

    async def on_ready(self) -> None:
        sep = "─" * 44
        print(f"\n{sep}")
        print(f"  Bot ready  :  {self.user}  (ID {self.user.id})")
        print(f"  Model      :  {settings.DEFAULT_MODEL}")
        print(f"  Ollama     :  {settings.OLLAMA_BASE_URL}")
        print(f"  Servers    :  {len(self.guilds)}")
        print(f"{sep}\n")

        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.listening,
                name="/help · Powered by Ollama",
            )
        )
