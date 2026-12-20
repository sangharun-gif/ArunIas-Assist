import json
import shutil
import tempfile
from pathlib import Path

import main


def test_audit_log_writes_record():
    api = main.Api()
    api._audit("test_event", {"foo": "bar"})
    assert main.AUDIT_LOG_PATH.exists()
    lines = main.AUDIT_LOG_PATH.read_text(encoding="utf-8").splitlines()
    assert lines
    record = json.loads(lines[-1])
    assert record["event"] == "test_event"
    assert record["foo"] == "bar"


def test_git_add_protected_path():
    api = main.Api()
    api._full_access_enabled = lambda: False
    r = api.git_add("/bin")
    assert r["success"] is False
    assert "Protected" in r["message"]


def test_git_commit_protected_path():
    api = main.Api()
    api._full_access_enabled = lambda: False
    r = api.git_commit("/bin", "msg")
    assert r["success"] is False
    assert "Protected" in r["message"]


def test_git_commit_empty_message():
    d = Path(tempfile.mkdtemp(prefix="ai-agent-f3-", dir="/tmp"))
    try:
        r = main.Api().git_commit(str(d), "")
        assert r["success"] is False
        assert "Empty commit message" in r["message"]
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_audit_truncation():
    api = main.Api()
    api._audit("big", {"text": "x" * 5000})
    lines = main.AUDIT_LOG_PATH.read_text(encoding="utf-8").splitlines()
    assert lines
    assert len(lines[-1]) <= 4000


def test_agent_git_add_requires_confirmation():
    api = main.Api()
    captured = {}

    def fake_confirm(message):
        captured["message"] = message
        return False

    api._agent_confirm = fake_confirm
    r = api._agent_execute_tool("git_add", {"path": ".", "files": "."})
    assert r.get("error") == "Cancelled by user"
    assert "Stage" in captured["message"]


def test_agent_git_commit_requires_confirmation():
    api = main.Api()
    captured = {}

    def fake_confirm(message):
        captured["message"] = message
        return False

    api._agent_confirm = fake_confirm
    r = api._agent_execute_tool("git_commit", {"path": ".", "message": "msg"})
    assert r.get("error") == "Cancelled by user"
    assert "Commit" in captured["message"]


def test_run_tests_protected_path():
    api = main.Api()
    api._full_access_enabled = lambda: False
    r = api.run_tests("/bin")
    assert r["success"] is False
    assert "Protected" in r["message"]


def test_audit_log_json_valid_after_truncation():
    import json
    api = main.Api()
    api._audit("big", {"text": "x" * 5000})
    for line in main.AUDIT_LOG_PATH.read_text(encoding="utf-8").splitlines():
        json.loads(line)
