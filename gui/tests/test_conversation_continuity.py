import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import main


def _proxy_up(api):
    status = api.get_service_status()
    if not status.get("proxy"):
        import pytest

        pytest.skip("freellmpool proxy is down")
    return status


def test_conversation_round_trips_through_storage():
    turns = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"}]
    main._save_conversation(turns)
    assert main._load_conversation() == turns


def test_clear_conversation_empties_and_persists():
    api = main.Api()
    main.conversation_turns = [{"role": "user", "content": "old"}]
    main._save_conversation(main.conversation_turns)
    assert api.clear_conversation()["success"] is True
    assert main.conversation_turns == []
    assert main._load_conversation() == []


def test_conversation_context_includes_prior_turns():
    main.conversation_turns = [{"role": "user", "content": "My name is Alice"}]
    api = main.Api()
    ctx = api._conversation_context("chat")
    assert "My name is Alice" in ctx
    assert ctx.startswith("Recent conversation:")


def test_conversation_context_respects_char_limit():
    main.conversation_turns = [{"role": "user", "content": "x" * 5000}]
    api = main.Api()
    ctx = api._conversation_context("chat")
    assert ctx.startswith("Recent conversation:")
    assert "..." in ctx
    assert len(ctx) <= api.MAX_CONTEXT_CHARS + 100


def test_conversation_context_sends_only_last_turns():
    main.conversation_turns = [
        {"role": "user", "content": f"turn {i}"} for i in range(10)
    ]
    api = main.Api()
    ctx = api._conversation_context("chat")
    assert "turn 9" in ctx
    assert "turn 1" not in ctx


def test_run_query_records_turns():
    main.conversation_turns = []
    api = main.Api()
    result = api.run_query("hello", {"mode": "chat"})
    assert len(main.conversation_turns) == 2
    assert main.conversation_turns[0] == {"role": "user", "content": "hello"}
    assert main._load_conversation() == main.conversation_turns


def test_conversation_continuity_end_to_end():
    api = main.Api()
    _proxy_up(api)
    api.clear_conversation()
    first = api.run_query("Remember this token: ZEBRA42. Reply with OK.", {"mode": "chat"})
    assert first["success"] is True
    second = api.run_query("What token did I just give you? Reply with only the token.", {"mode": "chat"})
    assert second["success"] is True
    assert "ZEBRA42" in (second["output"] or "")
