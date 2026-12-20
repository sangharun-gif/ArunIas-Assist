import shutil
import tempfile
from pathlib import Path

import main


def test_sessions_isolated_per_project():
    d = Path(tempfile.mkdtemp(prefix="ai-agent-proj-", dir="/tmp"))
    try:
        p1 = d / "p1"
        p2 = d / "p2"
        p1.mkdir()
        p2.mkdir()
        main.CURRENT_PROJECT_PATH = d / "current_project.json"
        api = main.Api()
        api._full_access_enabled = lambda: False
        api.set_project(str(p1))
        s = api.create_session("P1Session")
        sid = s.get("id") or s.get("session", {}).get("id")
        api.set_project(str(p2))
        names = [x["name"] for x in api.list_sessions()["sessions"]]
        assert "P1Session" not in names
        api.set_project(str(p1))
        names = [x["name"] for x in api.list_sessions()["sessions"]]
        assert "P1Session" in names
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_audit_log_isolated_per_project():
    d = Path(tempfile.mkdtemp(prefix="ai-agent-proj-", dir="/tmp"))
    try:
        p1 = d / "p1"
        p2 = d / "p2"
        p1.mkdir()
        p2.mkdir()
        main.CURRENT_PROJECT_PATH = d / "current_project.json"
        main.AUDIT_LOG_PATH = d / "audit.log"
        api = main.Api()
        api._full_access_enabled = lambda: False
        api.set_project(str(p1))
        api._audit("event1", {"x": "one"})
        api.set_project(str(p2))
        api._audit("event2", {"x": "two"})
        # project1 audit should contain event1 only
        api.set_project(str(p1))
        text = main._audit_log_path().read_text(encoding="utf-8")
        assert "event1" in text
        assert "event2" not in text
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_config_memory_cache_isolated_per_project():
    d = Path(tempfile.mkdtemp(prefix="ai-agent-proj-", dir="/tmp"))
    try:
        p1 = d / "p1"
        p2 = d / "p2"
        p1.mkdir()
        p2.mkdir()
        main.CURRENT_PROJECT_PATH = d / "current_project.json"
        main.CONFIG_PATH = d / "config.json"
        main.MEMORY_PATH = d / "memory.json"
        main.CACHE_PATH = d / "cache.json"
        api = main.Api()
        api._full_access_enabled = lambda: False
        api.set_project(str(p1))
        api._save_config({"marker": "p1"})
        api.set_project(str(p2))
        assert api._load_config().get("marker") != "p1"
        api.set_project(str(p1))
        assert api._load_config().get("marker") == "p1"
    finally:
        shutil.rmtree(d, ignore_errors=True)
