import json

import main


def make_api(tmp_path, monkeypatch, config=None, memory=None):
    monkeypatch.setattr(main, "CONFIG_PATH", tmp_path / "config.json")
    monkeypatch.setattr(main, "MEMORY_PATH", tmp_path / "memory.json")
    monkeypatch.setattr(main, "CACHE_PATH", tmp_path / "cache.json")
    monkeypatch.setattr(main, "ALWAYS_ON_SKILL", tmp_path / "SKILL.md")
    (tmp_path / "config.json").write_text(json.dumps(config or {}), encoding="utf-8")
    (tmp_path / "memory.json").write_text(
        json.dumps(memory or {"facts": [], "summaries": []}), encoding="utf-8"
    )
    api = main.Api()
    api._full_access_enabled = lambda: False
    return api


def test_local_chat_off_when_disabled(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, {"local_tasks": False})
    monkeypatch.setattr(api, "get_local_models", lambda: ["llama3.2"])
    assert api._local_chat([{"role": "user", "content": "hi"}]) is None


def test_local_chat_off_when_no_ollama(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, {"local_tasks": True})
    monkeypatch.setattr(api, "get_local_models", lambda: [])
    assert api._local_chat([{"role": "user", "content": "hi"}]) is None


def test_memory_check_uses_local_model_first(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, {"local_tasks": True}, {"facts": ["sky is green"], "summaries": []})
    monkeypatch.setattr(api, "_local_chat", lambda messages, max_tokens=500, temperature=0.2: '{"drop": [{"fact": "sky is green", "reason": "False"}], "summary": ""}')
    api._last_local_model = "llama3.2"

    def no_pool(*args, **kwargs):
        raise AssertionError("pool must not be used when the local model answers")

    monkeypatch.setattr(api, "_ask_pool", no_pool)
    plan = api._ask_memory_review(["sky is green"])
    assert plan["drop"][0]["fact"] == "sky is green"
    assert "local model" in plan["source"]


def test_memory_check_falls_back_to_pool_on_bad_local_json(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, {"local_tasks": True}, {"facts": ["a fact"], "summaries": []})
    monkeypatch.setattr(api, "_local_chat", lambda messages, max_tokens=500, temperature=0.2: "not json")
    monkeypatch.setattr(
        api,
        "_ask_pool",
        lambda messages, max_tokens=700, temperature=0.0: '{"drop": [], "summary": "clean"}',
    )
    plan = api._ask_memory_review(["a fact"])
    assert plan["summary"] == "clean"
    assert plan["source"] == "free pool"


def test_rewrite_command_uses_local_model(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, {"local_tasks": True})
    monkeypatch.setattr(api, "_local_chat", lambda messages, max_tokens=500, temperature=0.2: "Text is short.")
    api._last_local_model = "llama3.2"
    r = api.run_query("tulis ulang This text is very very long and hard to read.")
    assert r["success"] is True
    assert "Text is short." in r["output"]
    assert "[local model: llama3.2]" in r["output"]


def test_summarize_command_falls_back_to_pool(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, {"local_tasks": True})
    monkeypatch.setattr(api, "_local_chat", lambda messages, max_tokens=500, temperature=0.2: None)
    monkeypatch.setattr(api, "_ask_pool", lambda messages, max_tokens=700, temperature=0.0: "Short summary.")
    r = api.run_query("ringkas teks A long text goes here.")
    assert r["success"] is True
    assert "Short summary." in r["output"]
    assert "[free pool]" in r["output"]


def test_local_task_reports_when_no_model_answers(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, {"local_tasks": True})
    monkeypatch.setattr(api, "_local_chat", lambda messages, max_tokens=500, temperature=0.2: None)
    monkeypatch.setattr(api, "_ask_pool", lambda messages, max_tokens=700, temperature=0.0: None)
    r = api.run_query("tulis ulang hello")
    assert r["success"] is False
    assert "No model answered" in r["message"]


def test_set_local_model_rejects_missing_name(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, {})
    monkeypatch.setattr(api, "get_local_models", lambda: ["llama3.2"])
    r = api.run_query("pakai model lokal qwen9")
    assert r["success"] is False
    assert "llama3.2" in r["message"]


def test_set_local_model_saves_name(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, {})
    monkeypatch.setattr(api, "get_local_models", lambda: ["llama3.2", "qwen2.5"])
    api.run_query("pakai model lokal qwen2.5")
    cfg = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert cfg["local_model"] == "qwen2.5"
    assert cfg["local_tasks"] is True


def test_disable_local_model(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, {"local_tasks": True})
    api.run_query("matikan model lokal")
    cfg = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert cfg["local_tasks"] is False
    assert "off (disabled)" in api._local_status_line()


def test_status_shows_local_model(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, {"local_tasks": True})
    monkeypatch.setattr(api, "_proxy_status", lambda: {"on": False, "models": 0})
    monkeypatch.setattr(api, "get_local_models", lambda: ["llama3.2"])
    r = api.run_query("status")
    assert "Local model: llama3.2" in r["output"]


def test_status_tells_no_model_from_no_ollama(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, {"local_tasks": True})
    monkeypatch.setattr(api, "get_local_models", lambda: [])
    monkeypatch.setattr(api, "_check_url", lambda url: True)
    assert api._local_status_line() == "Local model: off (no model installed)"
    monkeypatch.setattr(api, "_check_url", lambda url: False)
    assert "Ollama not running" in api._local_status_line()


def test_local_chat_stops_after_one_failure(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, {"local_tasks": True})
    monkeypatch.setattr(api, "_local_model_name", lambda: "llama3.2")
    calls = []

    def boom(*args, **kwargs):
        calls.append(1)
        raise OSError("connection refused")

    monkeypatch.setattr(main.urllib.request, "urlopen", boom)
    assert api._local_chat([{"role": "user", "content": "hi"}]) is None
    assert api._local_chat([{"role": "user", "content": "hi"}]) is None
    assert len(calls) == 1
    assert "retry in" in api._local_status_line()


def test_local_model_resolves_short_name(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, {"local_tasks": True, "local_model": "qwen2.5"})
    monkeypatch.setattr(api, "get_local_models", lambda: ["qwen2.5:3b"])
    assert api._local_model_name() == "qwen2.5:3b"


def test_local_model_skips_embedding_model(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, {"local_tasks": True})
    monkeypatch.setattr(api, "get_local_models", lambda: ["nomic-embed-text:latest", "qwen2.5:3b"])
    assert api._local_model_name() == "qwen2.5:3b"


def test_set_local_model_accepts_short_name(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, {})
    monkeypatch.setattr(api, "get_local_models", lambda: ["qwen2.5:3b"])
    r = api.run_query("pakai model lokal qwen2.5")
    assert r["success"] is True
    cfg = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert cfg["local_model"] == "qwen2.5:3b"


def test_set_local_model_rejects_embedding_model(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, {})
    monkeypatch.setattr(api, "get_local_models", lambda: ["nomic-embed-text:latest"])
    r = api.run_query("pakai model lokal nomic-embed-text")
    assert r["success"] is False
    assert "not a chat model" in r["message"]


def test_local_task_marks_cut_text(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, {"local_tasks": True})
    monkeypatch.setattr(api, "_local_chat", lambda messages, max_tokens=500, temperature=0.2: "ok")
    r = api.local_task("summarize", "x" * 7000)
    assert r["success"] is True
    assert "[text cut to 6000 characters]" in r["output"]


def test_review_memory_reports_ignored_drop(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, {}, {"facts": ["real fact"], "summaries": []})
    monkeypatch.setattr(
        api,
        "_ask_memory_review",
        lambda facts: {"drop": [{"fact": "other fact", "reason": "no"}], "summary": "", "source": "local model: x"},
    )
    r = api.review_memory()
    assert r["success"] is True
    assert "did not match a stored fact" in r["message"]
    assert r.get("needs_confirmation") is None
    assert api.pending_action is None
