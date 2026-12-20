import json

import main


def make_api():
    api = main.Api()
    api._full_access_enabled = lambda: False
    return api


def test_help_lists_commands():
    api = make_api()
    r = api.run_query("help")
    assert r["success"] is True
    assert "baca layar" in r["output"]
    assert "mode agent" in r["output"]


def test_mode_command_sets_mode():
    api = make_api()
    r = api.run_query("mode agent")
    assert r["success"] is True
    assert r["mode"] == "agent"


def test_mode_alias_indonesian():
    api = make_api()
    r = api.run_query("mode perintah")
    assert r["mode"] == "command"


def test_unknown_mode_rejected():
    api = make_api()
    r = api.run_query("mode rocket")
    assert r["success"] is False


def test_normal_question_is_not_a_command():
    api = make_api()
    assert api._handle_text_command("Apa itu memori?") is None


def test_list_files_command(tmp_path):
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    api = make_api()
    r = api.run_query(f"daftar file {tmp_path}")
    assert r["success"] is True
    assert "a.txt" in r["output"]
    assert "[dir] sub" in r["output"]


def test_confirm_by_chat_lanjut():
    api = make_api()
    api.pending_action = {"type": "run_command", "command": "echo lanjut-ok", "id": "p1"}
    r = api.run_query("lanjut")
    assert "lanjut-ok" in r["output"]
    assert api.pending_action is None


def _memory_file(tmp_path, monkeypatch, facts):
    path = tmp_path / "memory.json"
    monkeypatch.setattr(main, "MEMORY_PATH", path)
    path.write_text(json.dumps({"facts": facts, "summaries": []}), encoding="utf-8")
    return path


def test_check_memory_asks_before_removing(tmp_path, monkeypatch):
    path = _memory_file(tmp_path, monkeypatch, ["the sky is blue", "the sky is blue", "x"])
    api = make_api()
    monkeypatch.setattr(api, "_ask_memory_review", lambda facts: None)
    r = api.run_query("rangkum memori")
    assert r["needs_confirmation"] is True
    assert "remove" in r["message"]
    assert len(json.loads(path.read_text(encoding="utf-8"))["facts"]) == 3
    r2 = api.run_query("lanjut")
    assert r2["success"] is True
    assert json.loads(path.read_text(encoding="utf-8"))["facts"] == ["the sky is blue"]


def test_check_memory_applies_model_plan(tmp_path, monkeypatch):
    path = _memory_file(tmp_path, monkeypatch, ["sky is green", "user likes tea"])
    api = make_api()
    monkeypatch.setattr(
        api,
        "_ask_memory_review",
        lambda facts: {"drop": [{"fact": "sky is green", "reason": "False"}], "summary": "User likes tea."},
    )
    r = api.run_query("rangkum memori")
    assert r["needs_confirmation"] is True
    api.confirm_pending()
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["facts"] == ["user likes tea"]
    assert data["summaries"][-1]["text"] == "User likes tea."


def test_check_memory_ignores_unknown_fact(tmp_path, monkeypatch):
    path = _memory_file(tmp_path, monkeypatch, ["user likes tea"])
    api = make_api()
    monkeypatch.setattr(
        api,
        "_ask_memory_review",
        lambda facts: {"drop": [{"fact": "not in memory", "reason": "x"}], "summary": ""},
    )
    r = api.run_query("rangkum memori")
    assert r["success"] is True
    assert "clean" in r["message"]
    assert json.loads(path.read_text(encoding="utf-8"))["facts"] == ["user likes tea"]


def test_delete_fact_by_number(tmp_path, monkeypatch):
    path = _memory_file(tmp_path, monkeypatch, ["a fact", "b fact"])
    api = make_api()
    r = api.run_query("hapus fakta 1")
    assert r["success"] is True
    assert json.loads(path.read_text(encoding="utf-8"))["facts"] == ["b fact"]


def test_cancel_by_chat_batal():
    api = make_api()
    api.pending_action = {"type": "run_command", "command": "echo x", "id": "p2"}
    r = api.run_query("batal")
    assert r["success"] is True
    assert api.pending_action is None
