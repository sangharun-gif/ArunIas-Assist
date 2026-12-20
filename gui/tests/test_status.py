import json

import main


def make_api(tmp_path, monkeypatch, proxy_models=0, memory=None):
    monkeypatch.setattr(main, "CONFIG_PATH", tmp_path / "config.json")
    monkeypatch.setattr(main, "MEMORY_PATH", tmp_path / "memory.json")
    monkeypatch.setattr(main, "CACHE_PATH", tmp_path / "cache.json")
    monkeypatch.setattr(main, "ALWAYS_ON_SKILL", tmp_path / "SKILL.md")
    if memory is not None:
        (tmp_path / "memory.json").write_text(json.dumps(memory), encoding="utf-8")
    api = main.Api()
    api._full_access_enabled = lambda: False
    api._proxy_status = lambda: {"on": proxy_models > 0, "models": proxy_models}
    return api


def test_app_data_paths_stay_in_the_test_folder(tmp_path):
    for path in (main.CONFIG_PATH, main.MEMORY_PATH, main.CACHE_PATH, main.CONVERSATION_PATH, main.ALWAYS_ON_SKILL):
        assert path.parent == tmp_path, path


def test_status_command_lists_all_sections(tmp_path, monkeypatch):
    (tmp_path / "config.json").write_text(
        json.dumps({"agent_model": "llama-3.1-8b", "memory_enabled": True, "always_on_skill": True}),
        encoding="utf-8",
    )
    api = make_api(tmp_path, monkeypatch, proxy_models=7, memory={"facts": ["sky is blue"], "summaries": []})
    (tmp_path / "SKILL.md").write_text("skill text", encoding="utf-8")
    api.save_cached_answer("apa itu cache", "simpanan jawaban")

    r = api.run_query("status")

    assert r["success"] is True
    out = r["output"]
    assert "Proxy: on" in out
    assert "models: 7" in out
    assert "llama-3.1-8b" in out
    assert "Last failure: none since start" in out
    assert "Cache: 1 answers" in out
    assert "Memory: on - 1 facts" in out
    assert "Skill: on - file found" in out
    assert "Full access: off" in out


def test_status_when_proxy_off_gives_hint(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, proxy_models=0)

    r = api.run_query("cek status")

    assert "Proxy: off" in r["output"]
    assert "start proxy" in r["output"]
    assert "Memory: off" in r["output"]


def test_status_shows_last_failure(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, proxy_models=3)
    api._record_failure("chat", "HTTP 402: rate limit from groq", 1)

    r = api.run_query("status")

    assert "Last failure:" in r["output"]
    assert "chat" in r["output"]
    assert "HTTP 402" in r["output"]


def test_status_is_not_sent_to_model(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch, proxy_models=1)
    monkeypatch.setattr(main, "DRAW_THINGS_PATHS", ())
    called = []
    monkeypatch.setattr(main.subprocess, "Popen", lambda *a, **k: called.append(a))

    api.run_query("status")

    assert called == []
