import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import main
import pytest

# Tests must never write into the real image output folder. A queued image job
# runs in a worker thread that can outlive its test, after per-test
# monkeypatching is undone. So the default output folder points to a session
# temp folder that is removed at the end of the run.
SAFE_IMAGE_DIR = Path(tempfile.mkdtemp(prefix="ai-agent-test-images-"))
main.IMAGE_OUTPUT_DIR = SAFE_IMAGE_DIR

# The real always-on skill file lives in the project. Tests read it and append
# notes to it, so each test gets its own copy.
REAL_ALWAYS_ON_SKILL = main.ALWAYS_ON_SKILL


@pytest.fixture(scope="session", autouse=True)
def _remove_safe_image_dir():
    yield
    shutil.rmtree(SAFE_IMAGE_DIR, ignore_errors=True)


@pytest.fixture(autouse=True)
def offline_model_scan(monkeypatch):
    # Model checks must not use the real Ollama or proxy during tests.
    monkeypatch.setattr(main.Api, "get_local_models", lambda self: [])

    def offline(*args, **kwargs):
        raise OSError("network disabled in tests")

    monkeypatch.setattr(main.urllib.request, "urlopen", offline)


@pytest.fixture(autouse=True)
def isolate_app_data(tmp_path, monkeypatch):
    # Keep every test away from the real app data in ~/.ai-agent-kolaborasi.
    monkeypatch.setattr(main, "CONFIG_PATH", tmp_path / "config.json")
    monkeypatch.setattr(main, "MEMORY_PATH", tmp_path / "memory.json")
    monkeypatch.setattr(main, "CACHE_PATH", tmp_path / "cache.json")
    monkeypatch.setattr(main, "CONVERSATION_PATH", tmp_path / "conversation.json")
    monkeypatch.setattr(main, "AUDIT_LOG_PATH", tmp_path / "audit.log")
    monkeypatch.setattr(main, "SESSIONS_DIR", tmp_path / "sessions")
    monkeypatch.setattr(main, "INDEX_DIR", tmp_path / "indexes")
    monkeypatch.setattr(main, "CURRENT_SESSION_PATH", tmp_path / "current_session.json")
    monkeypatch.setattr(main, "CURRENT_PROJECT_PATH", tmp_path / "current_project.json")
    monkeypatch.setattr(main, "LORA_CONFIG_PATH", tmp_path / "custom_lora.json")
    skill_copy = tmp_path / "SKILL.md"
    if REAL_ALWAYS_ON_SKILL.exists():
        shutil.copyfile(REAL_ALWAYS_ON_SKILL, skill_copy)
    monkeypatch.setattr(main, "ALWAYS_ON_SKILL", skill_copy)
    main.conversation_turns = []
    main.conversation_summary = ""
    yield
    main.conversation_turns = []
    main.conversation_summary = ""
