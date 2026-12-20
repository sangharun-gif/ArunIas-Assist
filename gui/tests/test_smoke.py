import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import main


@pytest.fixture
def api():
    return main.Api()


def _proxy_up(api):
    status = api.get_service_status()
    if not status.get("proxy"):
        pytest.skip("freellmpool proxy is down")
    return status


def test_service_status(api):
    _proxy_up(api)
    status = api.get_service_status()
    assert status["proxy"] is True
    assert status["proxy_models"] > 0
    assert isinstance(status["ollama"], bool)


def test_start_proxy(api):
    _proxy_up(api)
    result = api.start_proxy()
    assert result["success"] is True


def test_chat(api):
    _proxy_up(api)
    result = api.run_query("Reply with one word: hello", {"mode": "chat"})
    assert result["success"] is True
    assert result["output"]


def test_skills(api):
    _proxy_up(api)
    result = api.get_skills()
    assert result["success"] is True
    assert result["output"]


def test_models(api):
    _proxy_up(api)
    result = api.scan_models()
    assert result["success"] is True
    assert result["output"]


def test_history(api):
    _proxy_up(api)
    api.run_query("Reply with one word: history", {"mode": "chat"})
    history = api.get_history()
    assert len(history) > 0
    assert history[0]["query"] == "Reply with one word: history"