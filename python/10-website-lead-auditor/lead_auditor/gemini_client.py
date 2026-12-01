"""Minimal async Google Gemini REST client (JSON mode) with retry/backoff.

Self-contained on purpose: no SDK, just httpx. Any object with an async
``generate_json(prompt, schema)`` method can stand in for it (see ``fake_llm``).
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import random
import re
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any, Protocol

import httpx

API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEFAULT_MODEL = "gemini-flash-latest"
RETRYABLE_STATUS = {429, 500, 502, 503, 504}

log = logging.getLogger(__name__)


class LLMError(RuntimeError):
    """Raised when the model call fails or returns unusable output."""


class AsyncJSONLLM(Protocol):
    async def generate_json(self, prompt: str, schema: dict[str, Any] | None = None) -> Any: ...


def load_env_file(path: Path = Path(".env")) -> None:
    """Load KEY=VALUE pairs from a .env file without overriding real env vars."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def parse_json_text(text: str) -> Any:
    """Parse model output as JSON, tolerating code fences and stray prose."""
    cleaned = text.strip()
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, re.DOTALL)
    if fence:
        cleaned = fence.group(1)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    candidates = [(cleaned.find(o), o, c) for o, c in (("{", "}"), ("[", "]"))]
    for start, _opener, closer in sorted(c for c in candidates if c[0] != -1):
        end = cleaned.rfind(closer)
        if end > start:
            try:
                return json.loads(cleaned[start : end + 1])
            except json.JSONDecodeError:
                continue
    raise LLMError(f"Model did not return valid JSON: {text[:200]!r}")


def extract_text(payload: dict[str, Any]) -> str:
    try:
        parts = payload["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError(f"Empty or blocked Gemini response: {json.dumps(payload)[:300]}") from exc
    return "".join(part.get("text", "") for part in parts)


class AsyncGeminiClient:
    def __init__(
        self,
        api_key: str,
        model: str = DEFAULT_MODEL,
        *,
        timeout: float = 60.0,
        max_retries: int = 4,
        http: httpx.AsyncClient | None = None,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        if not api_key:
            raise LLMError("GEMINI_API_KEY is empty")
        self.api_key = api_key
        self.model = model
        self.max_retries = max_retries
        self._http = http or httpx.AsyncClient(timeout=timeout)
        self._sleep = sleep

    async def generate_json(self, prompt: str, schema: dict[str, Any] | None = None) -> Any:
        config: dict[str, Any] = {"responseMimeType": "application/json", "temperature": 0.4}
        if schema:
            config["responseSchema"] = schema
        body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": config}
        return parse_json_text(extract_text(await self._post(body)))

    async def _post(self, body: dict[str, Any]) -> dict[str, Any]:
        url = API_URL.format(model=self.model)
        headers = {"x-goog-api-key": self.api_key, "Content-Type": "application/json"}
        last_error = "unknown error"
        for attempt in range(self.max_retries + 1):
            retry_after: float | None = None
            try:
                response = await self._http.post(url, json=body, headers=headers)
            except httpx.TransportError as exc:
                last_error = f"network error: {exc}"
            else:
                if response.status_code < 400:
                    return response.json()
                if response.status_code not in RETRYABLE_STATUS:
                    raise LLMError(f"Gemini API error {response.status_code}: {response.text[:300]}")
                last_error = f"HTTP {response.status_code}"
                retry_after = _retry_after_seconds(response)
            if attempt < self.max_retries:
                delay = retry_after or min(2**attempt + random.random(), 30.0)
                log.warning("Gemini %s, retrying in %.1fs (attempt %d)", last_error, delay, attempt + 1)
                await self._sleep(delay)
        raise LLMError(f"Gemini request failed after {self.max_retries + 1} attempts: {last_error}")

    async def aclose(self) -> None:
        await self._http.aclose()


def _retry_after_seconds(response: httpx.Response) -> float | None:
    value = response.headers.get("retry-after", "")
    return float(value) if value.replace(".", "", 1).isdigit() else None


def client_from_env() -> AsyncGeminiClient | None:
    """Return a configured client, or None when GEMINI_API_KEY is not set."""
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        return None
    model = os.getenv("GEMINI_MODEL", "").strip() or DEFAULT_MODEL
    return AsyncGeminiClient(key, model)
