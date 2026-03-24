"""utils/openrouter_client.py — OpenRouter client (OpenAI-compatible API)."""

from __future__ import annotations

import base64

import aiohttp
from openai import AsyncOpenAI, APIError, APIConnectionError, APITimeoutError

import settings
from utils.ollama_client import OllamaError  # shared exception class


class OpenRouterClient:
    """Async client for OpenRouter using the OpenAI-compatible API."""

    BASE_URL = "https://openrouter.ai/api/v1"

    def __init__(self) -> None:
        self._client = AsyncOpenAI(
            base_url=self.BASE_URL,
            api_key=settings.OPENROUTER_API_KEY,
        )
        self._extra_headers = {
            "HTTP-Referer": settings.OPENROUTER_SITE_URL,
            "X-OpenRouter-Title": settings.OPENROUTER_SITE_TITLE,
        }

    # ── public methods ────────────────────────────────────────────────────────

    async def generate(
        self,
        prompt: str,
        model: str | None = None,
        system: str | None = None,
    ) -> str:
        """One-shot generation — builds a chat request internally."""
        messages: list[dict] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        return await self.chat(messages, model=model)

    async def chat(
        self,
        messages: list[dict],
        model: str | None = None,
    ) -> str:
        """Chat completion with message history."""
        if not settings.OPENROUTER_API_KEY:
            raise OllamaError(
                "OpenRouter API key is not set. "
                "Add `OPENROUTER_API_KEY=...` to your .env file."
            )
        try:
            completion = await self._client.chat.completions.create(
                model=model or settings.DEFAULT_MODEL,
                extra_headers=self._extra_headers,
                messages=messages,
            )
            return completion.choices[0].message.content or ""
        except APIConnectionError:
            raise OllamaError("Cannot connect to OpenRouter. Check your internet connection.")
        except APITimeoutError:
            raise OllamaError("OpenRouter request timed out. Try again or pick a faster model.")
        except APIError as exc:
            raise OllamaError(f"OpenRouter API error: {exc.message}") from exc
        except Exception as exc:
            raise OllamaError(f"Unexpected OpenRouter error: {exc}") from exc

    async def generate_with_image_url(
        self,
        prompt: str,
        image_url: str,
        model: str | None = None,
        system: str | None = None,
    ) -> str:
        """Download an image from URL and run a multimodal generation."""
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(image_url, timeout=timeout) as resp:
                    if resp.status != 200:
                        raise OllamaError(f"Could not download image: HTTP {resp.status}")
                    image_data = await resp.read()
                    content_type = resp.content_type or "image/jpeg"
            except aiohttp.ClientConnectorError:
                raise OllamaError("Could not download the attached image.")

        image_b64 = base64.b64encode(image_data).decode("utf-8")
        content: list[dict] = [
            {"type": "text", "text": prompt},
            {
                "type": "image_url",
                "image_url": {"url": f"data:{content_type};base64,{image_b64}"},
            },
        ]
        messages: list[dict] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": content})

        vision_model = model or settings.OPENROUTER_VISION_MODEL or settings.DEFAULT_MODEL
        return await self.chat(messages, model=vision_model)

    async def list_models(self) -> list[str]:
        """Fetch all models available on OpenRouter."""
        if not settings.OPENROUTER_API_KEY:
            raise OllamaError("OPENROUTER_API_KEY is not set.")
        timeout = aiohttp.ClientTimeout(total=15)
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(
                    f"{self.BASE_URL}/models",
                    headers={"Authorization": f"Bearer {settings.OPENROUTER_API_KEY}"},
                    timeout=timeout,
                ) as resp:
                    if resp.status != 200:
                        raise OllamaError(f"OpenRouter API error: HTTP {resp.status}")
                    data = await resp.json()
                    return sorted(m["id"] for m in data.get("data", []))
            except aiohttp.ClientConnectorError:
                raise OllamaError("Cannot connect to OpenRouter.")
