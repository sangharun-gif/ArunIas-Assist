import os
import shutil
import tempfile
from pathlib import Path

import main
import pytest


@pytest.fixture
def workdir():
    # The app blocks /var, and pytest's tmp_path lives under /var. Use /tmp.
    d = Path(tempfile.mkdtemp(prefix="ai-agent-files-", dir="/tmp"))
    try:
        yield d
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_list_files(workdir):
    d = workdir / "folder"
    d.mkdir()
    (d / "a.txt").write_text("hi", encoding="utf-8")
    (d / "sub").mkdir()
    api = main.Api()
    r = api.list_files(str(d))
    assert r["success"] is True
    names = [e["name"] for e in r["entries"]]
    assert "a.txt" in names
    assert "sub" in names


def test_list_files_missing():
    api = main.Api()
    r = api.list_files("/no/such/folder")
    assert r["success"] is False


def test_read_file_text(workdir):
    path = workdir / "note.txt"
    path.write_text("file content here", encoding="utf-8")
    api = main.Api()
    r = api.read_file_text(str(path))
    assert r["success"] is True
    assert "file content here" in r["text"]


def test_copy_file(workdir):
    src = workdir / "src.txt"
    dst = workdir / "dst.txt"
    src.write_text("copy me", encoding="utf-8")
    api = main.Api()
    r = api.copy_file(str(src), str(dst))
    assert r["success"] is True
    assert os.path.exists(dst)
    assert dst.read_text(encoding="utf-8") == "copy me"


def test_move_file(workdir):
    src = workdir / "src.txt"
    dst = workdir / "dst.txt"
    src.write_text("move me", encoding="utf-8")
    api = main.Api()
    r = api.move_file(str(src), str(dst))
    assert r["success"] is True
    assert not os.path.exists(src)
    assert os.path.exists(dst)


def test_delete_file(workdir):
    path = workdir / "del.txt"
    path.write_text("delete me", encoding="utf-8")
    api = main.Api()
    r = api.delete_file(str(path))
    assert r["success"] is True
    assert not os.path.exists(path)


def test_delete_protected_path():
    api = main.Api()
    r = api.delete_file("/")
    assert r["success"] is False
    assert "Protected" in r["message"]


def test_delete_protected_contents():
    api = main.Api()
    r = api.delete_file("/System/SomeFile")
    assert r["success"] is False
    assert "Protected" in r["message"]


def test_move_protected_contents():
    api = main.Api()
    r = api.move_file("/System/SomeFile", "/tmp/x")
    assert r["success"] is False
    assert "Protected" in r["message"]


def test_move_protected_path():
    api = main.Api()
    r = api.move_file("/", "/tmp/x")
    assert r["success"] is False
    assert "Protected" in r["message"]
