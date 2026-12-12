"""openai_compatible: keyless calls must not send Authorization; empty replies fail."""

import pytest

import ai_agent_kolaborasi.core.providers as p


def _fake_post(seen, message):
    def post(url, body, headers=None, timeout=120):
        seen.append({"url": url, "headers": headers, "body": body})
        return {"choices": [{"message": message}]}

    return post


def test_empty_key_sends_no_authorization_header(monkeypatch):
    seen = []
    monkeypatch.setattr(p, "_post_json", _fake_post(seen, {"content": "ok"}))

    assert p.openai_compatible("https://example.test/v1", "", "m", "hi") == "ok"
    assert seen[0]["headers"] is None
    assert seen[0]["url"] == "https://example.test/v1/chat/completions"


def test_present_key_sends_bearer_header(monkeypatch):
    seen = []
    monkeypatch.setattr(p, "_post_json", _fake_post(seen, {"content": "ok"}))

    p.openai_compatible("https://example.test/v1", "sk-x", "m", "hi")
    assert seen[0]["headers"] == {"Authorization": "Bearer sk-x"}


def test_empty_content_raises(monkeypatch):
    seen = []
    monkeypatch.setattr(p, "_post_json", _fake_post(seen, {"content": ""}))

    with pytest.raises(RuntimeError, match="empty content"):
        p.openai_compatible("https://example.test/v1", "", "m", "hi")


def test_whitespace_content_raises(monkeypatch):
    seen = []
    monkeypatch.setattr(p, "_post_json", _fake_post(seen, {"content": "  \n "}))

    with pytest.raises(RuntimeError, match="empty content"):
        p.openai_compatible("https://example.test/v1", "", "m", "hi")


def test_freellmpool_blank_content_raises(monkeypatch):
    monkeypatch.setattr(
        p, "_post_json", lambda *a, **k: {"choices": [{"message": {"content": " "}}]}
    )

    with pytest.raises(RuntimeError, match="empty content"):
        p.freellmpool_generate("hi")


def test_reasoning_only_message_raises(monkeypatch):
    seen = []
    monkeypatch.setattr(
        p, "_post_json", _fake_post(seen, {"reasoning": "internal thinking"})
    )

    with pytest.raises(RuntimeError, match="empty content"):
        p.openai_compatible("https://example.test/v1", "", "m", "hi")
