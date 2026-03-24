"""cogs/admin.py — Administration and information commands."""

from __future__ import annotations

import platform
import time

import discord
from discord import app_commands
from discord.ext import commands

import settings
from utils.ollama_client import OllamaError
from utils.ai_client import get_client


# ─── help pages ───────────────────────────────────────────────────────────────

def _page_overview() -> discord.Embed:
    provider_label = "☁️ OpenRouter" if settings.PROVIDER == "openrouter" else "🦙 Ollama"
    description = (
        "Soporta **[Ollama](https://ollama.ai)** (local, privado) y "
        "**[OpenRouter](https://openrouter.ai)** (cloud, 300+ modelos).\n"
        "Cambiá de proveedor en vivo con `/setprovider` sin reiniciar el bot.\n\n"
        "Seleccioná una categoría en el menú de abajo para ver cada comando en detalle."
    )
    e = discord.Embed(
        title="📚 Discord AI Bot — Referencia de Comandos",
        description=description,
        color=discord.Color.blurple(),
    )
    e.add_field(
        name="🤖 AI — One-shot (15)",
        value=(
            "`/ask` `/explain` `/summarize` `/analyze`\n"
            "`/translate` `/debate` `/code` `/fix`\n"
            "`/story` `/poem` `/brainstorm` `/quiz`\n"
            "`/recipe` `/roast` `/describe-image`"
        ),
        inline=True,
    )
    e.add_field(
        name="💬 Chat & Memoria (5)",
        value="`/chat` `/clear` `/history`\n`/system` `/persona`",
        inline=True,
    )
    e.add_field(name="\u200b", value="\u200b", inline=True)
    e.add_field(
        name="📊 Encuestas (2)",
        value="`/poll` `/vote`",
        inline=True,
    )
    e.add_field(
        name="⚙️ Admin & Info (8)",
        value="`/ping` `/info` `/model` `/models`\n`/setmodel` `/provider` `/setprovider` `/help`",
        inline=True,
    )
    e.set_footer(
        text=f"Modelo activo: {settings.DEFAULT_MODEL}  ·  Proveedor: {provider_label}  ·  Usá el menú ↓"
    )
    return e


def _page_ai() -> discord.Embed:
    e = discord.Embed(
        title="🤖 Comandos AI — One-Shot",
        description=(
            "Cada comando es independiente. **No se guarda historial** entre llamadas.\n"
            "Para conversaciones con contexto usá `/chat`."
        ),
        color=discord.Color.blurple(),
    )
    e.add_field(
        name="📝 Texto & Conocimiento",
        value=(
            "**`/ask`** `<prompt>`\n"
            "El comando de uso general. Hacé cualquier pregunta y recibís una respuesta directa.\n\n"

            "**`/explain`** `<texto>`\n"
            "Desglose paso a paso de código, matemática o cualquier concepto. Usa analogías cuando ayuda.\n\n"

            "**`/summarize`** `<texto>`\n"
            "Condensa cualquier texto en un resumen conciso con puntos clave.\n\n"

            "**`/analyze`** `<texto>`\n"
            "Análisis completo: sentimiento (% positivo/negativo/neutral) · tono · temas clave · estilo de escritura.\n\n"

            "**`/translate`** `<texto>` `<idioma>`\n"
            "Traduce preservando tono y significado.\n"
            "Idiomas: EN · ES · FR · DE · IT · PT · JA · ZH · KO · AR · RU · NL\n\n"

            "**`/debate`** `<tema>`\n"
            "Presenta 3 argumentos **A FAVOR** y 3 **EN CONTRA** de cualquier afirmación, con una conclusión neutral."
        ),
        inline=False,
    )
    e.add_field(
        name="💻 Programación",
        value=(
            "**`/code`** `<descripción>` `[lenguaje]`\n"
            "Genera código limpio y comentado a partir de una descripción en lenguaje natural.\n"
            "El lenguaje es opcional — si no lo especificás, la IA elige el más adecuado.\n"
            "*Soporta: Python · JS · TS · Rust · Go · Java · C++ · C# · Bash · SQL*\n\n"

            "**`/fix`** `<código>` `[error]`\n"
            "Identifica bugs, explica qué estaba mal y devuelve el código corregido.\n"
            "Pegá el mensaje de error en el campo `error` para un diagnóstico más preciso."
        ),
        inline=False,
    )
    e.add_field(
        name="🎨 Creativo & Entretenimiento",
        value=(
            "**`/story`** `<prompt>`\n"
            "Historia corta (~200–300 palabras) con inicio, desarrollo y final.\n\n"

            "**`/poem`** `<tema>` `[estilo]`\n"
            "Poema sobre cualquier tema. Especificá el estilo: *haiku, soneto, limerick…* o dejalo vacío para verso libre.\n\n"

            "**`/brainstorm`** `<tema>` `[cantidad]`\n"
            "Genera entre 3 y 20 ideas creativas y accionables. Por defecto: 10.\n\n"

            "**`/quiz`** `<tema>` `[dificultad]`\n"
            "5 preguntas de opción múltiple (A/B/C/D) con clave de respuestas al final.\n"
            "Dificultad: **Fácil** · **Medio** · **Difícil** (default: Medio)\n\n"

            "**`/recipe`** `<ingredientes>`\n"
            "Describí lo que tenés en la heladera y recibís una receta completa con pasos.\n\n"

            "**`/roast`** `<objetivo>`\n"
            "Roast cómico y de buen gusto. Estilo late-night TV, no ataques personales."
        ),
        inline=False,
    )
    e.add_field(
        name="🖼️ Visión",
        value=(
            "**`/describe-image`** `<imagen>` `[pregunta]`\n"
            "Adjuntá una imagen (PNG · JPG · WebP) y la IA la describe en detalle.\n"
            "Con `pregunta` podés hacer algo específico: *¿qué dice el texto en la imagen?*\n\n"
            "⚠️ **Requiere un modelo de visión instalado.**\n"
            "Default: `llava` → instalarlo con `ollama pull llava`\n"
            "Alternativas: `llama3.2-vision` · `moondream` · `bakllava`\n"
            "Cambiarlo en `.env`: `VISION_MODEL=llava`"
        ),
        inline=False,
    )
    e.set_footer(text="← Volvé al menú para explorar otras categorías")
    return e


def _page_chat() -> discord.Embed:
    e = discord.Embed(
        title="💬 Chat & Memoria",
        description=(
            "La IA **recuerda lo que le dijiste** dentro de una sesión. "
            "El historial se guarda en disco y sobrevive reinicios del bot "
            f"(máximo `{settings.MAX_HISTORY}` mensajes por usuario)."
        ),
        color=discord.Color.green(),
    )
    e.add_field(
        name="Comandos",
        value=(
            "**`/chat`** `<mensaje>`\n"
            "Inicia o continúa una conversación. Cada mensaje que mandás se agrega al contexto "
            "y la IA lo tiene en cuenta al responder.\n\n"

            "**`/clear`**\n"
            "Borra todo tu historial. En el próximo `/chat` la IA empieza de cero.\n\n"

            "**`/history`** `[últimos]`\n"
            "Muestra tus últimos N mensajes (1–20, default 6). Solo vos lo podés ver (efímero).\n\n"

            "**`/system`** `[prompt]`\n"
            "Define una instrucción personalizada que modifica cómo la IA te responde.\n"
            "Dejalo vacío para resetear al default *(útil, conciso, responde en tu idioma)*.\n"
            "→ Ejemplo: `/system Sos un senior dev de Go que revisa mi código con criterio estricto.`\n\n"

            "**`/persona`** `<nombre>`\n"
            "Aplica una personalidad preset y **reinicia** tu historial.\n"
            "Opciones disponibles:\n"
            "🏴‍☠️ Pirata · 🎭 Shakespeare · 🔬 Científico · 👨‍🍳 Chef\n"
            "📚 Maestro · 😂 Comediante · 🕵️ Detective · 🤔 Filósofo\n"
            "🔄 Resetear al default"
        ),
        inline=False,
    )
    e.set_footer(text="← Volvé al menú para explorar otras categorías")
    return e


def _page_polls() -> discord.Embed:
    e = discord.Embed(
        title="📊 Encuestas",
        description="Creá encuestas con botones de votación en tiempo real. La IA puede generar las opciones automáticamente.",
        color=discord.Color.gold(),
    )
    e.add_field(
        name="Crear una encuesta",
        value=(
            "**`/poll`** `<pregunta>` `[opcion_a]` `[opcion_b]` `[opcion_c]` `[opcion_d]`\n\n"
            "Crea una encuesta en el canal con 4 botones de votación (A B C D) y barras de progreso en vivo.\n\n"
            "**Modos:**\n"
            "• Dejás todas las opciones en blanco → **la IA genera 4 opciones** relevantes automáticamente.\n"
            "• Ponés al menos 2 opciones → **se usan las tuyas** (se completa a 4 si hace falta).\n\n"
            "Cada usuario puede votar una sola vez. Hacer click en otra opción **cambia** el voto.\n"
            "El **ID de 6 caracteres** de la encuesta aparece en el footer (ej: `a3f9b2`)."
        ),
        inline=False,
    )
    e.add_field(
        name="Votar y Cerrar",
        value=(
            "**Botones de votación** (A · B · C · D)\n"
            "Hacé click directamente en el mensaje de la encuesta. Las barras se actualizan en tiempo real para todos.\n\n"

            "**`/vote`** `<poll_id>` `<opción>`\n"
            "Alternativa de texto para cuando los botones no están disponibles.\n"
            "→ Ejemplo: `/vote a3f9b2 B`\n\n"

            "**Botón Close Poll** *(solo el creador)*\n"
            "Bloquea la encuesta, deshabilita todos los botones y muestra los resultados finales.\n"
            "Solo quien la creó puede cerrarla."
        ),
        inline=False,
    )
    e.set_footer(text="← Volvé al menú para explorar otras categorías")
    return e


def _page_admin() -> discord.Embed:
    e = discord.Embed(
        title="⚙️ Admin & Info",
        description="Comandos de información del bot, gestión de modelos y cambio de proveedor de IA.",
        color=discord.Color.teal(),
    )
    e.add_field(
        name="Información",
        value=(
            "**`/ping`**\n"
            "Latencia del WebSocket en milisegundos.\n"
            "🟢 < 100 ms · 🟡 < 250 ms · 🔴 ≥ 250 ms\n\n"

            "**`/info`**\n"
            "Muestra: modelo activo, proveedor, URL de Ollama, uptime, versión de Python, discord.py y cantidad de servidores.\n\n"

            "**`/help`**\n"
            "Este menú de ayuda interactivo."
        ),
        inline=False,
    )
    e.add_field(
        name="Gestión de Modelos",
        value=(
            "**`/model`**\n"
            "Muestra el modelo activo que usan todos los comandos.\n\n"

            "**`/models`**\n"
            "Lista los modelos disponibles en el proveedor activo.\n"
            "• **Ollama:** modelos instalados localmente (marcado con ✅ el activo)\n"
            "• **OpenRouter:** todos los modelos disponibles en la API\n\n"

            "**`/setmodel`** `<nombre_del_modelo>` *(requiere Administrador)*\n"
            "Cambia el modelo activo para todos los usuarios de forma inmediata.\n"
            "→ Ollama: `llama3.2` · `mistral` · `phi4` · `gemma3` · `deepseek-r1`\n"
            "→ OpenRouter: `openai/gpt-4o-mini` · `anthropic/claude-3.5-sonnet` · `google/gemini-flash-1.5`"
        ),
        inline=False,
    )
    e.add_field(
        name="Gestión de Proveedor",
        value=(
            "**`/provider`**\n"
            "Muestra el proveedor de IA activo (Ollama o OpenRouter), el modelo en uso y estado de la API key.\n\n"

            "**`/setprovider`** `<proveedor>` *(requiere Administrador)*\n"
            "Cambia el proveedor de IA en vivo, sin reiniciar el bot.\n"
            "• `🦙 Ollama` — inferencia local y privada, sin internet\n"
            "• `☁️ OpenRouter` — cloud, 300+ modelos (requiere `OPENROUTER_API_KEY` en `.env`)\n"
            "Al cambiar, el modelo activo se sincroniza automáticamente."
        ),
        inline=False,
    )
    e.set_footer(text="← Volvé al menú para explorar otras categorías")
    return e


_PAGES = {
    "overview": _page_overview,
    "ai":       _page_ai,
    "chat":     _page_chat,
    "polls":    _page_polls,
    "admin":    _page_admin,
}


# ─── interactive view ─────────────────────────────────────────────────────────

class HelpSelect(discord.ui.Select):
    def __init__(self) -> None:
        super().__init__(
            placeholder="Seleccioná una categoría para ver detalles…",
            min_values=1,
            max_values=1,
            options=[
                discord.SelectOption(
                    label="Vista general",
                    value="overview",
                    emoji="📚",
                    description="Listado completo de todos los comandos",
                ),
                discord.SelectOption(
                    label="AI Commands — One-Shot",
                    value="ai",
                    emoji="🤖",
                    description="15 comandos de IA sin historial",
                ),
                discord.SelectOption(
                    label="Chat & Memoria",
                    value="chat",
                    emoji="💬",
                    description="Conversaciones con contexto persistente",
                ),
                discord.SelectOption(
                    label="Encuestas",
                    value="polls",
                    emoji="📊",
                    description="Crear y votar encuestas con IA",
                ),
                discord.SelectOption(
                    label="Admin & Info",
                    value="admin",
                    emoji="⚙️",
                    description="Info del bot y gestión de modelos",
                ),
            ],
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        embed = _PAGES[self.values[0]]()
        await interaction.response.edit_message(embed=embed, view=self.view)


class HelpView(discord.ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=300)  # 5 minutes
        self.add_item(HelpSelect())


class Admin(commands.Cog):
    """Administrative and informational commands."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._start_time = time.time()

    # ── /ping ─────────────────────────────────────────────────────────────────
    @app_commands.command(name="ping", description="Check the bot's response latency")
    async def ping(self, interaction: discord.Interaction) -> None:
        ms = round(self.bot.latency * 1000)
        color = (
            discord.Color.green() if ms < 100
            else discord.Color.yellow() if ms < 250
            else discord.Color.red()
        )
        embed = discord.Embed(
            title="🏓 Pong!",
            description=f"**WebSocket latency:** {ms} ms",
            color=color,
        )
        await interaction.response.send_message(embed=embed)

    # ── /info ─────────────────────────────────────────────────────────────────
    @app_commands.command(name="info", description="Show information about the bot")
    async def info(self, interaction: discord.Interaction) -> None:
        uptime_s = int(time.time() - self._start_time)
        h, rem = divmod(uptime_s, 3600)
        m, s = divmod(rem, 60)
        uptime_str = f"{h}h {m}m {s}s"

        embed = discord.Embed(
            title="🤖 Discord Ollama Bot",
            description=(
                "A Discord bot powered by [Ollama](https://ollama.ai) for "
                "100% local AI inference — no cloud APIs, full privacy."
            ),
            color=discord.Color.blurple(),
        )
        embed.add_field(name="Active Model", value=f"`{settings.DEFAULT_MODEL}`", inline=True)
        embed.add_field(name="Ollama URL", value=f"`{settings.OLLAMA_BASE_URL}`", inline=True)
        embed.add_field(name="Uptime", value=uptime_str, inline=True)
        embed.add_field(name="Python", value=platform.python_version(), inline=True)
        embed.add_field(name="discord.py", value=discord.__version__, inline=True)
        embed.add_field(name="Servers", value=str(len(self.bot.guilds)), inline=True)
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        embed.set_footer(text="Use /help to see all available commands")
        await interaction.response.send_message(embed=embed)

    # ── /models ───────────────────────────────────────────────────────────────
    @app_commands.command(name="models", description="List all models available in Ollama")
    async def models(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(thinking=True)
        try:
            model_list = await get_client().list_models()
        except OllamaError as exc:
            await interaction.followup.send(f"⚠️ {exc}", ephemeral=True)
            return

        if not model_list:
            await interaction.followup.send(
                "No models found locally.\n"
                "Pull one with: `ollama pull llama3.2`",
                ephemeral=True,
            )
            return

        active = settings.DEFAULT_MODEL
        lines = [
            ("✅" if m == active else "⚪") + f" `{m}`" + (" ← active" if m == active else "")
            for m in model_list
        ]
        embed = discord.Embed(
            title="🦙 Available Ollama Models",
            description="\n".join(lines),
            color=discord.Color.green(),
        )
        embed.set_footer(text="Use /setmodel <name> to change the active model (admin only)")
        await interaction.followup.send(embed=embed)

    # ── /model ────────────────────────────────────────────────────────────────
    @app_commands.command(name="model", description="Show the currently active Ollama model")
    async def model(self, interaction: discord.Interaction) -> None:
        embed = discord.Embed(
            title="🧠 Active Model",
            description=f"`{settings.DEFAULT_MODEL}`",
            color=discord.Color.green(),
        )
        embed.set_footer(text=f"Ollama: {settings.OLLAMA_BASE_URL}  ·  Use /models to see all")
        await interaction.response.send_message(embed=embed)

    # ── /setmodel ─────────────────────────────────────────────────────────────
    @app_commands.command(
        name="setmodel",
        description="Change the active Ollama model for everyone [Admin only]",
    )
    @app_commands.describe(model_name="Model name, e.g. llama3.2, mistral, phi4, gemma3")
    @app_commands.default_permissions(administrator=True)
    async def setmodel(self, interaction: discord.Interaction, model_name: str) -> None:
        await interaction.response.defer(thinking=True, ephemeral=True)

        # Verify the model exists (gracefully skip if Ollama is unreachable)
        try:
            available = await get_client().list_models()
            if available and model_name not in available:
                names = "\n".join(f"• `{m}`" for m in available)
                await interaction.followup.send(
                    f"⚠️ Model `{model_name}` not found locally.\n\n**Available models:**\n{names}",
                    ephemeral=True,
                )
                return
        except OllamaError:
            pass  # Can't verify — allow the change anyway

        old_model = settings.DEFAULT_MODEL
        settings.DEFAULT_MODEL = model_name
        await interaction.followup.send(
            f"✅ Active model changed: `{old_model}` → `{model_name}`\n"
            "All subsequent commands will use the new model.",
            ephemeral=True,
        )

    # ── /provider ─────────────────────────────────────────────────────────────
    @app_commands.command(name="provider", description="Muestra el proveedor de IA activo (Ollama o OpenRouter)")
    async def provider(self, interaction: discord.Interaction) -> None:
        is_or = settings.PROVIDER == "openrouter"
        embed = discord.Embed(
            title="🔌 Proveedor Activo",
            color=discord.Color.orange() if is_or else discord.Color.green(),
        )
        if is_or:
            embed.description = (
                f"**☁️ OpenRouter** (cloud)\n"
                f"Modelo: `{settings.DEFAULT_MODEL}`\n"
                f"API key: `{'configurada ✅' if settings.OPENROUTER_API_KEY else 'NO configurada ❌'}`"
            )
        else:
            embed.description = (
                f"**🦙 Ollama** (local)\n"
                f"Modelo: `{settings.DEFAULT_MODEL}`\n"
                f"URL: `{settings.OLLAMA_BASE_URL}`"
            )
        embed.set_footer(text="Usá /setprovider para cambiar (solo admins)")
        await interaction.response.send_message(embed=embed)

    # ── /setprovider ──────────────────────────────────────────────────────────
    @app_commands.command(
        name="setprovider",
        description="Cambia el proveedor de IA entre Ollama y OpenRouter [Solo Admin]",
    )
    @app_commands.describe(provider="Proveedor a activar")
    @app_commands.choices(provider=[
        app_commands.Choice(name="🦙 Ollama  (local, privado)", value="ollama"),
        app_commands.Choice(name="☁️ OpenRouter  (cloud, muchos modelos)", value="openrouter"),
    ])
    @app_commands.default_permissions(administrator=True)
    async def setprovider(
        self,
        interaction: discord.Interaction,
        provider: app_commands.Choice[str],
    ) -> None:
        old = settings.PROVIDER
        settings.PROVIDER = provider.value

        if provider.value == "openrouter":
            if not settings.OPENROUTER_API_KEY:
                settings.PROVIDER = old  # revert
                await interaction.response.send_message(
                    "❌ `OPENROUTER_API_KEY` no está configurada en el `.env`.\n"
                    "Agregala y reiniciá el bot.",
                    ephemeral=True,
                )
                return
            settings.DEFAULT_MODEL = settings.OPENROUTER_DEFAULT_MODEL
        else:
            import os
            settings.DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "llama3.2")

        embed = discord.Embed(
            title="🔌 Proveedor Cambiado",
            description=(
                f"`{old}` → **`{provider.value}`**\n"
                f"Modelo activo: `{settings.DEFAULT_MODEL}`\n\n"
                f"Todos los comandos ya usan el nuevo proveedor."
            ),
            color=discord.Color.orange() if provider.value == "openrouter" else discord.Color.green(),
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # ── /help ─────────────────────────────────────────────────────────────────
    @app_commands.command(name="help", description="Muestra todos los comandos disponibles con detalles")
    async def help(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(
            embed=_page_overview(), view=HelpView(), ephemeral=True
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Admin(bot))
