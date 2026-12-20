import shutil
import tempfile
from pathlib import Path

import main


def test_build_index():
    d = Path(tempfile.mkdtemp(prefix="ai-agent-f4-", dir="/tmp"))
    try:
        (d / "a.py").write_text("def hello():\n    return 1\n", encoding="utf-8")
        (d / "b.txt").write_text("nothing", encoding="utf-8")
        api = main.Api()
        r = api.build_index(str(d))
        assert r["success"] is True
        assert r["count"] == 2
        assert main.INDEX_DIR.exists()
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_search_code_uses_index():
    d = Path(tempfile.mkdtemp(prefix="ai-agent-f4-", dir="/tmp"))
    try:
        (d / "a.py").write_text("def hello():\n    return 1\n", encoding="utf-8")
        api = main.Api()
        assert api.build_index(str(d))["success"] is True
        r = api.search_code("hello", str(d))
        assert r["success"] is True
        assert r["count"] == 1
        assert "a.py:1" in r["output"]
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_index_commands():
    d = Path(tempfile.mkdtemp(prefix="ai-agent-f4-", dir="/tmp"))
    try:
        (d / "a.py").write_text("def hello():\n    return 1\n", encoding="utf-8")
        api = main.Api()
        api._full_access_enabled = lambda: False
        r = api.run_query(f"indeks proyek {d}")
        assert r["success"] is True
        assert "Indexed" in r["output"]
        r2 = api.run_query(f"search code hello in {d}")
        assert r2["success"] is True
        assert "a.py:1" in r2["output"]
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_search_performance_on_real_project():
    import time
    proj = str(Path(__file__).resolve().parents[1])
    api = main.Api()
    api._full_access_enabled = lambda: False
    start = time.time()
    r = api.search_code("def", proj)
    elapsed = time.time() - start
    assert r["success"] is True
    assert r["count"] > 0
    assert elapsed < 10


def test_stale_index_invalidates():
    d = __import__("pathlib").Path(__import__("tempfile").mkdtemp(prefix="ai-agent-stale-", dir="/tmp"))
    try:
        (d / "a.py").write_text("hello\n", encoding="utf-8")
        api = main.Api()
        assert api.build_index(str(d))["success"] is True
        # change an indexed file so its mtime becomes newer than the index
        import time
        time.sleep(0.02)
        (d / "a.py").write_text("changed\n", encoding="utf-8")
        r = api.search_code("changed", str(d))
        assert r["success"] is True
        assert r["count"] == 1
    finally:
        __import__("shutil").rmtree(d, ignore_errors=True)
