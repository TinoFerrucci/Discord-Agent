"""utils/ollama_client.py — Async HTTP client for the Ollama API."""

from __future__ import annotations

import aiohttp
import settings


class OllamaError(Exception):
    """Raised when an Ollama request fails."""


class OllamaClient:
    """Thin async wrapper around the Ollama REST API."""

    def __init__(self) -> None:
        self.base_url = settings.OLLAMA_BASE_URL

    # ── public methods ────────────────────────────────────────────────────────

    async def generate(
        self,
        prompt: str,
        model: str | None = None,
        system: str | None = None,
    ) -> str:
        """One-shot text generation (no history)."""
        payload: dict = {
            "model": model or settings.DEFAULT_MODEL,
            "prompt": prompt,
            "stream": False,
        }
        if system:
            payload["system"] = system
        data = await self._post("/api/generate", payload)
        return data.get("response", "")

    async def chat(
        self,
        messages: list[dict],
        model: str | None = None,
    ) -> str:
        """Chat completion with message history."""
        payload: dict = {
            "model": model or settings.DEFAULT_MODEL,
            "messages": messages,
            "stream": False,
        }
        data = await self._post("/api/chat", payload)
        return data.get("message", {}).get("content", "")

    async def generate_with_image_url(
        self,
        prompt: str,
        image_url: str,
        model: str | None = None,
        system: str | None = None,
    ) -> str:
        """Download image from URL and run a multimodal generation."""
        import base64
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(image_url, timeout=timeout) as resp:
                    if resp.status != 200:
                        raise OllamaError(f"Could not download image: HTTP {resp.status}")
                    image_data = await resp.read()
            except aiohttp.ClientConnectorError:
                raise OllamaError("Could not download the attached image.")

        image_b64 = base64.b64encode(image_data).decode("utf-8")
        payload: dict = {
            "model": model or settings.VISION_MODEL,
            "prompt": prompt,
            "images": [image_b64],
            "stream": False,
        }
        if system:
            payload["system"] = system
        data = await self._post("/api/generate", payload)
        return data.get("response", "")

    async def list_models(self) -> list[str]:
        """Return names of all locally available models."""
        timeout = aiohttp.ClientTimeout(total=10)
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(
                    f"{self.base_url}/api/tags", timeout=timeout
                ) as resp:
                    if resp.status != 200:
                        raise OllamaError(f"HTTP {resp.status} from Ollama")
                    data = await resp.json()
                    return [m["name"] for m in data.get("models", [])]
            except aiohttp.ClientConnectorError:
                raise OllamaError(self._connection_error())

    # ── internals ─────────────────────────────────────────────────────────────

    async def _post(self, path: str, payload: dict) -> dict:
        timeout = aiohttp.ClientTimeout(total=settings.REQUEST_TIMEOUT)
        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(
                    f"{self.base_url}{path}", json=payload, timeout=timeout
                ) as resp:
                    if resp.status != 200:
                        text = await resp.text()
                        raise OllamaError(f"HTTP {resp.status}: {text[:300]}")
                    return await resp.json()
            except aiohttp.ClientConnectorError:
                raise OllamaError(self._connection_error())
            except aiohttp.ServerTimeoutError:
                raise OllamaError(
                    f"Request timed out after {settings.REQUEST_TIMEOUT}s. "
                    "Try a smaller/faster model or increase `REQUEST_TIMEOUT` in settings.py."
                )

    def _connection_error(self) -> str:
        return (
            f"Cannot connect to Ollama at `{self.base_url}`. "
            "Make sure Ollama is running (`ollama serve`) and reachable."
        )
