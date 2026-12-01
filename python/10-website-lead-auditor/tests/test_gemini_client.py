import asyncio
import json

import httpx
import pytest

from lead_auditor.gemini_client import AsyncGeminiClient, LLMError, parse_json_text


async def no_sleep(_: float) -> None:
    return None


def gemini_payload(text: str) -> dict:
    return {"candidates": [{"content": {"parts": [{"text": text}]}}]}


def test_parse_json_handles_fences() -> None:
    assert parse_json_text('```json\n{"opener": "hi"}\n```') == {"opener": "hi"}


def test_retries_on_503_then_succeeds() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(503) if len(calls) == 1 else httpx.Response(200, json=gemini_payload('{"opener": "x"}'))

    async def go():
        http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        client = AsyncGeminiClient("test-key", http=http, sleep=no_sleep)
        result = await client.generate_json("prompt", {"type": "OBJECT"})
        await client.aclose()
        return result

    assert asyncio.run(go()) == {"opener": "x"}
    assert len(calls) == 2 and calls[0].headers["x-goog-api-key"] == "test-key"
    assert json.loads(calls[0].content)["generationConfig"]["responseMimeType"] == "application/json"


def test_non_retryable_error_raises() -> None:
    async def go():
        http = httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(403, text="denied")))
        await AsyncGeminiClient("k", http=http, sleep=no_sleep).generate_json("p")

    with pytest.raises(LLMError, match="403"):
        asyncio.run(go())
