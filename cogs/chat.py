"""cogs/chat.py — Conversational commands with per-user history."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone

import discord
from discord import app_commands
from discord.ext import commands

import settings
from utils.ollama_client import OllamaError
from utils.ai_client import get_client


# ─── in-memory conversation store ─────────────────────────────────────────────
# Structure: { user_id: { "messages": [...], "system": str } }

_store: dict[int, dict] = {}


def _state(user_id: int) -> dict:
    if user_id not in _store:
        _store[user_id] = {
            "messages": [],
            "system": settings.DEFAULT_SYSTEM_PROMPT,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
    return _store[user_id]


def _trim(user_id: int) -> None:
    msgs = _store[user_id]["messages"]
    if len(msgs) > settings.MAX_HISTORY:
        _store[user_id]["messages"] = msgs[-settings.MAX_HISTORY :]


# ─── persistence ──────────────────────────────────────────────────────────────

def _save() -> None:
    path = settings.HISTORY_FILE
    if not path:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({str(k): v for k, v in _store.items()}, fh, indent=2)


def _load() -> None:
    path = settings.HISTORY_FILE
    if not path or not os.path.exists(path):
        return
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        _store.update({int(k): v for k, v in data.items()})
        print(f"  ✓ Loaded conversation history for {len(_store)} user(s)")
    except Exception as exc:
        print(f"  ⚠ Could not load history file: {exc}")


# ─── cog ──────────────────────────────────────────────────────────────────────

class Chat(commands.Cog):
    """Conversational commands — the AI remembers your messages within a session."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        _load()

    # ── /chat ─────────────────────────────────────────────────────────────────
    @app_commands.command(
        name="chat",
        description="Talk to the AI — it remembers what you said earlier in the conversation",
    )
    @app_commands.describe(message="Your message")
    async def chat(self, interaction: discord.Interaction, message: str) -> None:
        await interaction.response.defer(thinking=True)

        uid = interaction.user.id
        state = _state(uid)
        state["messages"].append({"role": "user", "content": message})
        _trim(uid)

        full_messages = [{"role": "system", "content": state["system"]}] + state["messages"]

        try:
            response = await get_client().chat(full_messages)
            state["messages"].append({"role": "assistant", "content": response})
            _save()

            MAX = settings.MAX_RESPONSE_LENGTH
            chunks = [response[i : i + MAX] for i in range(0, len(response), MAX)]

            embed = discord.Embed(description=chunks[0], color=discord.Color.blurple())
            embed.set_author(
                name=f"Chat with {interaction.user.display_name}",
                icon_url=interaction.user.display_avatar.url,
            )
            embed.set_footer(
                text=f"Model: {settings.DEFAULT_MODEL} · "
                f"Messages in context: {len(state['messages'])}/{settings.MAX_HISTORY}"
            )
            await interaction.followup.send(embed=embed)

            for chunk in chunks[1:]:
                await interaction.followup.send(chunk)

        except OllamaError as exc:
            state["messages"].pop()  # remove the user message we added
            await interaction.followup.send(f"⚠️ Ollama error: {exc}", ephemeral=True)
        except Exception as exc:
            state["messages"].pop()
            await interaction.followup.send(f"❌ Unexpected error: {exc}", ephemeral=True)

    # ── /clear ────────────────────────────────────────────────────────────────
    @app_commands.command(name="clear", description="Clear your conversation history")
    async def clear(self, interaction: discord.Interaction) -> None:
        state = _state(interaction.user.id)
        count = len(state["messages"])
        state["messages"] = []
        _save()
        embed = discord.Embed(
            title="🗑️ History Cleared",
            description=f"Deleted {count} message(s) from your conversation.",
            color=discord.Color.red(),
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # ── /history ──────────────────────────────────────────────────────────────
    @app_commands.command(name="history", description="Show your recent conversation history")
    @app_commands.describe(last="How many recent messages to show (1–20, default 6)")
    async def history(
        self,
        interaction: discord.Interaction,
        last: app_commands.Range[int, 1, 20] = 6,
    ) -> None:
        state = _state(interaction.user.id)
        msgs = state["messages"][-last:]

        if not msgs:
            await interaction.response.send_message(
                "No conversation history yet. Start one with `/chat`!", ephemeral=True
            )
            return

        lines = []
        for m in msgs:
            role_label = "**You**" if m["role"] == "user" else "**AI**"
            snippet = m["content"][:200] + ("…" if len(m["content"]) > 200 else "")
            lines.append(f"{role_label}: {snippet}")

        embed = discord.Embed(
            title=f"🕒 Last {len(msgs)} message(s)",
            description="\n\n".join(lines),
            color=discord.Color.greyple(),
        )
        embed.set_footer(
            text=f"Total in history: {len(state['messages'])} / {settings.MAX_HISTORY}"
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # ── /system ───────────────────────────────────────────────────────────────
    @app_commands.command(
        name="system",
        description="Set a custom system prompt that shapes how the AI responds to you",
    )
    @app_commands.describe(prompt="Your system prompt — leave empty to reset to default")
    async def system(
        self, interaction: discord.Interaction, prompt: str | None = None
    ) -> None:
        state = _state(interaction.user.id)
        if prompt:
            state["system"] = prompt
            msg = f"✅ System prompt updated:\n> {prompt}"
        else:
            state["system"] = settings.DEFAULT_SYSTEM_PROMPT
            msg = "✅ System prompt reset to default."
        _save()
        await interaction.response.send_message(msg, ephemeral=True)

    # ── /persona ──────────────────────────────────────────────────────────────
    @app_commands.command(
        name="persona",
        description="Give the AI a fun personality for your conversations",
    )
    @app_commands.describe(name="Choose a persona (resets your conversation history)")
    @app_commands.choices(
        name=[
            app_commands.Choice(name="🏴‍☠️ Pirate", value="pirate"),
            app_commands.Choice(name="🎭 Shakespeare", value="shakespeare"),
            app_commands.Choice(name="🔬 Scientist", value="scientist"),
            app_commands.Choice(name="👨‍🍳 Chef", value="chef"),
            app_commands.Choice(name="📚 Teacher", value="teacher"),
            app_commands.Choice(name="😂 Comedian", value="comedian"),
            app_commands.Choice(name="🕵️ Detective", value="detective"),
            app_commands.Choice(name="🤔 Philosopher", value="philosopher"),
            app_commands.Choice(name="🔄 Reset to Default", value="reset"),
        ]
    )
    async def persona(
        self, interaction: discord.Interaction, name: app_commands.Choice[str]
    ) -> None:
        state = _state(interaction.user.id)
        state["messages"] = []  # always reset history when changing persona

        if name.value == "reset":
            state["system"] = settings.DEFAULT_SYSTEM_PROMPT
            msg = "✅ Persona reset to default. Conversation history cleared."
        elif name.value in settings.PERSONAS:
            state["system"] = settings.PERSONAS[name.value]
            msg = f"✅ Persona set to **{name.name}**. Conversation history cleared."
        else:
            await interaction.response.send_message("❌ Unknown persona.", ephemeral=True)
            return

        _save()
        await interaction.response.send_message(msg, ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Chat(bot))
