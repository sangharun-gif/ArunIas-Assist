import shutil
import tempfile
from pathlib import Path

import main


def test_agents_md_create_and_read(tmp_path):
    api = main.Api()
    d = tmp_path / "proj"
    d.mkdir()
    r = api.create_agents_md(str(d))
    assert r["success"] is True
    assert Path(r["path"]).exists()
    r2 = api.read_agents_md(str(d))
    assert r2["success"] is True
    assert "AGENTS.md" in r2["content"] or "Project" in r2["content"]


def test_plan_mode_blocks_writes(tmp_path):
    api = main.Api()
    api.set_plan_mode(True)
    assert api._plan_mode_enabled() is True
    r = api._agent_execute_tool("write_file", {"path": str(tmp_path / "x.txt"), "content": "hi"})
    assert "Plan mode" in r.get("error", "")
    api.set_plan_mode(False)
    assert api._plan_mode_enabled() is False


def test_artifacts_save_and_list(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "STANDALONE_DIR", tmp_path)
    api = main.Api()
    r = api.save_artifact("note", "hello")
    assert r["success"] is True
    assert Path(r["path"]).exists()
    r2 = api.list_artifacts()
    assert r2["success"] is True
    assert any("note" in x for x in r2["items"])


def test_compress_conversation(monkeypatch):
    api = main.Api()
    main.conversation_turns = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"}]
    monkeypatch.setattr(api, "_local_chat", lambda messages, max_tokens=300, temperature=0.2: "short summary")
    r = api.compress_conversation()
    assert r["success"] is True
    assert r["output"] == "short summary"
    assert main.conversation_turns == []
    main.conversation_turns = []
    main.conversation_summary = ""


def test_browser_check_data_url():
    api = main.Api()
    url = "data:text/html,<html><head><title>T</title></head><body>Hello world</body></html>"
    r = api.browser_check(url)
    assert r["success"] is True
    assert r["title"] == "T"
    assert "Hello world" in r["text"]


def test_browser_screenshot_data_url(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "STANDALONE_DIR", tmp_path)
    api = main.Api()
    url = "data:text/html,<html><body>shot</body></html>"
    r = api.browser_screenshot(url)
    assert r["success"] is True
    from pathlib import Path
    assert Path(r["path"]).exists()
    assert Path(r["path"]).stat().st_size > 0


def test_conversation_summary_persist(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CONVERSATION_PATH", tmp_path / "conversation.json")
    # reset global
    main.conversation_summary = ""
    main._save_conversation_summary("persisted summary")
    assert main._load_conversation_summary() == "persisted summary"
    main.conversation_summary = ""


def test_mission_completes_on_done(monkeypatch):
    api = main.Api()
    monkeypatch.setattr(api, "run_agent", lambda prompt: {"success": True, "output": "DONE"})
    monkeypatch.setattr(api, "run_tests", lambda path: {"success": False})
    r = api.mission("do thing", ".", 2)
    assert r["success"] is True
    assert r["iterations"] == 1


def test_mission_max_iterations(monkeypatch):
    api = main.Api()
    monkeypatch.setattr(api, "run_agent", lambda prompt: {"success": True, "output": "not done"})
    monkeypatch.setattr(api, "run_tests", lambda path: {"success": False})
    r = api.mission("do thing", ".", 2)
    assert r["success"] is False
    assert r["iterations"] == 2


def test_subagent_returns_result(monkeypatch):
    api = main.Api()
    monkeypatch.setattr(api, "_agent_chat", lambda messages, model=None: ("summary text", model or "summary text"))
    r = api.subagent("summarize", "some context")
    assert r["success"] is True
    assert r["output"] == "summary text"


def test_subagent_empty_task():
    api = main.Api()
    r = api.subagent("")
    assert r["success"] is False

def test_subagent_model_selection(monkeypatch):
    api = main.Api()
    captured = {}
    def fake(messages, model=None):
        captured["model"] = model
        return "model output", model
    monkeypatch.setattr(api, "_agent_chat", fake)
    r = api.subagent("do task", model="gpt-4")
    assert r["success"] is True
    assert r["output"] == "model output"
    assert captured["model"] == "gpt-4"

def test_define_subagent_model(monkeypatch):
    api = main.Api()
    api.define_subagent("coder", role="coder", model="gpt-4")
    captured = {}
    def fake(messages, model=None):
        captured["model"] = model
        return "ok", model
    monkeypatch.setattr(api, "_agent_chat", fake)
    r = api.run_subagent("coder", "write code")
    assert r["success"] is True
    assert captured["model"] == "gpt-4"

def test_subagent_invalid_model_fallback(monkeypatch):
    api = main.Api()
    api._load_config = lambda: {"agent_model": "default-model", "models": ["gpt-4"]}
    monkeypatch.setattr(api, "_agent_chat", lambda messages, model=None: ("out", model or "out"))
    r = api.subagent("task", model="bad-model")
    assert r["success"] is True
    assert r["model"] == "default-model"

def test_subagent_result_reports_model(monkeypatch):
    api = main.Api()
    monkeypatch.setattr(api, "_agent_chat", lambda messages, model=None: ("out", model or "out"))
    r = api.subagent("task", model="gpt-4")
    assert r["success"] is True
    assert r["model"] == "gpt-4"

def test_subagent_role_model_default(monkeypatch):
    api = main.Api()
    api._load_config = lambda: {
        "agent_model": "default-model",
        "models": ["gpt-4", "gpt-4o-mini"],
        "subagent_role_models": {"coder": "gpt-4"},
    }
    captured = {}
    def fake(messages, model=None):
        captured["model"] = model
        return "ok", model
    monkeypatch.setattr(api, "_agent_chat", fake)
    r = api.subagent("write code", role="coder")
    assert r["success"] is True
    assert r["model"] == "gpt-4"
    assert captured["model"] == "gpt-4"

def test_subagent_role_model_invalid_fallback(monkeypatch):
    api = main.Api()
    api._load_config = lambda: {
        "agent_model": "default-model",
        "models": ["gpt-4"],
        "subagent_role_models": {"writer": "missing-model"},
    }
    monkeypatch.setattr(api, "_agent_chat", lambda messages, model=None: ("out", model or "out"))
    r = api.subagent("write text", role="writer")
    assert r["success"] is True
    assert r["model"] == "default-model"

def test_subagent_fallback_warns_once_in_chat(monkeypatch):
    api = main.Api()
    api._load_config = lambda: {
        "agent_model": "default-model",
        "models": ["gpt-4"],
        "subagent_role_models": {"writer": "missing-model"},
    }
    class FakeWindow:
        def __init__(self):
            self.calls = []
        def evaluate_js(self, script):
            self.calls.append(script)
    win = FakeWindow()
    monkeypatch.setattr(main, "main_window", win)
    monkeypatch.setattr(api, "_agent_chat", lambda messages, model=None: ("out", model or "out"))
    api.subagent("write text", role="writer")
    assert len(win.calls) == 1
    assert "missing-model" in win.calls[0]
    assert "default-model" in win.calls[0]
    api.subagent("write text", role="writer")
    assert len(win.calls) == 1

def test_agent_run_warns_when_saved_agent_model_unknown(monkeypatch):
    api = main.Api()
    api._load_config = lambda: {"agent_model": "missing-model", "models": ["gpt-4"]}
    class FakeWindow:
        def __init__(self):
            self.calls = []
        def evaluate_js(self, script):
            self.calls.append(script)
    win = FakeWindow()
    monkeypatch.setattr(main, "main_window", win)
    used = {}

    def fake_chat(messages, model=None):
        used["model"] = model
        return "done", model

    monkeypatch.setattr(api, "_agent_chat", fake_chat)
    r = api.run_agent("hi")
    assert r["success"] is True
    assert used["model"] == "gpt-4"
    assert len(win.calls) == 1
    assert "missing-model" in win.calls[0]
    assert "gpt-4" in win.calls[0]
    assert "Last run model: gpt-4 (agent); saved: missing-model" in api.get_status()["output"]

def test_status_hides_role_label_when_it_equals_model_name(monkeypatch):
    api = main.Api()
    api._load_config = lambda: {"agent_model": "agent", "models": ["agent"]}
    monkeypatch.setattr(api, "_agent_chat", lambda messages, model=None: ("done", model or "done"))
    monkeypatch.setattr(main, "main_window", None)
    r = api.run_agent("hi")
    assert r["success"] is True
    out = api.get_status()["output"]
    assert "Last run model: agent" in out
    assert "agent (agent)" not in out

def test_status_shows_model_reported_by_proxy(monkeypatch):
    api = main.Api()
    api._load_config = lambda: {"agent_model": "missing-model", "models": ["gpt-4"]}
    monkeypatch.setattr(main, "main_window", None)

    def fake_chat(messages, model=None):
        return "done", "real-model"

    monkeypatch.setattr(api, "_agent_chat", fake_chat)
    api.run_agent("hi")
    out = api.get_status()["output"]
    assert "Last run model: real-model (agent); saved: missing-model" in out
    assert "Last run model: gpt-4" not in out

def test_status_shows_model_used_by_last_run(monkeypatch):
    api = main.Api()
    api._load_config = lambda: {
        "agent_model": "default-model",
        "models": ["gpt-4"],
        "subagent_role_models": {"writer": "missing-model"},
    }
    monkeypatch.setattr(api, "_agent_chat", lambda messages, model=None: ("out", model or "out"))
    api.subagent("write text", role="writer")
    out = api.get_status()["output"]
    assert "Last run model: default-model (writer); saved: missing-model" in out

def test_save_model_config_rejects_unknown_role_model():
    api = main.Api()
    api._save_config({"models": ["gpt-4"], "agent_model": "gpt-4"})
    r = api.save_model_config(role_models={"coder": "gpt-5-typo"})
    assert r["success"] is False
    assert "gpt-5-typo" in r["message"]
    assert "subagent_role_models" not in api._load_config()

def test_save_model_config_rejects_unknown_role():
    api = main.Api()
    api._save_config({"models": ["gpt-4"], "agent_model": "gpt-4"})
    r = api.save_model_config(role_models={"writeer": "gpt-4"})
    assert r["success"] is False
    assert "writeer" in r["message"]

def test_save_model_config_rejects_unknown_agent_model():
    api = main.Api()
    api._save_config({"models": ["gpt-4"], "agent_model": "gpt-4"})
    r = api.save_model_config(agent_model="gpt-4x")
    assert r["success"] is False
    assert "gpt-4x" in r["message"]
    assert api._load_config()["agent_model"] == "gpt-4"

def test_save_model_config_valid_then_run_uses_role_model(monkeypatch):
    api = main.Api()
    api._save_config({"models": ["gpt-4", "gpt-4o-mini"], "agent_model": "gpt-4o-mini"})
    r = api.save_model_config(role_models={"coder": "gpt-4"})
    assert r["success"] is True
    captured = {}
    def fake(messages, model=None):
        captured["model"] = model
        return "ok", model
    monkeypatch.setattr(api, "_agent_chat", fake)
    res = api.subagent("write code", role="coder")
    assert res["success"] is True
    assert res["model"] == "gpt-4"
    assert captured["model"] == "gpt-4"

def test_get_model_config_returns_saved_values(monkeypatch):
    api = main.Api()
    monkeypatch.setattr(api, "_reachable_models", lambda: [])
    api._save_config({"agent_model": "gpt-4", "subagent_role_models": {"coder": "gpt-4o-mini"}})
    r = api.get_model_config()
    assert r["success"] is True
    assert r["agent_model"] == "gpt-4"
    assert r["subagent_role_models"]["coder"] == "gpt-4o-mini"
    assert "coder" in r["roles"]

def test_get_model_config_refresh_uses_reachable_models(monkeypatch):
    api = main.Api()
    api._save_config({"models": ["gpt-4"], "agent_model": "gpt-4"})
    monkeypatch.setattr(api, "_reachable_models", lambda: ["gpt-4", "gpt-4o"])
    assert api.get_model_config()["models"] == ["gpt-4"]
    assert api.get_model_config(True)["models"] == ["gpt-4", "gpt-4o"]

def test_save_model_config_adds_new_reachable_model(monkeypatch):
    api = main.Api()
    api._save_config({"models": ["gpt-4"], "agent_model": "gpt-4"})
    monkeypatch.setattr(api, "_reachable_models", lambda: ["gpt-4", "gpt-4o"])
    r = api.save_model_config(agent_model="gpt-4o")
    assert r["success"] is True
    assert api._load_config()["models"] == ["gpt-4", "gpt-4o"]

def test_get_model_config_falls_back_to_reachable_models(monkeypatch):
    api = main.Api()
    monkeypatch.setattr(api, "get_local_models", lambda: ["llama3", "gpt-4"])
    def offline(*args, **kwargs):
        raise OSError("proxy offline")
    monkeypatch.setattr(main.urllib.request, "urlopen", offline)
    r = api.get_model_config()
    assert r["success"] is True
    assert r["models"] == ["gpt-4", "llama3"]

def test_save_model_config_clears_role_with_empty_value():
    api = main.Api()
    api._save_config({"models": ["gpt-4"], "agent_model": "gpt-4", "subagent_role_models": {"coder": "gpt-4"}})
    r = api.save_model_config(role_models={"coder": ""})
    assert r["success"] is True
    assert "coder" not in api._load_config()["subagent_role_models"]

def test_save_model_config_rejects_bad_name_on_fresh_config(monkeypatch):
    api = main.Api()
    monkeypatch.setattr(api, "_reachable_models", lambda: ["gpt-4"])
    r = api.save_model_config(agent_model="bad-model")
    assert r["success"] is False
    assert "bad-model" in r["message"]
    assert api._load_config() == {}

def test_save_model_config_saves_reachable_models(monkeypatch):
    api = main.Api()
    monkeypatch.setattr(api, "_reachable_models", lambda: ["gpt-4", "gpt-4o-mini"])
    r = api.save_model_config(agent_model="gpt-4")
    assert r["success"] is True
    assert api._load_config()["models"] == ["gpt-4", "gpt-4o-mini"]

def test_save_model_config_rejects_name_without_reachable_models(monkeypatch):
    api = main.Api()
    monkeypatch.setattr(api, "_reachable_models", lambda: [])
    r = api.save_model_config(agent_model="anything")
    assert r["success"] is False
    assert "anything" in r["message"]
    assert "no model is reachable" in r["message"]
    assert api._load_config() == {}

def test_save_model_config_allows_empty_name_without_reachable_models(monkeypatch):
    api = main.Api()
    monkeypatch.setattr(api, "_reachable_models", lambda: [])
    r = api.save_model_config(agent_model="")
    assert r["success"] is True

def test_set_model_command_checks_reachable_models(monkeypatch):
    api = main.Api()
    monkeypatch.setattr(api, "_reachable_models", lambda: ["gpt-4"])
    r = api.run_query("atur model typo")
    assert r["success"] is False
    assert "typo" in r["message"]

def test_set_model_command_rejects_bad_name():
    api = main.Api()
    api._save_config({"models": ["gpt-4"], "agent_model": "gpt-4"})
    r = api.run_query("atur model gpt-4x")
    assert r["success"] is False
    assert "gpt-4x" in r["message"]
    assert api._load_config()["agent_model"] == "gpt-4"

def test_set_model_command_saves_agent_model():
    api = main.Api()
    api._save_config({"models": ["gpt-4", "gpt-4o-mini"], "agent_model": "gpt-4o-mini"})
    r = api.run_query("set model gpt-4")
    assert r["success"] is True
    assert api._load_config()["agent_model"] == "gpt-4"

def test_set_model_command_saves_role_model(monkeypatch):
    api = main.Api()
    api._save_config({"models": ["gpt-4", "gpt-4o-mini"], "agent_model": "gpt-4o-mini"})
    r = api.run_query("atur model coder gpt-4")
    assert r["success"] is True
    assert api._load_config()["subagent_role_models"]["coder"] == "gpt-4"
    captured = {}
    def fake(messages, model=None):
        captured["model"] = model
        return "ok", model
    monkeypatch.setattr(api, "_agent_chat", fake)
    res = api.subagent("write code", role="coder")
    assert res["model"] == "gpt-4"
    assert captured["model"] == "gpt-4"

def test_subagent_explicit_model_overrides_role_default(monkeypatch):
    api = main.Api()
    api._load_config = lambda: {
        "agent_model": "default-model",
        "models": ["gpt-4", "gpt-4o-mini"],
        "subagent_role_models": {"reviewer": "gpt-4"},
    }
    captured = {}
    def fake(messages, model=None):
        captured["model"] = model
        return "ok", model
    monkeypatch.setattr(api, "_agent_chat", fake)
    r = api.subagent("review code", role="reviewer", model="gpt-4o-mini")
    assert r["success"] is True
    assert r["model"] == "gpt-4o-mini"
    assert captured["model"] == "gpt-4o-mini"


def test_snapshot_and_rollback(tmp_path, monkeypatch):
    import main as m
    f = tmp_path / "a.txt"
    f.write_text("hello", encoding="utf-8")
    api = m.Api()
    monkeypatch.setattr(m, "_get_project", lambda: str(tmp_path))
    r = api.snapshot([str(f)])
    assert r["success"] is True
    f.write_text("changed", encoding="utf-8")
    r2 = api.rollback()
    assert r2["success"] is True
    assert f.read_text(encoding="utf-8") == "hello"


def test_parse_tool_call_code_fence():
    api = main.Api()
    text = "```json\n{\"tool\": \"read_file\", \"args\": {\"path\": \"x\"}}\n```"
    r = api._parse_tool_call(text)
    assert r is not None
    assert r["tool"] == "read_file"



def test_project_read_only_blocks_writes(tmp_path, monkeypatch):
    api = main.Api()
    monkeypatch.setattr(api, "_agent_confirm", lambda msg: True)
    proj = tmp_path / "proj"
    proj.mkdir()
    api.set_project(str(proj))
    api.set_project_read_only(True)
    assert api.is_project_read_only()["enabled"] is True
    r = api._agent_execute_tool("write_file", {"path": str(proj / "x.txt"), "content": "hi"})
    assert "Read-only" in r.get("error", "")
    # Reads remain available.
    (proj / "x.txt").write_text("hi", encoding="utf-8")
    r2 = api._agent_execute_tool("read_file", {"path": str(proj / "x.txt")})
    assert r2.get("success") is True
    api.set_project_read_only(False)
    assert api.is_project_read_only()["enabled"] is False
    r3 = api._agent_execute_tool("write_file", {"path": str(proj / "y.txt"), "content": "hi"})
    assert r3.get("success") is True


def test_project_read_only_scoped_to_project(tmp_path, monkeypatch):
    api = main.Api()
    monkeypatch.setattr(api, "_agent_confirm", lambda msg: True)
    proj = tmp_path / "proj"
    other = tmp_path / "other"
    proj.mkdir()
    other.mkdir()
    api.set_project(str(proj))
    api.set_project_read_only(True)
    # A different project is not blocked.
    r = api._agent_execute_tool("write_file", {"path": str(other / "z.txt"), "content": "hi"})
    assert r.get("success") is True


def test_auto_test_runs_after_write(tmp_path, monkeypatch):
    api = main.Api()
    monkeypatch.setattr(main, "CONFIG_PATH", tmp_path / "config.json")
    api.set_auto_test_after_edit(True)
    monkeypatch.setattr(api, "_agent_confirm", lambda msg: True)
    calls = {"n": 0}

    def fake_tests(path):
        calls["n"] += 1
        return {"success": True, "output": "ok", "path": path}

    monkeypatch.setattr(api, "run_tests", fake_tests)
    seq = {"n": 0}

    def fake_chat(messages, model=None):
        seq["n"] += 1
        if seq["n"] == 1:
            return '{"tool":"write_file","args":{"path":"' + str(tmp_path / "x.txt") + '","content":"hi"}}', model
        return "done", model

    monkeypatch.setattr(api, "_agent_chat", fake_chat)
    monkeypatch.setattr(api, "_agent_execute_tool", lambda name, args: {"success": True} if name == "write_file" else {"ok": True})
    import main as m
    m.main_window = None
    r = api.run_agent("hi")
    assert r["success"] is True
    assert calls["n"] == 1


def test_integration_registry_crud(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CONFIG_PATH", tmp_path / "config.json")
    api = main.Api()
    assert api.list_integrations()["items"] == []
    r = api.add_integration("srv", "python3", ["/tmp/x.py"])
    assert r["success"] is True
    assert api.get_integration("srv")["success"] is True
    assert api.list_integrations()["count"] == 1
    r2 = api.add_integration("srv", "python3", ["/tmp/y.py"])
    assert r2.get("updated") is True
    assert api.disable_integration("srv")["success"] is True
    assert any(not x.get("enabled") for x in api.list_integrations()["items"])
    api.enable_integration("srv", True)
    assert all(x.get("enabled") for x in api.list_integrations()["items"])
    assert api.remove_integration("srv")["success"] is True
    assert api.remove_integration("srv")["success"] is False


def test_integration_registry_persist(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CONFIG_PATH", tmp_path / "config.json")
    api = main.Api()
    api.add_integration("srv", "cmd", [])
    api2 = main.Api()
    assert api2.list_integrations()["count"] == 1
    assert api2.list_integrations()["items"][0]["name"] == "srv"


def test_mcp_stdio_client(tmp_path, monkeypatch):
    import sys

    monkeypatch.setattr(main, "CONFIG_PATH", tmp_path / "config.json")
    script = tmp_path / "fake_mcp.py"
    script.write_text(
        "import sys, json\n"
        "def send(o):\n"
        "    sys.stdout.write(json.dumps(o)+chr(10)); sys.stdout.flush()\n"
        "for line in sys.stdin:\n"
        "    line=line.strip()\n"
        "    if not line: continue\n"
        "    try: msg=json.loads(line)\n"
        "    except Exception: continue\n"
        "    m=msg.get('method'); mid=msg.get('id')\n"
        "    if m=='initialize': send({'jsonrpc':'2.0','id':mid,'result':{'protocolVersion':'2024-11-05','capabilities':{'tools':{}},'serverInfo':{'name':'fake','version':'1'}}})\n"
        "    elif m=='tools/list': send({'jsonrpc':'2.0','id':mid,'result':{'tools':[{'name':'echo','description':'echo text','inputSchema':{'type':'object'}}]}})\n"
        "    elif m=='tools/call':\n"
        "        args=msg.get('params',{}).get('arguments',{})\n"
        "        send({'jsonrpc':'2.0','id':mid,'result':{'content':[{'type':'text','text':args.get('text','')}]}})\n",
        encoding="utf-8",
    )
    api = main.Api()
    r = api.add_integration("fake", sys.executable, [str(script)])
    assert r["success"] is True
    conn = api.connect_integration("fake")
    assert conn["success"] is True
    assert conn["tools"][0]["name"] == "echo"
    tools = api.mcp_list_tools("fake")
    assert tools["success"] is True
    assert tools["tools"][0]["name"] == "echo"
    call = api.mcp_call_tool("fake", "echo", {"text": "hello"})
    assert call["success"] is True
    assert call["text"] == "hello"
    assert api.mcp_status("fake")["connected"] is True
    api.disconnect_integration("fake")
    assert api.mcp_status("fake")["connected"] is False


def test_mcp_invalid_command(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CONFIG_PATH", tmp_path / "config.json")
    api = main.Api()
    api.add_integration("bad", "definitely-not-a-real-command-xyz", [])
    r = api.connect_integration("bad")
    assert r["success"] is False


def _write_fake_mcp_script(path, sleep_on_call=False):
    lines = [
        "import sys, json",
        "def send(o):",
        "    sys.stdout.write(json.dumps(o)+chr(10)); sys.stdout.flush()",
        "for line in sys.stdin:",
        "    line=line.strip()",
        "    if not line: continue",
        "    try: msg=json.loads(line)",
        "    except Exception: continue",
        "    m=msg.get('method'); mid=msg.get('id')",
        "    if m=='initialize': send({'jsonrpc':'2.0','id':mid,'result':{'protocolVersion':'2024-11-05','capabilities':{'tools':{}},'serverInfo':{'name':'fake','version':'1'}}})",
        "    elif m=='tools/list': send({'jsonrpc':'2.0','id':mid,'result':{'tools':[{'name':'echo','description':'echo text','inputSchema':{'type':'object'}}]}})",
        "    elif m=='tools/call':",
    ]
    if sleep_on_call:
        lines.append("        import time; time.sleep(5)")
    else:
        lines.append("        args=msg.get('params',{}).get('arguments',{})")
        lines.append("        send({'jsonrpc':'2.0','id':mid,'result':{'content':[{'type':'text','text':args.get('text','')}]}})")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_mcp_client_startup_and_cleanup(tmp_path):
    import sys

    script = tmp_path / "fake_mcp.py"
    _write_fake_mcp_script(script)
    client = main._MCPClient({"name": "fake", "command": sys.executable, "args": [str(script)], "env": {}})
    r = client.start()
    assert r["success"] is True
    assert client.initialized is True
    assert client.proc is not None
    assert client.proc.poll() is None
    proc = client.proc
    client.stop()
    assert client.initialized is False
    assert client.proc is None
    assert proc.poll() is not None


def test_mcp_client_startup_failure():
    client = main._MCPClient({"name": "bad", "command": "definitely-not-a-real-command-xyz", "args": []})
    r = client.start()
    assert r["success"] is False
    assert client.initialized is False
    assert client.proc is None


def test_mcp_client_call(tmp_path):
    import sys

    script = tmp_path / "fake_mcp.py"
    _write_fake_mcp_script(script)
    client = main._MCPClient({"name": "fake", "command": sys.executable, "args": [str(script)], "env": {}})
    assert client.start()["success"] is True
    tools = client.list_tools()
    assert tools["success"] is True
    assert tools["tools"][0]["name"] == "echo"
    call = client.call_tool("echo", {"text": "hello"})
    assert call["success"] is True
    assert call["text"] == "hello"
    client.stop()


def test_mcp_client_timeout(tmp_path):
    import sys

    script = tmp_path / "slow_mcp.py"
    _write_fake_mcp_script(script, sleep_on_call=True)
    client = main._MCPClient({"name": "slow", "command": sys.executable, "args": [str(script)], "env": {}})
    assert client.start()["success"] is True
    result = client.call_tool("echo", {"text": "hello"}, timeout=0.2)
    assert result["success"] is False
    client.stop()
