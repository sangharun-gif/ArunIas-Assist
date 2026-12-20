"""Fallback chain wiring: free providers are used from config (ADR-003)."""

import ai_agent_kolaborasi.core.fallback_chain as fc
from ai_agent_kolaborasi.core.circuit_breaker import BreakerRegistry


def _chain():
    return fc.FallbackChain(breakers=BreakerRegistry())


def _boom(*a, **k):
    raise RuntimeError("down")


def test_groq_used_first(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.setenv("OPENROUTER_API_KEY", "k")
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setattr(fc, "freellmpool_generate", _boom)
    monkeypatch.setattr(fc, "perchance_generate", _boom)

    seen = []

    def call(base_url, key, model, prompt):
        seen.append((base_url, model))
        return "ok"

    monkeypatch.setattr(fc, "openai_compatible", call)

    res = _chain().dispatch("hi", "local-model")
    assert res.source == "groq"
    assert seen and "api.groq.com" in seen[0][0]
    assert seen[0][1] == "openai/gpt-oss-120b"


def test_falls_through_to_gemini(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.setenv("OPENROUTER_API_KEY", "k")
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setattr(fc, "freellmpool_generate", _boom)
    monkeypatch.setattr(fc, "perchance_generate", _boom)

    def call(base_url, key, model, prompt):
        if "groq" in base_url or "openrouter" in base_url:
            raise RuntimeError("down")
        assert "generativelanguage" in base_url
        return "ok"

    monkeypatch.setattr(fc, "openai_compatible", call)

    res = _chain().dispatch("hi", "local-model")
    assert res.source == "gemini"


def test_empty_reply_falls_through_to_next_source(monkeypatch):
    """A provider answering with blank content must not end the chain."""
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.setenv("OPENROUTER_API_KEY", "k")
    monkeypatch.setattr(fc, "freellmpool_generate", _boom)
    monkeypatch.setattr(fc, "perchance_generate", _boom)

    import ai_agent_kolaborasi.core.providers as p

    def post(url, body, headers=None, timeout=120):
        if "groq" in url:
            return {"choices": [{"message": {"content": ""}}]}
        return {"choices": [{"message": {"content": "ok"}}]}

    monkeypatch.setattr(p, "_post_json", post)

    res = _chain().dispatch("hi", "local-model")
    assert res.source == "openrouter"
    assert res.answer == "ok"


def test_blank_freellmpool_reply_falls_through(monkeypatch):
    """A blank freellmpool reply must not end the chain at step 1."""
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.setattr(fc, "perchance_generate", _boom)

    import ai_agent_kolaborasi.core.providers as p

    def post(url, body, headers=None, timeout=120):
        if "/chat/completions" in url and "groq" not in url:
            return {"choices": [{"message": {"content": ""}}]}
        return {"choices": [{"message": {"content": "ok"}}]}

    monkeypatch.setattr(p, "_post_json", post)

    res = _chain().dispatch("hi", "local-model")
    assert res.source == "groq"
    assert res.answer == "ok"


def test_cloud_skipped_without_openai_key(monkeypatch):
    """No OPENAI_API_KEY means no request to api.openai.com at all."""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(fc, "freellmpool_generate", _boom)
    monkeypatch.setattr(fc, "perchance_generate", _boom)
    monkeypatch.setattr(fc, "available_sources", list)
    monkeypatch.setattr(fc, "ollama_generate", _boom)

    seen = []

    def call(base_url, key, model, prompt):
        seen.append(base_url)
        return "ok"

    monkeypatch.setattr(fc, "openai_compatible", call)

    res = _chain().dispatch("hi", "local-model")
    assert res.source == "gagal"
    assert seen == []
    assert "cloud dilewati" in res.answer


def test_chosen_cloud_without_key_fails_fast(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    seen = []
    monkeypatch.setattr(fc, "openai_compatible", lambda *a, **k: seen.append(a) or "ok")

    res = _chain().dispatch("hi", "local-model", chosen_source="cloud")
    assert res.source == "gagal"
    assert "OPENAI_API_KEY" in res.answer
    assert seen == []


def test_keyless_names_come_from_sources_json(monkeypatch):
    """Adding a keyless provider is a sources.json edit, not a code edit."""
    import ai_agent_kolaborasi.core.sources as smod

    srcs = [
        {"name": "a", "base_url": "https://a.test/v1", "key_env": None, "model": "m"},
        {"name": "b", "base_url": "https://b.test/v1", "key_env": "B_KEY", "model": "m"},
        {"name": "c", "base_url": "https://c.test/v1", "key_env": None, "model": "m"},
    ]
    monkeypatch.setattr(smod, "load_sources", lambda: srcs)

    assert smod.keyless_names() == {"a", "c"}
    assert [s["name"] for s in smod.keyless_sources()] == ["a", "c"]


def test_empty_ollama_reply_fails_last_resort(monkeypatch):
    """An empty local Ollama reply must not return an empty answer."""
    import ai_agent_kolaborasi.core.providers as p

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(fc, "freellmpool_generate", _boom)
    monkeypatch.setattr(fc, "perchance_generate", _boom)
    monkeypatch.setattr(fc, "available_sources", list)

    def post(url, body, headers=None, timeout=120):
        if url.endswith("/api/generate"):
            return {"response": "   "}
        raise RuntimeError("down")

    monkeypatch.setattr(p, "_post_json", post)

    res = _chain().dispatch("hi", "local-model")
    assert res.source == "gagal"
    assert res.answer != ""


def test_disabled_source_is_skipped(monkeypatch):
    """enabled: false keeps a source in sources.json but out of the chain."""
    import ai_agent_kolaborasi.core.sources as smod

    srcs = [
        {"name": "a", "base_url": "https://a.test/v1", "key_env": None, "model": "m"},
        {
            "name": "b",
            "base_url": "https://b.test/v1",
            "key_env": None,
            "model": "m",
            "enabled": False,
        },
    ]
    monkeypatch.setattr(smod, "load_sources", lambda: srcs)

    assert [s["name"] for s in smod.available_sources()] == ["a"]
    assert smod.keyless_names() == {"a"}


def test_full_dispatch_order_offline(monkeypatch):
    """Whole chain with a faked transport: keyless order from config, no cloud, local last."""
    import urllib.error
    from urllib.parse import urlsplit

    import ai_agent_kolaborasi.core.providers as p
    import ai_agent_kolaborasi.core.sources as smod
    from ai_agent_kolaborasi.core.config import FREELLMPOOL_URL

    # No keyed provider may be available, so step 2 cannot answer.
    for src in smod.load_sources():
        if src.get("key_env"):
            monkeypatch.delenv(src["key_env"], raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(fc, "perchance_generate", _boom)

    calls = []

    def post(url, body, headers=None, timeout=120):
        calls.append(url)
        if url.endswith("/api/generate"):
            return {"response": "  local answer  "}
        raise urllib.error.HTTPError(url, 503, "down", None, None)

    monkeypatch.setattr(p, "_post_json", post)

    res = _chain().dispatch("hi", "qwen3:4b-instruct")

    hosts = [urlsplit(u).netloc for u in calls]
    # ovh sets "enabled": false in sources.json, so it must not be called.
    assert hosts == [
        urlsplit(FREELLMPOOL_URL).netloc,
        "oai.aihorde.net",
        "ai-gateway.kilo.ai",
        "127.0.0.1:11434",
    ]
    assert not any("api.openai.com" in u for u in calls)
    assert res.source == "lokal"
    assert res.answer == "local answer"


def test_free_chain_membership_and_order_come_from_config(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.setenv("OPENROUTER_API_KEY", "k")
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setenv("ZHIPU_API_KEY", "k")
    # zhipu is not in the old hardcoded tuple; config alone must add it.
    monkeypatch.setitem(fc.SOURCE_PRIORITY, "zhipu", (0.0, 11, 11))

    order = [s["name"] for s in fc._ordered_free_sources()]
    assert order[0] == "zhipu"
    assert {"groq", "openrouter", "gemini"} <= set(order)


def test_run_log_written_per_dispatch(monkeypatch, tmp_path):
    """Each dispatch appends one JSON line with time, source, duration and step errors."""
    import json

    log = tmp_path / "run.jsonl"
    monkeypatch.setattr(fc, "RUN_LOG_FILE", log)
    monkeypatch.setattr(fc, "freellmpool_generate", _boom)
    monkeypatch.setattr(fc, "perchance_generate", _boom)
    monkeypatch.setattr(fc, "available_sources", list)
    monkeypatch.setattr(fc, "ollama_generate", _boom)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    res = _chain().dispatch("hi", "local-model")
    assert res.source == "gagal"

    lines = log.read_text().strip().splitlines()
    assert len(lines) == 1
    rec = json.loads(lines[0])
    assert set(rec) >= {"time", "source", "duration", "steps"}
    assert rec["source"] == "gagal"
    assert isinstance(rec["duration"], (int, float))
    # Every step that failed carries an error string.
    assert rec["steps"]
    assert all("error" in s for s in rec["steps"] if not s.get("ok"))
    assert any(s.get("source") == "lokal" and not s.get("ok") for s in rec["steps"])
