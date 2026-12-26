from datetime import UTC, datetime, timedelta
import json

import httpx
import pytest

from app.llm.providers.anthropic import AnthropicProvider
from app.matching.proposals import safe_ai_error_reason, strip_json_fences
from app.moderation.filters import contains_link, contains_profanity, is_new_account


def test_profanity_english_and_filipino_without_false_positives() -> None:
    assert contains_profanity("This is spam") is True
    assert contains_profanity("What a fucking mess") is True
    assert contains_profanity("bullshit claim") is True
    assert contains_profanity("putang ina mo") is True
    assert contains_profanity("tarantado ka") is True
    assert contains_profanity("punyeta naman") is True
    assert contains_profanity("classic assignment about Python classes") is False
    assert contains_profanity("sensor disconnected during field test") is False


def test_contains_link_rules() -> None:
    assert contains_link("Check https://example.com/spam") is True
    assert contains_link("Visit www.example.org now") is True
    assert contains_link("Go to mysite.ph/deal") is True
    assert contains_link("Click [here](https://bad.test)") is True
    assert contains_link("Use Python 3.12 and app.py, e.g. FastAPI") is False
    assert contains_link("No links here at all") is False


def test_is_new_account_boundary() -> None:
    now = datetime(2026, 12, 26, 12, 0, tzinfo=UTC)
    assert is_new_account(now - timedelta(hours=23), now=now) is True
    assert is_new_account(now - timedelta(hours=24), now=now) is False
    assert is_new_account(now - timedelta(hours=48), now=now) is False
    # Naive timestamp treated as UTC
    naive_recent = (now - timedelta(hours=2)).replace(tzinfo=None)
    assert is_new_account(naive_recent, now=now) is True


def test_strip_json_fences_and_safe_error_reason() -> None:
    fenced = "```json\n{\"title\": \"Test\"}\n```"
    assert strip_json_fences(fenced) == '{"title": "Test"}'
    assert strip_json_fences('{"title": "Plain"}') == '{"title": "Plain"}'

    req = httpx.Request("POST", "https://api.example.com/v1?key=sk-TOPSECRET")
    resp = httpx.Response(401, request=req)
    err = httpx.HTTPStatusError("401 for sk-TOPSECRET", request=req, response=resp)
    msg = safe_ai_error_reason(err)
    assert "401" in msg
    assert "sk-TOPSECRET" not in msg
    assert "api.example.com" not in msg

    trunc = safe_ai_error_reason(ValueError("AI response truncated at max_tokens"))
    assert "cut off" in trunc.lower()


async def test_anthropic_provider_raises_max_tokens_and_detects_truncation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen_payloads: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        seen_payloads.append(payload)
        if len(seen_payloads) == 1:
            return httpx.Response(
                200,
                json={"stop_reason": "end_turn", "content": [{"type": "text", "text": '{"ok": true}'}]},
            )
        return httpx.Response(
            200,
            json={"stop_reason": "max_tokens", "content": [{"type": "text", "text": '{"ok":'}]},
        )

    transport = httpx.MockTransport(handler)
    real_async_client = httpx.AsyncClient

    def mock_client(*args, **kwargs):
        kwargs["transport"] = transport
        return real_async_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", mock_client)
    provider = AnthropicProvider(api_key="test-key")
    assert await provider.complete("return json") == '{"ok": true}'
    assert seen_payloads[0]["max_tokens"] >= 4096

    with pytest.raises(ValueError, match="truncated"):
        await provider.complete("return json")
