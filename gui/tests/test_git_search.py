import shutil
import subprocess
import tempfile
from pathlib import Path

import main


def _git_repo():
    d = Path(tempfile.mkdtemp(prefix="ai-agent-git-", dir="/tmp"))
    subprocess.run(["git", "init", "-q"], cwd=d, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=d, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=d, check=True)
    (d / "a.txt").write_text("hi\n", encoding="utf-8")
    subprocess.run(["git", "add", "a.txt"], cwd=d, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "first"], cwd=d, check=True)
    (d / "a.txt").write_text("hi\nchange\n", encoding="utf-8")
    (d / "b.txt").write_text("second commit file\n", encoding="utf-8")
    subprocess.run(["git", "add", "b.txt"], cwd=d, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "second"], cwd=d, check=True)
    (d / "a.txt").write_text("hi\nchange\nmore\n", encoding="utf-8")
    return d


def test_git_status():
    d = _git_repo()
    try:
        api = main.Api()
        r = api.git_status(str(d))
        assert r["success"] is True
        assert "a.txt" in r["output"]
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_git_diff():
    d = _git_repo()
    try:
        api = main.Api()
        r = api.git_diff(str(d))
        assert r["success"] is True
        assert "more" in r["output"]
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_git_log_limit():
    d = _git_repo()
    try:
        api = main.Api()
        r = api.git_log(str(d), limit=1)
        assert r["success"] is True
        assert len(r["output"].splitlines()) == 1
        r2 = api.run_query(f"git log 2 {d}")
        assert r2["success"] is True
        assert len(r2["output"].splitlines()) == 2
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_search_code_finds_text():
    d = Path(tempfile.mkdtemp(prefix="ai-agent-search-", dir="/tmp"))
    try:
        (d / "a.py").write_text("def hello():\n    return 1\n", encoding="utf-8")
        (d / "b.txt").write_text("nothing here", encoding="utf-8")
        api = main.Api()
        r = api.search_code("hello", str(d))
        assert r["success"] is True
        assert r["count"] == 1
        assert "a.py:1" in r["output"]
        cmd = api.run_query(f"search code hello in {d}")
        assert cmd["success"] is True
        assert "a.py:1" in cmd["output"]
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_search_code_skips_binary_and_large():
    d = Path(tempfile.mkdtemp(prefix="ai-agent-search-", dir="/tmp"))
    try:
        (d / "text.txt").write_text("needle in text\n", encoding="utf-8")
        (d / "binary.bin").write_bytes(b"needle\x00binary")
        (d / "large.txt").write_text("needle " + ("x" * (1024 * 1024 + 10)), encoding="utf-8")
        api = main.Api()
        r = api.search_code("needle", str(d))
        assert r["success"] is True
        assert r["count"] == 1
        assert "text.txt:1" in r["output"]
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_git_add_folder_stages_all():
    d = _git_repo()
    try:
        (d / "a.txt").write_text("changed a\n", encoding="utf-8")
        (d / "b.txt").write_text("changed b\n", encoding="utf-8")
        api = main.Api()
        r = api.git_add(str(d))
        assert r["success"] is True
        st = api.git_status(str(d))["output"]
        assert "M  a.txt" in st
        assert "M  b.txt" in st
        subprocess.run(["git", "reset", "-q", "HEAD"], cwd=d, check=True)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_git_add_file_stages_one():
    d = _git_repo()
    try:
        (d / "a.txt").write_text("changed a\n", encoding="utf-8")
        (d / "b.txt").write_text("changed b\n", encoding="utf-8")
        api = main.Api()
        r = api.git_add(str(d / "a.txt"))
        assert r["success"] is True
        st = api.git_status(str(d))["output"]
        assert "M  a.txt" in st
        assert " M b.txt" in st
        subprocess.run(["git", "reset", "-q", "HEAD"], cwd=d, check=True)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_git_commit_creates_commit():
    d = _git_repo()
    try:
        (d / "a.txt").write_text("committed change\n", encoding="utf-8")
        api = main.Api()
        assert api.git_add(str(d))["success"] is True
        r = api.git_commit(str(d), "commit from test")
        assert r["success"] is True
        log = api.git_log(str(d), limit=1)["output"]
        assert "commit from test" in log
    finally:
        shutil.rmtree(d, ignore_errors=True)
