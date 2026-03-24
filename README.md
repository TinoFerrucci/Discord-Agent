# 🤖 Discord AI Bot

A feature-rich Discord bot that connects to **[Ollama](https://ollama.com)** (local, private) or **[OpenRouter](https://openrouter.ai)** (cloud, 300+ models) and exposes 30 slash commands — from code generation and translation to live polls and image analysis.

> **100% local mode available** — run entirely on your machine with Ollama. No data leaves your server.
> **Cloud mode available** — switch to OpenRouter at runtime with `/setprovider` for access to GPT-4o, Claude, Gemini, and 300+ more models.

---

## ✨ Features

- **30 slash commands** organized into 4 categories
- **Dual provider support** — switch between Ollama and OpenRouter at runtime with `/setprovider`
- **Conversation memory** — per-user chat history saved to disk, survives bot restarts
- **Vision** — describe and ask questions about images (requires a multimodal model)
- **Live polls** — AI-generated options, button voting, real-time progress bars
- **Personas** — 8 preset personalities (Pirate, Shakespeare, Chef, Detective…)
- **Admin tools** — change model/provider on-the-fly without restarting
- **Beautiful embeds** — every response uses Discord embeds with colors and footers

---

## 📋 Commands

### 🤖 AI — One-Shot *(no memory)*

| Command | Description |
|---------|-------------|
| `/ask <prompt>` | Ask anything — general-purpose Q&A |
| `/explain <text>` | Step-by-step explanation of code or concepts |
| `/summarize <text>` | Bullet-point summary of any text |
| `/analyze <text>` | Sentiment %, tone, key themes and writing style |
| `/translate <text> <language>` | Translate to 12 languages |
| `/debate <topic>` | 3 arguments FOR + 3 AGAINST + neutral conclusion |
| `/code <description> [language]` | Generate clean, commented code |
| `/fix <code> [error]` | Debug and fix broken code |
| `/story <prompt>` | Short story (~200–300 words) |
| `/poem <topic> [style]` | Poem in any style (haiku, sonnet, limerick…) |
| `/brainstorm <topic> [count]` | 3–20 creative ideas |
| `/quiz <topic> [difficulty]` | 5 multiple-choice questions with answer key |
| `/recipe <ingredients>` | Recipe from what's in your fridge |
| `/roast <target>` | Playful comedy roast |
| `/describe-image <image> [question]` | Analyze an image (requires vision model) |

### 💬 Chat & Memory

| Command | Description |
|---------|-------------|
| `/chat <message>` | Conversation with persistent context |
| `/clear` | Wipe your conversation history |
| `/history [last]` | View your recent messages |
| `/system [prompt]` | Set a custom system prompt |
| `/persona <name>` | Apply a preset personality to the AI |

### 📊 Polls

| Command | Description |
|---------|-------------|
| `/poll <question> [options]` | Create a poll — AI generates options if you leave them blank |
| `/vote <poll_id> <option>` | Vote on a poll by its ID (text alternative to buttons) |

### ⚙️ Admin & Info

| Command | Description |
|---------|-------------|
| `/ping` | WebSocket latency |
| `/info` | Bot stats (model, uptime, servers…) |
| `/model` | Show active model |
| `/models` | List all available models |
| `/setmodel <name>` | Change active model *(admin)* |
| `/provider` | Show active AI provider |
| `/setprovider <provider>` | Switch between Ollama and OpenRouter *(admin)* |
| `/help` | Interactive help menu with dropdown |

---

## 🛠️ Prerequisites

| Requirement | Version |
|-------------|---------|
| Python | ≥ 3.12 |
| [uv](https://docs.astral.sh/uv/) | latest |
| [Ollama](https://ollama.com/download) | latest *(for local mode)* |
| Discord Bot Token | — |

---

## 🚀 Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/your-username/discord-agent.git
cd discord-agent
```

### 2. Install dependencies

```bash
uv sync
```

### 3. Create your bot on Discord

1. Go to [discord.com/developers/applications](https://discord.com/developers/applications) → **New Application**
2. **Bot** tab → **Add Bot** → **Reset Token** → copy it
3. **Bot** tab → enable **Message Content Intent** under *Privileged Gateway Intents*
4. **OAuth2 → URL Generator** → check both `bot` **and** `applications.commands`
5. Bot Permissions → `Send Messages` + `Embed Links` + `Read Messages/View Channels`
6. Copy the generated URL, open it in your browser, and invite the bot to your server

### 4. Configure environment

```bash
cp .env.example .env
```

Edit `.env` — the minimum required:

```env
DISCORD_TOKEN=your_token_here
GUILD_ID=your_server_id_here   # right-click server → Copy Server ID
```

> **How to get your Server ID:** Discord Settings → Advanced → enable **Developer Mode**, then right-click your server icon → **Copy Server ID**.

### 5. Install and start Ollama *(local mode only)*

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh   # Linux/macOS
# or download from https://ollama.com/download  # Windows

# Start the server
ollama serve

# Pull a model (in a separate terminal)
ollama pull llama3.2          # text model  (~2 GB)
ollama pull llava             # vision model (~4 GB) — needed for /describe-image
```

### 6. Run the bot

```bash
uv run python main.py
```

You should see something like this (varies by provider):

```
Starting Discord AI Bot…
  ✓ Loaded cogs.ai_commands
  ✓ Loaded cogs.chat
  ✓ Loaded cogs.admin
  ✓ Loaded cogs.polls
  ✓ Synced 30 command(s) to guild 123456789012345678 (instant)
  ✓ Cleared global commands (no more duplicates)
────────────────────────────────────────────
  Bot ready  :  YourBot#1234  (ID 123456789)
  Provider   :  ollama  (or openrouter)
  Model      :  llama3.2  (or openai/gpt-4o-mini)
  Ollama     :  http://localhost:11434
  Servers    :  1
────────────────────────────────────────────
```

Type `/help` in Discord and you should see the interactive help menu.

---

## ☁️ Using OpenRouter (Cloud Models)

OpenRouter gives you access to 300+ models — GPT-4o, Claude 3.5 Sonnet, Gemini, Mistral, and more — with a single API key.

### Setup

1. Create a free account and get your key at [openrouter.ai/keys](https://openrouter.ai/keys)
2. Add to your `.env`:

```env
OPENROUTER_API_KEY=sk-or-v1-xxxxxxxxxxxx
PROVIDER=openrouter
OPENROUTER_DEFAULT_MODEL=openai/gpt-4o-mini
```

3. Restart the bot. All commands now route through OpenRouter.

### Switch providers at runtime *(no restart needed)*

```
/setprovider  →  ☁️ OpenRouter (cloud, muchos modelos)
/setprovider  →  🦙 Ollama (local, privado)
```

### Recommended OpenRouter models

| Use case | Model |
|----------|-------|
| Best quality/price | `openai/gpt-4o-mini` |
| Best overall | `openai/gpt-4o` |
| Best for coding | `anthropic/claude-3.5-sonnet` |
| Fast & long context | `google/gemini-flash-1.5` |
| Open-source powerhouse | `meta-llama/llama-3.1-70b-instruct` |
| Vision | `openai/gpt-4o` |

---

## ⚙️ Configuration Reference

All settings live in `.env` (copy from `.env.example`). They can also be overridden in `settings.py`.

| Variable | Default | Description |
|----------|---------|-------------|
| `DISCORD_TOKEN` | *(required)* | Bot token from Discord Developer Portal |
| `GUILD_ID` | `""` | Server ID for instant command sync. Leave empty for global sync. |
| `PROVIDER` | `ollama` | Active AI backend: `ollama` or `openrouter` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server address |
| `DEFAULT_MODEL` | `llama3.2` | Active model for Ollama (text) |
| `REQUEST_TIMEOUT` | `120` | Ollama request timeout in seconds |
| `VISION_MODEL` | `llava` | Ollama model for `/describe-image` |
| `OPENROUTER_API_KEY` | `""` | OpenRouter API key |
| `OPENROUTER_DEFAULT_MODEL` | `openai/gpt-4o-mini` | Default OpenRouter model |
| `OPENROUTER_VISION_MODEL` | `openai/gpt-4o` | OpenRouter model for `/describe-image` |
| `OPENROUTER_SITE_URL` | `""` | Your site URL (shown on OR rankings) |
| `OPENROUTER_SITE_TITLE` | `Discord AI Bot` | Your site title (shown on OR rankings) |

### Runtime configuration (no restart needed)

| Command | What it changes |
|---------|-----------------|
| `/setprovider <provider>` | Switch between Ollama and OpenRouter — model syncs automatically |
| `/setmodel <name>` | Change the active model for all users |
| `/provider` | View the currently active provider, model, and API key status |

---

## 📁 Project Structure

```
discord-agent/
├── main.py                  # Entry point
├── bot.py                   # Bot class, cog loading, command sync
├── settings.py              # All configuration (reads from .env)
├── .env.example             # Environment variable template
│
├── cogs/
│   ├── ai_commands.py       # 15 one-shot AI commands
│   ├── chat.py              # 5 conversation + memory commands
│   ├── polls.py             # /poll and /vote with button UI
│   └── admin.py             # Info, model/provider management, /help
│
├── utils/
│   ├── ai_client.py         # Factory: returns the active backend
│   ├── ollama_client.py     # Async HTTP client for Ollama REST API
│   └── openrouter_client.py # Async client for OpenRouter (OpenAI-compat.)
│
└── data/
    └── history.json         # Per-user conversation history (auto-created)
```

### How provider switching works

```
Any slash command
       │
       ▼
  get_client()  ←── reads settings.PROVIDER at call time
       │
       ├── "ollama"      →  OllamaClient      (HTTP → localhost:11434)
       └── "openrouter"  →  OpenRouterClient  (HTTPS → openrouter.ai)
```

Both clients implement the same interface (`generate`, `chat`, `generate_with_image_url`, `list_models`), so **all 30 commands work identically** regardless of provider.

### Long response handling

Responses are split into multiple Discord embeds automatically — no truncation. Each chunk is ≤ `MAX_RESPONSE_LENGTH` characters (default: `3900`, just under Discord's embed limit of `4096`). Continuation embeds are labeled `*(cont.)*` in the title.

---

## 🧩 Adding New Commands

1. Choose the right cog:
   - One-shot AI? → `cogs/ai_commands.py`
   - Needs conversation memory? → `cogs/chat.py`
   - Poll / interactive UI? → `cogs/polls.py`
   - Info / admin? → `cogs/admin.py`

2. Add an `app_commands.command` method to the cog class.

3. Use `get_client()` to call the AI:

```python
from utils.ai_client import get_client
from utils.ollama_client import OllamaError

@app_commands.command(name="mycommand", description="Does something cool")
async def mycommand(self, interaction: discord.Interaction, prompt: str) -> None:
    await interaction.response.defer(thinking=True)
    try:
        response = await get_client().generate(prompt=prompt)
        await interaction.followup.send(response)
    except OllamaError as exc:
        await interaction.followup.send(f"⚠️ {exc}", ephemeral=True)
```

4. Update the `/help` command in `cogs/admin.py` to include your new command.

---

## 🗂️ Conversation History

- Stored per user in `data/history.json`
- Survives bot restarts
- Max `MAX_HISTORY` messages per user (default: 20, configurable in `settings.py`)
- Users manage their own history with `/clear`, `/history`, `/system`, `/persona`
- For production use, consider migrating to SQLite with `aiosqlite`

---

## 🔒 Security Notes

- **Never commit your `.env` file** — it's in `.gitignore` by default
- The bot token gives full control over the bot; treat it like a password
- `/setmodel` and `/setprovider` require **Administrator** permission in the Discord server
- Local Ollama mode: no data ever leaves your machine
- OpenRouter mode: messages are sent to third-party servers per their [privacy policy](https://openrouter.ai/privacy)

---

## 🐛 Troubleshooting

**Commands don't show up in Discord**
- Make sure `GUILD_ID` is set in `.env` — without it, global sync takes up to 1 hour
- Re-invite the bot using a URL that includes both `bot` and `applications.commands` scopes
- Restart the bot and check the console for `✓ Synced N command(s)`

**Commands appear twice**
- This happens when you previously ran without `GUILD_ID` (global sync) and then added it
- The bot automatically clears global commands on startup when `GUILD_ID` is set — just restart

**Ollama connection refused**
- Make sure Ollama is running: `ollama serve`
- Check `OLLAMA_BASE_URL` matches your Ollama address (default: `http://localhost:11434`)

**`/describe-image` fails**
- Ollama: run `ollama pull llava` (or set `VISION_MODEL` to a model you have)
- OpenRouter: make sure `OPENROUTER_VISION_MODEL` is a vision-capable model (e.g. `openai/gpt-4o`)

**OpenRouter returns errors**
- Verify `OPENROUTER_API_KEY` is set and valid
- Check that the model name in `OPENROUTER_DEFAULT_MODEL` exists at [openrouter.ai/models](https://openrouter.ai/models)
- Check your OpenRouter credit balance

**Responses are slow**
- Increase `REQUEST_TIMEOUT` in `.env`
- Switch to a smaller/faster model with `/setmodel`
- For OpenRouter: some models are slower — try `openai/gpt-4o-mini` or `google/gemini-flash-1.5`

---

## 📦 Dependencies

| Package | Purpose |
|---------|---------|
| `discord.py >= 2.3` | Discord API + slash commands + UI components |
| `aiohttp >= 3.9` | Async HTTP for Ollama REST API |
| `openai >= 1.0` | OpenRouter client (OpenAI-compatible SDK) |
| `python-dotenv >= 1.0` | Load `.env` file into environment |

---

## 📄 License

MIT — see [LICENSE](LICENSE) for details.
