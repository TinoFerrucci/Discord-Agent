"""cogs/polls.py — AI-powered polls with interactive button voting."""

from __future__ import annotations

import secrets
from datetime import datetime, timezone

import discord
from discord import app_commands
from discord.ext import commands

import settings
from utils.ollama_client import OllamaError
from utils.ai_client import get_client

# ─── data ─────────────────────────────────────────────────────────────────────
# { poll_id: { question, options, votes, creator_id, creator_name,
#              message_id, channel_id, active, created_at } }
_polls: dict[str, dict] = {}

OPTION_EMOJIS = ["🇦", "🇧", "🇨", "🇩"]
OPTION_LABELS = ["A", "B", "C", "D"]
OPTION_STYLES = [
    discord.ButtonStyle.primary,
    discord.ButtonStyle.success,
    discord.ButtonStyle.danger,
    discord.ButtonStyle.secondary,
]


def _new_id() -> str:
    return secrets.token_hex(3)  # 6-char lowercase hex, e.g. "a3f9b2"


def _bar(count: int, total: int, width: int = 8) -> str:
    filled = round(count / total * width) if total > 0 else 0
    pct = round(count / total * 100) if total > 0 else 0
    return f"{'█' * filled}{'░' * (width - filled)} **{count}** ({pct}%)"


def _build_embed(poll_id: str, *, closed: bool = False) -> discord.Embed:
    poll = _polls[poll_id]
    total = sum(len(v) for v in poll["votes"].values())
    lines = [
        f"{OPTION_EMOJIS[i]} **{opt}**\n{_bar(len(poll['votes'][i]), total)}"
        for i, opt in enumerate(poll["options"])
    ]
    color = discord.Color.greyple() if closed else discord.Color.blurple()
    status = "🔒 Closed" if closed else "🟢 Active"
    embed = discord.Embed(
        title=f"{'🔒' if closed else '📊'} {poll['question']}",
        description="\n\n".join(lines),
        color=color,
    )
    embed.set_footer(
        text=f"ID: {poll_id}  ·  {total} vote(s)  ·  {status}  ·  by {poll['creator_name']}"
    )
    return embed


# ─── UI components ────────────────────────────────────────────────────────────

class VoteButton(discord.ui.Button):
    def __init__(self, poll_id: str, idx: int, option_text: str) -> None:
        super().__init__(
            label=f"{OPTION_LABELS[idx]}: {option_text[:35]}",
            emoji=OPTION_EMOJIS[idx],
            custom_id=f"poll:{poll_id}:{idx}",
            style=OPTION_STYLES[idx],
            row=idx // 2,
        )
        self.poll_id = poll_id
        self.idx = idx

    async def callback(self, interaction: discord.Interaction) -> None:
        poll = _polls.get(self.poll_id)
        if not poll or not poll["active"]:
            await interaction.response.send_message(
                "This poll is no longer active.", ephemeral=True
            )
            return

        uid = interaction.user.id
        # Switch vote: remove from all options, add to selected
        for votes in poll["votes"].values():
            votes.discard(uid)
        poll["votes"][self.idx].add(uid)

        await interaction.response.edit_message(embed=_build_embed(self.poll_id))
        await interaction.followup.send(
            f"✅ Voted for **{OPTION_LABELS[self.idx]}: {poll['options'][self.idx]}**",
            ephemeral=True,
        )


class CloseButton(discord.ui.Button):
    def __init__(self, poll_id: str, creator_id: int) -> None:
        super().__init__(
            label="Close Poll",
            emoji="🔒",
            custom_id=f"poll:{poll_id}:close",
            style=discord.ButtonStyle.danger,
            row=2,
        )
        self.poll_id = poll_id
        self.creator_id = creator_id

    async def callback(self, interaction: discord.Interaction) -> None:
        if interaction.user.id != self.creator_id:
            await interaction.response.send_message(
                "Only the poll creator can close it.", ephemeral=True
            )
            return

        poll = _polls.get(self.poll_id)
        if not poll:
            return

        poll["active"] = False
        for item in self.view.children:
            item.disabled = True

        await interaction.response.edit_message(
            embed=_build_embed(self.poll_id, closed=True), view=self.view
        )


class PollView(discord.ui.View):
    def __init__(self, poll_id: str) -> None:
        super().__init__(timeout=None)
        poll = _polls[poll_id]
        for i, option in enumerate(poll["options"]):
            self.add_item(VoteButton(poll_id, i, option))
        self.add_item(CloseButton(poll_id, poll["creator_id"]))


# ─── cog ──────────────────────────────────────────────────────────────────────

class Polls(commands.Cog):
    """AI-powered poll creation and button-based voting."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # ── /poll ─────────────────────────────────────────────────────────────────
    @app_commands.command(
        name="poll",
        description="Create a poll — AI generates the options, or supply your own",
    )
    @app_commands.describe(
        question="The poll question or topic",
        option_a="Custom option A (leave blank to let the AI generate all four)",
        option_b="Custom option B",
        option_c="Custom option C",
        option_d="Custom option D",
    )
    async def poll(
        self,
        interaction: discord.Interaction,
        question: str,
        option_a: str | None = None,
        option_b: str | None = None,
        option_c: str | None = None,
        option_d: str | None = None,
    ) -> None:
        await interaction.response.defer(thinking=True)

        manual = [o for o in (option_a, option_b, option_c, option_d) if o]

        if len(manual) >= 2:
            # Use the supplied options, pad to 4 if needed
            while len(manual) < 4:
                manual.append(f"Option {OPTION_LABELS[len(manual)]}")
            options = manual[:4]
        else:
            # Ask the AI to generate 4 options
            try:
                raw = await get_client().generate(
                    prompt=(
                        f'Create exactly 4 short, distinct answer options for this poll question: "{question}"\n\n'
                        "Output ONLY the 4 options, one per line, no labels, no blank lines, no explanations."
                    ),
                    system=(
                        "You are a poll creator. Output exactly 4 concise answer options, one per line. "
                        "No numbering, no bullet points, no extra text."
                    ),
                )
            except OllamaError as exc:
                await interaction.followup.send(f"⚠️ Ollama error: {exc}", ephemeral=True)
                return

            lines = [ln.strip() for ln in raw.strip().splitlines() if ln.strip()]
            # Strip common leading tokens: "1.", "A.", "-", "*", "•"
            cleaned = []
            for line in lines[:4]:
                for prefix in ("1.", "2.", "3.", "4.", "A.", "B.", "C.", "D.", "-", "*", "•"):
                    if line.startswith(prefix):
                        line = line[len(prefix):].strip()
                        break
                if line:
                    cleaned.append(line)

            while len(cleaned) < 4:
                cleaned.append(f"Option {OPTION_LABELS[len(cleaned)]}")
            options = cleaned[:4]

        poll_id = _new_id()
        _polls[poll_id] = {
            "question": question,
            "options": options,
            "votes": {i: set() for i in range(4)},
            "creator_id": interaction.user.id,
            "creator_name": interaction.user.display_name,
            "message_id": None,
            "channel_id": interaction.channel_id,
            "active": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        view = PollView(poll_id)
        msg = await interaction.followup.send(embed=_build_embed(poll_id), view=view)
        _polls[poll_id]["message_id"] = msg.id

    # ── /vote ─────────────────────────────────────────────────────────────────
    @app_commands.command(
        name="vote",
        description="Vote on a poll by its ID (text alternative to clicking buttons)",
    )
    @app_commands.describe(
        poll_id="6-character poll ID shown in the poll footer",
        option="Your choice",
    )
    @app_commands.choices(
        option=[
            app_commands.Choice(name="A", value="0"),
            app_commands.Choice(name="B", value="1"),
            app_commands.Choice(name="C", value="2"),
            app_commands.Choice(name="D", value="3"),
        ]
    )
    async def vote(
        self,
        interaction: discord.Interaction,
        poll_id: str,
        option: app_commands.Choice[str],
    ) -> None:
        poll = _polls.get(poll_id.lower())
        if not poll:
            await interaction.response.send_message(
                f"Poll `{poll_id}` not found. Check the ID in the poll footer.",
                ephemeral=True,
            )
            return

        if not poll["active"]:
            await interaction.response.send_message(
                "That poll is already closed.", ephemeral=True
            )
            return

        idx = int(option.value)
        uid = interaction.user.id

        for votes in poll["votes"].values():
            votes.discard(uid)
        poll["votes"][idx].add(uid)

        # Update the original poll message if we can find it
        channel = self.bot.get_channel(poll["channel_id"])
        if channel and poll["message_id"]:
            try:
                msg = await channel.fetch_message(poll["message_id"])
                await msg.edit(embed=_build_embed(poll_id.lower()))
            except Exception:
                pass  # message deleted or missing permissions

        await interaction.response.send_message(
            f"✅ Voted **{OPTION_LABELS[idx]}: {poll['options'][idx]}**\n"
            f"*{poll['question']}*",
            ephemeral=True,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Polls(bot))
