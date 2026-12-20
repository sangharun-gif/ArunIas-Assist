import os
import sys
import time
import tempfile
from pathlib import Path

import main


def _api():
    return main.Api()


def test_code_search_and_glob(tmp_path):
    d = tmp_path / "d"
    d.mkdir()
    (d / "x.py").write_text("needle here\n", encoding="utf-8")
    (d / "y.txt").write_text("nope\n", encoding="utf-8")
    api = _api()
    r = api._agent_execute_tool("code_search", {"pattern": "needle", "path": str(d)})
    assert r["success"] is True
    assert r["count"] == 1
    r = api._agent_execute_tool("glob", {"pattern": "*.py", "path": str(d)})
    assert r["success"] is True
    assert any(p.endswith("x.py") for p in r["files"])


def test_generate_image_monkeypatched(tmp_path, monkeypatch):
    class FakeResp:
        def read(self):
            return b"PNGDATA"
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: FakeResp())
    api = _api()
    api._outputs_dir = lambda: tmp_path
    r = api._agent_execute_tool("generate_image", {"prompt": "x", "path": "img.png"})
    assert r["success"] is True
    assert (tmp_path / "img.png").read_bytes() == b"PNGDATA"


def test_open_url_monkeypatched(monkeypatch):
    calls = {}
    monkeypatch.setattr("webbrowser.open", lambda url: calls.setdefault("url", url) or True)
    api = _api()
    r = api._agent_execute_tool("open_url", {"url": "https://example.com"})
    assert r["success"] is True
    assert calls["url"] == "https://example.com"


def test_background_process_lifecycle(tmp_path):
    api = _api()
    api._outputs_dir = lambda: tmp_path
    r = api._agent_execute_tool("run_background", {"command": "echo bg-ok"})
    assert r["success"] is True
    bid = r["id"]
    time.sleep(0.3)
    r = api._agent_execute_tool("process_read", {"id": bid})
    assert r["success"] is True
    assert "bg-ok" in r["output"]
    r = api._agent_execute_tool("process_stop", {"id": bid})
    assert r["success"] is True

def test_git_summary_and_diff_stat(tmp_path):
    import subprocess
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.email", "t@t.com"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "t"], cwd=repo, check=True)
    (repo / "a.txt").write_text("hello\n", encoding="utf-8")
    subprocess.run(["git", "add", "a.txt"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True)
    (repo / "a.txt").write_text("hello world\n", encoding="utf-8")
    api = _api()
    r = api._agent_execute_tool("git_diff_stat", {"path": str(repo)})
    assert r["success"] is True
    assert "a.txt" in r["output"]
    r = api._agent_execute_tool("git_summary", {"path": str(repo)})
    assert r["success"] is True
    assert "STATUS" in r["output"] or "DIFF STAT" in r["output"]


def test_reminders_lifecycle(tmp_path):
    api = _api()
    api._outputs_dir = lambda: tmp_path
    r = api._agent_execute_tool("reminder_add", {"text": "hi", "when": ""})
    assert r["success"] is True
    rid = r["id"]
    r = api._agent_execute_tool("reminder_list", {})
    assert r["success"] is True and r["count"] == 1
    r = api._agent_execute_tool("reminder_due", {})
    assert r["success"] is True and r["count"] == 1
    r = api._agent_execute_tool("reminder_remove", {"id": rid})
    assert r["success"] is True
    r = api._agent_execute_tool("reminder_list", {})
    assert r["count"] == 0


def test_create_artifacts(tmp_path):
    api = _api()
    api._outputs_dir = lambda: tmp_path
    r = api._agent_execute_tool("create_document", {"title": "T", "content": "hello\n\nworld", "path": "d.docx"})
    assert r["success"] is True and Path(r["path"]).is_file()
    r = api._agent_execute_tool("create_presentation", {"title": "T", "slides": ["s1", "s2"], "path": "p.pptx"})
    assert r["success"] is True and Path(r["path"]).is_file()
    r = api._agent_execute_tool("create_spreadsheet", {"rows": [["a", 1], ["b", 2]], "path": "s.xlsx"})
    assert r["success"] is True and Path(r["path"]).is_file()
    r = api._agent_execute_tool("create_site", {"title": "T", "content": "hi", "path": "site"})
    assert r["success"] is True and Path(r["path"]).is_file()


def test_db_tools(tmp_path):
    import sqlite3
    db = tmp_path / "t.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE t (a TEXT)")
    con.execute("INSERT INTO t VALUES ('x')")
    con.commit()
    con.close()
    api = _api()
    r = api._agent_execute_tool("db_tables", {"path": str(db)})
    assert r["success"] is True and r["count"] == 1
    r = api._agent_execute_tool("db_query", {"path": str(db), "sql": "SELECT * FROM t"})
    assert r["success"] is True and r["rows"][0]["a"] == "x"
    r = api._agent_execute_tool("db_query", {"path": str(db), "sql": "DELETE FROM t"})
    assert r["success"] is False


def test_browser_no_session_and_computer_gate():
    api = _api()
    r = api._agent_execute_tool("browser_text", {})
    assert r["success"] is False
    r = api._agent_execute_tool("browser_close", {})
    assert r["success"] is True
    r = api._agent_execute_tool("computer_click", {"x": 1, "y": 2})
    assert r["success"] is False
