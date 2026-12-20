import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import main


def _git_repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess = __import__("subprocess")
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.email", "t@t.com"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "t"], cwd=repo, check=True)
    (repo / "a.txt").write_text("hello\n", encoding="utf-8")
    return repo


def test_git_add_commit_log_diff(tmp_path):
    repo = _git_repo(tmp_path)
    r = main._execute_tool("git_add", {"path": str(repo)})
    assert r["ok"] is True
    r = main._execute_tool("git_commit", {"path": str(repo), "message": "init"})
    assert r["ok"] is True
    (repo / "a.txt").write_text("hello world\n", encoding="utf-8")
    r = main._execute_tool("git_diff", {"path": str(repo / "a.txt")})
    assert "hello world" in r["stdout"] or "hello" in r["stdout"]
    r = main._execute_tool("git_log", {"path": str(repo), "n": 5})
    assert "init" in r["stdout"]


def test_code_search_and_glob_and_read_files(tmp_path):
    d = tmp_path / "d"
    d.mkdir()
    (d / "x.py").write_text("needle here\n", encoding="utf-8")
    (d / "y.txt").write_text("nope\n", encoding="utf-8")
    r = main._execute_tool("code_search", {"pattern": "needle", "path": str(d)})
    assert r["count"] == 1
    assert "x.py:1" in r["matches"][0]
    r = main._execute_tool("glob", {"pattern": "*.py", "path": str(d)})
    assert any(p.endswith("x.py") for p in r["files"])
    r = main._execute_tool("read_files", {"paths": [str(d / "x.py"), str(d / "missing")]})
    assert r["files"][0]["ok"] is True
    assert r["files"][1]["ok"] is False


def test_background_process_lifecycle():
    r = main._execute_tool("run_background", {"command": "echo bg-ok"})
    assert r["ok"] is True
    bid = r["id"]
    time.sleep(0.3)
    r = main._execute_tool("process_read", {"id": bid})
    assert "bg-ok" in r["output"]
    r = main._execute_tool("process_stop", {"id": bid})
    assert r["ok"] is True


def test_generate_image_monkeypatched(tmp_path, monkeypatch):
    class FakeResp:
        def read(self):
            return b"PNGDATA"
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: FakeResp())
    out = tmp_path / "img.png"
    r = main._execute_tool("generate_image", {"prompt": "x", "path": str(out)})
    assert r["ok"] is True
    assert out.read_bytes() == b"PNGDATA"


def test_open_url_monkeypatched(monkeypatch):
    calls = {}
    monkeypatch.setattr("webbrowser.open", lambda url: calls.setdefault("url", url) or True)
    r = main._execute_tool("open_url", {"url": "https://example.com"})
    assert r["ok"] is True
    assert calls["url"] == "https://example.com"


def test_git_add_multi_repo(tmp_path):
    import subprocess
    repos = []
    for i in (1, 2):
        repo = tmp_path / f"repo{i}"
        repo.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        subprocess.run(["git", "config", "user.email", "t@t.com"], cwd=repo, check=True)
        subprocess.run(["git", "config", "user.name", "t"], cwd=repo, check=True)
        (repo / f"f{i}.txt").write_text(f"v{i}\n", encoding="utf-8")
        repos.append(repo)
    r = main._execute_tool("git_add", {"paths": [str(repos[0] / "f1.txt"), str(repos[1] / "f2.txt")]})
    assert r["ok"] is True
    assert "A  f1.txt" in main._execute_tool("git_status", {"path": str(repos[0])})["stdout"]
    assert "A  f2.txt" in main._execute_tool("git_status", {"path": str(repos[1])})["stdout"]


def test_fetch_url_limits_to_20kb(monkeypatch):
    class FakeResp:
        def read(self, *a, **k):
            return b"x" * 30000
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
        @property
        def headers(self):
            return {"Content-Type": "text/plain"}
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: FakeResp())
    r = main._execute_tool("fetch_url", {"url": "https://example.com/big"})
    assert r["ok"] is True
    assert len(r["content"]) == 20000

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
    r = main._execute_tool("git_diff_stat", {"path": str(repo)})
    assert r["ok"] is True
    assert "a.txt" in r["output"]
    r = main._execute_tool("git_summary", {"path": str(repo)})
    assert r["ok"] is True
    assert "STATUS" in r["output"] or "DIFF STAT" in r["output"]


def test_reminders_lifecycle(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "OUT_DIR", str(tmp_path))
    r = main._execute_tool("reminder_add", {"text": "hi", "when": ""})
    assert r["ok"] is True
    rid = r["id"]
    r = main._execute_tool("reminder_list", {})
    assert r["ok"] is True and r["count"] == 1
    r = main._execute_tool("reminder_due", {})
    assert r["ok"] is True and r["count"] == 1
    r = main._execute_tool("reminder_remove", {"id": rid})
    assert r["ok"] is True
    r = main._execute_tool("reminder_list", {})
    assert r["count"] == 0


def test_create_artifacts(tmp_path):
    r = main._execute_tool("create_document", {"title": "T", "content": "hello\n\nworld", "path": str(tmp_path / "d.docx")})
    assert r["ok"] is True
    assert (tmp_path / "d.docx").is_file()
    r = main._execute_tool("create_presentation", {"title": "T", "slides": ["s1", "s2"], "path": str(tmp_path / "p.pptx")})
    assert r["ok"] is True
    assert (tmp_path / "p.pptx").is_file()
    r = main._execute_tool("create_spreadsheet", {"rows": [["a", 1], ["b", 2]], "path": str(tmp_path / "s.xlsx")})
    assert r["ok"] is True
    assert (tmp_path / "s.xlsx").is_file()
    r = main._execute_tool("create_site", {"title": "T", "content": "hi", "path": str(tmp_path / "site")})
    assert r["ok"] is True
    assert (tmp_path / "site" / "index.html").is_file()


def test_db_tools(tmp_path):
    import sqlite3
    db = tmp_path / "t.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE t (a TEXT)")
    con.execute("INSERT INTO t VALUES ('x')")
    con.commit()
    con.close()
    r = main._execute_tool("db_tables", {"path": str(db)})
    assert r["ok"] is True and r["count"] == 1
    r = main._execute_tool("db_query", {"path": str(db), "sql": "SELECT * FROM t"})
    assert r["ok"] is True and r["rows"][0]["a"] == "x"
    r = main._execute_tool("db_query", {"path": str(db), "sql": "DELETE FROM t"})
    assert "error" in r


def test_browser_no_session_and_computer_gate():
    r = main._execute_tool("browser_text", {})
    assert "error" in r
    r = main._execute_tool("browser_close", {})
    assert r["ok"] is True
    r = main._execute_tool("computer_click", {"x": 1, "y": 2})
    assert "error" in r
