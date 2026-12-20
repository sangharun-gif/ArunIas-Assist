import os
import sqlite3
import tempfile

import shared_tools


def test_artifact_path_traversal_blocked():
    with tempfile.TemporaryDirectory() as d:
        assert shared_tools.artifact_path("../evil.txt", "x.txt", d) is None


def test_url_allowed():
    assert shared_tools.url_allowed("https://example.com")
    assert not shared_tools.url_allowed("file:///etc/passwd")


def test_check_command_safety():
    assert shared_tools.check_command_safety("rm -rf /") is not None
    assert shared_tools.check_command_safety("echo hi") is None


def test_to_pywebview_adapter():
    res = shared_tools.to_pywebview({"ok": True, "path": "/tmp/x"})
    assert res["success"] is True
    assert res["path"] == "/tmp/x"
    err = shared_tools.to_pywebview({"error": "boom"})
    assert err["success"] is False
    assert err["message"] == "boom"


def test_create_document_and_db():
    with tempfile.TemporaryDirectory() as d:
        out = shared_tools.create_document("doc.docx", "Title", "hello", d)
        assert out["ok"] is True
        assert os.path.exists(out["path"])

        db = os.path.join(d, "t.db")
        con = sqlite3.connect(db)
        con.execute("CREATE TABLE t(a TEXT)")
        con.execute("INSERT INTO t VALUES('x')")
        con.commit()
        con.close()
        tabs = shared_tools.db_tables(db)
        assert tabs["ok"] is True
        q = shared_tools.db_query(db, "SELECT * FROM t")
        assert q["ok"] is True
        assert q["rows"][0]["a"] == "x"

def test_path_traversal_variants():
    with tempfile.TemporaryDirectory() as d:
        for bad in ["../x", "a/../b", "..\\x", "a/../../b"]:
            assert shared_tools.artifact_path(bad, "x.txt", d) is None
