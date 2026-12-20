import json

import main


def make_api():
    api = main.Api()
    api._full_access_enabled = lambda: False
    return api


def test_cache_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CACHE_PATH", tmp_path / "cache.json")
    api = make_api()
    api.save_cached_answer("Apa itu memori?", "Memori menyimpan fakta.")
    hit = api.get_cached_answer("apa itu  memori?")
    assert hit["answer"] == "Memori menyimpan fakta."
    assert hit["hits"] == 1


def test_cache_skips_agent_mode(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CACHE_PATH", tmp_path / "cache.json")
    api = make_api()
    api.save_cached_answer("x", "y", mode="agent")
    assert api.get_cached_answer("x", mode="agent") is None


def test_cache_expires(tmp_path, monkeypatch):
    path = tmp_path / "cache.json"
    monkeypatch.setattr(main, "CACHE_PATH", path)
    api = make_api()
    api.save_cached_answer("q", "a")
    data = json.loads(path.read_text(encoding="utf-8"))
    for entry in data.values():
        entry["time"] = 0
    path.write_text(json.dumps(data), encoding="utf-8")
    assert api.get_cached_answer("q") is None


def test_run_query_uses_cache_without_model(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CACHE_PATH", tmp_path / "cache.json")
    api = make_api()
    api.save_cached_answer("hello", "cached answer")

    def boom(*args, **kwargs):
        raise AssertionError("model must not run on a cache hit")

    monkeypatch.setattr(main.subprocess, "Popen", boom)
    r = api.run_query("hello", {"mode": "chat"})
    assert r["success"] is True
    assert r["cached"] is True
    assert "cached answer" in r["output"]
    assert "0 tokens" in r["output"]


def test_cache_commands(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CACHE_PATH", tmp_path / "cache.json")
    api = make_api()
    api.save_cached_answer("apa itu cache", "simpanan jawaban")
    listed = api.run_query("cache")
    assert "apa itu cache" in listed["output"]
    cleared = api.run_query("hapus cache")
    assert cleared["success"] is True
    assert api.run_query("cache")["output"] == "Cache is empty."


def test_cache_list_shows_tokens_saved(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CACHE_PATH", tmp_path / "cache.json")
    api = make_api()
    api.save_cached_answer("q", "a" * 40)
    api.get_cached_answer("q")
    api.get_cached_answer("q")
    r = api.list_cache()
    per_hit = api._estimate_tokens("q" + "a" * 40)
    assert r["tokens_saved"] == per_hit * 2
    assert f"~{per_hit * 2} tokens saved" in r["output"]
    assert f"Total saved: ~{per_hit * 2} tokens" in r["output"]


def test_cache_list_without_hits_shows_zero(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CACHE_PATH", tmp_path / "cache.json")
    api = make_api()
    api.save_cached_answer("q", "a")
    r = api.list_cache()
    assert r["tokens_saved"] == 0
    assert "Total saved: ~0 tokens" in r["output"]


def test_cache_key_changes_with_memory_facts(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CACHE_PATH", tmp_path / "cache.json")
    api = make_api()
    monkeypatch.setattr(api, "_load_config", lambda: {"memory_enabled": True})
    monkeypatch.setattr(api, "_load_memory", lambda: {"facts": ["a"], "summaries": []})
    first = api._cache_key("q", "chat")
    monkeypatch.setattr(api, "_load_memory", lambda: {"facts": ["b"], "summaries": []})
    assert api._cache_key("q", "chat") != first


def test_cache_key_ignores_new_summaries(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CACHE_PATH", tmp_path / "cache.json")
    api = make_api()
    monkeypatch.setattr(api, "_load_config", lambda: {"memory_enabled": True})
    monkeypatch.setattr(api, "_load_memory", lambda: {"facts": ["a"], "summaries": []})
    first = api._cache_key("q", "chat")
    monkeypatch.setattr(
        api, "_load_memory", lambda: {"facts": ["a"], "summaries": [{"text": "new"}]}
    )
    assert api._cache_key("q", "chat") == first


def test_cache_key_ignores_trailing_punctuation(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CACHE_PATH", tmp_path / "cache.json")
    api = make_api()
    assert api._cache_key("Apa itu memori?", "chat") == api._cache_key("apa itu  memori", "chat")


def test_save_keeps_hit_count(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CACHE_PATH", tmp_path / "cache.json")
    api = make_api()
    api.save_cached_answer("q", "a")
    api.get_cached_answer("q")
    api.save_cached_answer("q", "a2")
    assert api.get_cached_answer("q")["hits"] == 2


def test_list_cache_skips_expired_and_broken_entries(tmp_path, monkeypatch):
    path = tmp_path / "cache.json"
    monkeypatch.setattr(main, "CACHE_PATH", path)
    api = make_api()
    api.save_cached_answer("fresh", "a")
    data = json.loads(path.read_text(encoding="utf-8"))
    data["old"] = {"query": "old", "answer": "a", "time": 0, "hits": 5}
    data["broken"] = "not a dict"
    path.write_text(json.dumps(data), encoding="utf-8")
    r = api.list_cache()
    assert r["count"] == 1
    assert "old" not in r["output"]
    assert r["tokens_saved"] == 0


def test_cache_hit_keeps_conversation_clean(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CACHE_PATH", tmp_path / "cache.json")
    api = make_api()
    api.save_cached_answer("hello", "cached answer")
    api.run_query("hello", {"mode": "chat"})
    assert main.conversation_turns[-1] == {"role": "assistant", "content": "cached answer"}
