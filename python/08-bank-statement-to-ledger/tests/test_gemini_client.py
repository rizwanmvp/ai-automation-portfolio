import json

import httpx
import pytest

from bank_ledger.gemini_client import GeminiClient, LLMError, parse_json_text


def gemini_payload(text: str) -> dict:
    return {"candidates": [{"content": {"parts": [{"text": text}]}}]}


def test_parse_json_handles_fences_and_prose() -> None:
    assert parse_json_text('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json_text('Sure! Here it is: [1, 2] done') == [1, 2]
    with pytest.raises(LLMError):
        parse_json_text("no json here")


def test_retries_on_429_then_succeeds() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if len(calls) < 3:
            return httpx.Response(429, json={"error": "rate limited"})
        return httpx.Response(200, json=gemini_payload('{"ok": true}'))

    client = GeminiClient("test-key", http=httpx.Client(transport=httpx.MockTransport(handler)), sleep=lambda _: None)
    assert client.generate_json("hi", {"type": "OBJECT"}) == {"ok": True}
    assert len(calls) == 3
    body = json.loads(calls[0].content)
    assert calls[0].headers["x-goog-api-key"] == "test-key"
    assert body["generationConfig"]["responseMimeType"] == "application/json"
    assert "gemini-flash-latest:generateContent" in str(calls[0].url)


def test_non_retryable_error_raises_immediately() -> None:
    transport = httpx.MockTransport(lambda r: httpx.Response(400, text="bad request"))
    client = GeminiClient("k", http=httpx.Client(transport=transport), sleep=lambda _: None)
    with pytest.raises(LLMError, match="400"):
        client.generate_json("hi")


def test_gives_up_after_max_retries() -> None:
    transport = httpx.MockTransport(lambda r: httpx.Response(503))
    client = GeminiClient("k", max_retries=2, http=httpx.Client(transport=transport), sleep=lambda _: None)
    with pytest.raises(LLMError, match="3 attempts"):
        client.generate_json("hi")
