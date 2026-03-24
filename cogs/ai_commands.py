"""cogs/ai_commands.py — One-shot AI commands (no conversation history)."""

from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

import settings
from utils.ollama_client import OllamaError
from utils.ai_client import get_client, get_vision_model


# ─── shared helpers ───────────────────────────────────────────────────────────

def _split_text(text: str, max_len: int) -> list[str]:
    """Split text into chunks ≤ max_len chars, breaking on newlines when possible."""
    if len(text) <= max_len:
        return [text]
    chunks: list[str] = []
    while text:
        if len(text) <= max_len:
            chunks.append(text)
            break
        split_at = text.rfind("\n", 0, max_len)
        if split_at == -1:
            split_at = max_len
        chunks.append(text[:split_at])
        text = text[split_at:].lstrip("\n")
    return chunks


def _make_embed(
    title: str,
    description: str,
    color: discord.Color,
    footer: str | None = None,
) -> discord.Embed:
    embed = discord.Embed(title=title, description=description, color=color)
    if footer:
        embed.set_footer(text=footer)
    return embed


async def _run(
    interaction: discord.Interaction,
    prompt: str,
    system: str,
    *,
    title: str,
    color: discord.Color,
    footer: str | None = None,
) -> None:
    """Defer, call AI client, and reply with one or more embeds."""
    await interaction.response.defer(thinking=True)
    try:
        response = await get_client().generate(prompt=prompt, system=system)
        chunks = _split_text(response, settings.MAX_RESPONSE_LENGTH)
        for i, chunk in enumerate(chunks):
            chunk_title = title if i == 0 else f"{title} *(cont.)*"
            embed = _make_embed(chunk_title, chunk, color, footer=footer if i == len(chunks) - 1 else None)
            await interaction.followup.send(embed=embed)
    except OllamaError as exc:
        await interaction.followup.send(f"⚠️ Ollama error: {exc}", ephemeral=True)
    except Exception as exc:
        await interaction.followup.send(f"❌ Unexpected error: {exc}", ephemeral=True)


# ─── choice lists ─────────────────────────────────────────────────────────────

LANG_CHOICES = [
    app_commands.Choice(name="English", value="English"),
    app_commands.Choice(name="Spanish", value="Spanish"),
    app_commands.Choice(name="French", value="French"),
    app_commands.Choice(name="German", value="German"),
    app_commands.Choice(name="Italian", value="Italian"),
    app_commands.Choice(name="Portuguese", value="Portuguese"),
    app_commands.Choice(name="Japanese", value="Japanese"),
    app_commands.Choice(name="Chinese (Simplified)", value="Simplified Chinese"),
    app_commands.Choice(name="Korean", value="Korean"),
    app_commands.Choice(name="Arabic", value="Arabic"),
    app_commands.Choice(name="Russian", value="Russian"),
    app_commands.Choice(name="Dutch", value="Dutch"),
]

CODE_LANG_CHOICES = [
    app_commands.Choice(name="Python", value="Python"),
    app_commands.Choice(name="JavaScript", value="JavaScript"),
    app_commands.Choice(name="TypeScript", value="TypeScript"),
    app_commands.Choice(name="Rust", value="Rust"),
    app_commands.Choice(name="Go", value="Go"),
    app_commands.Choice(name="Java", value="Java"),
    app_commands.Choice(name="C++", value="C++"),
    app_commands.Choice(name="C#", value="C#"),
    app_commands.Choice(name="Bash", value="Bash"),
    app_commands.Choice(name="SQL", value="SQL"),
]

DIFFICULTY_CHOICES = [
    app_commands.Choice(name="Easy", value="easy"),
    app_commands.Choice(name="Medium", value="medium"),
    app_commands.Choice(name="Hard", value="hard"),
]


# ─── cog ──────────────────────────────────────────────────────────────────────

class AICommands(commands.Cog):
    """One-shot AI commands — each call is independent (no history)."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # ── /ask ──────────────────────────────────────────────────────────────────
    @app_commands.command(name="ask", description="Ask the AI any question")
    @app_commands.describe(prompt="Your question or prompt")
    async def ask(self, interaction: discord.Interaction, prompt: str) -> None:
        short = prompt[:60] + ("…" if len(prompt) > 60 else "")
        await _run(
            interaction, prompt, settings.DEFAULT_SYSTEM_PROMPT,
            title=f"💬 {short}",
            color=discord.Color.blurple(),
            footer=f"Model: {settings.DEFAULT_MODEL}",
        )

    # ── /summarize ────────────────────────────────────────────────────────────
    @app_commands.command(name="summarize", description="Summarize a piece of text")
    @app_commands.describe(text="The text you want summarized")
    async def summarize(self, interaction: discord.Interaction, text: str) -> None:
        system = (
            "You are an expert at summarizing text. "
            "Produce a clear, concise summary with the key points in bullet form."
        )
        prompt = f"Summarize the following text:\n\n{text}"
        await _run(
            interaction, prompt, system,
            title="📄 Summary",
            color=discord.Color.blue(),
        )

    # ── /translate ────────────────────────────────────────────────────────────
    @app_commands.command(name="translate", description="Translate text into another language")
    @app_commands.describe(text="Text to translate", language="Target language")
    @app_commands.choices(language=LANG_CHOICES)
    async def translate(
        self,
        interaction: discord.Interaction,
        text: str,
        language: app_commands.Choice[str],
    ) -> None:
        system = (
            "You are a professional translator. "
            "Translate accurately, preserving tone and meaning. "
            "Output only the translation — no explanations."
        )
        prompt = f"Translate to {language.value}:\n\n{text}"
        await _run(
            interaction, prompt, system,
            title=f"🌐 Translation → {language.name}",
            color=discord.Color.blue(),
        )

    # ── /code ─────────────────────────────────────────────────────────────────
    @app_commands.command(name="code", description="Generate code from a description")
    @app_commands.describe(
        description="What the code should do",
        language="Programming language (optional)",
    )
    @app_commands.choices(language=CODE_LANG_CHOICES)
    async def code(
        self,
        interaction: discord.Interaction,
        description: str,
        language: app_commands.Choice[str] | None = None,
    ) -> None:
        lang = language.value if language else "the most appropriate language"
        system = (
            "You are a senior software engineer. "
            "Write clean, correct, well-commented code. "
            "Always wrap code in markdown fenced code blocks with the language tag."
        )
        prompt = f"Write {lang} code that does the following:\n\n{description}"
        short = description[:50] + ("…" if len(description) > 50 else "")
        await _run(
            interaction, prompt, system,
            title=f"💻 Code: {short}",
            color=discord.Color.green(),
            footer=f"Language: {lang}",
        )

    # ── /explain ──────────────────────────────────────────────────────────────
    @app_commands.command(name="explain", description="Explain code or a concept clearly")
    @app_commands.describe(text="Code snippet or concept to explain")
    async def explain(self, interaction: discord.Interaction, text: str) -> None:
        system = (
            "You are a patient teacher. Explain things clearly and step by step. "
            "If it's code, walk through what each part does. Use analogies where helpful."
        )
        prompt = f"Explain the following:\n\n{text}"
        await _run(
            interaction, prompt, system,
            title="📖 Explanation",
            color=discord.Color.blurple(),
        )

    # ── /fix ──────────────────────────────────────────────────────────────────
    @app_commands.command(name="fix", description="Debug and fix broken code")
    @app_commands.describe(
        code="The broken code",
        error="Error message or description of the problem (optional)",
    )
    async def fix(
        self,
        interaction: discord.Interaction,
        code: str,
        error: str | None = None,
    ) -> None:
        system = (
            "You are an expert debugger. "
            "Identify the bugs, explain what was wrong, and provide the corrected code "
            "in a properly fenced markdown code block."
        )
        prompt = f"Fix the following code:\n\n```\n{code}\n```"
        if error:
            prompt += f"\n\nError / problem description:\n```\n{error}\n```"
        await _run(
            interaction, prompt, system,
            title="🔧 Code Fix",
            color=discord.Color.green(),
        )

    # ── /story ────────────────────────────────────────────────────────────────
    @app_commands.command(name="story", description="Generate a short story")
    @app_commands.describe(prompt="Story premise, theme, or characters")
    async def story(self, interaction: discord.Interaction, prompt: str) -> None:
        system = (
            "You are a creative storyteller. Write engaging, vivid short stories "
            "(200-300 words) with a clear beginning, middle, and end."
        )
        short = prompt[:50] + ("…" if len(prompt) > 50 else "")
        await _run(
            interaction, prompt, system,
            title=f"📚 Story: {short}",
            color=discord.Color.orange(),
        )

    # ── /poem ─────────────────────────────────────────────────────────────────
    @app_commands.command(name="poem", description="Write a poem about any topic")
    @app_commands.describe(
        topic="The subject or theme",
        style="Poetry style, e.g. haiku, sonnet, free verse (optional)",
    )
    async def poem(
        self,
        interaction: discord.Interaction,
        topic: str,
        style: str | None = None,
    ) -> None:
        system = "You are a talented poet. Write beautiful, evocative poetry."
        style_str = f" in the style of a {style}" if style else ""
        prompt = f"Write a poem{style_str} about: {topic}"
        await _run(
            interaction, prompt, system,
            title=f"🎭 Poem: {topic[:50]}",
            color=discord.Color.from_rgb(200, 160, 230),
        )

    # ── /brainstorm ───────────────────────────────────────────────────────────
    @app_commands.command(name="brainstorm", description="Generate a list of creative ideas on any topic")
    @app_commands.describe(
        topic="What to brainstorm about",
        count="How many ideas to generate (3–20, default 10)",
    )
    async def brainstorm(
        self,
        interaction: discord.Interaction,
        topic: str,
        count: app_commands.Range[int, 3, 20] = 10,
    ) -> None:
        system = (
            "You are a creative brainstorming assistant. "
            "Generate diverse, original, and actionable ideas."
        )
        prompt = f"Generate {count} creative ideas for: {topic}\n\nFormat as a numbered list."
        await _run(
            interaction, prompt, system,
            title=f"💡 Brainstorm: {topic[:50]}",
            color=discord.Color.gold(),
        )

    # ── /quiz ─────────────────────────────────────────────────────────────────
    @app_commands.command(name="quiz", description="Generate a multiple-choice quiz on any topic")
    @app_commands.describe(topic="Quiz subject", difficulty="Difficulty level")
    @app_commands.choices(difficulty=DIFFICULTY_CHOICES)
    async def quiz(
        self,
        interaction: discord.Interaction,
        topic: str,
        difficulty: app_commands.Choice[str] | None = None,
    ) -> None:
        diff = difficulty.value if difficulty else "medium"
        system = "You are a quiz master. Create accurate, engaging quiz questions."
        prompt = (
            f"Create a {diff}-difficulty quiz about '{topic}' with 5 multiple-choice questions. "
            "Format each question with A/B/C/D options, then show the answer key at the end."
        )
        await _run(
            interaction, prompt, system,
            title=f"🎯 Quiz: {topic}",
            color=discord.Color.gold(),
            footer=f"Difficulty: {diff.capitalize()}",
        )

    # ── /recipe ───────────────────────────────────────────────────────────────
    @app_commands.command(name="recipe", description="Get a recipe from a list of ingredients")
    @app_commands.describe(ingredients="Comma-separated list of ingredients you have")
    async def recipe(self, interaction: discord.Interaction, ingredients: str) -> None:
        system = "You are a creative and practical chef. Suggest delicious recipes with clear steps."
        prompt = (
            f"Suggest a recipe using some or all of these ingredients: {ingredients}\n\n"
            "Include: dish name, estimated time, full ingredients list, and step-by-step instructions."
        )
        await _run(
            interaction, prompt, system,
            title="🍳 Recipe Suggestion",
            color=discord.Color.from_rgb(255, 165, 0),
        )

    # ── /analyze ──────────────────────────────────────────────────────────────
    @app_commands.command(name="analyze", description="Analyze the tone and sentiment of a text")
    @app_commands.describe(text="The text to analyze")
    async def analyze(self, interaction: discord.Interaction, text: str) -> None:
        system = "You are an expert in linguistics and text analysis."
        prompt = (
            "Analyze the following text and provide:\n"
            "1. **Sentiment** (positive / negative / neutral with rough percentage)\n"
            "2. **Tone** (e.g. formal, casual, aggressive, friendly, sarcastic)\n"
            "3. **Key themes** or topics\n"
            "4. **Writing style** observations\n\n"
            f"Text:\n{text}"
        )
        await _run(
            interaction, prompt, system,
            title="🔍 Text Analysis",
            color=discord.Color.teal(),
        )

    # ── /debate ───────────────────────────────────────────────────────────────
    @app_commands.command(name="debate", description="See strong arguments for both sides of a topic")
    @app_commands.describe(topic="The statement or topic to debate")
    async def debate(self, interaction: discord.Interaction, topic: str) -> None:
        system = "You are an objective analyst who presents balanced, well-reasoned perspectives."
        prompt = (
            f"Present a balanced debate on: '{topic}'\n\n"
            "Give 3 strong arguments **FOR** and 3 strong arguments **AGAINST**. "
            "End with a brief, neutral conclusion."
        )
        short = topic[:50] + ("…" if len(topic) > 50 else "")
        await _run(
            interaction, prompt, system,
            title=f"⚖️ Debate: {short}",
            color=discord.Color.purple(),
        )

    # ── /roast ────────────────────────────────────────────────────────────────
    @app_commands.command(name="roast", description="Get a playful, lighthearted comedy roast")
    @app_commands.describe(target="What or who to roast — keep it fun, not mean!")
    async def roast(self, interaction: discord.Interaction, target: str) -> None:
        system = (
            "You are a comedian doing a late-night TV comedy roast. "
            "Keep it playful, witty, and good-natured — clever jokes, NOT personal attacks."
        )
        prompt = f"Give a funny, lighthearted comedy roast of: {target}"
        short = target[:50] + ("…" if len(target) > 50 else "")
        await _run(
            interaction, prompt, system,
            title=f"🔥 Roast: {short}",
            color=discord.Color.red(),
            footer="All in good fun! 😄",
        )


    # ── /describe-image ───────────────────────────────────────────────────────
    @app_commands.command(
        name="describe-image",
        description="Describe or ask questions about an attached image (requires a vision model in Ollama)",
    )
    @app_commands.describe(
        image="Upload the image",
        question="What to ask about the image (default: full description)",
    )
    async def describe_image(
        self,
        interaction: discord.Interaction,
        image: discord.Attachment,
        question: str | None = None,
    ) -> None:
        if not image.content_type or not image.content_type.startswith("image/"):
            await interaction.response.send_message(
                "Please attach an image file (PNG, JPG, GIF, WebP…)", ephemeral=True
            )
            return

        await interaction.response.defer(thinking=True)
        prompt = question or "Describe this image in detail. Note objects, people, text, colors, and overall context."
        try:
            response = await get_client().generate_with_image_url(prompt, image.url)
            title = question[:60] + ("…" if question and len(question) > 60 else "") if question else "Image Description"
            embed = _make_embed(f"🖼️ {title}", response, discord.Color.teal(), footer=f"Vision model: {get_vision_model()}")
            embed.set_image(url=image.url)
            await interaction.followup.send(embed=embed)
        except OllamaError as exc:
            await interaction.followup.send(
                f"⚠️ Ollama error: {exc}\n"
                f"Make sure you have a vision model available (`{get_vision_model()}`).",
                ephemeral=True,
            )
        except Exception as exc:
            await interaction.followup.send(f"❌ Unexpected error: {exc}", ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AICommands(bot))
