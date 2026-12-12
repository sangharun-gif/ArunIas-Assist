import json
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _url_ok(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=3):
            return True
    except Exception:
        return False


FREELLMPOOL_URL = "http://127.0.0.1:8080/v1/models"
OLLAMA_URL = "http://127.0.0.1:11434/api/tags"


def test_service_status_smoke():
    import pytest

    if not _url_ok(FREELLMPOOL_URL):
        pytest.skip("freellmpool is not running")
    if not _url_ok(OLLAMA_URL):
        pytest.skip("Ollama is not running")

    with urllib.request.urlopen(FREELLMPOOL_URL, timeout=5) as resp:
        data = json.load(resp)
    assert "data" in data

    with urllib.request.urlopen(OLLAMA_URL, timeout=5) as resp:
        data = json.load(resp)
    assert "models" in data


def test_chat_smoke():
    if not _url_ok(FREELLMPOOL_URL):
        import pytest

        pytest.skip("freellmpool is not running")

    result = subprocess.run(
        [sys.executable, "main.py", "hello"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert result.returncode == 0, result.stderr
    assert "JAWABAN" in result.stdout