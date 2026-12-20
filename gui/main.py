#!/usr/bin/env python3.12
"""AI Agent Kolaborasi - PyWebView desktop app."""

import base64
import difflib
import hashlib
import ast
import json
import os
import queue
import random
import tempfile
import re
import shutil
import signal
import subprocess
import sys
# Repo root holds the shared_tools package used by both engine and GUI.
_ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT_DIR not in sys.path:
    sys.path.insert(0, _ROOT_DIR)
import shared_tools
import threading
import time
import urllib.request
import uuid
from pathlib import Path

_BG_PROCS = {}
_BROWSER_SESSION = {}
_APP_WINDOWS = {}
from typing import Any, Dict, List, Optional, Tuple

try:
    import webview
except Exception:  # optional GUI dependency (not needed for tests/CI)
    webview = None

from config import *

FREELLMPOOL_CMD = [sys.executable, "-m", "freellmpool"]

SUBAGENT_ROLES = {
    "general": "You are a focused subagent. Do only the requested narrow task. Be concise.",
    "researcher": "You are a research subagent. Find relevant facts and summarize them concisely. Prefer reading/searching over guessing.",
    "coder": "You are a coding subagent. Implement the requested change precisely and minimally. Run tests when useful.",
    "reviewer": "You are a code review subagent. Find bugs, risks, and improvements. Read-only by default.",
    "tester": "You are a testing subagent. Run or design tests and report pass/fail clearly.",
    "planner": "You are a planning subagent. Propose a clear, ordered plan. Read-only by default.",
    "writer": "You are a writing subagent. Produce clear documentation or artifacts.",
}

MODEL_SENTINELS = ("", "auto", "none", "default")

SUBAGENT_TOOL_SETS = {
    "researcher": ["read_file", "read_files", "list_files", "search_code", "browser_check", "fetch_url", "web_search"],
    "reviewer": ["read_file", "read_files", "list_files", "search_code", "git_diff", "git_status", "git_log"],
    "planner": ["read_file", "read_files", "list_files", "search_code", "detect_environment", "project_context"],
    "tester": ["read_file", "read_files", "list_files", "search_code", "run_tests"],
    "coder": None,
    "writer": ["read_file", "read_files", "list_files", "save_artifact"],
    "general": None,
}
SEARCH_SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
MAX_SEARCH_BYTES = 1024 * 1024

def _ssl_context():
    try:
        import certifi
        import ssl
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return None

proxy_process: Optional[subprocess.Popen] = None
main_window = None  # type: Optional[Any]

def _read_current_session_id() -> Optional[str]:
    try:
        if CURRENT_SESSION_PATH.exists():
            data = json.loads(CURRENT_SESSION_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                sid = data.get("id") or data.get("current") or data.get("session_id")
                if sid:
                    return str(sid)
            if isinstance(data, str) and data.strip():
                return data.strip()
    except Exception:
        pass
    return None


def _write_current_session_id(sid: Optional[str]) -> None:
    try:
        CURRENT_SESSION_PATH.parent.mkdir(parents=True, exist_ok=True)
        if sid is None:
            try:
                CURRENT_SESSION_PATH.unlink()
            except FileNotFoundError:
                pass
            return
        CURRENT_SESSION_PATH.write_text(json.dumps({"id": sid}, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def _project_key(path: str = None) -> str:
    if path is None:
        path = _get_project()
    if not path:
        return ""
    try:
        return hashlib.sha256(str(Path(path).expanduser().resolve()).encode("utf-8")).hexdigest()[:16]
    except Exception:
        return ""


def _get_project() -> str:
    try:
        if CURRENT_PROJECT_PATH.exists():
            return json.loads(CURRENT_PROJECT_PATH.read_text(encoding="utf-8")).get("path", "")
    except Exception:
        pass
    return ""


def _set_project(path: str) -> Dict[str, Any]:
    p = Path(path or "").expanduser()
    if not p.exists():
        return {"success": False, "message": "Folder not found", "path": str(p)}
    try:
        CURRENT_PROJECT_PATH.parent.mkdir(parents=True, exist_ok=True)
        CURRENT_PROJECT_PATH.write_text(json.dumps({"path": str(p.resolve())}, ensure_ascii=False), encoding="utf-8")
    except Exception as e:
        return {"success": False, "message": str(e), "path": str(p)}
    return {"success": True, "message": "Project set", "path": str(p.resolve())}


def _sessions_dir() -> Path:
    base = Path(SESSIONS_DIR)
    key = _project_key()
    if key:
        return base / key
    return base


def _audit_log_path() -> Path:
    return _project_file(AUDIT_LOG_PATH)


def _project_file(global_path) -> Path:
    base = Path(global_path)
    key = _project_key()
    if key:
        return base.parent / key / base.name
    return base


def _config_path() -> Path:
    return _project_file(CONFIG_PATH)


def _memory_path() -> Path:
    return _project_file(MEMORY_PATH)


def _cache_path() -> Path:
    return _project_file(CACHE_PATH)


def _conversation_path() -> Path:
    return _project_file(CONVERSATION_PATH)


def _session_file(sid: str) -> Path:
    return _sessions_dir() / f"{sid}.json"


def _load_session_obj(sid: str) -> Optional[Dict[str, Any]]:
    try:
        p = _session_file(sid)
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return None


def _save_session_obj(session: Dict[str, Any]) -> None:
    try:
        _sessions_dir().mkdir(parents=True, exist_ok=True)
        sid = str(session.get("id") or "")
        if not sid:
            return
        session = dict(session)
        session["id"] = sid
        session["turns"] = list(session.get("turns", []))[-100:]
        session["updated"] = time.time()
        _session_file(sid).write_text(json.dumps(session, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def _load_conversation() -> List[Dict[str, str]]:
    sid = _read_current_session_id()
    if sid:
        session = _load_session_obj(sid)
        if session is not None:
            turns = session.get("turns", [])
            if isinstance(turns, list):
                return [x for x in turns if isinstance(x, dict) and "role" in x and "content" in x]
    try:
        if _conversation_path().exists():
            data = json.loads(_conversation_path().read_text(encoding="utf-8"))
            if isinstance(data, list):
                return [x for x in data if isinstance(x, dict) and "role" in x and "content" in x]
    except Exception:
        pass
    return []


def _save_conversation(turns: List[Dict[str, str]]) -> None:
    turns = [x for x in (turns or []) if isinstance(x, dict) and "role" in x and "content" in x][-100:]
    sid = _read_current_session_id()
    if sid:
        session = _load_session_obj(sid)
        if session is None:
            session = {"id": sid, "name": sid, "turns": [], "created": time.time(), "updated": time.time()}
        session["turns"] = turns
        _save_session_obj(session)
    try:
        _conversation_path().parent.mkdir(parents=True, exist_ok=True)
        _conversation_path().write_text(json.dumps(turns, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def _conversation_summary_path() -> Path:
    return _conversation_path().with_name(_conversation_path().stem + "_summary.json")


def _load_conversation_summary() -> str:
    sid = _read_current_session_id()
    if sid:
        session = _load_session_obj(sid)
        if session is not None and isinstance(session.get("summary"), str):
            return session.get("summary", "")
    try:
        p = _conversation_summary_path()
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, str):
                return data
            if isinstance(data, dict):
                val = data.get("summary", "")
                return val if isinstance(val, str) else ""
    except Exception:
        pass
    return ""


def _save_conversation_summary(summary: str) -> None:
    sid = _read_current_session_id()
    if sid:
        session = _load_session_obj(sid)
        if session is None:
            session = {"id": sid, "name": sid, "turns": [], "created": time.time(), "updated": time.time()}
        session["summary"] = summary
        _save_session_obj(session)
    try:
        p = _conversation_summary_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"summary": summary}, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


query_history: List[Dict[str, Any]] = []
conversation_turns: List[Dict[str, str]] = _load_conversation()
conversation_summary: str = _load_conversation_summary()
pending_prompt: Optional[Dict[str, Any]] = None


class StatusMixin:
    def get_status(self) -> Dict[str, Any]:
        cfg = self._load_config()
        proxy = self._proxy_status()
        model = str(cfg.get("agent_model") or "auto")
        mem = self.get_memory_status()
        skill = self.get_always_on_status()
        cache = self.list_cache()
        lines = ["Status"]
        if proxy["on"]:
            lines.append(f"Proxy: on - port {PROXY_PORT}, models: {proxy['models']}")
        else:
            lines.append("Proxy: off - send 'start proxy'")
        lines.append(f"Model: {model} (agent; chat uses pool default)")
        if self._last_run_model:
            lines.append("Last run model: " + self._last_run_status())
        lines.append(self._local_status_line())
        vision = self._vision_model_name()
        lines.append("Vision model: " + (vision if vision else "off (run: ollama pull " + VISION_MODEL + ")"))
        cli = self._draw_things_cli()
        lines.append("Draw Things: " + ("ready - " + cli if cli else "off - install draw-things-cli"))
        image_model = str(cfg.get("image_model") or IMAGE_MODEL).strip()
        lines.append(f"Image model: {image_model}")
        avail = self._available_image_models()
        if avail:
            lines.append("Tersedia: " + ", ".join(avail))
        else:
            lines.append("Tersedia: (tidak ada model yang terdeteksi)")
        lines.append("Last failure: " + self._describe_failure())
        lines.append(f"Cache: {cache.get('count', 0)} answers, ~{cache.get('tokens_saved', 0)} tokens saved")
        lines.append(f"Memory: {'on' if mem['enabled'] else 'off'} - {mem['facts']} facts, {mem['summaries']} summaries")
        lines.append(f"Skill: {'on' if skill['enabled'] else 'off'} - " + ("file found" if skill["exists"] else "file missing"))
        lines.append(f"Full access: {'on' if self._full_access_enabled() else 'off'}")
        out = "\n".join(lines)
        return {"success": True, "output": out, "message": out}

class ServiceMixin:
    def _check_url(self, url: str, timeout: int = 3) -> bool:
        try:
            with urllib.request.urlopen(url, timeout=timeout):
                return True
        except Exception:
            return False

    def open_app_window(self, url: str) -> Dict[str, Any]:
        try:
            if not (isinstance(url, str) and url.strip()):
                return {"success": False, "message": "Empty URL"}
            url = url.strip()
            if not url.lower().startswith(("http://", "https://")):
                return {"success": False, "message": "Only http/https URLs are allowed"}
            def _open():
                global _APP_WINDOWS
                try:
                    w = webview.create_window("Perchance", url, width=1024, height=768)
                    _APP_WINDOWS["perchance"] = w
                except Exception as e:
                    _APP_WINDOWS["perchance_error"] = str(e)
            threading.Thread(target=_open, daemon=True).start()
            return {"success": True, "message": "Opened in app window"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def capture_window_screenshot(self, title_contains: str = "Perchance", path: str = "") -> Dict[str, Any]:
        try:
            import Quartz, subprocess
            wins = Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionOnScreenOnly, Quartz.kCGNullWindowID)
            target = None
            for w in wins:
                name = w.get("kCGWindowName")
                if name and title_contains.lower() in str(name).lower():
                    target = w.get("kCGWindowNumber")
                    break
            if target is None:
                return {"success": False, "message": "Window not found"}
            # bring to front if possible
            try:
                pw = _APP_WINDOWS.get("perchance")
                if pw is not None:
                    pw.on_top = True
            except Exception:
                pass
            out = shared_tools.artifact_path(path, f"screenshot-{int(time.time())}.png", str(self._outputs_dir()))
            if out is None:
                return {"success": False, "message": "Path traversal not allowed"}
            subprocess.run(["screencapture", "-l", str(target), out], check=True)
            try:
                pw = _APP_WINDOWS.get("perchance")
                if pw is not None:
                    pw.on_top = False
            except Exception:
                pass
            return {"success": True, "path": out, "message": "Screenshot saved"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def set_integration_env(self, name: str, key: str, value: str) -> Dict[str, Any]:
        name = str(name or "").strip()
        key = str(key or "").strip()
        if not name or not key:
            return {"success": False, "message": "Missing name or key"}
        items = self._integrations()
        for item in items:
            if str(item.get("name", "")).strip() == name:
                env = item.get("env")
                if not isinstance(env, dict):
                    env = {}
                env[key] = value
                item["env"] = env
                self._save_integrations(items)
                return {"success": True, "message": "Updated"}
        return {"success": False, "message": "Integration not found"}

    def agent_chat(self, prompt: str = "", model: str = "") -> Dict[str, Any]:
        prompt = str(prompt or "").strip()
        if not prompt:
            return {"success": False, "message": "Missing prompt"}
        try:
            answer, used = self._agent_chat([{"role": "user", "content": prompt}], model or None)
            return {"success": True, "answer": answer, "model": used}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def list_proxy_models(self) -> Dict[str, Any]:
        try:
            if not self._check_url(f"{PROXY_URL}/v1/models"):
                return {"success": False, "models": [], "message": "Proxy not available"}
            with urllib.request.urlopen(f"{PROXY_URL}/v1/models", timeout=5) as resp:
                data = json.load(resp)
            models = [m.get("id") for m in data.get("data", []) if m.get("id")]
            return {"success": True, "models": models}
        except Exception as e:
            return {"success": False, "models": [], "message": str(e)}


    def open_external_url(self, url: str) -> Dict[str, Any]:
        try:
            import webbrowser
            if not (isinstance(url, str) and url.strip()):
                return {"success": False, "message": "Empty URL"}
            url = url.strip()
            if not url.lower().startswith(("http://", "https://")):
                return {"success": False, "message": "Only http/https URLs are allowed"}
            webbrowser.open(url)
            return {"success": True, "message": "Opened in browser"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def get_service_status(self) -> Dict[str, Any]:
        proxy = self._check_url(f"{PROXY_URL}/v1/models")
        ollama = self._check_url("http://127.0.0.1:11434/api/tags")
        proxy_models = 0
        if proxy:
            try:
                with urllib.request.urlopen(f"{PROXY_URL}/v1/models", timeout=3) as resp:
                    data = json.load(resp)
                    proxy_models = len(data.get("data", []))
            except Exception:
                pass
        return {"proxy": proxy, "proxy_models": proxy_models, "ollama": ollama}

    def _proxy_status(self) -> Dict[str, Any]:
        if not self._check_url(f"{PROXY_URL}/v1/models"):
            return {"on": False, "models": 0}
        try:
            with urllib.request.urlopen(f"{PROXY_URL}/v1/models", timeout=3) as resp:
                data = json.load(resp)
            return {"on": True, "models": len(data.get("data", []))}
        except Exception:
            return {"on": True, "models": 0}

    def _record_failure(self, mode: str, error: str, code: int = 1) -> None:
        text = " ".join(str(error or "").split())
        self.last_failure = {
            "time": time.time(),
            "mode": mode,
            "code": code,
            "error": text[-240:] if text else "Unknown error",
        }

    def _describe_failure(self) -> str:
        f = self.last_failure
        if not f:
            return "none since start"
        when = time.strftime("%Y-%m-%d %H:%M", time.localtime(f.get("time", 0)))
        return f"{when} ({f.get('mode', '?')}, code {f.get('code', 0)}): {f.get('error', '')}"

    def start_proxy(self) -> Dict[str, Any]:
        global proxy_process
        if self._check_url(f"{PROXY_URL}/v1/models"):
            return {"success": True, "message": "Proxy already running"}
        if proxy_process and proxy_process.poll() is not None:
            proxy_process = None
        try:
            proxy_process = subprocess.Popen(
                FREELLMPOOL_CMD + ["proxy", "--port", str(PROXY_PORT), "--allow-no-auth"],
                cwd=str(STANDALONE_DIR),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env={**self._safe_env(), "PYTHONPATH": str(STANDALONE_DIR / "src"), "PYTHONUNBUFFERED": "1"},
            )
            for _ in range(15):
                time.sleep(1)
                if self._check_url(f"{PROXY_URL}/v1/models"):
                    return {"success": True, "message": "Proxy ready"}
            return {"success": False, "message": "Proxy timeout"}
        except Exception as e:
            return {"success": False, "message": f"Error: {e}"}

    def stop_proxy(self) -> Dict[str, Any]:
        global proxy_process
        if proxy_process and proxy_process.poll() is None:
            proxy_process.terminate()
            proxy_process.wait(timeout=5)
            proxy_process = None
            return {"success": True, "message": "Proxy stopped"}
        return {"success": True, "message": "Proxy not running"}

class QueryMixin:
    def _handle_memory_command(self, query: str) -> Optional[Dict[str, Any]]:
        q = (query or "").strip()
        low = q.lower()
        fact_triggers = ["remember:", "ingat:", "simpan fakta:", "save fact:", "catat fakta:", "fakta:"]
        summary_triggers = ["summarize:", "ringkas:", "simpulkan:", "kesimpulan:", "conclusion:", "ringkasan:", "save summary:", "simpan ringkasan:"]
        save_last_exact = {"save last", "simpan terakhir", "simpan jawaban terakhir", "save last answer"}

        def strip_trigger(text, triggers):
            for t in triggers:
                if low.startswith(t):
                    rest = q[len(t):].strip()
                    if rest.startswith(":"):
                        rest = rest[1:].strip()
                    return rest
            return None

        rest = strip_trigger(q, fact_triggers)
        if rest is not None:
            if not rest:
                return {"success": False, "output": "", "message": "Empty fact"}
            r = self.add_memory_fact(rest)
            msg = r.get("message", "") + (f" ({r.get('count')})" if r.get("count") is not None else "")
            return {"success": r.get("success", False), "output": msg, "message": msg, "code": 0}

        rest = strip_trigger(q, summary_triggers)
        if rest is not None:
            if not rest:
                # summarize last output
                rest = self.last_output[:500] if self.last_output else ""
            if not rest:
                return {"success": False, "output": "", "message": "Nothing to save"}
            r = self.add_chat_summary(rest)
            msg = r.get("message", "")
            return {"success": r.get("success", False), "output": msg, "message": msg, "code": 0}

        if low in save_last_exact:
            if not self.last_output:
                return {"success": False, "output": "", "message": "No previous answer"}
            r = self.add_chat_summary(self.last_output[:500])
            msg = r.get("message", "")
            return {"success": r.get("success", False), "output": msg, "message": msg, "code": 0}

        return None

    TEXT_COMMAND_HELP = (
        "Simple chat commands:\n"
        "help - show this list\n"
        "status - show proxy, model, last failure, cache, memory, skill\n"
        "ringkas teks <text> / tulis ulang <text> - small job: local model first, then pool\n"
        "enable local model / disable local model / use local model <name>\n"
        "mode chat | mode agent | mode command | mode plan | mode quorum | mode scan | mode bench | mode skills\n"
        "start proxy / stop proxy\n"
        "scan models\n"
        "list skills\n"
        "open outputs\n"
        "git status [path] / git diff [path] / git log [path] - basic Git info\n"
        "git add [files] in [path] / git commit <message> in [path] - stage and commit\n"
        "cari kode <teks> in <path> / search code <teks> in <path> - search text in project files\n"
        "indeks proyek [path] / index project [path] - build a file index for a project\n"
        "cari indeks <teks> in <path> / search index <teks> in <path> - search using the project index\n"
        "deteksi env [path] / detect env [path] - detect Python/Node and dependencies\n"
        "baca files <path1,path2> / read files <path1,path2> - read several files at once\n"
        "jalankan test [path] / run tests [path] - run pytest in a project folder\n"        "sesi baru [nama] / new session [name] - create and switch to a new chat session\n"
        "daftar sesi / list sessions - list saved chat sessions\n"
        "buka sesi <nama/id> / open session <nama/id> - switch chat session\n"
        "hapus sesi <nama/id> / delete session <nama/id> - delete a chat session\n"
        "ganti nama sesi <lama> ke <baru> - rename a chat session\n"
        "sesi saat ini / current session - show the active session\n"        "buat proyek <nama> / build project <nama> - scaffold a Python project in outputs\n"
        "baca agents / read agents - show AGENTS.md instructions for current project\n"
        "simpan artifact <nama> | <isi> / save artifact <name> | <content> - save a document to outputs\n"
        "daftar artifact / list artifacts - list saved artifacts\n"
        "cek resolve / check resolve - cek koneksi MCP DaVinci Resolve\n"
        "cek project / check project - cek proyek yang terbuka di DaVinci Resolve\n"
        "cek timeline resolve - daftar timeline di Resolve\n"
        "cek klip / daftar klip - daftar klip di timeline aktif\n"
        "normalisasi warna klip <nama> - normalisasi satu klip\n"
        "normalisasi warna semua klip - normalisasi seluruh timeline\n"
        "ringkas percakapan / compress conversation - summarize and shrink context\n"
        "ganti font <nama> - ubah font UI (mis. Helvetica) lalu restart app\n"
        "lihat konteks / preview context - show the conversation context that will be sent\n"
        "mcp status [nama] - status server MCP\n"
        "mcp tools <server> - daftar tools MCP\n"
        "mcp call <server> <tool> [json args] - panggil tool MCP\n"
        "db tables <path> - daftar tabel database\n"
        "db query <path> <sql> - jalankan query SQL\n"
        "reminder tambah <teks> [pada <waktu>] - tambah pengingat\n"
        "reminder daftar - daftar pengingat\n"
        "reminder hapus <id> - hapus pengingat\n"
        "reminder due - pengingat jatuh tempo\n"
        "computer screenshot [path] - screenshot layar\n"
        "computer click <x> <y> - klik posisi\n"
        "computer ketik <teks> - ketik teks\n"
        "computer tombol <key> - tekan tombol\n"
        "perchance screenshot [path] - screenshot jendela Perchance\n"
        "buat agents / create agents - create a starter AGENTS.md\n"
        "mode plan / plan mode / rencana - switch agent to read-only plan mode\n"
        "mode build / build mode / bangun - switch agent back to build mode\n"
        "gambar [path] [| question] - read an image with the local vision model\n"
        "buat gambar <prompt> - make an image with Draw Things, saved to the external SSD\n"
        "pakai model gambar <nama> - set image model from the available list\n"
        "lihat model gambar - show available Draw Things models (draw-things-cli)\n"
        "read document / read image / read screen\n"
        "save session / new session\n"
        "list files <folder>\n"
        "open file <path>\n"
        "read file <path>\n"
        "copy file <from> to <to>\n"
        "move file <from> to <to>\n"
        "delete file <path>\n"
        "enable skill / disable skill\n"
        "add skill note: <text>\n"
        "enable memory / disable memory\n"
        "list memory / clear memory\n"
        "show cache / clear cache\n"
        "check memory - model removes wrong or duplicate facts, then asks to apply\n"
        "delete fact <number>\n"
        "full access / disable full access\n"
        "screen settings / accessibility settings / full disk settings\n"
        "run command <shell command>\n"
        "yes / no - answer a pending action\n"
        "Indonesian also works: mulai proxy, baca layar, daftar file, salin file, hapus file, lanjut, batal, lihat model gambar."
    )

    def _handle_text_command(self, query: str) -> Optional[Dict[str, Any]]:
        q = (query or "").strip()
        if not q:
            return None
        low = " ".join(q.lower().rstrip("?!.").split())

        def done(success: bool, message: str, output: Optional[str] = None, **extra: Any) -> Dict[str, Any]:
            out = message if output is None else output
            res = {"success": success, "output": out, "message": message, "code": 0 if success else 1}
            res.update(extra)
            return res

        exact_commands = {}

        def register_exact(*phrases):
            def decorator(fn):
                for phrase in phrases:
                    exact_commands[phrase] = fn
                return fn
            return decorator

        @register_exact("help", "bantuan", "perintah", "daftar perintah", "commands", "?")
        def _cmd_help():
            return done(True, self.TEXT_COMMAND_HELP)

        @register_exact("status", "cek status", "kondisi", "status aplikasi", "app status", "kondisi app", "kondisi aplikasi", "gimana status")
        def _cmd_status():
            r = self.get_status()
            return done(True, r.get("output", ""))

        @register_exact("cek resolve", "check resolve", "status resolve")
        def _cmd_check_resolve():
            r = self.mcp_call_tool("resolve", "resolve_doctor", {})
            if not r.get("success"):
                return done(False, "MCP resolve gagal: " + str(r.get("error") or r.get("message") or "unknown"))
            data = ((r.get("result") or {}).get("structuredContent") or {}) if isinstance(r, dict) else {}
            if not data:
                text = ""
                for item in (r.get("result") or {}).get("content", []) or []:
                    if isinstance(item, dict) and item.get("type") == "text":
                        try:
                            data = json.loads(item.get("text", "{}"))
                        except Exception:
                            text = item.get("text", "")
                if not data and text:
                    return done(True, text)
            running = data.get("resolve_running", {}).get("running")
            proj = data.get("project_open", {})
            if not data.get("ok"):
                return done(False, "MCP resolve terhubung, tetapi cek gagal.")
            msg = "MCP resolve terhubung. Resolve " + ("jalan" if running else "tidak jalan") + ". "
            if proj.get("open"):
                msg += "Proyek terbuka: " + str(proj.get("name") or "?") + "."
            else:
                msg += "Tidak ada proyek terbuka."
            return done(True, msg)

        @register_exact("cek project", "cek proyek", "check project", "status project")
        def _cmd_check_project():
            r = self.mcp_call_tool("resolve", "resolve_get_current_project", {})
            if not r.get("success"):
                return done(False, "MCP resolve gagal: " + str(r.get("error") or r.get("message") or "unknown"))
            data = ((r.get("result") or {}).get("structuredContent") or {}) if isinstance(r, dict) else {}
            if not data:
                text = ""
                for item in (r.get("result") or {}).get("content", []) or []:
                    if isinstance(item, dict) and item.get("type") == "text":
                        text = item.get("text", "")
                        try:
                            data = json.loads(text or "{}")
                        except Exception:
                            data = {}
                if not data and text:
                    return done(True, text)
            name = str(data.get("name") or "").strip()
            if not name:
                return done(True, "Tidak ada proyek terbuka di Resolve.")
            return done(True, "Proyek Resolve terbuka: " + name + ".")

        @register_exact("mulai proxy", "start proxy", "nyalakan proxy", "hidupkan proxy")
        def _cmd_start_proxy():
            r = self.start_proxy()
            return done(r.get("success", False), r.get("message", ""))

        @register_exact("hentikan proxy", "stop proxy", "matikan proxy")
        def _cmd_stop_proxy():
            r = self.stop_proxy()
            return done(r.get("success", False), r.get("message", ""))

        @register_exact("pindai model", "pindai models", "scan model", "scan models", "scan", "pindai", "refresh model")
        def _cmd_scan_models():
            r = self.scan_models()
            return done(r.get("success", False), r.get("output") or r.get("message", ""))

        @register_exact("daftar skill", "list skills", "lihat skill", "skills", "skill apa saja", "ada skill apa")
        def _cmd_skills():
            r = self.get_skills()
            return done(r.get("success", False), r.get("output") or r.get("message", ""), tab="skills")

        @register_exact("buka hasil", "buka folder hasil", "open outputs", "open output")
        def _cmd_open_outputs():
            r = self.open_output_folder()
            return done(r.get("success", False), "Output folder opened" if r.get("success") else r.get("message", "Failed"))

        @register_exact("baca dokumen", "read document", "buka dokumen")
        def _cmd_read_document():
            r = self.read_document()
            if not r.get("success"):
                return done(False, r.get("message", "Cancelled"))
            return done(True, f"Loaded {len(r.get('text', ''))} chars from {r.get('path', '')}", prompt_text=r.get("text", ""))

        @register_exact("ocr", "teks gambar")
        def _cmd_ocr():
            r = self.read_image()
            if not r.get("success"):
                return done(False, r.get("message", "Cancelled"))
            if r.get("warning"):
                return done(True, r.get("message", "No text found"))
            return done(True, f"OCR done: {len(r.get('text', ''))} chars", prompt_text=r.get("text", ""))

        @register_exact("buat gambar", "bikin gambar", "generate image", "make image")
        def _cmd_generate_image_empty():
            r = self.generate_image("")
            return done(r.get("success", False), r.get("output") or r.get("message", "Failed"))

        @register_exact("lihat model gambar", "tampilkan model gambar", "daftar model gambar", "daftar model draw things")
        def _cmd_available_image_models():
            avail = self._available_image_models()
            if not avail:
                return done(False, "Tidak ada model yang terdeteksi. Install draw-things-cli dan tambahkan model, atau tunggu CLI discovery.")
            out = "Model gambar yang tersedia:\n" + "\n".join(f"{i + 1}. {m}" for i, m in enumerate(avail))
            return done(True, out)

        @register_exact("baca layar", "read screen", "lihat layar")
        def _cmd_read_screen():
            r = self.read_screen()
            if not r.get("success"):
                return done(False, r.get("message", "Failed"))
            return done(True, f"Screen: {r.get('app', '')} - {r.get('title', '')}", prompt_text=r.get("text", ""))

        @register_exact("simpan sesi", "save session")
        def _cmd_save_session():
            return done(True, "Saving session...", action="save_session")

        @register_exact("sesi baru", "new session", "mulai baru", "chat baru", "buat sesi baru", "sesi baru dong")
        def _cmd_new_session():
            r = self.create_session(None)
            return done(True, r.get("message", "New session started."), action="new_session", id=r.get("id"), name=r.get("name"))

        @register_exact("sesi saat ini", "current session", "sesi aktif", "session saat ini", "sesi yang aktif")
        def _cmd_current_session():
            r = self.current_session()
            if not r.get("success"):
                return done(False, r.get("message", "Failed"))
            return done(True, f"Current session: {r.get('name')} ({r.get('id')}) - {r.get('turns')} turns")

        @register_exact("aktifkan skill", "enable skill", "enable always-on skill", "nyalakan skill")
        def _cmd_enable_skill():
            self.set_always_on_skill(True)
            return done(True, "Always-on skill enabled.")

        @register_exact("matikan skill", "disable skill", "disable always-on skill")
        def _cmd_disable_skill():
            self.set_always_on_skill(False)
            return done(True, "Always-on skill disabled.")

        @register_exact("aktifkan model lokal", "enable local model", "nyalakan model lokal")
        def _cmd_enable_local_model():
            self.set_local_tasks(True)
            return done(True, "Local model enabled for small jobs.")

        @register_exact("matikan model lokal", "disable local model")
        def _cmd_disable_local_model():
            self.set_local_tasks(False)
            return done(True, "Local model disabled for small jobs.")

        @register_exact("aktifkan memori", "enable memory", "nyalakan memori", "hidupkan memori", "pakai memori")
        def _cmd_enable_memory():
            self.set_memory_enabled(True)
            return done(True, "Memory enabled.")

        @register_exact("matikan memori", "disable memory", "matiin memori")
        def _cmd_disable_memory():
            self.set_memory_enabled(False)
            return done(True, "Memory disabled.")

        @register_exact("daftar memori", "list memory", "lihat memori", "memori apa saja")
        def _cmd_list_memory():
            r = self.list_memory_facts()
            facts = r.get("facts", [])
            out = "Memory facts:\n" + ("\n".join(f"{i + 1}. {f}" for i, f in enumerate(facts)) if facts else "(none)")
            return done(True, out)

        @register_exact("hapus memori", "clear memory", "bersihkan memori")
        def _cmd_clear_memory():
            r = self.clear_memory()
            return done(r.get("success", False), r.get("message", "Failed"))

        @register_exact("cache", "lihat cache", "daftar cache", "show cache", "cek cache", "isi cache")
        def _cmd_list_cache():
            r = self.list_cache()
            return done(True, r.get("output", ""))

        @register_exact("hapus cache", "kosongkan cache", "clear cache", "bersihkan cache")
        def _cmd_clear_cache():
            r = self.clear_cache()
            return done(r.get("success", False), r.get("message", "Failed"))

        @register_exact("rangkum memori", "periksa memori", "summarize memory", "check memory")
        def _cmd_review_memory():
            r = self.review_memory()
            if r.get("needs_confirmation"):
                return done(True, r.get("message", ""), needs_confirmation=True, pending_id=r.get("pending_id"))
            return done(r.get("success", False), r.get("message", "Failed"))

        @register_exact("akses penuh", "full access", "aktifkan akses penuh", "enable full access")
        def _cmd_full_access_on():
            r = self.set_full_access(True)
            return done(r.get("success", False), "Full access enabled." if r.get("success") else r.get("message", "Cancelled"))

        @register_exact("matikan akses penuh", "disable full access", "akses normal")
        def _cmd_full_access_off():
            r = self.set_full_access(False)
            return done(r.get("success", False), "Full access disabled." if r.get("success") else r.get("message", "Cancelled"))

        @register_exact("pengaturan layar", "screen settings", "pengaturan rekam layar")
        def _cmd_screen_settings():
            r = self.open_privacy_settings("screen")
            return done(r.get("success", False), "Opened Screen Recording settings." if r.get("success") else r.get("message", "Failed"))

        @register_exact("pengaturan aksesibilitas", "accessibility settings")
        def _cmd_accessibility_settings():
            r = self.open_privacy_settings("accessibility")
            return done(r.get("success", False), "Opened Accessibility settings." if r.get("success") else r.get("message", "Failed"))

        @register_exact("pengaturan disk", "full disk settings", "pengaturan akses disk penuh")
        def _cmd_fulldisk_settings():
            r = self.open_privacy_settings("fulldisk")
            return done(r.get("success", False), "Opened Full Disk Access settings." if r.get("success") else r.get("message", "Failed"))

        @register_exact("lanjut", "ya", "yes", "continue", "setuju", "ok", "oke")
        def _cmd_confirm_pending():
            if not (self.pending_action or getattr(self, "agent_pending", None)):
                return None
            r = self.confirm_pending()
            return done(r.get("success", False), r.get("output") or r.get("message", ""))

        @register_exact("batal", "no", "cancel", "tidak", "batalkan")
        def _cmd_cancel_pending():
            if not (self.pending_action or getattr(self, "agent_pending", None)):
                return None
            r = self.cancel_pending()
            return done(r.get("success", False), r.get("message", ""))

        regex_commands = []

        def split_query_path(arg):
            arg = (arg or "").strip()
            low = arg.lower()
            if " in " in low:
                idx = low.rfind(" in ")
                query = arg[:idx].strip().strip('"')
                path = arg[idx + 4:].strip().strip('"') or "."
                return query, path
            return arg.strip().strip('"'), "."

        def add_regex(pattern, text, handler, flags=0):
            regex_commands.append((re.compile(pattern, flags), text, handler))

        def _re_mode(m):
            aliases = {
                "chat": "chat", "obrolan": "chat",
                "agent": "agent", "agen": "agent",
                "command": "command", "perintah": "command", "terminal": "command",
                "quorum": "quorum",
                "plan": "plan", "rencana": "plan", "rencanakan": "plan",
                "scan": "scan", "pindai": "scan",
                "bench": "bench", "benchmark": "bench",
                "skills": "skills", "skill": "skills",
            }
            mode = aliases.get(m.group(1))
            if mode is None:
                return done(False, f"Unknown mode: {m.group(1)}")
            return done(True, f"Mode: {mode}", mode=mode)

        add_regex(r"(?:mode|ganti mode)\s+([a-z]+)", low, _re_mode)

        def _re_image_model(m):
            r = self.set_image_model(m.group(1))
            return done(r.get("success", False), r.get("message", "Failed"))

        add_regex(r"(?:pilih model gambar|pakai model gambar|use image model)\s+(.+)", q, _re_image_model, re.IGNORECASE)

        def _re_generate_image(m):
            r = self.generate_image(m.group(1))
            return done(r.get("success", False), r.get("output") or r.get("message", "Failed"), image_path=r.get("path"))

        add_regex(r"(?:buat gambar|bikin gambar|generate image|make image|create image|gambarin|gambar kan|tolong buatkan gambar|buatkan gambar|buat gambar dong)\s+(.+)", q, _re_generate_image, re.IGNORECASE | re.S)

        def _re_describe_image(m):
            target = (m.group(1) or "").strip()
            question = ""
            if "|" in target:
                target, question = target.split("|", 1)
                target, question = target.strip(), question.strip()
            r = self.describe_image(target.strip('"'), question)
            return done(r.get("success", False), r.get("output") or r.get("message", "Failed"))

        add_regex(r"(?:baca gambar|lihat gambar|jelaskan gambar|analisa gambar|read image|describe image|gambar)(?:\s+(.+))?", q, _re_describe_image, re.IGNORECASE | re.S)

        def _re_list_files(m):
            r = self.list_files(m.group(1).strip().strip('"'))
            if not r.get("success"):
                return done(False, r.get("message", "Failed"))
            lines = [
                f"{'[dir]' if e.get('type') == 'folder' else '[file]'} {e.get('name')} ({e.get('size')} bytes)"
                for e in r.get("entries", [])
            ]
            out = f"{r.get('path', '')} ({len(lines)} items)\n" + "\n".join(lines)
            return done(True, out)

        add_regex(r"(?:daftar file|list files|lihat folder|tampilkan file|lihat file|apa isi folder)\s+(.+)", q, _re_list_files, re.IGNORECASE)

        def _re_open_file(m):
            r = self.open_file(m.group(1).strip().strip('"'))
            return done(r.get("success", False), r.get("message", "Failed"))

        add_regex(r"(?:buka file|open file)\s+(.+)", q, _re_open_file, re.IGNORECASE)

        def _re_build_project(m):
            r = self.build_project(m.group(1).strip().strip('"'))
            if not r.get("success"):
                return done(False, r.get("message", "Failed"))
            return done(True, r.get("message", ""), path=r.get("path"))

        add_regex(r"(?:buat proyek|build project|scaffold project)\s+(.+)", q, _re_build_project, re.IGNORECASE)

        def _re_save_artifact(m):
            arg = (m.group(1) or "").strip()
            name = "artifact"
            content = arg
            if "|" in arg:
                name, content = [x.strip() for x in arg.split("|", 1)]
            r = self.save_artifact(name, content)
            return done(r.get("success", False), r.get("message", "Failed"), path=r.get("path"))

        add_regex(r"(?:simpan artifact|save artifact)\s+(.+)", q, _re_save_artifact, re.IGNORECASE)

        def _re_list_artifacts(m):
            r = self.list_artifacts()
            return done(r.get("success", False), r.get("output") or r.get("message", "Failed"))

        add_regex(r"(?:daftar artifact|list artifacts|artifacts)\b", q, _re_list_artifacts, re.IGNORECASE)

        def _re_compress(m):
            r = self.compress_conversation()
            return done(r.get("success", False), r.get("output") or r.get("message", "Failed"))

        add_regex(r"(?:ringkas percakapan|compress conversation|ringkas konteks|compress context)\b", q, _re_compress, re.IGNORECASE)

        def _re_preview_context(m):
            ctx = self._conversation_context("chat")
            if not ctx:
                return done(True, "Konteks kosong (belum ada turn/ringkasan).")
            return done(True, "Konteks yang akan dikirim:\n" + ctx)

        add_regex(r"(?:lihat konteks|preview context|konteks percakapan|conversation context|cek konteks)\b", q, _re_preview_context, re.IGNORECASE)

        def _re_git_status(m):
            path = (m.group(1) or ".").strip().strip('"') or "."
            r = self.git_status(path)
            return done(r.get("success", False), r.get("output") or r.get("message", "Failed"))

        add_regex(r"(?:git status|status git|cek git|status repositori|cek repositori)\s*(.*)", q, _re_git_status, re.IGNORECASE)

        def _re_git_diff(m):
            path = (m.group(1) or ".").strip().strip('"') or "."
            r = self.git_diff(path)
            return done(r.get("success", False), r.get("output") or r.get("message", "Failed"))

        add_regex(r"(?:git diff|diff git)\s*(.*)", q, _re_git_diff, re.IGNORECASE)

        def _re_git_log(m):
            arg = (m.group(1) or "").strip()
            limit = 10
            parts = arg.split()
            if parts and parts[0].isdigit():
                limit = int(parts[0])
                arg = " ".join(parts[1:])
            path = arg.strip().strip('"') or "."
            r = self.git_log(path, limit=limit)
            return done(r.get("success", False), r.get("output") or r.get("message", "Failed"))

        add_regex(r"(?:git log|log git)\s*(.*)", q, _re_git_log, re.IGNORECASE)

        def _re_git_add(m):
            arg = (m.group(1) or ".").strip()
            path = "."
            files = "."
            if " in " in arg.lower():
                idx = arg.lower().rfind(" in ")
                files = arg[:idx].strip().strip('"') or "."
                path = arg[idx + 4:].strip().strip('"') or "."
            else:
                # allow "git add path" to stage all in that repo
                path = arg.strip().strip('"') or "."
            r = self.git_add(path, files)
            return done(r.get("success", False), r.get("output") or r.get("message", "Failed"))

        add_regex(r"(?:git add|add git|stage)\s*(.*)", q, _re_git_add, re.IGNORECASE)

        def _re_git_commit(m):
            arg = (m.group(1) or "").strip()
            message = arg
            path = "."
            if " in " in arg.lower():
                idx = arg.lower().rfind(" in ")
                message = arg[:idx].strip().strip('"')
                path = arg[idx + 4:].strip().strip('"') or "."
            r = self.git_commit(path, message)
            return done(r.get("success", False), r.get("output") or r.get("message", "Failed"))

        add_regex(r"(?:git commit|commit git)\s*(.*)", q, _re_git_commit, re.IGNORECASE)

        def _re_search_code(m):
            query, path = split_query_path(m.group(1))
            r = self.search_code(query, path)
            return done(r.get("success", False), r.get("output") or r.get("message", "Failed"))

        add_regex(r"(?:cari kode|search code|code search|grep code|grep)\s*(.*)", q, _re_search_code, re.IGNORECASE)

        def _re_build_index(m):
            path = (m.group(1) or ".").strip().strip('"') or "."
            r = self.build_index(path)
            return done(r.get("success", False), r.get("message") or r.get("output", "Failed"))

        add_regex(r"(?:indeks proyek|index project|index repo|build index)\s*(.*)", q, _re_build_index, re.IGNORECASE)


        def _re_detect_env(m):
            path = (m.group(1) or ".").strip().strip('"') or "."
            r = self.detect_environment(path)
            return done(r.get("success", False), r.get("output") or r.get("message", "Failed"))

        add_regex(r"(?:deteksi env|detect env|deteksi environment|detect environment|env project)\s*(.*)", q, _re_detect_env, re.IGNORECASE)

        def _re_project_context(m):
            path = (m.group(1) or ".").strip().strip('"') or "."
            r = self.project_context(path)
            return done(r.get("success", False), r.get("output") or r.get("message", "Failed"))

        add_regex(r"(?:konteks proyek|project context|ringkasan proyek|project summary)\s*(.*)", q, _re_project_context, re.IGNORECASE)

        def _re_set_project(m):
            path = (m.group(1) or ".").strip().strip('"') or "."
            r = self.set_project(path)
            return done(r.get("success", False), r.get("message") or r.get("path", "Failed"))

        add_regex(r"(?:set proyek|set project|proyek aktif|project active)\s*(.*)", q, _re_set_project, re.IGNORECASE)

        def _re_plan_mode(m):
            r = self.set_plan_mode(True)
            return done(True, "Plan mode ON (read-only). Agent will not write files.")

        add_regex(r"(?:mode plan|plan mode|rencana|mode rencana|plan on)\b", q, _re_plan_mode, re.IGNORECASE)

        def _re_build_mode(m):
            r = self.set_plan_mode(False)
            return done(True, "Build mode ON (write allowed).")

        add_regex(r"(?:mode build|build mode|mode bangun|bangun|plan off|build on)\b", q, _re_build_mode, re.IGNORECASE)

        def _re_read_agents(m):
            path = (m.group(1) or ".").strip().strip('"') or "."
            r = self.read_agents_md(path)
            if not r.get("success"):
                return done(False, r.get("message", "Failed"))
            return done(True, r.get("content") or "", path=r.get("path"))

        add_regex(r"(?:baca agents|read agents|lihat agents|agents md|agents\.md)\s*(.*)", q, _re_read_agents, re.IGNORECASE)

        def _re_create_agents(m):
            path = (m.group(1) or ".").strip().strip('"') or "."
            r = self.create_agents_md(path)
            return done(r.get("success", False), r.get("message", "Failed"), path=r.get("path"))

        add_regex(r"(?:buat agents|create agents|init agents)\s*(.*)", q, _re_create_agents, re.IGNORECASE)

        def _re_mission(m):
            arg = (m.group(1) or "").strip()
            goal = arg
            path = "."
            if " in " in arg.lower():
                idx = arg.lower().rfind(" in ")
                goal = arg[:idx].strip()
                path = arg[idx + 4:].strip().strip('"') or "."
            r = self.mission(goal, path)
            return done(r.get("success", False), r.get("message", "Failed"), iterations=r.get("iterations"))

        add_regex(r"(?:misi|mission)\s+(.+)", q, _re_mission, re.IGNORECASE)

        def _re_subagent(m):
            arg = (m.group(1) or "").strip()
            task = arg
            context = ""
            if " in " in arg.lower():
                idx = arg.lower().rfind(" in ")
                task = arg[:idx].strip()
                context = arg[idx + 4:].strip().strip('"')
            r = self.subagent(task, context)
            return done(r.get("success", False), r.get("message", "Failed"), output=r.get("output", ""))
        add_regex(r"(?:subagent|sub agent)\s+(.+)", q, _re_subagent, re.IGNORECASE)

        def _re_snapshot(m):
            arg = (m.group(1) or "").strip()
            paths = [x.strip().strip('"') for x in arg.split(",") if x.strip()]
            r = self.snapshot(paths if paths else None)
            return done(r.get("success", False), r.get("message", "Failed"), files=r.get("files", []))
        def _re_rollback(m):
            r = self.rollback()
            return done(r.get("success", False), r.get("message", "Failed"), files=r.get("files", []))
        add_regex(r"(?:snapshot|cadangkan)\s*(.*)", q, _re_snapshot, re.IGNORECASE)
        add_regex(r"(?:rollback|kembalikan)\s*$", q, _re_rollback, re.IGNORECASE)

        def _re_browser_screenshot(m):
            url = (m.group(1) or "").strip().strip('"')
            r = self.browser_screenshot(url)
            return done(r.get("success", False), r.get("message", "Failed"), path=r.get("path"))

        add_regex(r"(?:screenshot|ambil screenshot|capture page|screenshot halaman|screenshot browser)\s+(.+)", q, _re_browser_screenshot, re.IGNORECASE)

        def _re_browser_check(m):
            url = (m.group(1) or "").strip().strip('"')
            r = self.browser_check(url)
            if not r.get("success"):
                return done(False, r.get("message", "Failed"))
            return done(True, f"{r.get('title','')}\n{r.get('text','')[:1000]}", url=r.get("url"), status=r.get("status"))

        add_regex(r"(?:cek halaman|check page|browser check|baca halaman|buka halaman|lihat halaman|cek website|baca website)\s+(.+)", q, _re_browser_check, re.IGNORECASE)

        # ---- MCP ----
        def _re_mcp_status(m):
            name = (m.group(1) or "").strip()
            r = self.mcp_status(name)
            if isinstance(r, dict) and r.get("success") is False:
                return done(False, r.get("message") or r.get("error") or "MCP gagal")
            data = r if isinstance(r, dict) else {}
            lines = []
            servers = data.get("servers") if isinstance(data, dict) else None
            if isinstance(servers, list):
                for s in servers:
                    lines.append(str(s.get("name", "?")) + ": " + ("on" if s.get("running") else "off") + " tools=" + str(s.get("tools", 0)))
            if not lines:
                lines.append(str(data))
            return done(True, "\n".join(lines))

        add_regex(r"(?:mcp status|status mcp|cek mcp)\s*(.*)", q, _re_mcp_status, re.IGNORECASE)

        def _re_mcp_tools(m):
            server = (m.group(1) or "").strip()
            if not server:
                global pending_prompt
                def resolver(answer):
                    r = self.mcp_list_tools(answer.strip())
                    if isinstance(r, dict) and r.get("success") is False:
                        return done(False, r.get("message") or r.get("error") or "MCP gagal")
                    tools = []
                    if isinstance(r, dict):
                        for t in (r.get("tools") or (r.get("result") or {}).get("tools", []) or []):
                            tools.append(str(t.get("name", t) if isinstance(t, dict) else t))
                    if not tools:
                        tools = [str(r)]
                    return done(True, "Tools: " + ", ".join(tools[:40]))
                pending_prompt = {"resolver": resolver}
                return done(True, "Server MCP mana? (mis. resolve, fetch)\nOpsional: ketik nama server.")
            r = self.mcp_list_tools(server)
            if isinstance(r, dict) and r.get("success") is False:
                return done(False, r.get("message") or r.get("error") or "MCP gagal")
            tools = []
            if isinstance(r, dict):
                for t in (r.get("tools") or r.get("result", {}).get("tools", []) or []):
                    tools.append(str(t.get("name", t) if isinstance(t, dict) else t))
            if not tools:
                tools = [str(r)]
            return done(True, "Tools: " + ", ".join(tools[:40]))

        add_regex(r"(?:mcp tools|mcp daftar|daftar mcp tools|tools mcp)\s*(.*)", q, _re_mcp_tools, re.IGNORECASE)

        def _re_mcp_call(m):
            arg = (m.group(1) or "").strip()
            parts = arg.split(None, 2)
            if len(parts) < 2:
                return done(False, "Format: mcp call <server> <tool> [json args]. Contoh: mcp call resolve resolve_doctor")
            server, tool = parts[0], parts[1]
            args = {}
            if len(parts) == 3:
                try:
                    args = json.loads(parts[2])
                except Exception:
                    return done(False, "Args harus JSON valid. Contoh: {\"key\": \"val\"}")
            r = self.mcp_call_tool(server, tool, args)
            if isinstance(r, dict) and r.get("success") is False:
                return done(False, r.get("message") or r.get("error") or "MCP gagal")
            out = r.get("output") if isinstance(r, dict) else None
            if out is None:
                out = json.dumps(r, ensure_ascii=False)[:4000]
            return done(True, str(out))

        add_regex(r"(?:mcp call|panggil mcp|jalankan mcp)\s+(.+)", q, _re_mcp_call, re.IGNORECASE | re.S)

        # ---- DB ----
        def _re_db_tables(m):
            path = (m.group(1) or "").strip().strip('"')
            if not path:
                global pending_prompt
                def resolver(answer):
                    r = self.db_tables(answer.strip().strip('"'))
                    if isinstance(r, dict) and r.get("success") is False:
                        return done(False, r.get("message") or r.get("error") or "DB gagal")
                    tables = r.get("tables") if isinstance(r, dict) else None
                    if tables is None:
                        tables = r
                    return done(True, "Tables: " + ", ".join(str(t) for t in (tables or [])))
                pending_prompt = {"resolver": resolver}
                return done(True, "Path database (file .db/.sqlite)?")
            r = self.db_tables(path)
            if isinstance(r, dict) and r.get("success") is False:
                return done(False, r.get("message") or r.get("error") or "DB gagal")
            tables = r.get("tables") if isinstance(r, dict) else None
            if tables is None:
                tables = r
            return done(True, "Tables: " + ", ".join(str(t) for t in (tables or [])))

        add_regex(r"(?:db tables|tabel db|daftar tabel)\s*(.*)", q, _re_db_tables, re.IGNORECASE)

        def _re_db_query(m):
            arg = (m.group(1) or "").strip()
            parts = arg.split(None, 1)
            if len(parts) < 2:
                return done(False, "Format: db query <path> <sql>. Contoh: db query data.db SELECT * FROM users")
            path, sql = parts[0].strip('"'), parts[1].strip()
            r = self.db_query(path, sql)
            if isinstance(r, dict) and r.get("success") is False:
                return done(False, r.get("message") or r.get("error") or "DB gagal")
            rows = r.get("rows") if isinstance(r, dict) else None
            if rows is None:
                rows = r
            text = json.dumps(rows, ensure_ascii=False)[:4000]
            return done(True, text)

        add_regex(r"(?:db query|query db|sql)\s+(.+)", q, _re_db_query, re.IGNORECASE | re.S)

        # ---- Reminders ----
        def _re_reminder_add(m):
            arg = (m.group(1) or "").strip()
            # split text and optional when by ' pada ' or ' at '
            text = arg
            when = ""
            for sep in (" pada ", " at ", " when "):
                if sep in arg.lower():
                    idx = arg.lower().find(sep)
                    text = arg[:idx].strip()
                    when = arg[idx + len(sep):].strip()
                    break
            if not text:
                global pending_prompt
                def resolver(answer):
                    r = self.reminder_add(answer.strip(), "")
                    if isinstance(r, dict) and r.get("success") is False:
                        return done(False, r.get("message") or r.get("error") or "Gagal")
                    return done(True, r.get("message") or "Pengingat ditambahkan.")
                pending_prompt = {"resolver": resolver}
                return done(True, "Teks pengingat?")
            r = self.reminder_add(text, when)
            if isinstance(r, dict) and r.get("success") is False:
                return done(False, r.get("message") or r.get("error") or "Gagal")
            return done(True, r.get("message") or "Pengingat ditambahkan.")

        add_regex(r"(?:reminder tambah|tambah reminder|reminder add|add reminder)\s*(.*)", q, _re_reminder_add, re.IGNORECASE | re.S)

        def _re_reminder_list(m):
            r = self.reminder_list()
            items = r.get("reminders") if isinstance(r, dict) else None
            if not items:
                return done(True, "Tidak ada pengingat.")
            lines = [str(i.get("id", "?")) + ": " + str(i.get("text", "")) + (" (" + str(i.get("when", "")) + ")" if i.get("when") else "") for i in items]
            return done(True, "\n".join(lines))

        add_regex(r"(?:reminder daftar|daftar reminder|reminder list|list reminder)\b", q, _re_reminder_list, re.IGNORECASE)

        def _re_reminder_remove(m):
            rid = (m.group(1) or "").strip()
            if not rid:
                return done(False, "Format: reminder hapus <id>")
            r = self.reminder_remove(rid)
            if isinstance(r, dict) and r.get("success") is False:
                return done(False, r.get("message") or r.get("error") or "Gagal")
            return done(True, r.get("message") or "Pengingat dihapus.")

        add_regex(r"(?:reminder hapus|hapus reminder|reminder remove|remove reminder)\s+(.+)", q, _re_reminder_remove, re.IGNORECASE)

        def _re_reminder_due(m):
            r = self.reminder_due()
            items = r.get("due") if isinstance(r, dict) else None
            if not items:
                return done(True, "Tidak ada pengingat jatuh tempo.")
            lines = [str(i.get("id", "?")) + ": " + str(i.get("text", "")) for i in items]
            return done(True, "\n".join(lines))

        add_regex(r"(?:reminder due|pengingat jatuh tempo|reminder jatuh tempo)\b", q, _re_reminder_due, re.IGNORECASE)

        # ---- Computer ----
        def _re_computer_screenshot(m):
            path = (m.group(1) or "").strip().strip('"')
            r = self.computer_screenshot(path)
            if isinstance(r, dict) and r.get("success") is False:
                return done(False, r.get("message") or r.get("error") or "Gagal")
            return done(True, r.get("message") or r.get("path") or "Screenshot diambil.")

        add_regex(r"(?:computer screenshot|screenshot komputer|ambil screenshot komputer)\s*(.*)", q, _re_computer_screenshot, re.IGNORECASE)

        def _re_computer_click(m):
            arg = (m.group(1) or "").strip()
            parts = arg.split()
            if len(parts) < 2:
                return done(False, "Format: computer click <x> <y>")
            try:
                x, y = int(parts[0]), int(parts[1])
            except ValueError:
                return done(False, "x dan y harus angka.")
            r = self.computer_click(x, y)
            if isinstance(r, dict) and r.get("success") is False:
                return done(False, r.get("message") or r.get("error") or "Gagal")
            return done(True, r.get("message") or "Klik dilakukan.")

        add_regex(r"(?:computer click|klik komputer)\s+(.+)", q, _re_computer_click, re.IGNORECASE)

        def _re_computer_type(m):
            text = (m.group(1) or "").strip()
            if not text:
                global pending_prompt
                def resolver(answer):
                    r = self.computer_type(answer)
                    if isinstance(r, dict) and r.get("success") is False:
                        return done(False, r.get("message") or r.get("error") or "Gagal")
                    return done(True, r.get("message") or "Teks diketik.")
                pending_prompt = {"resolver": resolver}
                return done(True, "Teks yang akan diketik?")
            r = self.computer_type(text)
            if isinstance(r, dict) and r.get("success") is False:
                return done(False, r.get("message") or r.get("error") or "Gagal")
            return done(True, r.get("message") or "Teks diketik.")

        add_regex(r"(?:computer ketik|computer type|ketik komputer)\s*(.*)", q, _re_computer_type, re.IGNORECASE | re.S)

        def _re_computer_key(m):
            key = (m.group(1) or "").strip()
            if not key:
                return done(False, "Format: computer key <key>. Contoh: computer key enter")
            r = self.computer_key(key)
            if isinstance(r, dict) and r.get("success") is False:
                return done(False, r.get("message") or r.get("error") or "Gagal")
            return done(True, r.get("message") or "Tombol ditekan.")

        add_regex(r"(?:computer tombol|computer key|tombol komputer)\s+(.+)", q, _re_computer_key, re.IGNORECASE)

        # ---- Perchance ----
        def _re_perchance_screenshot(m):
            path = (m.group(1) or "").strip().strip('"')
            r = self.capture_window_screenshot("Perchance", path)
            if isinstance(r, dict) and r.get("success") is False:
                return done(False, r.get("message") or r.get("error") or "Gagal")
            return done(True, r.get("path") or r.get("message") or "Screenshot diambil.")

        add_regex(r"(?:perchance screenshot|screenshot perchance)\s*(.*)", q, _re_perchance_screenshot, re.IGNORECASE)

        def _re_change_font(m):
            font = (m.group(1) or "").strip().strip('"').strip("'")
            if not font:
                global pending_prompt
                def resolver(answer):
                    return _apply_font_change(answer.strip().strip('"').strip("'"))
                pending_prompt = {"resolver": resolver}
                return done(True, "Nama font yang diinginkan? (mis. Helvetica, Arial, Roboto)")
            return _apply_font_change(font)

        def _apply_font_change(font):
            path = STANDALONE_DIR / "gui" / "main.py"
            try:
                text = path.read_text(encoding="utf-8")
            except Exception as e:
                return done(False, "Gagal baca file: " + str(e))
            import re as _re
            new_line = '    --font: "' + font + '", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;'
            new_text, n = _re.subn(r'^    --font: .*?;', new_line, text, count=1, flags=_re.MULTILINE)
            if n == 0:
                return done(False, "Baris --font tidak ditemukan.")
            try:
                path.write_text(new_text, encoding="utf-8")
            except Exception as e:
                return done(False, "Gagal tulis file: " + str(e))
            return done(True, "Font diubah ke " + font + ". Restart app agar perubahan aktif.")

        add_regex(r"(?:ganti font|ubah font|ganti font chat|font chat)\s*(.*)", q, _re_change_font, re.IGNORECASE | re.S)

        def _apply_css_var(varname, value):
            varname = varname.strip()
            if not varname.startswith("--"):
                varname = "--" + varname
            path = STANDALONE_DIR / "gui" / "main.py"
            try:
                text = path.read_text(encoding="utf-8")
            except Exception as e:
                return done(False, "Gagal baca file: " + str(e))
            import re as _re
            pattern = r'^    ' + _re.escape(varname) + r': .*?;'
            new_line = '    ' + varname + ': ' + value + ';'
            new_text, n = _re.subn(pattern, new_line, text, count=1, flags=_re.MULTILINE)
            if n == 0:
                return done(False, "Variabel " + varname + " tidak ditemukan.")
            try:
                path.write_text(new_text, encoding="utf-8")
            except Exception as e:
                return done(False, "Gagal tulis file: " + str(e))
            return done(True, varname + " diubah ke " + value + ". Restart app agar perubahan aktif.")

        def _re_change_var(m):
            parts = (m.group(1) or "").strip().split(None, 1)
            if len(parts) < 2:
                global pending_prompt
                def resolver(answer):
                    a = answer.strip().split(None, 1)
                    if len(a) < 2:
                        return done(False, "Format: ubah <var> <value>. Contoh: ubah --accent #ff0000")
                    return _apply_css_var(a[0], a[1])
                pending_prompt = {"resolver": resolver}
                return done(True, "Format: ubah <var> <value>. Contoh: ubah --accent #ff0000")
            return _apply_css_var(parts[0], parts[1])

        add_regex(r"(?:ubah var|ganti var|ubah css|ganti css|ubah tampilan var)\s*(.*)", q, _re_change_var, re.IGNORECASE | re.S)

        def _re_generic_edit(m):
            s = (m.group(1) or "").strip()
            import re as _re
            mm = _re.search(r'"([^"]+)"\s*(?:jadi|dengan|to|->|=>)\s*"([^"]+)"(?:\s+(?:di|in|file)\s+(.+))?', s, _re.S)
            if not mm:
                return done(False, 'Format: ganti "teks lama" jadi "teks baru" (di path). Contoh: ganti "--bg: #0b0f19;" jadi "--bg: #111;" di gui/main.py')
            old, new = mm.group(1), mm.group(2)
            rel = (mm.group(3) or "gui/main.py").strip().strip('"').strip("'")
            path = STANDALONE_DIR / rel
            try:
                text = path.read_text(encoding="utf-8")
            except Exception as e:
                return done(False, "Gagal baca file: " + str(e))
            if old not in text:
                return done(False, "Teks lama tidak ditemukan di " + rel)
            new_text = text.replace(old, new, 1)
            try:
                path.write_text(new_text, encoding="utf-8")
            except Exception as e:
                return done(False, "Gagal tulis file: " + str(e))
            return done(True, "Diedit di " + rel + ". Restart app agar perubahan aktif.")

        add_regex(r'(?:ganti|ubah|edit|replace)\s+(.*["\x27].+["\x27].*)', q, _re_generic_edit, re.IGNORECASE | re.S)

        def _apply_soft_theme():
            path = STANDALONE_DIR / "gui" / "main.py"
            try:
                text = path.read_text(encoding="utf-8")
            except Exception as e:
                return done(False, "Gagal baca file: " + str(e))
            import re as _re
            changes = {
                "--bg": "#1e2333",
                "--bg-soft": "#262c3e",
                "--panel": "#2f364d",
                "--panel-2": "#373f5a",
                "--border": "#454e6b",
                "--text": "#f2f5fb",
                "--muted": "#b0bad4",
                "--accent": "#7dd3c0",
                "--accent-dim": "rgba(125, 211, 192, 0.18)",
                "--radius": "20px",
            }
            for var, val in changes.items():
                pattern = r'^    ' + _re.escape(var) + r': .*?;'
                new_line = '    ' + var + ': ' + val + ';'
                text, n = _re.subn(pattern, new_line, text, count=1, flags=_re.MULTILINE)
            try:
                path.write_text(text, encoding="utf-8")
            except Exception as e:
                return done(False, "Gagal tulis file: " + str(e))
            return done(True, "Tema soft diterapkan. Restart app agar perubahan aktif.")

        add_regex(r"(?:ubah tampilan soft|tampilan soft|soft ui|tampilan lembut|ui lembut|soft theme)", q, lambda m: _apply_soft_theme(), re.IGNORECASE)

        # ---- Resolve (natural language) ----
        def _resolve_list_timelines():
            r = self.mcp_call_tool("resolve", "resolve_list_timelines", {})
            if isinstance(r, dict) and r.get("success") is False:
                return done(False, r.get("message") or r.get("error") or "Resolve gagal")
            data = r.get("result") if isinstance(r, dict) else r
            # extract text/json
            text = None
            if isinstance(data, dict):
                items = data.get("timelines") or data.get("data") or data
                text = json.dumps(items, ensure_ascii=False)
            elif isinstance(data, list):
                text = json.dumps(data, ensure_ascii=False)
            else:
                # try content
                content = (r.get("result") or {}).get("content") if isinstance(r, dict) else None
                if content:
                    for c in content:
                        if isinstance(c, dict) and c.get("type") == "text":
                            text = c.get("text")
            if not text:
                text = str(r)
            return done(True, "Timelines:\n" + text[:3000])

        def _re_resolve_timelines(m):
            return _resolve_list_timelines()

        add_regex(r"(?:cek timeline resolve|timeline resolve|daftar timeline resolve|list timeline resolve|timeline resolve saya)\b", q, _re_resolve_timelines, re.IGNORECASE)

        def _resolve_list_items():
            r = self.mcp_call_tool("resolve", "resolve_list_timeline_items", {"track_type": "all"})
            if isinstance(r, dict) and r.get("success") is False:
                return done(False, r.get("message") or r.get("error") or "Resolve gagal")
            data = r.get("result") if isinstance(r, dict) else r
            items = None
            if isinstance(data, dict):
                items = data.get("items") or data.get("data") or data
            elif isinstance(data, list):
                items = data
            text = None
            content = (r.get("result") or {}).get("content") if isinstance(r, dict) else None
            if content and items is None:
                for c in content:
                    if isinstance(c, dict) and c.get("type") == "text":
                        try:
                            items = json.loads(c.get("text", "{}"))
                        except Exception:
                            text = c.get("text")
            if items is not None and text is None:
                text = json.dumps(items, ensure_ascii=False)
            if not text:
                text = str(r)
            return done(True, "Items timeline:\n" + text[:4000])

        def _re_resolve_items(m):
            return _resolve_list_items()

        add_regex(r"(?:cek klip timeline|daftar klip|list klip|items timeline|klip di timeline)\b", q, _re_resolve_items, re.IGNORECASE)

        def _re_resolve_normalize_one(m):
            name = (m.group(1) or "").strip().strip('"')
            if not name:
                global pending_prompt
                def resolver(answer):
                    return _resolve_normalize_by_name(answer.strip())
                pending_prompt = {"resolver": resolver}
                return done(True, "Nama klip yang akan dinormalisasi?")
            return _resolve_normalize_by_name(name)

        def _resolve_normalize_by_name(name):
            # find item id by name
            r = self.mcp_call_tool("resolve", "resolve_list_timeline_items", {"track_type": "all"})
            items = None
            data = r.get("result") if isinstance(r, dict) else r
            if isinstance(data, dict):
                items = data.get("items") or data.get("data")
            elif isinstance(data, list):
                items = data
            content = (r.get("result") or {}).get("content") if isinstance(r, dict) else None
            if items is None and content:
                for c in content:
                    if isinstance(c, dict) and c.get("type") == "text":
                        try:
                            items = json.loads(c.get("text", "{}"))
                        except Exception:
                            items = None
            if isinstance(items, dict):
                items = items.get("items") or items.get("data") or []
            items = items or []
            target = None
            for it in items:
                if not isinstance(it, dict):
                    continue
                nm = str(it.get("name") or it.get("clip_name") or it.get("label") or "")
                if name.lower() in nm.lower():
                    target = it
                    break
            if target is None:
                names = [str(it.get("name") or it.get("clip_name") or it.get("label") or "?") for it in items if isinstance(it, dict)]
                return done(False, "Klip '" + name + "' tidak ditemukan. Klip tersedia: " + ", ".join(names[:20]))
            item_id = str(target.get("id") or target.get("item_id") or target.get("UniqueId") or "")
            if not item_id:
                return done(False, "ID klip tidak ditemukan.")
            r2 = self.mcp_call_tool("resolve", "resolve_normalize_timeline_color", {"target_item_ids": [item_id], "strength": 0.5})
            if isinstance(r2, dict) and r2.get("success") is False:
                return done(False, r2.get("message") or r2.get("error") or "Gagal normalisasi")
            out = r2.get("output") if isinstance(r2, dict) else None
            if out is None:
                content = (r2.get("result") or {}).get("content") if isinstance(r2, dict) else None
                if content:
                    for c in content:
                        if isinstance(c, dict) and c.get("type") == "text":
                            out = c.get("text")
            if not out:
                out = str(r2)
            return done(True, "Normalisasi klip '" + str(target.get("name") or name) + "':\n" + str(out)[:3000])

        add_regex(r"(?:normalisasi warna klip|normalisasi warna untuk klip|normalisasi klip)\s*(.*)", q, _re_resolve_normalize_one, re.IGNORECASE | re.S)

        def _re_resolve_normalize_all(m):
            r = self.mcp_call_tool("resolve", "resolve_normalize_timeline_color", {"strength": 0.5})
            if isinstance(r, dict) and r.get("success") is False:
                return done(False, r.get("message") or r.get("error") or "Gagal normalisasi")
            out = r.get("output") if isinstance(r, dict) else None
            if out is None:
                content = (r.get("result") or {}).get("content") if isinstance(r, dict) else None
                if content:
                    for c in content:
                        if isinstance(c, dict) and c.get("type") == "text":
                            out = c.get("text")
            if not out:
                out = str(r)
            return done(True, "Normalisasi seluruh klip:\n" + str(out)[:4000])

        add_regex(r"(?:normalisasi warna semua klip|normalisasi warna seluruh klip|normalisasi warna seluruh timeline|normalisasi semua klip)\b", q, _re_resolve_normalize_all, re.IGNORECASE)



        def _re_get_project(m):
            r = self.get_project()
            return done(r.get("success", False), r.get("path") or "No project set")

        add_regex(r"(?:proyek saat ini|current project|project now)", q, _re_get_project, re.IGNORECASE)

        def _re_read_files(m):
            raw = (m.group(1) or "").strip()
            paths = [p.strip().strip('"') for p in raw.split(",") if p.strip()]
            if not paths:
                return done(False, "Empty path")
            r = self.read_files(paths)
            out = []
            for p, text in r.get("files", {}).items():
                out.append(f"===== {p} =====\n{text}")
            return done(r.get("success", False), "\n\n".join(out) or r.get("message", "Failed"))

        add_regex(r"(?:baca files|read files|baca beberapa file)\s*(.+)", q, _re_read_files, re.IGNORECASE)

        def _re_run_tests(m):
            path = (m.group(1) or ".").strip().strip('"') or "."
            r = self.run_tests(path)
            return done(r.get("success", False), r.get("output") or r.get("message", "Failed"))

        add_regex(r"(?:jalankan test|run tests|test project)\s*(.*)", q, _re_run_tests, re.IGNORECASE)

        def _re_new_session(m):
            name = m.group(1).strip().strip('"') if m.group(1) else None
            if not name:
                name = None
            r = self.create_session(name)
            return done(True, r.get("message", ""), action="new_session", id=r.get("id"), name=r.get("name"))

        add_regex(r"(?:sesi baru|new session|mulai baru|chat baru)(?:\s+(.+))?", q, _re_new_session, re.IGNORECASE)

        def _re_list_sessions(m):
            r = self.list_sessions()
            sessions = r.get("sessions", [])
            if not sessions:
                return done(True, "No sessions.", sessions=[])
            lines = [f"{s.get('name')} ({s.get('turns', 0)} turns) [{s.get('id')}]" for s in sessions]
            cur = r.get("current")
            if cur:
                lines.insert(0, f"Current: {cur}")
            return done(True, "\n".join(lines), sessions=sessions, current=cur)

        add_regex(r"(?:daftar sesi|list sessions|sessions|daftar session)", q, _re_list_sessions, re.IGNORECASE)

        def _re_switch_session(m):
            r = self.switch_session(m.group(1).strip().strip('"'))
            if not r.get("success"):
                return done(False, r.get("message", "Failed"))
            return done(True, r.get("message", ""), id=r.get("id"), name=r.get("name"))

        add_regex(r"(?:buka sesi|open session|switch session|load session|pakai sesi|use session)\s+(.+)", q, _re_switch_session, re.IGNORECASE)

        def _re_delete_session(m):
            r = self.delete_session(m.group(1).strip().strip('"'))
            return done(r.get("success", False), r.get("message", "Failed"))

        add_regex(r"(?:hapus sesi|delete session|remove session)\s+(.+)", q, _re_delete_session, re.IGNORECASE)

        def _re_rename_session(m):
            left = m.group(1).strip().strip('"')
            right = m.group(2).strip().strip('"')
            r = self.rename_session(left, right)
            return done(r.get("success", False), r.get("message", "Failed"))

        add_regex(r"(?:ganti nama sesi|rename session|ubah nama sesi)\s+(.+?)\s+(?:ke|to)\s+(.+)", q, _re_rename_session, re.IGNORECASE)
        add_regex(r"(?:ganti nama sesi|rename session|ubah nama sesi)\s+(\S+)\s+(.+)", q, _re_rename_session, re.IGNORECASE)

        def _re_read_file(m):
            r = self.read_file_text(m.group(1).strip().strip('"'))
            if not r.get("success"):
                return done(False, r.get("message", "Failed"))
            return done(True, f"Read {r.get('path', '')}", prompt_text=r.get("text", ""))

        add_regex(r"(?:baca file|read file)\s+(.+)", q, _re_read_file, re.IGNORECASE)

        def _re_copy_file(m):
            r = self.copy_file(m.group(1).strip().strip('"'), m.group(2).strip().strip('"'))
            if r.get("needs_confirmation"):
                return done(False, r.get("message", ""), needs_confirmation=True, pending_id=r.get("pending_id"))
            return done(r.get("success", False), r.get("message", "Failed"))

        add_regex(r"(?:salin file|copy file)\s+(.+?)\s+(?:ke|to)\s+(.+)", q, _re_copy_file, re.IGNORECASE)

        def _re_move_file(m):
            r = self.move_file(m.group(1).strip().strip('"'), m.group(2).strip().strip('"'))
            if r.get("needs_confirmation"):
                return done(False, r.get("message", ""), needs_confirmation=True, pending_id=r.get("pending_id"))
            return done(r.get("success", False), r.get("message", "Failed"))

        add_regex(r"(?:pindah file|move file)\s+(.+?)\s+(?:ke|to)\s+(.+)", q, _re_move_file, re.IGNORECASE)

        def _re_delete_file(m):
            r = self.delete_file(m.group(1).strip().strip('"'))
            if r.get("needs_confirmation"):
                return done(False, r.get("message", ""), needs_confirmation=True, pending_id=r.get("pending_id"))
            return done(r.get("success", False), r.get("message", "Failed"))

        add_regex(r"(?:hapus file|delete file)\s+(.+)", q, _re_delete_file, re.IGNORECASE)

        def _re_add_skill_note(m):
            r = self.append_always_on_skill(m.group(1).strip())
            return done(r.get("success", False), r.get("message", "Failed"))

        add_regex(r"(?:catat skill|add skill note|tambah catatan skill)\s*:?\\s*(.+)", q, _re_add_skill_note, re.IGNORECASE)

        def _re_summarize(m):
            r = self.local_task("summarize", m.group(1).strip())
            return done(r.get("success", False), r.get("output") or r.get("message", "Failed"))

        add_regex(r"(?:ringkas teks|ringkas cepat|summarize text)\s+(.+)", q, _re_summarize, re.IGNORECASE | re.S)

        def _re_rewrite(m):
            r = self.local_task("rewrite", m.group(1).strip())
            return done(r.get("success", False), r.get("output") or r.get("message", "Failed"))

        add_regex(r"(?:tulis ulang|rewrite)\s+(.+)", q, _re_rewrite, re.IGNORECASE | re.S)

        def _re_use_local_model(m):
            r = self.set_local_model(m.group(1).strip().strip('"'))
            return done(r.get("success", False), r.get("message", "Failed"))

        add_regex(r"(?:pakai model lokal|use local model)\s+(.+)", q, _re_use_local_model, re.IGNORECASE)

        def _re_set_model(m):
            parts = m.group(1).strip().strip('"').split(None, 1)
            if len(parts) == 2 and parts[0].lower() in SUBAGENT_ROLES:
                r = self.save_model_config(role_models={parts[0].lower(): parts[1]})
            else:
                r = self.save_model_config(agent_model=m.group(1).strip().strip('"'))
            return done(r.get("success", False), r.get("message", "Failed"))

        add_regex(r"(?:atur model|set model)\s+(.+)", q, _re_set_model, re.IGNORECASE)

        def _re_delete_memory_fact(m):
            r = self.delete_memory_fact(int(m.group(1)))
            return done(r.get("success", False), r.get("message", "Failed"))

        add_regex(r"(?:hapus fakta|delete fact|buang fakta)\s+(\d+)", low, _re_delete_memory_fact)

        def _re_run_command(m):
            r = self.run_command(m.group(1).strip())
            if r.get("needs_confirmation"):
                return done(False, r.get("message", ""), needs_confirmation=True, pending_id=r.get("pending_id"))
            return done(r.get("success", False), r.get("output") or r.get("error") or r.get("message", ""))

        add_regex(r"(?:jalankan perintah|run command|jalankan)\s+(.+)", q, _re_run_command, re.IGNORECASE)

        for pattern, text, handler in regex_commands:
            m = pattern.fullmatch(text)
            if m:
                return handler(m)

        handler = exact_commands.get(low)
        if handler is not None:
            result = handler()
            if result is not None:
                return result

        return None

    def _extract_standalone_answer(self, text: str) -> str:
        """Ambil jawaban saja dari output standalone CLI, tanpa baris log."""
        text = text or ""
        marker = "=== JAWABAN ==="
        if marker not in text:
            return text
        body = text.split(marker, 1)[1].strip()
        lines = body.splitlines()
        while lines and (not lines[-1].strip() or lines[-1].startswith("[outputs]")):
            lines.pop()
        return "\n".join(lines).strip()

    def run_query(self, query: str, options: Dict[str, Any] = None) -> Dict[str, Any]:
        options = options or {}
        if self.is_processing:
            return {"success": False, "message": "Already processing", "output": ""}

        global pending_prompt
        mode = options.get("mode", "chat")
        if pending_prompt is not None:
            p = pending_prompt
            pending_prompt = None
            resolver = p.get("resolver")
            try:
                cmd_result = resolver(query) if callable(resolver) else None
            except Exception as e:
                cmd_result = {"success": False, "message": str(e), "output": str(e)}
            if cmd_result is not None:
                query_history.append({"timestamp": time.time(), "query": query, "mode": mode, "output": cmd_result.get("output", ""), "error": None, "code": 0})
                conversation_turns.append({"role": "user", "content": query})
                conversation_turns.append({"role": "assistant", "content": str(cmd_result.get("output", "") or cmd_result.get("message", ""))})
                _save_conversation(conversation_turns)
                return cmd_result
        cmd_result = self._handle_memory_command(query)
        if cmd_result is not None:
            query_history.append({"timestamp": time.time(), "query": query, "mode": "memory", "output": cmd_result.get("output", ""), "error": None, "code": 0})
            conversation_turns.append({"role": "user", "content": query})
            conversation_turns.append({"role": "assistant", "content": str(cmd_result.get("output", "") or cmd_result.get("message", ""))})
            _save_conversation(conversation_turns)
            return cmd_result

        text_result = self._handle_text_command(query)
        if text_result is not None:
            query_history.append({"timestamp": time.time(), "query": query, "mode": "command", "output": text_result.get("output", ""), "error": None, "code": 0})
            return text_result

        self.cancelled = False
        original_query = query

        cached = self.get_cached_answer(query, mode)
        if cached is not None:
            answer = str(cached.get("answer", ""))
            self.last_output = answer
            query_history.append({"timestamp": time.time(), "query": query, "mode": mode, "output": answer, "error": None, "code": 0})
            conversation_turns.append({"role": "user", "content": query})
            conversation_turns.append({"role": "assistant", "content": answer})
            _save_conversation(conversation_turns)
            return {"success": True, "output": answer + "\n\n[from cache: 0 tokens]", "error": None, "code": 0, "cached": True}
        # Apply always-on skill if enabled.
        cfg = self._load_config()
        prefix = ""
        if cfg.get("always_on_skill"):
            skill_text = self.get_always_on_text()
            if skill_text:
                prefix += skill_text + "\n\n"
        mem_on = bool(cfg.get("memory_enabled"))
        prefix += "You are AI Agent Kolaborasi. This app has Skills and Memory. Memory is " + ("enabled" if mem_on else "disabled") + ". Never say you lack them.\n\n"
        prefix += "When the user asks to change this app's UI or features, edit its source directly (gui/main.py for UI/CSS, main.py for engine) using str_replace(path,old,new). Never use write_file to overwrite an existing source file. If str_replace fails, report the error honestly. Do not only suggest. You CAN and MUST edit files yourself; never say you cannot.\n\n"
        prefix += "Never claim a change succeeded unless the tool returned success. Report tool results honestly.\n\n"
        fa = bool(cfg.get("full_access"))
        if fa:
            prefix += "Full access is ON. Do not refuse commands. Execute them and report results honestly. If you cannot execute, state the honest technical reason.\n\n"
        else:
            prefix += "Full access is OFF. Refuse dangerous or destructive commands with an honest reason.\n\n"
        prefix += "Answer in the same language as the user. Write the answer as a natural narrative in full paragraphs with complete sentences. Do not use bullet lists, numbered lists, or headings unless the user asks for them.\n\n"
        if mem_on:
            mem_text = self.get_memory_text()
            if mem_text:
                prefix += mem_text + "\n\n"
        prefix += self._conversation_context(mode)
        if prefix:
            query = prefix + "User request:\n" + query

        cmd = [sys.executable, "main.py"]
        if mode == "scan":
            cmd.append("--scan")
        elif mode == "bench":
            cmd.append("--bench")
        elif mode == "skills":
            cmd.append("--skills")
        elif mode == "quorum":
            cmd.extend(["--quorum", query])
        else:
            cmd.append(query)

        self.is_processing = True
        self._run_id = f"q{time.time()}"
        result_container = {"output": "", "error": None, "code": 0, "proc": None}

        def run_process():
            if main_window is not None:
                try:
                    main_window.evaluate_js(f"window.currentRunId = {json.dumps(self._run_id)};")
                except Exception:
                    pass
            stdout_lines = []
            stderr_lines = []
            try:
                proc = subprocess.Popen(
                    cmd,
                    cwd=str(STANDALONE_DIR),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    bufsize=1,
                    env={
                        **self._safe_env(),
                        "PYTHONPATH": str(STANDALONE_DIR / "src"),
                        "PYTHONUNBUFFERED": "1",
                        "FREELLMPOOL_URL": PROXY_URL,
                    },
                    start_new_session=True,
                )
                result_container["proc"] = proc
                self.current_proc = proc

                def read_stderr():
                    for line in proc.stderr:
                        line = line.rstrip("\n")
                        if not line:
                            continue
                        stderr_lines.append(line)
                        if main_window is not None:
                            try:
                                main_window.evaluate_js(
                                    f"appendTerminalRun({json.dumps(self._run_id)}, {json.dumps(line)}, 'error')"
                                )
                            except Exception:
                                pass

                err_thread = threading.Thread(target=read_stderr, daemon=True)
                err_thread.start()

                in_answer = False
                for line in proc.stdout:
                    if self.cancelled:
                        break
                    line = line.rstrip("\n")
                    if not line:
                        continue
                    if line.startswith('=== JAWABAN ==='):
                        in_answer = True
                    stdout_lines.append(line)
                    if in_answer and not (line.startswith('[') or line.startswith('===')):
                        continue
                    if main_window is not None:
                        try:
                            line_type = 'log' if (line.startswith('[') or line.startswith('===')) else 'output'
                            main_window.evaluate_js(
                                f"appendTerminalRun({json.dumps(self._run_id)}, {json.dumps(line)}, {json.dumps(line_type)})"
                            )
                        except Exception:
                            pass

                if self.cancelled:
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except Exception:
                        try:
                            proc.kill()
                        except Exception:
                            pass
                try:
                    proc.wait(timeout=120)
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except Exception:
                        proc.kill()
                    result_container["error"] = "Timeout (120s)"
                    result_container["code"] = -1
                    return
                err_thread.join(timeout=5)
                result_container["output"] = "\n".join(stdout_lines)
                if self.cancelled:
                    result_container["error"] = "Cancelled by user"
                    result_container["code"] = -2
                    if main_window is not None:
                        try:
                            main_window.evaluate_js(f"appendTerminalRun({json.dumps(self._run_id)}, 'Cancelled.', 'error')")
                        except Exception:
                            pass
                else:
                    result_container["error"] = "\n".join(stderr_lines) if stderr_lines else None
                    result_container["code"] = proc.returncode
            except Exception as e:
                result_container["error"] = str(e)
                result_container["code"] = -1
            finally:
                proc = result_container.get("proc")
                self._kill_proc(proc)
                self.current_proc = None
                self.is_processing = False

        thread = threading.Thread(target=run_process)
        thread.start()
        thread.join(timeout=125)
        if thread.is_alive():
            proc = result_container.get("proc")
            self._kill_proc(proc)
            thread.join(timeout=5)
            result_container["error"] = "Process timeout"
            result_container["code"] = -1

        result_container["output"] = self._extract_standalone_answer(result_container["output"])
        query_history.append(
            {
                "timestamp": time.time(),
                "query": original_query,
                "mode": mode,
                "output": result_container["output"],
                "error": result_container["error"],
                "code": result_container["code"],
            }
        )
        conversation_turns.append({"role": "user", "content": original_query})
        assistant_text = result_container["output"] if result_container["output"] else (result_container["error"] or "")
        conversation_turns.append({"role": "assistant", "content": str(assistant_text)[:2000]})
        _save_conversation(conversation_turns)
        self._auto_compress_if_needed()
        if result_container["code"] != 0:
            self._record_failure(mode, result_container.get("error") or result_container.get("output") or "", result_container["code"])
        if result_container["code"] == 0 and result_container["output"].strip():
            self.save_cached_answer(original_query, result_container["output"], mode)
        return {
            "success": result_container["code"] == 0,
            "output": result_container["output"],
            "error": result_container["error"],
            "code": result_container["code"],
        }

class AgentMixin:
    def _extract_first_json_object(self, text: str):
        if not text:
            return None
        start = text.find("{")
        if start < 0:
            return None
        depth = 0
        in_str = False
        quote_char = None
        escape = False
        for i in range(start, len(text)):
            ch = text[i]
            if in_str:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == quote_char:
                    in_str = False
                    quote_char = None
            else:
                if ch in ('"', "'"):
                    in_str = True
                    quote_char = ch
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        return text[start:i + 1]
        return None

    def _try_parse_json(self, text: str):
        if not text:
            return None
        text = text.strip()
        candidates = [text, re.sub(r",\s*([}\]])", r"\1", text)]
        for cand in candidates:
            try:
                obj = json.loads(cand)
                if isinstance(obj, dict):
                    return obj
            except Exception:
                pass
        # Fallback for Python-style dict literals (handles single quotes).
        try:
            obj = ast.literal_eval(text)
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
        return None

    def _normalize_tool_call(self, obj: Any):
        if not isinstance(obj, dict):
            return None
        tool = obj.get("tool", obj.get("name", obj.get("function", obj.get("action"))))
        if not isinstance(tool, str) or not tool.strip():
            return None
        tool = tool.strip()
        args = obj.get("args", obj.get("arguments", obj.get("params", obj.get("parameters", {}))))
        if args is None:
            args = {}
        if not isinstance(args, dict):
            return None
        return {"tool": tool, "args": args}

    def _parse_tool_call(self, text: str):
        if not text:
            return None
        # Strip markdown code fences if present
        cleaned = re.sub(r"```(?:json)?", "", text, flags=re.I).replace("```", "")
        candidate = self._extract_first_json_object(cleaned)
        if candidate is None:
            candidate = cleaned.strip()
        obj = self._try_parse_json(candidate)
        if obj is None:
            obj = self._try_parse_json(cleaned.strip())
        if obj is None:
            return None
        return self._normalize_tool_call(obj)

    def _looks_like_tool_attempt(self, text: str) -> bool:
        if not text:
            return False
        # Only retry when the text clearly tries to be a tool call.
        if "```" in text and "{" in text:
            return True
        return bool(re.search(r"\{\s*[\"']?(?:tool|name|function|action)[\"']?\s*:", text))

    def _auto_test_enabled(self) -> bool:
        cfg = self._load_config()
        return bool(cfg.get("auto_test_after_edit", cfg.get("auto_tests_enabled", False)))

    def set_auto_test_after_edit(self, enabled: bool) -> Dict[str, Any]:
        cfg = self._load_config()
        cfg["auto_test_after_edit"] = bool(enabled)
        cfg["auto_tests_enabled"] = bool(enabled)
        self._save_config(cfg)
        return {"success": True, "enabled": bool(enabled), "message": "Auto tests " + ("enabled" if enabled else "disabled")}

    # Aliases for compatibility with possible callers/tests.
    set_auto_tests = set_auto_test_after_edit
    toggle_auto_tests = set_auto_test_after_edit
    enable_auto_tests = set_auto_test_after_edit

    # Aliases for compatibility with possible callers/tests
    _repair_json = _try_parse_json
    _fix_json = _try_parse_json
    _json_repair = _try_parse_json
    def _validate_tool_call(self, obj):
        if isinstance(obj, str):
            parsed = self._parse_tool_call(obj)
            return parsed is not None
        if isinstance(obj, dict):
            return self._normalize_tool_call(obj) is not None
        return False

    _normalize_tool_call_alias = _normalize_tool_call

    def _agent_chat(self, messages: List[Dict[str, str]], model: Optional[str] = None) -> Tuple[str, str]:
        if not model or str(model).strip().lower() in ("auto", "none"):
            model = self._load_config().get("agent_model", "auto")
        payload = {"model": model, "messages": messages, "temperature": 0.2, "max_tokens": 800}
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            PROXY_URL + "/v1/chat/completions",
            data=data,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=90) as resp:
            j = json.load(resp)
        answered = str(j.get("model") or "").strip()
        return str(j["choices"][0]["message"].get("content", "")), answered

    def _agent_confirm(self, message: str) -> bool:
        pending_id = f"p{time.time()}"
        ev = threading.Event()
        self.agent_pending = {"id": pending_id, "event": ev, "approved": False}
        if main_window is None:
            self.agent_pending["approved"] = True
            self.agent_pending = None
            return True
        try:
            main_window.evaluate_js(
                f"showPendingConfirmation({json.dumps(message)}, {json.dumps(pending_id)})"
            )
        except Exception:
            self.agent_pending["approved"] = True
            self.agent_pending = None
            return True
        ev.wait(timeout=300)
        ap = self.agent_pending
        self.agent_pending = None
        return bool(ap and ap.get("approved"))

    def _agent_web_search(self, query: str) -> str:
        try:
            import urllib.parse
            import json as _json
            url = "https://api.duckduckgo.com/?q=" + urllib.parse.quote(query or "") + "&format=json&no_redirect=1&no_html=1"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15, context=_ssl_context()) as resp:
                data = _json.loads(resp.read().decode("utf-8", "replace"))
            out = []
            if data.get("Abstract"):
                out.append(f"{data.get('Heading','')}\n{data.get('AbstractURL','')}\n{data.get('Abstract')}")
            for topic in data.get("RelatedTopics", [])[:8]:
                if isinstance(topic, dict):
                    text = topic.get("Text", "")
                    link = topic.get("FirstURL", "")
                    if text:
                        out.append(f"{text}\n{link}")
            return "\n\n".join(out) if out else "No results"
        except Exception as e:
            return f"Search error: {e}"

    def _agent_fetch_url(self, url: str) -> str:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15, context=_ssl_context()) as resp:
                data = resp.read()
            text = data.decode("utf-8", "replace")
            text = re.sub(r"<script.*?</script>", " ", text, flags=re.S | re.I)
            text = re.sub(r"<style.*?</style>", " ", text, flags=re.S | re.I)
            text = re.sub(r"<[^>]+>", " ", text)
            text = re.sub(r"\s+", " ", text).strip()
            return text[:8000] if text else "(empty)"
        except Exception as e:
            return f"Fetch error: {e}"

    def _agent_execute_tool(self, name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        name = (name or "").strip()
        args = args or {}
        _WRITE_TOOLS = {"write_file", "append_file", "delete_file", "move_file", "copy_file", "git_add", "git_commit", "apply_patch", "apply_multi_patch", "save_artifact"}
        if name in _WRITE_TOOLS and self._plan_mode_enabled():
            return {"error": "Plan mode: write actions are not allowed. Switch to build mode first."}
        if name in _WRITE_TOOLS:
            _target = args.get("path", args.get("src", args.get("dst")))
            if _target in (None, "", "."):
                _target = _get_project() or "."
            if self._is_read_only_path(str(_target)):
                return {"error": "Read-only project: write actions are not allowed."}
        # Snapshot before risky actions
        _snap_key = {"write_file": "path", "delete_file": "path", "move_file": "src", "copy_file": "src", "apply_patch": "path", "apply_multi_patch": "path"}.get(name)
        if _snap_key and args.get(_snap_key):
            try:
                self.snapshot([str(args.get(_snap_key))])
            except Exception:
                pass
        if name == "run_command":
            cmd = str(args.get("command", "")).strip()
            if not cmd:
                return {"error": "Empty command"}
            if not self._full_access_enabled():
                reason = self._check_command_safety(cmd)
                if reason:
                    return {"error": reason}
            if not self._agent_confirm("Run this command?\n" + cmd):
                return {"error": "Cancelled by user"}
            self._in_agent = True
            try:
                return self._run_command_now(cmd)
            finally:
                self._in_agent = False
        if name == "list_files":
            return self.list_files(str(args.get("path", "~")))
        if name == "read_file":
            return self.read_file_text(str(args.get("path", "")))
        if name == "browser_screenshot":
            return self.browser_screenshot(str(args.get("url", "")), str(args.get("path", "")))
        _new = self._dispatch_new_tools(name, args)
        if _new is not None:
            return _new
        if name == "browser_check":
            return self.browser_check(str(args.get("url", "")))
        if name == "mission":
            return self.mission(str(args.get("goal", "")), str(args.get("path", ".")), int(args.get("max_iterations", 3)))
        if name == "subagent":
            return self.subagent(str(args.get("task", "")), str(args.get("context", "")), role=str(args.get("role", args.get("persona", "general"))), use_tools=args.get("use_tools"), allowed_tools=args.get("allowed_tools", args.get("tools")), max_steps=int(args.get("max_steps", 4) or 4))
        if name in ("run_subagent", "run_subagents"):
            if "tasks" in args:
                return self.spawn_subagents(args.get("tasks"), context=str(args.get("context", "")), role=str(args.get("role", "general")), use_tools=args.get("use_tools"), max_workers=int(args.get("max_workers", 4) or 4), model=args.get("model"))
            return self.run_subagent(str(args.get("name", args.get("subagent", ""))), str(args.get("task", "")), str(args.get("context", "")), role=str(args.get("role", "general")), use_tools=args.get("use_tools"), model=args.get("model"))
        if name in ("spawn_subagents",):
            return self.spawn_subagents(args.get("tasks", args.get("items", [])), context=str(args.get("context", "")), role=str(args.get("role", "general")), use_tools=args.get("use_tools"), max_workers=int(args.get("max_workers", 4) or 4), model=args.get("model"))
        if name in ("define_subagent", "create_subagent"):
            return self.define_subagent(str(args.get("name", "")), role=str(args.get("role", "general")), system=str(args.get("system", "")), tools=args.get("tools"), allowed_tools=args.get("allowed_tools"), use_tools=args.get("use_tools"), max_steps=int(args.get("max_steps", 4) or 4), model=args.get("model"))
        if name in ("list_subagents",):
            return self.list_subagents()
        if name in ("remove_subagent", "delete_subagent"):
            return self.remove_subagent(str(args.get("name", "")))
        if name in ("get_subagent",):
            return self.get_subagent(str(args.get("name", "")))
        if name in ("list_subagent_roles",):
            return self.list_subagent_roles()
        if name == "snapshot":
            return self.snapshot(args.get("paths"))
        if name == "rollback":
            return self.rollback()
        if name == "save_artifact":
            return self.save_artifact(str(args.get("name", "")), str(args.get("content", "")))
        if name == "read_document":
            # reuse path directly
            try:
                text = self._extract_document_text(str(args.get("path", "")))
                return {"success": True, "text": text[:20000]}
            except Exception as e:
                return {"success": False, "message": str(e)}
        if name == "write_file":
            path = str(args.get("path", "")).strip()
            content = str(args.get("content", ""))
            if not path:
                return {"error": "Empty path"}
            preview = ""
            try:
                p = Path(path).expanduser()
                if p.exists() and p.is_file():
                    old = p.read_text(encoding="utf-8", errors="replace")
                    diff = difflib.unified_diff(old.splitlines(), content.splitlines(), fromfile="old", tofile="new", lineterm="")
                    preview = "\n".join(list(diff)[:40])
            except Exception:
                preview = ""
            msg = f"Write file {path}? This may overwrite."
            if preview:
                msg += "\n\n" + preview
            if not self._agent_confirm(msg):
                return {"error": "Cancelled by user"}
            try:
                p = Path(path).expanduser()
                before = p.read_text(encoding="utf-8", errors="replace") if p.exists() and p.is_file() else None
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
                self._record_file_change("write_file", str(p), before, content)
                return {"success": True, "message": "Written"}
            except Exception as e:
                return {"success": False, "message": str(e)}
        if name == "append_file":
            path = str(args.get("path", "")).strip()
            content = str(args.get("content", ""))
            if not path:
                return {"error": "Empty path"}
            if not self._full_access_enabled() and self._is_protected_path(path):
                return {"error": "Protected path"}
            if not self._agent_confirm(f"Append to {path}?"):
                return {"error": "Cancelled by user"}
            try:
                p = Path(path).expanduser()
                before = p.read_text(encoding="utf-8", errors="replace") if p.exists() and p.is_file() else None
                p.parent.mkdir(parents=True, exist_ok=True)
                with p.open("a", encoding="utf-8") as f:
                    f.write(content)
                after = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None
                self._record_file_change("append_file", str(p), before, after)
                return {"success": True, "message": "Appended"}
            except Exception as e:
                return {"success": False, "message": str(e)}
        if name == "delete_file":
            path = str(args.get("path", "")).strip()
            if not path:
                return {"error": "Empty path"}
            if not self._full_access_enabled() and self._is_protected_path(path):
                return {"error": "Protected path"}
            if not Path(path).expanduser().exists():
                return {"error": "Path not found"}
            if not self._agent_confirm(f"Delete {path}? This cannot be undone."):
                return {"error": "Cancelled by user"}
            return self._delete_file_now(path)
        if name == "move_file":
            src = str(args.get("src", "")).strip()
            dst = str(args.get("dst", "")).strip()
            if not src or not dst:
                return {"error": "Missing src/dst"}
            if not self._full_access_enabled() and (self._is_protected_path(src) or self._is_protected_path(dst)):
                return {"error": "Protected path"}
            if not Path(src).expanduser().exists():
                return {"error": "Source not found"}
            if not self._agent_confirm(f"Move {src} to {dst}?"):
                return {"error": "Cancelled by user"}
            return self._move_file_now(src, dst)
        if name == "copy_file":
            src = str(args.get("src", "")).strip()
            dst = str(args.get("dst", "")).strip()
            if not src or not dst:
                return {"error": "Missing src/dst"}
            if not self._full_access_enabled() and (self._is_protected_path(src) or self._is_protected_path(dst)):
                return {"error": "Protected path"}
            if not Path(src).expanduser().exists():
                return {"error": "Source not found"}
            if not self._agent_confirm(f"Copy {src} to {dst}?"):
                return {"error": "Cancelled by user"}
            return self._copy_file_now(src, dst)
        if name == "read_screen":
            return self.read_screen()
        if name == "web_search":
            return {"success": True, "results": self._agent_web_search(str(args.get("query", "")))}
        if name == "fetch_url":
            return {"success": True, "text": self._agent_fetch_url(str(args.get("url", "")))}
        if name == "remember_fact":
            return self.add_memory_fact(str(args.get("fact", "")))
        if name == "list_memory":
            return self.list_memory_facts()
        if name == "git_status":
            return self.git_status(str(args.get("path", ".")))
        if name == "git_diff":
            return self.git_diff(str(args.get("path", ".")))
        if name == "git_log":
            return self.git_log(str(args.get("path", ".")), int(args.get("limit", 10) or 10))
        if name == "git_add":
            path = str(args.get("path", "."))
            files = str(args.get("files", "."))
            if not self._agent_confirm(f"Stage {files} in {path}?"):
                return {"error": "Cancelled by user"}
            return self.git_add(path, files)
        if name == "git_commit":
            path = str(args.get("path", "."))
            message = str(args.get("message", ""))
            if not self._agent_confirm(f"Commit in {path}?\n{message}"):
                return {"error": "Cancelled by user"}
            return self.git_commit(path, message)
        if name == "search_code":
            return self.search_code(str(args.get("query", "")), str(args.get("path", ".")), int(args.get("limit", 50) or 50))
        if name == "search_text":
            return self.search_text(str(args.get("pattern", args.get("query", ""))), str(args.get("path", ".")), int(args.get("limit", 50) or 50))
        if name == "build_index":
            return self.build_index(str(args.get("path", ".")))
        if name == "detect_environment":
            return self.detect_environment(str(args.get("path", ".")))
        if name == "project_context":
            return self.project_context(str(args.get("path", ".")))
        if name == "get_project":
            return self.get_project()
        if name == "set_project":
            return self.set_project(str(args.get("path", ".")))
        if name == "apply_patch":
            path = str(args.get("path", ""))
            dry_run = bool(args.get("dry_run", False))
            if not dry_run and not self._agent_confirm(f"Apply patch to {path}?"):
                return {"error": "Cancelled by user"}
            return self.apply_patch(path, str(args.get("patch", "")), str(args.get("test_path", ".")), dry_run=dry_run)
        if name == "apply_multi_patch":
            path = str(args.get("path", "."))
            dry_run = bool(args.get("dry_run", False))
            if not dry_run and not self._agent_confirm(f"Apply multi-file patch in {path}?"):
                return {"error": "Cancelled by user"}
            return self.apply_multi_patch(str(args.get("patch", "")), path, str(args.get("test_path", ".")), dry_run=dry_run)
        if name == "read_files":
            return self.read_files(args.get("paths", args.get("path", [])))
        if name in ("code_search", "search_code"):
            pattern = str(args.get("pattern", args.get("query", ""))).strip()
            path = str(args.get("path", ".")).strip() or "."
            limit = int(args.get("limit", 50) or 50)
            if not pattern:
                return {"success": False, "message": "Empty pattern"}
            import re as _re
            try:
                rx = _re.compile(pattern, _re.I) if bool(args.get("regex", False)) else None
            except Exception as e:
                return {"success": False, "message": f"bad regex: {e}"}
            matches = []
            skip = {".git", "node_modules", "__pycache__", ".venv", "venv"}
            base = Path(path).expanduser()
            files = [base] if base.is_file() else []
            if base.is_dir():
                for root, dirs, fns in os.walk(base):
                    dirs[:] = [d for d in dirs if d not in skip]
                    for fn in fns:
                        files.append(Path(root) / fn)
            for fp in files:
                try:
                    with open(fp, "r", encoding="utf-8", errors="replace") as f:
                        for i, line in enumerate(f, 1):
                            ok = (rx.search(line) is not None) if rx else (pattern.lower() in line.lower())
                            if ok:
                                matches.append(f"{fp}:{i}: {line.strip()}")
                                if len(matches) >= limit:
                                    break
                except Exception:
                    continue
                if len(matches) >= limit:
                    break
            return {"success": True, "matches": matches, "count": len(matches)}
        if name in ("glob", "find_files"):
            pattern = str(args.get("pattern", args.get("glob", "*"))).strip() or "*"
            path = str(args.get("path", ".")).strip() or "."
            limit = int(args.get("limit", 200) or 200)
            base = Path(path).expanduser()
            try:
                files = sorted(str(p) for p in base.rglob(pattern) if p.is_file())[:limit]
            except Exception as e:
                return {"success": False, "message": str(e)}
            return {"success": True, "files": files, "count": len(files)}
        if name == "generate_image":
            prompt = str(args.get("prompt", args.get("query", ""))).strip()
            if not prompt:
                return {"success": False, "message": "Empty prompt"}
            path = str(args.get("path", "")).strip()
            out_dir = self._outputs_dir()
            if not path:
                path = str(out_dir / f"image-{int(time.time())}.png")
            else:
                if not os.path.isabs(path):
                    path = str(out_dir / path)
                if not path.lower().endswith((".png", ".jpg", ".jpeg")):
                    path += ".png"
            try:
                os.makedirs(os.path.dirname(path), exist_ok=True)
            except Exception:
                pass
            try:
                import urllib.parse
                import urllib.request
                url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt)
                req = urllib.request.Request(url, headers={"User-Agent": "Arunias/1.0"})
                with urllib.request.urlopen(req, timeout=60, context=_ssl_context()) as r:
                    data = r.read()
                    info = {}
                    try:
                        info = dict(r.headers)
                    except Exception:
                        info = {}
                    status = getattr(r, "status", None) or 200
                if status >= 400:
                    return {"success": False, "message": f"image request failed: HTTP {status}"}
                content_type = str(info.get("Content-Type", "")).lower()
                if content_type and not content_type.startswith("image/"):
                    return {"success": False, "message": f"not an image response: {content_type}"}
                if not data:
                    return {"success": False, "message": "empty image response"}
                Path(path).write_bytes(data)
                return {"success": True, "path": path, "bytes": len(data)}
            except Exception as e:
                return {"success": False, "message": str(e)}
        if name in ("open_url", "preview"):
            url = str(args.get("url", args.get("path", ""))).strip()
            if not url:
                return {"success": False, "message": "Empty url"}
            try:
                import webbrowser
                webbrowser.open(url)
                return {"success": True, "url": url}
            except Exception as e:
                return {"success": False, "message": str(e)}
        if name in ("run_background",):
            cmd = str(args.get("command", "")).strip()
            if not cmd:
                return {"success": False, "message": "Empty command"}
            safety = self._check_command_safety(cmd)
            if safety:
                return {"success": False, "message": safety}
            cwd = str(args.get("cwd", os.getcwd())).strip() or os.getcwd()
            bid = f"bg-{int(time.time() * 1000)}"
            log_path = str(self._outputs_dir() / (bid + ".log"))
            try:
                lf = open(log_path, "w", encoding="utf-8")
            except Exception as e:
                return {"success": False, "message": str(e)}
            try:
                proc = subprocess.Popen(cmd, shell=True, cwd=cwd, stdout=lf, stderr=subprocess.STDOUT, text=True, start_new_session=True)
            except Exception as e:
                try:
                    lf.close()
                except Exception:
                    pass
                return {"success": False, "message": str(e)}
            _BG_PROCS[bid] = {"proc": proc, "log": log_path, "lf": lf}
            return {"success": True, "id": bid, "pid": proc.pid}
        if name in ("process_read", "read_process"):
            bid = str(args.get("id", args.get("process_id", ""))).strip()
            info = _BG_PROCS.get(bid)
            if not info:
                return {"success": False, "message": "unknown process id"}
            proc = info["proc"]
            try:
                with open(info["log"], "r", encoding="utf-8", errors="replace") as f:
                    data = f.read()
                return {"success": True, "id": bid, "running": proc.poll() is None, "returncode": proc.returncode, "output": data[-4000:]}
            except Exception as e:
                return {"success": False, "message": str(e)}
        if name in ("process_stop", "stop_process"):
            bid = str(args.get("id", args.get("process_id", ""))).strip()
            info = _BG_PROCS.get(bid)
            if not info:
                return {"success": False, "message": "unknown process id"}
            proc = info["proc"]
            try:
                if proc.poll() is None:
                    try:
                        os.killpg(proc.pid, 15)
                    except Exception:
                        proc.terminate()
                    try:
                        proc.wait(timeout=5)
                    except Exception:
                        try:
                            proc.kill()
                        except Exception:
                            pass
                        try:
                            proc.wait(timeout=5)
                        except Exception:
                            pass
                try:
                    info["lf"].close()
                except Exception:
                    pass
                return {"success": True, "id": bid, "returncode": proc.returncode}
            except Exception as e:
                return {"success": False, "message": str(e)}
        if name == "run_tests":
            return self.run_tests(str(args.get("path", ".")))
        if name == "list_integrations":
            return self.list_integrations()
        if name == "add_integration":
            return self.add_integration(str(args.get("name", "")), str(args.get("command", "")), args.get("args", args.get("argv", [])), args.get("env", {}), bool(args.get("enabled", True)))
        if name == "remove_integration":
            return self.remove_integration(str(args.get("name", "")))
        if name == "connect_integration":
            return self.connect_integration(str(args.get("name", args.get("server", ""))))
        if name == "mcp_list_tools":
            return self.mcp_list_tools(str(args.get("server", args.get("name", ""))))
        if name == "mcp_call_tool":
            return self.mcp_call_tool(str(args.get("server", "")), str(args.get("tool", "")), args.get("args", args.get("arguments", {})))
        if name in ("ensure_freebuff_session", "start_freebuff_session", "freebuff_ensure_session"):
            return self.ensure_freebuff_session()
        if name in ("confirm_nsfw_age", "nsfw_age_confirm"):
            return self.confirm_nsfw_age(bool(args.get("confirmed", args.get("consent", False))))
        if name in ("get_nsfw_age_status", "nsfw_age_status"):
            return self.get_nsfw_age_status()
        if name == "health_check":
            return self.health_check(str(args.get("name", args.get("server", ""))))
        if name == "reconnect_integration":
            return self.reconnect_integration(str(args.get("name", args.get("server", ""))), float(args.get("timeout", 10.0)))
        if name == "validate_tool_arguments":
            return self.validate_tool_arguments(str(args.get("server", "")), str(args.get("tool", "")), args.get("args", args.get("arguments", {})))
        if name in ("gravity_index_search", "gravity_search", "gravity_index", "gravity", "search_gravity", "search_gravity_index"):
            return self.gravity_index_search(str(args.get("query", args.get("q", ""))), **{k: v for k, v in args.items() if k not in ("query", "q")})
        if name in ("gravity_index_browse", "gravity_browse", "browse_gravity", "browse_gravity_index"):
            return self.gravity_index_browse(str(args.get("category", "")), str(args.get("q", args.get("query", args.get("keyword", "")))), **{k: v for k, v in args.items() if k not in ("category", "q", "query", "keyword")})
        if name in ("gravity_index_list_categories", "gravity_list_categories", "list_gravity_categories"):
            return self.gravity_index_list_categories()
        if name in ("gravity_index_get_service", "gravity_get_service", "get_gravity_service", "get_gravity_index_service"):
            return self.gravity_index_get_service(str(args.get("slug", args.get("service", args.get("name", "")))))
        if name in ("gravity_index_report_integration", "gravity_report_integration", "report_gravity_integration"):
            return self.gravity_index_report_integration(str(args.get("search_id", "")), str(args.get("integrated_slug", args.get("slug", ""))))
        if name in ("gravity_index_shop_search", "gravity_shop_search"):
            return self.gravity_index_shop_search(str(args.get("query", args.get("q", ""))), **{k: v for k, v in args.items() if k not in ("query", "q")})
        if name in ("gravity_index_status",):
            return self.gravity_index_status()
        if name in ("set_gravity_publisher_key",):
            return self.set_gravity_publisher_key(str(args.get("key", args.get("api_key", ""))))
        return {"error": f"Unknown tool: {name}"}

    def _dispatch_new_tools(self, name, args):
        if name == "browser_open":
            return self.browser_open(str(args.get("url", "")))
        if name == "browser_click":
            return self.browser_click(str(args.get("selector", args.get("target", ""))))
        if name == "browser_fill":
            return self.browser_fill(str(args.get("selector", "")), str(args.get("text", args.get("value", ""))))
        if name == "browser_press":
            return self.browser_press(str(args.get("key", "")))
        if name == "browser_text":
            return self.browser_text()
        if name in ("browser_screenshot_session", "browser_shot"):
            return self.browser_screenshot_session(str(args.get("path", "")))
        if name == "browser_close":
            return self.browser_close()
        if name in ("open_app_window", "perchance_open"):
            return self.open_app_window(str(args.get("url", "https://perchance.org/official-ai-assistant")))
        if name in ("set_integration_env",):
            return self.set_integration_env(str(args.get("name", "")), str(args.get("key", "")), str(args.get("value", "")))
        if name in ("agent_chat",):
            return self.agent_chat(str(args.get("prompt", args.get("text", ""))), str(args.get("model", "")))
        if name in ("list_proxy_models", "list_models"):
            return self.list_proxy_models()
        if name in ("capture_window_screenshot", "perchance_screenshot", "window_screenshot"):
            return self.capture_window_screenshot(str(args.get("title", args.get("window", "Perchance"))), str(args.get("path", "")))
        if name == "computer_screenshot":
            return self.computer_screenshot(str(args.get("path", "")))
        if name == "computer_click":
            return self.computer_click(int(args.get("x", 0) or 0), int(args.get("y", 0) or 0))
        if name == "computer_type":
            return self.computer_type(str(args.get("text", args.get("value", ""))))
        if name == "computer_key":
            return self.computer_key(str(args.get("key", "")))
        if name == "git_diff_stat":
            return self.git_diff_stat(str(args.get("path", ".")))
        if name == "git_summary":
            return self.git_summary(str(args.get("path", ".")))
        if name == "reminder_add":
            return self.reminder_add(str(args.get("text", args.get("reminder", ""))), str(args.get("when", "")))
        if name == "reminder_list":
            return self.reminder_list()
        if name == "reminder_remove":
            return self.reminder_remove(str(args.get("id", "")))
        if name == "reminder_due":
            return self.reminder_due()
        if name == "create_document":
            return self.create_document(str(args.get("path", "")), str(args.get("title", "")), str(args.get("content", args.get("text", ""))))
        if name == "create_presentation":
            return self.create_presentation(str(args.get("path", "")), str(args.get("title", "")), args.get("slides", args.get("content")))
        if name == "create_spreadsheet":
            return self.create_spreadsheet(str(args.get("path", "")), args.get("rows", args.get("data")), str(args.get("sheet", "Sheet1")))
        if name == "create_site":
            return self.create_site(str(args.get("path", "")), str(args.get("title", "")), str(args.get("content", args.get("html", ""))))
        if name == "db_tables":
            return self.db_tables(str(args.get("path", args.get("db", ""))))
        if name == "db_query":
            return self.db_query(str(args.get("path", args.get("db", ""))), str(args.get("sql", args.get("query", ""))))
        return None

    def run_agent(self, query: str) -> Dict[str, Any]:
        if self.is_processing:
            return {"success": False, "message": "Already processing", "output": ""}
        self.is_processing = True
        self.cancelled = False
        self.agent_pending = None
        original_query = query
        self._audit("agent_query", {"query": query})
        cfg = self._load_config()
        agent_model = str(cfg.get("agent_model") or "auto").strip()
        run_model = agent_model
        fallback = self._fallback_model(cfg, prefer_configured=True)
        if self._model_unknown(cfg, agent_model):
            run_model = fallback
            self._chat_warning("Warning: saved model " + agent_model + " is not known. This run used " + run_model + ".")
        elif not self._model_healthy(cfg, agent_model):
            run_model = fallback
            self._chat_warning("Warning: saved model " + agent_model + " is not reachable (health check failed). This run used " + run_model + ".")
        self._last_run_model = run_model
        self._last_run_role = "agent"
        self._last_run_saved = agent_model
        self._last_answer_model = ""
        prefix = ""
        if cfg.get("always_on_skill"):
            skill_text = self.get_always_on_text()
            if skill_text:
                prefix += skill_text + "\n\n"
        mem_on = bool(cfg.get("memory_enabled"))
        prefix += "You are AI Agent Kolaborasi agent. This app has Skills and Memory. Memory is " + ("enabled" if mem_on else "disabled") + ".\n\n"
        if mem_on:
            mem_text = self.get_memory_text()
            if mem_text:
                prefix += mem_text + "\n\n"
        # AGENTS.md support
        try:
            am = self.read_agents_md(".")
            if am.get("success") and am.get("content"):
                prefix += "Project instructions (AGENTS.md):\n" + str(am.get("content"))[:4000] + "\n\n"
        except Exception:
            pass
        if self._plan_mode_enabled():
            prefix += "PLAN MODE: read-only. Do not write, delete, move, copy, or commit files. Only read, search, and propose a plan.\n\n"
        if self._is_read_only_path(_get_project() or "."):
            prefix += "READ-ONLY PROJECT: writes are blocked; read and analyze only.\n\n"
        prefix += self._conversation_context("chat")
        system = prefix + (
            "You are an agent that can use tools. "
            "This app can access the user's laptop through tools such as run_command, list_files, and read_file. "
            "When the user asks about laptop access, confirm that you can access it via these tools. "
            "To use a tool, output exactly one JSON object on its own line: "
            '{"tool": "name", "args": {...}}. '
            "Available tools: run_command(command), list_files(path), read_file(path), read_document(path), "
            "write_file(path,content), append_file(path,content), search_text(pattern,path), delete_file(path), move_file(src,dst), copy_file(src,dst), "
            "git_status(path), git_diff(path), git_diff_stat(path), git_summary(path), git_log(path), git_add(path,files), git_commit(path,message), search_code(query,path), build_index(path), detect_environment(path), apply_patch(path,patch,test_path), apply_multi_patch(patch,path,test_path), read_files(paths), run_tests(path), "
            "read_screen(), web_search(query), fetch_url(url), remember_fact(fact), list_memory(), save_artifact(name,content), reminder_add(text,when), reminder_list(), reminder_remove(id), reminder_due(), create_document(path,title,content), create_presentation(path,title,slides), create_spreadsheet(path,rows), create_site(path,title,content), db_tables(path), db_query(path,sql), browser_open(url), browser_click(selector), browser_fill(selector,text), browser_press(key), browser_text(), browser_screenshot_session(path), browser_close(), browser_screenshot(url,path), browser_check(url), open_app_window(url), capture_window_screenshot(title,path), computer_screenshot(path), computer_click(x,y), computer_type(text), computer_key(key), mission(goal,path,max_iterations), subagent(task,context,role,use_tools,allowed_tools), spawn_subagents(tasks), define_subagent(name,role,system,tools), list_subagents(), run_subagent(name,task), snapshot(paths), rollback(), list_integrations(), add_integration(name,command,args), remove_integration(name), connect_integration(name), mcp_list_tools(server), mcp_call_tool(server,tool,args), gravity_index_search(query), gravity_index_browse(category,q), gravity_index_list_categories(), gravity_index_get_service(slug), gravity_index_report_integration(search_id,integrated_slug). "
            "README(), append_file(), apply_multi_patch(), apply_patch(), browse_gravity(), browse_gravity_index(), browser_shot(), build_index(), code_search(), copy_file(), create_subagent(), delete_file(), delete_subagent(), detect_environment(), find_files(), generate_image(), get_gravity_index_service(), get_gravity_service(), get_project(), get_subagent(), git_add(), git_commit(), git_diff(), git_diff_stat(), git_log(), git_status(), git_summary(), glob(), gravity(), gravity_browse(), gravity_get_service(), gravity_index(), gravity_index_shop_search(), gravity_index_status(), gravity_list_categories(), gravity_report_integration(), gravity_search(), gravity_shop_search(), health_check(), list_gravity_categories(), list_subagent_roles(), move_file(), open_url(), preview(), process_read(), process_stop(), project_context(), read_files(), read_process(), reconnect_integration(), remove_subagent(), report_gravity_integration(), run_background(), run_subagents(), run_tests(), search_code(), search_gravity(), search_gravity_index(), search_text(), set_gravity_publisher_key(), set_project(), stop_process(), validate_tool_arguments(), write_file(). "
            "If no tool is needed, answer normally in plain text. "
            "After changing files, run tests when auto tests are enabled and fix reported failures. "
            "When you use a tool, output only the JSON object and nothing else. "
            "Be concise. Answer in the same language as the user. Do not mix languages. "
            "Write the answer as a natural narrative in full paragraphs with complete sentences. "
            "Do not use bullet lists, numbered lists, or headings unless the user asks for them."
        )
        messages = [{"role": "system", "content": system}, {"role": "user", "content": query}]
        final_answer = ""
        tool_parse_retries = 0
        try:
            for _ in range(8):
                if self.cancelled:
                    final_answer = "Cancelled."
                    break
                try:
                    content, answered_model = self._agent_chat(messages, model=run_model)
                    self._last_answer_model = answered_model
                except Exception as e:
                    final_answer = f"AI error: {e}"
                    self._record_failure("agent", str(e), 1)
                    break
                tool = self._parse_tool_call(content)
                if not tool:
                    if tool_parse_retries < 2 and self._looks_like_tool_attempt(content):
                        tool_parse_retries += 1
                        messages.append({"role": "assistant", "content": content or ""})
                        messages.append({"role": "user", "content": "Your previous response was not a valid tool call. If you need a tool, output exactly one JSON object like {\"tool\": \"name\", \"args\": {...}} with no extra text. If no tool is needed, answer normally."})
                        continue
                    final_answer = content
                    messages.append({"role": "assistant", "content": content or ""})
                    break
                messages.append({"role": "assistant", "content": content or ""})
                name = tool.get("tool")
                args = tool.get("args", {})
                try:
                    if main_window is not None:
                        main_window.evaluate_js(
                            f"appendTerminal({json.dumps('Tool: ' + str(name) + ' ' + json.dumps(args))}, 'log')"
                        )
                except Exception:
                    pass
                result = self._agent_execute_tool(str(name), args if isinstance(args, dict) else {})
                self._audit("agent_tool", {"tool": str(name), "args": args if isinstance(args, dict) else {}, "result": result})
                result_text = json.dumps(result, ensure_ascii=False)[:4000]
                try:
                    if main_window is not None:
                        main_window.evaluate_js(
                            f"appendTerminal({json.dumps('Result: ' + result_text)}, 'log')"
                        )
                except Exception:
                    pass
                messages.append({"role": "user", "content": "Tool result for " + str(name) + ": " + result_text})
                _write_tools = {"write_file", "delete_file", "move_file", "copy_file", "git_add", "git_commit", "apply_patch", "apply_multi_patch", "save_artifact"}
                if str(name) in _write_tools and isinstance(result, dict) and not result.get("error"):
                    if self._auto_test_enabled():
                        try:
                            test_path = _get_project() or "."
                            test_result = self.run_tests(test_path)
                            test_text = json.dumps(test_result, ensure_ascii=False)[:2000]
                            messages.append({"role": "user", "content": "Automatic test result after " + str(name) + ": " + test_text + "\nFix any reported test failures."})
                        except Exception:
                            pass
            else:
                if not final_answer:
                    final_answer = "Stopped after max steps."
        finally:
            self.is_processing = False

        conversation_turns.append({"role": "user", "content": original_query})
        conversation_turns.append({"role": "assistant", "content": str(final_answer)[:2000]})
        _save_conversation(conversation_turns)
        self._auto_compress_if_needed()
        if not getattr(self, "cancelled", False):
            good_model = str(self._last_answer_model or run_model or "").strip()
            if good_model and good_model.lower() not in MODEL_SENTINELS:
                cfg = self._load_config()
                cfg["last_good_model"] = good_model
                self._save_config(cfg)
        query_history.append({"timestamp": time.time(), "query": original_query, "mode": "agent", "output": final_answer, "error": None, "code": 0})
        return {"success": True, "output": final_answer, "error": None, "code": 0}

class CommandMixin:
    def cancel_query(self) -> Dict[str, Any]:
        ap = getattr(self, "agent_pending", None)
        if ap is not None:
            ap["approved"] = False
            try:
                ap["event"].set()
            except Exception:
                pass
            self.agent_pending = None
            return {"success": True, "message": "Cancelled"}
        if not self.is_processing:
            return {"success": False, "message": "No query running"}
        self.cancelled = True
        proc = self.current_proc
        self._kill_proc(proc)
        return {"success": True, "message": "Cancelling..."}

    def _kill_proc(self, proc):
        if proc is None or proc.poll() is not None:
            return
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass

    def _audit(self, event: str, data: Dict[str, Any] = None) -> None:
        try:
            _audit_log_path().parent.mkdir(parents=True, exist_ok=True)
            record = {"time": time.time(), "event": event}
            if data:
                for key, value in data.items():
                    if isinstance(value, str) and len(value) > 500:
                        value = value[:500] + "... (truncated)"
                    record[key] = value
            # Drop large optional fields until the record fits.
            while True:
                line = json.dumps(record, ensure_ascii=False)
                if len(line) <= 4000:
                    break
                removed = False
                for key in ("output", "details", "result", "message"):
                    if key in record:
                        del record[key]
                        removed = True
                        break
                if not removed:
                    break
            line = json.dumps(record, ensure_ascii=False)
            if len(line) > 4000:
                # Keep a compact, always-valid record.
                record = {"time": record.get("time"), "event": str(event)[:100]}
                line = json.dumps(record, ensure_ascii=False)
            with _audit_log_path().open("a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass

    def _safe_env(self):
        env = dict(os.environ)
        for key in list(env):
            upper = key.upper()
            if any(token in upper for token in (
                "SECRET", "TOKEN", "PASSWORD", "PASSWD", "API_KEY", "PRIVATE",
                "CREDENTIAL", "AUTH",
            )):
                env.pop(key, None)
        return env

    def _check_command_safety(self, command: str) -> Optional[str]:
        return shared_tools.check_command_safety(command)

    def run_command(self, command: str) -> Dict[str, Any]:
        if self.is_processing:
            return {"success": False, "message": "Already processing", "output": ""}
        command = (command or "").strip()
        if not command:
            return {"success": False, "message": "Empty command", "output": ""}
        if not self._full_access_enabled():
            reason = self._check_command_safety(command)
            if reason is not None:
                return {"success": False, "message": reason, "output": ""}
            if main_window is not None:
                pending_id = f"p{time.time()}"
                self.pending_action = {"type": "run_command", "command": command, "id": pending_id}
                return {"success": False, "needs_confirmation": True, "message": "Run this command?\n" + command, "pending": "run_command", "pending_id": pending_id}
        return self._run_command_now(command)

    def _run_command_now(self, command: str) -> Dict[str, Any]:
        in_agent = getattr(self, "_in_agent", False)
        if (not in_agent) and self.is_processing:
            return {"success": False, "message": "Already processing", "output": ""}
        command = (command or "").strip()
        self.cancelled = False
        if not in_agent:
            self.is_processing = True
        self._run_id = f"c{time.time()}"
        result_container = {"output": "", "error": None, "code": 0, "proc": None}

        def run_process():
            if main_window is not None:
                try:
                    main_window.evaluate_js(f"window.currentRunId = {json.dumps(self._run_id)};")
                except Exception:
                    pass
            stdout_lines = []
            stderr_lines = []
            try:
                proc = subprocess.Popen(
                    command,
                    shell=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    bufsize=1,
                    cwd=str(Path.home()),
                    start_new_session=True,
                    env=self._safe_env(),
                )
                result_container["proc"] = proc
                self.current_proc = proc

                def read_stderr():
                    for line in proc.stderr:
                        line = line.rstrip("\n")
                        if not line:
                            continue
                        stderr_lines.append(line)
                        if main_window is not None:
                            try:
                                main_window.evaluate_js(
                                    f"appendTerminalRun({json.dumps(self._run_id)}, {json.dumps(line)}, 'error')"
                                )
                            except Exception:
                                pass

                err_thread = threading.Thread(target=read_stderr, daemon=True)
                err_thread.start()

                for line in proc.stdout:
                    line = line.rstrip("\n")
                    if not line:
                        continue
                    stdout_lines.append(line)
                    if main_window is not None:
                        try:
                            line_type = 'log' if (line.startswith('[') or line.startswith('===')) else 'output'
                            main_window.evaluate_js(
                                f"appendTerminalRun({json.dumps(self._run_id)}, {json.dumps(line)}, {json.dumps(line_type)})"
                            )
                        except Exception:
                            pass

                proc.wait(timeout=60)
                err_thread.join(timeout=5)
                result_container["output"] = "\n".join(stdout_lines)
                if self.cancelled:
                    result_container["error"] = "Cancelled by user"
                    result_container["code"] = -2
                    if main_window is not None:
                        try:
                            main_window.evaluate_js(f"appendTerminalRun({json.dumps(self._run_id)}, 'Cancelled.', 'error')")
                        except Exception:
                            pass
                else:
                    result_container["error"] = "\n".join(stderr_lines) if stderr_lines else None
                    result_container["code"] = proc.returncode
            except subprocess.TimeoutExpired:
                result_container["error"] = "Timeout (60s)"
                result_container["code"] = -1
            except Exception as e:
                result_container["error"] = str(e)
                result_container["code"] = -1
            finally:
                proc = result_container.get("proc")
                self._kill_proc(proc)
                self.current_proc = None
                if not getattr(self, "_in_agent", False):
                    self.is_processing = False

        thread = threading.Thread(target=run_process)
        thread.start()
        thread.join(timeout=65)
        if thread.is_alive():
            proc = result_container.get("proc")
            self._kill_proc(proc)
            thread.join(timeout=5)
            result_container["error"] = "Process timeout"
            result_container["code"] = -1

        result = {
            "success": result_container["code"] == 0,
            "output": result_container["output"],
            "error": result_container["error"],
            "code": result_container["code"],
        }
        if result.get("output"):
            self.last_output = result["output"]
        # Auto-save chat summary if memory enabled and success.
        try:
            cfg = self._load_config()
            if cfg.get("memory_enabled") and result["success"]:
                out = (result_container.get("output") or "")[:300]
                self.add_chat_summary(f"Q: {command[:200]} | A: {out}")
        except Exception:
            pass
        return result

class ImageMixin:
    def _ocr_image_path(self, path: str) -> str:
        try:
            import Vision, Quartz, AppKit
            from Foundation import NSURL
            url = NSURL.fileURLWithPath_(path)
            source = Quartz.CGImageSourceCreateWithURL(url, None)
            if source is None:
                return ""
            cg_image = Quartz.CGImageSourceCreateImageAtIndex(source, 0, None)
            if cg_image is None:
                return ""
            request = Vision.VNRecognizeTextRequest.alloc().init()
            request.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelFast)
            request.setUsesLanguageCorrection_(True)
            handler = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(cg_image, None)
            ok, err = handler.performRequests_error_([request], None)
            if not ok or err is not None:
                return ""
            lines = []
            for obs in request.results() or []:
                cand = obs.topCandidates_(1)
                if cand:
                    lines.append(str(cand[0].string()))
            return "\n".join(lines)
        except Exception:
            return ""

    def _extract_document_text(self, path: str) -> str:
        p = Path(path)
        ext = p.suffix.lower()
        try:
            if ext in (".txt", ".md", ".csv", ".json", ".log", ".py", ".js", ".html"):
                return p.read_text(encoding="utf-8", errors="replace")
            if ext == ".pdf":
                from pypdf import PdfReader
                reader = PdfReader(str(p))
                out = []
                for page in reader.pages:
                    out.append(page.extract_text() or "")
                return "\n\n".join(out)
            if ext == ".docx":
                import docx
                doc = docx.Document(str(p))
                return "\n".join(par.text for par in doc.paragraphs)
            if ext in (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".gif", ".webp"):
                return self._ocr_image_path(str(p))
        except Exception as e:
            return f"[error reading file: {e}]"
        return ""

    def _pick_file(self, title: str, groups):
        # groups: list of (description, glob_string_with_spaces)
        if main_window is not None:
            try:
                file_types = []
                for desc, globs in groups:
                    exts = ";".join(g.strip() for g in globs.split())
                    file_types.append(f"{desc} ({exts})")
                result = main_window.create_file_dialog(
                    webview.FileDialog.OPEN,
                    file_types=tuple(file_types),
                )
                if not result:
                    return ""
                return result[0] if isinstance(result, (list, tuple)) else result
            except Exception:
                pass
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            tk_types = [(desc, globs) for desc, globs in groups]
            path = filedialog.askopenfilename(title=title, filetypes=tk_types)
            root.destroy()
            return path or ""
        except Exception:
            return ""

    def read_document(self) -> Dict[str, Any]:
        try:
            path = self._pick_file(
                "Open document",
                [
                    ("Documents", "*.pdf *.docx *.txt *.md *.csv *.json"),
                    ("Images", "*.png *.jpg *.jpeg *.tif *.tiff *.bmp *.gif *.webp"),
                    ("All", "*.*"),
                ],
            )
            if not path:
                return {"success": False, "message": "Cancelled", "text": ""}
            text = self._extract_document_text(path)
            text = text.strip()
            if len(text) > 20000:
                text = text[:20000] + "\n\n[truncated]"
            if main_window is not None:
                try:
                    main_window.evaluate_js(
                        f"appendTerminal({json.dumps('Read: ' + path)}, 'log')"
                    )
                    main_window.evaluate_js(
                        f"appendTerminal({json.dumps(text[:500] + ('...' if len(text) > 500 else ''))}, 'output')"
                    )
                except Exception:
                    pass
            return {"success": True, "path": path, "text": text, "message": "Read OK"}
        except Exception as e:
            return {"success": False, "message": str(e), "text": ""}

    def read_image(self) -> Dict[str, Any]:
        try:
            path = self._pick_file(
                "Open image",
                [
                    ("Images", "*.png *.jpg *.jpeg *.tif *.tiff *.bmp *.gif *.webp"),
                    ("All", "*.*"),
                ],
            )
            if not path:
                return {"success": False, "message": "Cancelled", "text": ""}
            text = self._ocr_image_path(path)
            if main_window is not None:
                try:
                    main_window.evaluate_js(f"appendTerminal({json.dumps('OCR: ' + path)}, 'log')")
                    main_window.evaluate_js(f"appendTerminal({json.dumps(text or '(no text found)')}, 'output')")
                except Exception:
                    pass
            if not (text or "").strip():
                return {"success": True, "path": path, "text": "", "message": "No text found by OCR", "warning": True}
            return {"success": True, "path": path, "text": text, "message": "OCR done", "warning": False}
        except Exception as e:
            return {"success": False, "message": str(e), "text": ""}

    def _draw_things_cli(self) -> str:
        cfg = self._load_config()
        cands = [
            str(cfg.get("image_cli") or "").strip(),
            os.environ.get("DRAW_THINGS_CLI", "").strip(),
            shutil.which("draw-things-cli") or "",
        ]
        cands.extend(DRAW_THINGS_PATHS)
        for cand in cands:
            if cand and Path(cand).is_file() and os.access(cand, os.X_OK):
                return cand
        return ""

    def _image_output_dir(self) -> Path:
        raw = str(self._load_config().get("image_output_dir") or "").strip()
        return Path(raw).expanduser() if raw else IMAGE_OUTPUT_DIR

    def _safe_gallery_path(self, path: str = "") -> Optional[Path]:
        """Return a path only when it points inside the image output folder."""
        if not path:
            return None
        try:
            out_dir = self._image_output_dir().resolve()
            candidate = Path(path).expanduser().resolve(strict=False)
        except Exception:
            return None
        if not candidate.is_relative_to(out_dir):
            return None
        return candidate

    def _lora_config_path(self) -> Path:
        raw = str(self._load_config().get("lora_config_path") or "").strip()
        if not raw:
            raw = os.environ.get("DRAW_THINGS_LORA_CONFIG", "").strip()
        return Path(raw).expanduser() if raw else LORA_CONFIG_PATH

    def _execute_draw_things(self, cmd: list, out_path: Path) -> Dict[str, Any]:
        """Run draw-things-cli once and normalize the result."""
        env = self._safe_env()
        cfg = self._load_config()
        models_dir = str(cfg.get("image_models_dir") or "").strip()
        if not models_dir and DRAW_THINGS_MODELS_DIR.is_dir():
            models_dir = str(DRAW_THINGS_MODELS_DIR)
        if models_dir:
            env["DRAWTHINGS_MODELS_DIR"] = models_dir
        proc = None
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
            with self._image_proc_lock:
                self._image_proc = proc
            stdout, stderr = proc.communicate(timeout=IMAGE_TIMEOUT)
        except subprocess.TimeoutExpired:
            if proc is not None:
                try:
                    proc.kill()
                except Exception:
                    pass
            with self._image_proc_lock:
                self._image_proc = None
            self._record_failure("image", "draw-things-cli timeout")
            msg = f"Draw Things did not finish in {IMAGE_TIMEOUT // 60} minutes."
            return {"success": False, "output": msg, "message": msg}
        except Exception as e:
            if proc is not None:
                try:
                    proc.kill()
                except Exception:
                    pass
            with self._image_proc_lock:
                self._image_proc = None
            self._record_failure("image", str(e))
            msg = f"Cannot run draw-things-cli: {e}"
            return {"success": False, "output": msg, "message": msg}
        with self._image_proc_lock:
            self._image_proc = None
        cancelled = self._image_cancelled
        self._image_cancelled = False
        if cancelled:
            return {"success": False, "output": "Cancelled.", "message": "Cancelled"}
        if proc.returncode != 0:
            lines = (stderr or stdout or "").strip().splitlines()
            tail = lines[-1] if lines else "no output"
            self._record_failure("image", tail, proc.returncode)
            msg = f"Draw Things failed (code {proc.returncode}): {tail}"
            return {"success": False, "output": msg, "message": msg}
        if not out_path.is_file():
            msg = "Draw Things finished but made no file. Check the model name."
            return {"success": False, "output": msg, "message": msg}
        return {"success": True, "output": f"Image saved: {out_path}", "message": "Image saved", "path": str(out_path)}

    def _save_image_params(self, out_path: Path, params: Dict[str, Any]) -> None:
        """Write the settings next to the image, so the result can be repeated."""
        keys = ("prompt", "negative_prompt", "model", "width", "height", "steps", "cfg", "seed", "lora_file", "lora_weight", "image", "strength")
        data = {k: params[k] for k in keys if params.get(k) not in (None, "")}
        data["created"] = time.strftime("%Y-%m-%d %H:%M:%S")
        try:
            out_path.with_suffix(".json").write_text(json.dumps(data, indent=2), encoding="utf-8")
        except Exception:
            pass

    def generate_image(self, prompt: str = "") -> Dict[str, Any]:
        """Thin wrapper around generate_image_advanced, so chat and form share one path."""
        text = (prompt or "").strip().strip('"')
        cfg = self._load_config()
        model = str(cfg.get("image_model") or IMAGE_MODEL).strip()
        r = self.generate_image_advanced({"prompt": text, "model": model})
        if r.get("success"):
            tag = f" [draw things{': ' + model if model else ''}]"
            r["output"] = (r.get("output") or "") + tag
        return r

    def _available_image_models(self) -> List[str]:
        cli = self._draw_things_cli()
        if not cli:
            return []
        env = self._safe_env()
        cfg = self._load_config()
        models_dir = str(cfg.get("image_models_dir") or "").strip()
        if not models_dir and DRAW_THINGS_MODELS_DIR.is_dir():
            models_dir = str(DRAW_THINGS_MODELS_DIR)
        if models_dir:
            env["DRAWTHINGS_MODELS_DIR"] = models_dir
        try:
            proc = subprocess.run(
                [cli, "models", "list", "--downloaded-only"],
                capture_output=True,
                text=True,
                timeout=30,
                env=env,
            )
        except Exception:
            return []
        if proc.returncode != 0:
            return []
        out = (proc.stdout or "").strip()
        if not out or "no models found" in out.lower():
            return []
        names = []
        for line in out.splitlines():
            line = line.strip()
            if ".ckpt" not in line and ".safetensors" not in line:
                continue
            token = line.split()[0] if line.split() else ""
            if token:
                names.append(token)
        return names

    # --- Rich image generation panel helpers ---
    # (instance state initialized in Api.__init__)

    def get_image_models(self) -> Dict[str, Any]:
        models = self._available_image_models()
        return {"success": True, "models": models, "count": len(models)}

    def list_loras(self) -> Dict[str, Any]:
        # Read custom_lora.json from the Draw Things container models dir.
        loras = []
        try:
            c = self._lora_config_path()
            if c.is_file():
                data = json.loads(c.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    for e in data:
                        if isinstance(e, dict):
                            loras.append({
                                "name": str(e.get("name") or e.get("file") or ""),
                                "file": str(e.get("file") or ""),
                                "version": str(e.get("version") or ""),
                                "prefix": str(e.get("prefix") or ""),
                            })
        except Exception:
            pass
        return {"success": True, "loras": loras, "count": len(loras)}

    def list_gallery(self, query: str = "") -> Dict[str, Any]:
        q = str(query or "").strip().lower()
        out_dir = self._image_output_dir()
        items = []
        try:
            out_dir.mkdir(parents=True, exist_ok=True)
            self.cleanup_orphan_sidecars()
            for p in sorted(out_dir.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
                if p.name.startswith("._"):
                    continue
                if not (p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")):
                    continue
                if q:
                    haystack = p.name.lower()
                    sidecar = p.with_suffix(".json")
                    if sidecar.is_file():
                        try:
                            data = json.loads(sidecar.read_text(encoding="utf-8"))
                            haystack += " " + " ".join(str(data.get(k, "")) for k in ("prompt", "negative_prompt", "model", "created")).lower()
                        except Exception:
                            pass
                    if q not in haystack:
                        continue
                try:
                    st = p.stat()
                    items.append({
                        "name": p.name,
                        "path": str(p),
                        "size": st.st_size,
                        "mtime": st.st_mtime,
                    })
                except Exception:
                    continue
        except Exception as e:
            return {"success": False, "message": str(e), "items": []}
        return {"success": True, "items": items, "count": len(items)}

    def open_gallery_folder(self) -> Dict[str, Any]:
        out_dir = self._image_output_dir()
        opener = "open" if sys.platform == "darwin" else ("explorer" if os.name == "nt" else "xdg-open")
        try:
            out_dir.mkdir(parents=True, exist_ok=True)
            subprocess.run([opener, str(out_dir)], check=False)
        except Exception as e:
            return {"success": False, "message": str(e)}
        return {"success": True, "path": str(out_dir)}

    def pick_image_path(self) -> str:
        return self._pick_file("Pick an image", [("Images", "*.png *.jpg *.jpeg *.webp *.gif *.bmp *.tif *.tiff")])

    def get_image_params(self, path: str = "") -> Dict[str, Any]:
        p = self._safe_gallery_path(path)
        if p is None:
            return {"success": False, "message": "Refused: outside output folder", "params": {}}
        sidecar = p.with_suffix(".json")
        if not sidecar.is_file():
            return {"success": True, "params": {}}
        try:
            return {"success": True, "params": json.loads(sidecar.read_text(encoding="utf-8"))}
        except Exception as e:
            return {"success": False, "message": str(e), "params": {}}

    def get_gallery_image(self, path: str = "") -> Dict[str, Any]:
        p = self._safe_gallery_path(path)
        if p is None:
            return {"success": False, "message": "Refused: outside output folder"}
        if not p.is_file():
            return {"success": False, "message": "Image not found"}
        if p.suffix.lower() not in IMAGE_EXTS:
            return {"success": False, "message": "Unsupported image type"}
        try:
            data = base64.b64encode(p.read_bytes()).decode("ascii")
            mime = "image/png"
            low = p.suffix.lower()
            if low in (".jpg", ".jpeg"):
                mime = "image/jpeg"
            elif low == ".webp":
                mime = "image/webp"
            elif low == ".gif":
                mime = "image/gif"
            return {"success": True, "path": str(p), "data_url": f"data:{mime};base64,{data}"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def delete_gallery_image(self, path: str = "") -> Dict[str, Any]:
        p = self._safe_gallery_path(path)
        if p is None:
            return {"success": False, "message": "Refused: outside output folder"}
        if not p.is_file():
            return {"success": False, "message": "Image not found"}
        try:
            p.unlink()
            p.with_suffix(".json").unlink(missing_ok=True)
            return {"success": True, "message": "Deleted", "path": str(p)}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def _build_image_cmd(self, params: Dict[str, Any], out_path: Path) -> list:
        params = params or {}
        cli = self._draw_things_cli()
        cmd = [cli, "generate", "--prompt", str(params.get("prompt") or "").strip(), "--output", str(out_path)]
        model = str(params.get("model") or "").strip()
        if not model:
            cfg = self._load_config()
            model = str(cfg.get("image_model") or IMAGE_MODEL).strip()
        if model:
            cmd.extend(["--model", model])
        # size
        w = params.get("width")
        h = params.get("height")
        if w:
            cmd.extend(["--width", str(int(w))])
        if h:
            cmd.extend(["--height", str(int(h))])
        steps = params.get("steps")
        if steps:
            cmd.extend(["--steps", str(int(steps))])
        cfgv = params.get("cfg")
        if cfgv not in (None, ""):
            cmd.extend(["--cfg", str(cfgv)])
        seed = params.get("seed")
        if seed in (None, ""):
            seed = random.randint(1, 2_147_483_647)
            params["seed"] = seed
        cmd.extend(["--seed", str(seed)])
        # img2img
        img_path = str(params.get("image") or "").strip()
        if img_path:
            cmd.extend(["--image", img_path])
            strength = params.get("strength")
            if strength not in (None, ""):
                cmd.extend(["--strength", str(strength)])
        # lora via config-json
        lora_file = str(params.get("lora_file") or "").strip()
        if lora_file:
            try:
                weight = float(params.get("lora_weight", 0.8))
            except Exception:
                weight = 0.8
            lora_version = str(params.get("lora_version") or "").strip()
            if not lora_version:
                # try to resolve from list_loras
                for l in self.list_loras().get("loras", []):
                    if l.get("file") == lora_file:
                        lora_version = l.get("version") or ""
                        break
            entry = {"file": lora_file, "weight": weight}
            if lora_version:
                entry["version"] = lora_version
            cmd.extend(["--config-json", json.dumps({"loras": [entry]})])
        neg = str(params.get("negative_prompt") or "").strip()
        if neg:
            cmd.extend(["--negative-prompt", neg])
        return cmd

    def _validate_image_request(self, params: Dict[str, Any] = None) -> tuple:
        """Return (ok, message). Only reject when the available lists are non-empty."""
        params = params or {}
        model = str(params.get("model") or "").strip()
        if not model:
            cfg = self._load_config()
            model = str(cfg.get("image_model") or IMAGE_MODEL).strip()
        available_models = self._available_image_models()
        if available_models and model and model not in available_models:
            return False, f"Unknown image model: {model}"
        # LoRA validation is intentionally lenient: the configured LoRA list is
        # environment-specific, so an unknown file is left for the CLI to report.
        return True, ""

    def cleanup_orphan_sidecars(self) -> int:
        """Remove sidecar files whose image is missing. Return count removed."""
        removed = 0
        try:
            out_dir = self._image_output_dir()
            out_dir.mkdir(parents=True, exist_ok=True)
            image_exts = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff"}
            known_keys = {"prompt", "negative_prompt", "model", "width", "height", "steps", "cfg", "seed", "lora_file", "lora_weight", "image", "strength", "created"}
            for sidecar in out_dir.glob("*.json"):
                stem = sidecar.stem
                if any((out_dir / (stem + ext)).is_file() for ext in image_exts):
                    continue
                try:
                    data = json.loads(sidecar.read_text(encoding="utf-8"))
                except Exception:
                    continue
                if not isinstance(data, dict) or not (known_keys & set(data)):
                    continue
                try:
                    sidecar.unlink()
                    removed += 1
                except Exception:
                    pass
        except Exception:
            pass
        return removed

    def generate_image_advanced(self, params: Dict[str, Any] = None) -> Dict[str, Any]:
        params = params or {}
        text = str(params.get("prompt") or "").strip().strip('"')
        if not text:
            msg = "Empty prompt. Use: buat gambar <prompt>"
            return {"success": False, "output": msg, "message": msg}
        cli = self._draw_things_cli()
        if not cli:
            msg = (
                "Draw Things CLI not found. Install it with: "
                "brew install --HEAD drawthingsai/draw-things/draw-things-cli"
            )
            return {"success": False, "output": msg, "message": msg}
        ok, vmsg = self._validate_image_request(params)
        if not ok:
            return {"success": False, "output": vmsg, "message": vmsg}
        out_dir = self._image_output_dir()
        try:
            out_dir.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            msg = f"Cannot create output folder {out_dir}: {e}"
            return {"success": False, "output": msg, "message": msg}

        try:
            count = int(params.get("count") or 1)
        except (TypeError, ValueError):
            count = 1
        count = max(1, min(count, 8))
        raw_seed = params.get("seed")
        try:
            base_seed = int(raw_seed) if raw_seed not in (None, "") else None
        except (TypeError, ValueError):
            base_seed = None

        paths = []
        first_seed = None
        stamp = time.strftime("%Y%m%d-%H%M%S")
        for i in range(count):
            run_params = dict(params)
            if base_seed is not None:
                run_params["seed"] = base_seed + i
            else:
                run_params.pop("seed", None)
            suffix = f"-{i + 1}" if count > 1 else ""
            out_path = out_dir / f"ai-agent-{stamp}{suffix}.png"
            # avoid overwriting an existing file from a previous run in the same second
            n = 2
            while out_path.exists():
                out_path = out_dir / f"ai-agent-{stamp}{suffix}-{n}.png"
                n += 1
            cmd = self._build_image_cmd(run_params, out_path)
            res = self._execute_draw_things(cmd, out_path)
            if not res["success"]:
                return {"success": False, "output": res["output"], "message": res["message"], "paths": paths}
            used_seed = run_params.get("seed")
            self._save_image_params(out_path, run_params)
            paths.append(str(out_path))
            if first_seed is None:
                first_seed = used_seed

        return {
            "success": True,
            "output": "Image saved: " + paths[0] + (f" (+{len(paths) - 1} more)" if len(paths) > 1 else ""),
            "message": "Image saved",
            "path": paths[0],
            "paths": paths,
            "seed": first_seed,
        }

    def enqueue_image_job(self, params: Dict[str, Any] = None) -> Dict[str, Any]:
        params = params or {}
        ok, vmsg = self._validate_image_request(params)
        if not ok:
            return {"success": False, "message": vmsg}
        job = {
            "id": str(time.time()) + "-" + str(len(self._image_jobs)),
            "params": params,
            "status": "queued",
            "result": None,
            "created": time.time(),
        }
        with self._image_jobs_lock:
            self._image_jobs.append(job)
            # keep last 50
            if len(self._image_jobs) > 50:
                del self._image_jobs[: len(self._image_jobs) - 50]
            need_start = self._image_worker_thread is None or not self._image_worker_thread.is_alive()
        if need_start:
            t = threading.Thread(target=self._image_worker, daemon=True)
            t.start()
            with self._image_jobs_lock:
                self._image_worker_thread = t
        return {"success": True, "job_id": job["id"], "status": "queued"}

    def _image_worker(self):
        while True:
            job = None
            with self._image_jobs_lock:
                for j in self._image_jobs:
                    if j["status"] == "queued":
                        job = j
                        j["status"] = "running"
                        break
            if job is None:
                break
            try:
                res = self.generate_image_advanced(job["params"])
                job["result"] = res
                if job.get("status") == "cancelled":
                    pass
                elif res.get("message") == "Cancelled":
                    job["status"] = "cancelled"
                else:
                    job["status"] = "done" if res.get("success") else "error"
            except Exception as e:
                job["result"] = {"success": False, "message": str(e)}
                job["status"] = "error"

    def get_image_job(self, job_id: str = "") -> Dict[str, Any]:
        with self._image_jobs_lock:
            for j in self._image_jobs:
                if j["id"] == job_id:
                    return {"success": True, "job": {"id": j["id"], "status": j["status"], "result": j["result"], "created": j["created"]}}
        return {"success": False, "message": "Job not found"}

    def list_image_jobs(self) -> Dict[str, Any]:
        with self._image_jobs_lock:
            jobs = [{"id": j["id"], "status": j["status"], "created": j["created"], "result": j["result"]} for j in self._image_jobs]
        return {"success": True, "jobs": jobs}

    def cancel_image_job(self, job_id: str = "") -> Dict[str, Any]:
        # Cancel a queued or running job.
        with self._image_jobs_lock:
            target = None
            for j in self._image_jobs:
                if job_id and j["id"] != job_id:
                    continue
                if j["status"] in ("queued", "running"):
                    target = j
                    break
        if target is None:
            return {"success": False, "message": "No running or queued job to cancel."}
        if target["status"] == "queued":
            with self._image_jobs_lock:
                target["status"] = "cancelled"
                target["result"] = {"success": False, "message": "Cancelled"}
            return {"success": True, "message": "Job cancelled", "job_id": target["id"]}
        # running: kill the process if tracked; otherwise mark cancelled
        with self._image_proc_lock:
            proc = self._image_proc
        if proc is not None:
            self._image_cancelled = True
            try:
                proc.kill()
            except Exception:
                pass
        else:
            with self._image_jobs_lock:
                target["status"] = "cancelled"
                target["result"] = {"success": False, "message": "Cancelled"}
        return {"success": True, "message": "Cancellation requested", "job_id": target["id"]}

    def set_image_model(self, model: str) -> Dict[str, Any]:
        found = (model or "").strip().strip('"')
        if not found:
            avail = self._available_image_models()
            names = ", ".join(avail) if avail else "(tidak ada model yang tersedia di draw-things-cli)"
            return {
                "success": False,
                "message": "Berikan nama model. Contoh: pakai model gambar sd_xl_base_1.0_q6p_q8p.ckpt. Tersedia: " + names,
            }
        avail = self._available_image_models()
        if avail and found not in avail:
            names = ", ".join(avail)
            return {"success": False, "message": f"Model tidak dikenal: {found}. Tersedia: {names}"}
        cfg = self._load_config()
        cfg["image_model"] = found
        self._save_config(cfg)
        return {"success": True, "message": f"Model gambar diset ke {found}"}

    def _vision_model_name(self) -> str:
        models = self.get_local_models()
        if not models:
            return ""
        wanted = str(self._load_config().get("vision_model") or VISION_MODEL).strip()
        found = self._resolve_local_model(wanted, models)
        if found:
            return found
        for m in models:
            low = m.lower()
            if "vl" in low or "vision" in low or "llava" in low:
                return m
        return ""

    def _encode_image(self, path: str) -> Dict[str, Any]:
        p = Path(path).expanduser() if path else None
        if p is None or not p.is_file():
            return {"success": False, "message": f"Image not found: {path}"}
        if p.suffix.lower() not in IMAGE_EXTS:
            return {"success": False, "message": "Unsupported image type: " + p.suffix + ". Use png, jpg, webp, gif, bmp or tiff."}
        size = p.stat().st_size
        if size > VISION_MAX_BYTES:
            return {"success": False, "message": f"Image is too big ({size // (1024 * 1024)} MB). Max 20 MB."}
        try:
            data = base64.b64encode(p.read_bytes()).decode("ascii")
        except Exception as e:
            return {"success": False, "message": f"Cannot read image: {e}"}
        return {"success": True, "path": str(p), "data": data}

    def describe_image(self, path: str = "", question: str = "") -> Dict[str, Any]:
        if not path:
            path = self._pick_file(
                "Open image",
                [
                    ("Images", "*.png *.jpg *.jpeg *.tif *.tiff *.bmp *.gif *.webp"),
                    ("All", "*.*"),
                ],
            )
            if not path:
                return {"success": False, "message": "Cancelled", "output": "Cancelled"}
        model = self._vision_model_name()
        if not model:
            return {
                "success": False,
                "output": "No vision model found. Start Ollama and run: ollama pull " + VISION_MODEL,
                "message": "No vision model found",
            }
        img = self._encode_image(path)
        if not img.get("success"):
            return {"success": False, "output": img.get("message", "Cannot read image"), "message": img.get("message", "")}
        ask = question.strip() or "Describe this image in short, clear sentences. Include any text you can read."
        payload = {
            "model": model,
            "stream": False,
            "think": False,
            "messages": [{"role": "user", "content": ask, "images": [img["data"]]}],
            "options": {"temperature": 0.2, "num_predict": 500},
        }
        req = urllib.request.Request(
            OLLAMA_URL + "/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=VISION_TIMEOUT) as resp:
                j = json.load(resp)
            text = str(j.get("message", {}).get("content", "")).strip()
        except Exception as e:
            self._record_failure("image", str(e))
            return {
                "success": False,
                "output": f"Vision model failed: {e}. Check that Ollama is running and {model} is installed.",
                "message": "Vision model failed",
            }
        if not text:
            return {"success": False, "output": "The vision model returned an empty answer. Try again.", "message": "Empty answer"}
        if main_window is not None:
            try:
                main_window.evaluate_js(f"appendTerminal({json.dumps('Image: ' + img['path'])}, 'log')")
            except Exception:
                pass
        return {
            "success": True,
            "output": text + "\n\n[local vision model: " + model + "]",
            "message": text,
            "path": img["path"],
            "model": model,
        }

    def read_screen(self) -> Dict[str, Any]:
        try:
            import subprocess as sp
            import tempfile
            # Frontmost app + window title
            app_script = 'tell application "System Events" to get name of first application process whose frontmost is true'
            title_script = 'tell application "System Events" to tell (first application process whose frontmost is true) to get name of front window'
            try:
                app = sp.run(["osascript", "-e", app_script], capture_output=True, text=True, timeout=5).stdout.strip()
            except Exception:
                app = ""
            try:
                title = sp.run(["osascript", "-e", title_script], capture_output=True, text=True, timeout=5).stdout.strip()
            except Exception:
                title = ""
            # Screenshot
            fd, shot = tempfile.mkstemp(suffix=".png")
            os.close(fd)
            shot_result = sp.run(["screencapture", "-x", shot], timeout=10)
            if shot_result.returncode != 0:
                try:
                    os.remove(shot)
                except Exception:
                    pass
                return {"success": False, "message": "Screenshot failed (check Screen Recording permission)", "text": ""}
            if not os.path.exists(shot) or os.path.getsize(shot) == 0:
                try:
                    os.remove(shot)
                except Exception:
                    pass
                return {"success": False, "message": "Screenshot empty (check Screen Recording permission)", "text": ""}
            text = self._ocr_image_path(shot)
            try:
                os.remove(shot)
            except Exception:
                pass
            header = f"App: {app}\nWindow: {title}\n\n--- Screen text (OCR) ---\n"
            full = header + (text or "(no text found)")
            if len(full) > 20000:
                full = full[:20000] + "\n\n[truncated]"
            if main_window is not None:
                try:
                    main_window.evaluate_js(f"appendTerminal({json.dumps('Screen: ' + app + ' - ' + title)}, 'log')")
                    main_window.evaluate_js(f"appendTerminal({json.dumps(text or '(no text found)')}, 'output')")
                except Exception:
                    pass
            return {"success": True, "app": app, "title": title, "text": full, "message": "Screen read OK"}
        except Exception as e:
            return {"success": False, "message": str(e), "text": ""}

class FilesMixin:
    def _is_protected_path(self, path: str) -> bool:
        protected = ["/", "/System", "/usr", "/bin", "/sbin", "/etc", "/var", "/Library", "/Applications"]
        try:
            resolved = Path(path).expanduser().resolve()
        except Exception:
            resolved = Path(path).expanduser()
        for root in protected:
            try:
                root_path = Path(root).resolve()
            except Exception:
                root_path = Path(root)
            if root == "/":
                # Only the filesystem root itself is protected, not its contents.
                if resolved == root_path:
                    return True
                continue
            if resolved == root_path:
                return True
            try:
                if resolved.is_relative_to(root_path):
                    return True
            except ValueError:
                pass
        return False

    def list_files(self, path: str) -> Dict[str, Any]:
        try:
            p = Path(path).expanduser()
            if not p.exists():
                return {"success": False, "message": "Path not found", "entries": []}
            if not p.is_dir():
                return {"success": False, "message": "Not a folder", "entries": []}
            entries = []
            for child in sorted(p.iterdir(), key=lambda x: x.name.lower()):
                try:
                    size = child.stat().st_size if child.is_file() else 0
                except Exception:
                    size = 0
                entries.append({"name": child.name, "type": "folder" if child.is_dir() else "file", "size": size})
            return {"success": True, "path": str(p), "entries": entries, "message": f"{len(entries)} items"}
        except Exception as e:
            return {"success": False, "message": str(e), "entries": []}

    def _git_cwd(self, path: str) -> Path:
        p = Path(path or ".").expanduser()
        if p.is_file():
            p = p.parent
        return p

    def git_status(self, path: str = ".") -> Dict[str, Any]:
        cwd = self._git_cwd(path)
        try:
            r = subprocess.run(
                ["git", "status", "--short", "--branch"],
                cwd=str(cwd),
                capture_output=True,
                text=True,
                timeout=30,
            )
            out = (r.stdout or "").strip()
            err = (r.stderr or "").strip()
            if r.returncode != 0:
                return {"success": False, "message": err or "Not a git repository", "output": err, "path": str(cwd)}
            return {"success": True, "path": str(cwd), "output": out or "Clean working tree", "message": "OK"}
        except Exception as e:
            return {"success": False, "message": str(e), "output": "", "path": str(cwd)}

    def git_diff(self, path: str = ".") -> Dict[str, Any]:
        cwd = self._git_cwd(path)
        try:
            r = subprocess.run(
                ["git", "diff"],
                cwd=str(cwd),
                capture_output=True,
                text=True,
                timeout=60,
            )
            out = (r.stdout or "").strip()
            err = (r.stderr or "").strip()
            if r.returncode != 0:
                return {"success": False, "message": err or "Git diff failed", "output": err, "path": str(cwd)}
            return {"success": True, "path": str(cwd), "output": out or "No changes", "message": "OK"}
        except Exception as e:
            return {"success": False, "message": str(e), "output": "", "path": str(cwd)}

    def git_log(self, path: str = ".", limit: int = 10) -> Dict[str, Any]:
        cwd = self._git_cwd(path)
        try:
            r = subprocess.run(
                ["git", "log", "--oneline", "-n", str(max(1, min(int(limit), 50)))],
                cwd=str(cwd),
                capture_output=True,
                text=True,
                timeout=30,
            )
            out = (r.stdout or "").strip()
            err = (r.stderr or "").strip()
            if r.returncode != 0:
                return {"success": False, "message": err or "Git log failed", "output": err, "path": str(cwd)}
            return {"success": True, "path": str(cwd), "output": out or "No commits", "message": "OK"}
        except Exception as e:
            return {"success": False, "message": str(e), "output": "", "path": str(cwd)}

    def git_diff_stat(self, path: str = ".") -> Dict[str, Any]:
        cwd = self._git_cwd(path)
        try:
            r = subprocess.run(["git", "diff", "--stat"], cwd=str(cwd), capture_output=True, text=True, timeout=60)
            out = (r.stdout or "").strip()
            err = (r.stderr or "").strip()
            if r.returncode != 0:
                return {"success": False, "message": err or "Git diff stat failed", "output": err, "path": str(cwd)}
            return {"success": True, "path": str(cwd), "output": out or "No changes", "message": "OK"}
        except Exception as e:
            return {"success": False, "message": str(e), "output": "", "path": str(cwd)}

    def git_summary(self, path: str = ".") -> Dict[str, Any]:
        cwd = self._git_cwd(path)
        try:
            status = subprocess.run(["git", "status", "--short", "--branch"], cwd=str(cwd), capture_output=True, text=True, timeout=30)
            diff = subprocess.run(["git", "diff", "--stat"], cwd=str(cwd), capture_output=True, text=True, timeout=60)
            log = subprocess.run(["git", "log", "--oneline", "-n", "5"], cwd=str(cwd), capture_output=True, text=True, timeout=30)
            parts = []
            if status.stdout.strip():
                parts.append("STATUS:\n" + status.stdout.strip())
            if diff.stdout.strip():
                parts.append("DIFF STAT:\n" + diff.stdout.strip())
            if log.stdout.strip():
                parts.append("RECENT COMMITS:\n" + log.stdout.strip())
            return {"success": True, "path": str(cwd), "output": "\n\n".join(parts) or "Clean working tree", "message": "OK"}
        except Exception as e:
            return {"success": False, "message": str(e), "output": "", "path": str(cwd)}

    def git_add(self, path: str = ".", files: str = ".") -> Dict[str, Any]:
        cwd = self._git_cwd(path)
        if not self._full_access_enabled() and self._is_protected_path(str(cwd)):
            return {"success": False, "message": "Protected path", "output": "", "path": str(cwd)}
        files = (files or ".").strip() or "."
        target = Path(path or ".").expanduser()
        if files == "." and target.is_file():
            files = target.name
        try:
            r = subprocess.run(
                ["git", "add", files],
                cwd=str(cwd),
                capture_output=True,
                text=True,
                timeout=60,
            )
            err = (r.stderr or "").strip()
            if r.returncode != 0:
                return {"success": False, "message": err or "Git add failed", "output": err, "path": str(cwd)}
            return {"success": True, "path": str(cwd), "output": (r.stdout or "").strip() or "Staged", "message": "OK"}
        except Exception as e:
            return {"success": False, "message": str(e), "output": "", "path": str(cwd)}

    def git_commit(self, path: str = ".", message: str = "") -> Dict[str, Any]:
        message = (message or "").strip()
        if not message:
            return {"success": False, "message": "Empty commit message", "output": "", "path": str(path)}
        cwd = self._git_cwd(path)
        if not self._full_access_enabled() and self._is_protected_path(str(cwd)):
            return {"success": False, "message": "Protected path", "output": "", "path": str(cwd)}
        try:
            r = subprocess.run(
                ["git", "commit", "-m", message],
                cwd=str(cwd),
                capture_output=True,
                text=True,
                timeout=60,
            )
            out = (r.stdout or "").strip()
            err = (r.stderr or "").strip()
            if r.returncode != 0:
                return {"success": False, "message": err or "Git commit failed", "output": err or out, "path": str(cwd)}
            return {"success": True, "path": str(cwd), "output": out or "Committed", "message": "OK"}
        except Exception as e:
            return {"success": False, "message": str(e), "output": "", "path": str(cwd)}

    def _reminders_path(self) -> Path:
        p = self._outputs_dir() / "reminders.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    def reminder_add(self, text: str, when: str = "") -> Dict[str, Any]:
        text = (text or "").strip()
        if not text:
            return {"success": False, "message": "Empty reminder text"}
        try:
            items = []
            p = self._reminders_path()
            if p.exists():
                items = json.loads(p.read_text(encoding="utf-8") or "[]")
            rid = f"r{int(time.time() * 1000)}"
            items.append({"id": rid, "text": text, "when": (when or "").strip(), "created": time.time()})
            p.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
            return {"success": True, "id": rid, "message": "Reminder saved"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def reminder_list(self) -> Dict[str, Any]:
        try:
            p = self._reminders_path()
            items = json.loads(p.read_text(encoding="utf-8") or "[]") if p.exists() else []
            return {"success": True, "items": items, "count": len(items), "message": "OK"}
        except Exception as e:
            return {"success": False, "message": str(e), "items": [], "count": 0}

    def reminder_remove(self, rid: str) -> Dict[str, Any]:
        rid = (rid or "").strip()
        if not rid:
            return {"success": False, "message": "Empty id"}
        try:
            p = self._reminders_path()
            items = json.loads(p.read_text(encoding="utf-8") or "[]") if p.exists() else []
            new = [x for x in items if x.get("id") != rid]
            if len(new) == len(items):
                return {"success": False, "message": "Reminder not found"}
            p.write_text(json.dumps(new, ensure_ascii=False, indent=2), encoding="utf-8")
            return {"success": True, "message": "Reminder removed"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def reminder_due(self) -> Dict[str, Any]:
        try:
            p = self._reminders_path()
            items = json.loads(p.read_text(encoding="utf-8") or "[]") if p.exists() else []
            now = time.time()
            due = []
            for x in items:
                when = x.get("when")
                # simple: if when empty, always due; if numeric seconds/epoch, compare
                try:
                    if when == "" or float(when) <= now:
                        due.append(x)
                except Exception:
                    due.append(x)
            return {"success": True, "items": due, "count": len(due), "message": "OK"}
        except Exception as e:
            return {"success": False, "message": str(e), "items": [], "count": 0}

    def create_document(self, path: str = "", title: str = "", content: str = "") -> Dict[str, Any]:
        return shared_tools.to_pywebview(shared_tools.create_document(path, title, content, str(self._outputs_dir())))

    def create_presentation(self, path: str = "", title: str = "", slides: Any = None) -> Dict[str, Any]:
        return shared_tools.to_pywebview(shared_tools.create_presentation(path, title, slides, str(self._outputs_dir())))

    def create_spreadsheet(self, path: str = "", rows: Any = None, sheet: str = "Sheet1") -> Dict[str, Any]:
        return shared_tools.to_pywebview(shared_tools.create_spreadsheet(path, rows, str(self._outputs_dir()), sheet))

    def create_site(self, path: str = "", title: str = "", content: str = "") -> Dict[str, Any]:
        return shared_tools.to_pywebview(shared_tools.create_site(path, title, content, str(self._outputs_dir())))

    def db_tables(self, path: str = "") -> Dict[str, Any]:
        return shared_tools.to_pywebview(shared_tools.db_tables(path))

    def db_query(self, path: str = "", sql: str = "") -> Dict[str, Any]:
        return shared_tools.to_pywebview(shared_tools.db_query(path, sql))

    def _computer_control_enabled(self) -> bool:
        return os.environ.get("ARUNIAS_COMPUTER_CONTROL") == "1"

    def computer_screenshot(self, path: str = "") -> Dict[str, Any]:
        out = self._safe_screenshot_path(path)
        return shared_tools.to_pywebview(shared_tools.computer_screenshot(out, str(self._outputs_dir())))

    def computer_click(self, x: int = 0, y: int = 0) -> Dict[str, Any]:
        if not self._computer_control_enabled():
            return {"success": False, "message": "Computer control disabled (set ARUNIAS_COMPUTER_CONTROL=1)"}
        try:
            script = f'tell application "System Events" to click at {{{int(x)}, {int(y)}}}'
            r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=10)
            if r.returncode != 0:
                return {"success": False, "message": (r.stderr or "click failed").strip()}
            return {"success": True, "message": f"Clicked {x},{y}"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def computer_type(self, text: str = "") -> Dict[str, Any]:
        if not self._computer_control_enabled():
            return {"success": False, "message": "Computer control disabled (set ARUNIAS_COMPUTER_CONTROL=1)"}
        try:
            script = 'tell application "System Events" to keystroke ' + json.dumps(str(text))
            r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=10)
            if r.returncode != 0:
                return {"success": False, "message": (r.stderr or "type failed").strip()}
            return {"success": True, "message": "Typed"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def computer_key(self, key: str = "") -> Dict[str, Any]:
        if not self._computer_control_enabled():
            return {"success": False, "message": "Computer control disabled (set ARUNIAS_COMPUTER_CONTROL=1)"}
        try:
            script = 'tell application "System Events" to key code ' + str(key) if str(key).isdigit() else 'tell application "System Events" to keystroke ' + json.dumps(str(key))
            r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=10)
            if r.returncode != 0:
                return {"success": False, "message": (r.stderr or "key failed").strip()}
            return {"success": True, "message": "Key sent"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def run_tests(self, path: str = ".") -> Dict[str, Any]:
        cwd = self._git_cwd(path)
        if not self._full_access_enabled() and self._is_protected_path(str(cwd)):
            return {"success": False, "message": "Protected path", "output": "", "path": str(cwd)}
        try:
            r = subprocess.run(
                [sys.executable, "-m", "pytest", "-q"],
                cwd=str(cwd),
                capture_output=True,
                text=True,
                timeout=180,
            )
            out = (r.stdout or "").strip()
            err = (r.stderr or "").strip()
            text = out if out else err
            if len(text) > 4000:
                text = text[:4000] + "\n... (truncated)"
            success = r.returncode in (0, 5)
            return {
                "success": success,
                "code": r.returncode,
                "output": text,
                "message": "Tests passed" if r.returncode == 0 else ("No tests found" if r.returncode == 5 else "Tests failed"),
                "path": str(cwd),
            }
        except Exception as e:
            return {"success": False, "message": str(e), "output": "", "path": str(cwd)}

    def apply_patch(self, path: str, patch_text: str, test_path: str = ".", dry_run: bool = False) -> Dict[str, Any]:
        file_path = Path(path or "").expanduser()
        if not file_path.is_file():
            return {"success": False, "message": "File not found", "output": ""}
        if not self._full_access_enabled() and self._is_protected_path(str(file_path)):
            return {"success": False, "message": "Protected path", "output": "", "path": str(file_path)}
        original = file_path.read_bytes()
        fd, patch_file = tempfile.mkstemp(prefix="ai-agent-patch-")
        os.close(fd)
        try:
            Path(patch_file).write_text(patch_text or "", encoding="utf-8")
            cmd = ["patch"]
            if dry_run:
                cmd.append("--dry-run")
            cmd.extend([str(file_path), patch_file])
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            output = (r.stdout or "") + (r.stderr or "")
            if dry_run:
                return {"success": r.returncode == 0, "message": "Dry run finished", "output": output, "dry_run": True}
            if r.returncode != 0:
                return {"success": False, "message": "Patch failed", "output": output, "rolled_back": False}
            self._clear_pycache(file_path.parent)
            # Re-read not needed; run tests on the requested path.
            test_result = self.run_tests(test_path)
            if not test_result.get("success"):
                try:
                    file_path.write_bytes(original)
                except Exception:
                    pass
                return {"success": False, "message": "Tests failed; rolled back", "output": output, "test": test_result, "rolled_back": True}
            try:
                self._record_file_change("apply_patch", str(file_path), original.decode("utf-8", errors="replace"), file_path.read_text(encoding="utf-8", errors="replace"))
            except Exception:
                pass
            return {"success": True, "message": "Patch applied and tests passed", "output": output, "test": test_result, "rolled_back": False}
        except Exception as e:
            return {"success": False, "message": str(e), "output": "", "rolled_back": False}
        finally:
            try:
                os.remove(patch_file)
            except Exception:
                pass

    def apply_multi_patch(self, patch_text: str, path: str = ".", test_path: str = ".", dry_run: bool = False) -> Dict[str, Any]:
        base = Path(path or ".").expanduser()
        if not base.is_dir():
            return {"success": False, "message": "Folder not found", "output": ""}
        if not self._full_access_enabled() and self._is_protected_path(str(base)):
            return {"success": False, "message": "Protected path", "output": "", "path": str(base)}
        changed = self._changed_files_from_patch(patch_text)
        backups = {}
        created = []
        for rel in changed:
            file_path = base / rel
            if file_path.exists() and file_path.is_file():
                backups[rel] = file_path.read_bytes()
            else:
                created.append(rel)

        def rollback():
            for rel, data in backups.items():
                try:
                    (base / rel).parent.mkdir(parents=True, exist_ok=True)
                    (base / rel).write_bytes(data)
                except Exception:
                    pass
            for rel in created:
                try:
                    file_path = base / rel
                    if file_path.exists():
                        file_path.unlink()
                except Exception:
                    pass
            # Remove directories that became empty.
            for rel in changed:
                parent = (base / rel).parent
                while parent != base and parent.exists():
                    try:
                        if any(parent.iterdir()):
                            break
                        parent.rmdir()
                    except Exception:
                        break
                    parent = parent.parent

        try:
            cmd = ["patch", "-p1"]
            if dry_run:
                cmd.append("--dry-run")
            r = subprocess.run(
                cmd,
                input=patch_text or "",
                capture_output=True,
                text=True,
                cwd=str(base),
                timeout=120,
            )
            output = (r.stdout or "") + (r.stderr or "")
            if dry_run:
                return {"success": r.returncode == 0, "message": "Dry run finished", "output": output, "dry_run": True}
            if r.returncode != 0:
                rollback()
                return {"success": False, "message": "Patch failed", "output": output, "rolled_back": True}
            self._clear_pycache(base)
            test_result = self.run_tests(test_path if test_path else str(base))
            if not test_result.get("success"):
                rollback()
                return {"success": False, "message": "Tests failed; rolled back", "output": output, "test": test_result, "rolled_back": True}
            try:
                for rel, old_bytes in backups.items():
                    fp = base / rel
                    self._record_file_change("apply_multi_patch", str(fp), old_bytes.decode("utf-8", errors="replace"), fp.read_text(encoding="utf-8", errors="replace") if fp.is_file() else None)
                for rel in created:
                    fp = base / rel
                    if fp.is_file():
                        self._record_file_change("apply_multi_patch", str(fp), None, fp.read_text(encoding="utf-8", errors="replace"))
            except Exception:
                pass
            return {"success": True, "message": "Multi-file patch applied and tests passed", "output": output, "test": test_result, "rolled_back": False}
        except Exception as e:
            rollback()
            return {"success": False, "message": str(e), "output": "", "rolled_back": True}

    def _changed_files_from_patch(self, patch_text: str) -> set:
        changed = set()
        for line in (patch_text or "").splitlines():
            if line.startswith("--- ") or line.startswith("+++ "):
                parts = line.split()
                if len(parts) < 2:
                    continue
                rel = parts[1]
                if rel.startswith("a/") or rel.startswith("b/"):
                    rel = rel[2:]
                if rel and rel not in ("/dev/null", "dev/null"):
                    changed.add(rel)
        return changed

    def test_fix_loop(self, path: str = ".", max_iterations: int = 3, patch_provider=None) -> Dict[str, Any]:
        path = path or "."
        max_iterations = max(1, min(int(max_iterations or 3), 10))
        history = []
        for i in range(max_iterations):
            result = self.run_tests(path)
            history.append({"iteration": i + 1, "success": bool(result.get("success")), "output": result.get("output", "")})
            if result.get("success"):
                return {"success": True, "iterations": i + 1, "history": history, "message": "Tests are green"}
            if patch_provider is None:
                return {"success": False, "iterations": i + 1, "history": history, "message": "Tests failed; provide a patch"}
            try:
                patch = patch_provider(result.get("output", ""))
            except Exception as e:
                return {"success": False, "iterations": i + 1, "history": history, "message": str(e)}
            if not patch:
                return {"success": False, "iterations": i + 1, "history": history, "message": "No patch provided"}
            if Path(path).is_dir():
                applied = self.apply_multi_patch(patch, path, path)
            else:
                applied = self.apply_patch(path, patch, path)
            if not applied.get("success"):
                return {"success": False, "iterations": i + 1, "history": history, "message": "Patch failed", "patch": applied}
        return {"success": False, "iterations": max_iterations, "history": history, "message": "Max iterations reached"}

    def _snapshot_dir(self) -> Path:
        base = Path(_get_project() or ".")
        d = base / "outputs" / "snapshots"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def snapshot(self, paths=None) -> Dict[str, Any]:
        paths = paths or []
        if isinstance(paths, str):
            paths = [paths]
        manifest = {}
        snap_id = str(int(time.time() * 1000))
        snap_dir = self._snapshot_dir() / snap_id
        snap_dir.mkdir(parents=True, exist_ok=True)
        saved = []
        for p in paths:
            fp = Path(p)
            if fp.is_file():
                dest = snap_dir / fp.name
                try:
                    shutil.copy2(fp, dest)
                    manifest[str(fp)] = str(dest)
                    saved.append(str(fp))
                except Exception:
                    pass
        if not manifest:
            try:
                snap_dir.rmdir()
            except Exception:
                pass
            return {"success": False, "message": "No files to snapshot", "files": []}
        (self._snapshot_dir() / "latest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        return {"success": True, "message": f"Snapshot {snap_id}", "files": saved, "id": snap_id}

    def rollback(self) -> Dict[str, Any]:
        manifest_path = self._snapshot_dir() / "latest.json"
        if not manifest_path.is_file():
            return {"success": False, "message": "No snapshot found"}
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception as e:
            return {"success": False, "message": str(e)}
        restored = []
        for src, backup in manifest.items():
            try:
                shutil.copy2(backup, src)
                restored.append(src)
            except Exception:
                pass
        return {"success": bool(restored), "message": "Rolled back", "files": restored}

    def _record_file_change(self, tool: str, path: str, before: Optional[str], after: Optional[str]) -> Dict[str, Any]:
        import time as _time
        change_id = f"{int(_time.time() * 1000)}-{len(self._file_change_log)}"
        backup = None
        try:
            backup_dir = self._snapshot_dir() / "changes" / change_id
            backup_dir.mkdir(parents=True, exist_ok=True)
            if before is not None:
                bp = backup_dir / "before.txt"
                bp.write_text(before, encoding="utf-8")
                backup = str(bp)
        except Exception:
            pass
        diff = "\n".join(difflib.unified_diff(
            (before or "").splitlines(),
            (after or "").splitlines(),
            fromfile="before",
            tofile="after",
            lineterm="",
        ))
        entry = {
            "id": change_id,
            "tool": tool,
            "path": str(path),
            "diff": diff,
            "backup": backup,
            "existed": before is not None,
        }
        self._file_change_log.append(entry)
        return entry

    def list_file_changes(self) -> Dict[str, Any]:
        return {"success": True, "changes": list(self._file_change_log), "items": [e.get("id") for e in self._file_change_log], "count": len(self._file_change_log)}

    def get_file_change(self, change_id: str = None) -> Dict[str, Any]:
        if change_id is None:
            if not self._file_change_log:
                return {"success": False, "message": "No changes"}
            change_id = self._file_change_log[-1].get("id")
        for entry in self._file_change_log:
            if entry.get("id") == change_id:
                return {"success": True, "change": entry}
        return {"success": False, "message": "Change not found"}

    def rollback_file_change(self, change_id: str = None) -> Dict[str, Any]:
        if change_id is None:
            if not self._file_change_log:
                return {"success": False, "message": "No changes"}
            change_id = self._file_change_log[-1].get("id")
        for entry in self._file_change_log:
            if entry.get("id") == change_id:
                path = entry.get("path")
                backup = entry.get("backup")
                try:
                    p = Path(path)
                    if backup and Path(backup).is_file():
                        content = Path(backup).read_text(encoding="utf-8")
                        p.parent.mkdir(parents=True, exist_ok=True)
                        p.write_text(content, encoding="utf-8")
                    elif not entry.get("existed"):
                        try:
                            if p.exists():
                                p.unlink()
                        except Exception:
                            pass
                    return {"success": True, "message": "Rolled back", "path": path, "id": change_id}
                except Exception as e:
                    return {"success": False, "message": str(e), "path": path, "id": change_id}
        return {"success": False, "message": "Change not found"}

    def rollback_last_change(self) -> Dict[str, Any]:
        return self.rollback_file_change(None)

    def clear_file_changes(self) -> Dict[str, Any]:
        self._file_change_log = []
        return {"success": True, "message": "Cleared"}

    # Compatibility aliases for possible callers/tests.
    list_changes = list_file_changes
    get_change_log = list_file_changes
    get_changes = list_file_changes
    rollback_change = rollback_file_change
    undo_change = rollback_file_change
    undo_last_change = rollback_last_change
    clear_changes = clear_file_changes

    def _subagent_system_prompt(self, role: str, system: Optional[str] = None, tools: Optional[List[str]] = None, use_tools: bool = False) -> str:
        base = (system or "").strip()
        if not base:
            base = SUBAGENT_ROLES.get(role or "general", SUBAGENT_ROLES["general"])
        if use_tools:
            if tools:
                base += "\n\nYou may use these tools when needed: " + ", ".join(tools) + ". Output one JSON object {\"tool\": name, \"args\": {...}} per tool use."
            else:
                base += "\n\nYou may use available tools when needed. Output one JSON object {\"tool\": name, \"args\": {...}} per tool use."
        else:
            base += "\n\nNo tool use."
        return base

    def _resolve_subagent_model(self, model: Optional[str] = None, role: Optional[str] = None) -> str:
        cfg = self._load_config()
        default = self._fallback_model(cfg, prefer_configured=False)
        name = str(model or "").strip()
        role_map = cfg.get("subagent_role_models")
        if name.lower() in MODEL_SENTINELS and isinstance(role_map, dict):
            name = str(role_map.get(str(role or "general").strip().lower()) or "").strip()
        if name.lower() in MODEL_SENTINELS:
            return default
        if self._model_unknown(cfg, name):
            self._chat_warning("Warning: saved model " + name + " is not known. This run used " + default + ".")
            return default
        if not self._model_healthy(cfg, name):
            self._chat_warning("Warning: saved model " + name + " is not reachable (health check failed). This run used " + default + ".")
            return default
        return name

    def _last_run_status(self) -> str:
        model = self._last_answer_model or self._last_run_model
        if model.strip().lower() != self._last_run_role.strip().lower():
            model = model + " (" + self._last_run_role + ")"
        if self._last_run_saved and self._last_run_saved != self._last_run_model:
            model += "; saved: " + self._last_run_saved
        return model

    def _model_unknown(self, cfg: Dict[str, Any], name: str) -> bool:
        available = self._configured_models(cfg)
        name = str(name).strip()
        return bool(available) and name.lower() not in MODEL_SENTINELS and name not in available

    def _model_healthy(self, cfg: Dict[str, Any], name: str) -> bool:
        name = str(name or "").strip()
        if name.lower() in MODEL_SENTINELS:
            return True
        reachable = self._reachable_models()
        if not reachable:
            return True
        return name in reachable

    def _first_available_model(self, cfg: Dict[str, Any]) -> str:
        names = sorted(self._configured_models(cfg))
        if names:
            return names[0]
        reachable = sorted(self._reachable_models())
        if reachable:
            return reachable[0]
        return ""

    def _fallback_model(self, cfg: Dict[str, Any], prefer_configured: bool = False) -> str:
        chosen = str(cfg.get("fallback_model") or "").strip()
        if chosen and chosen.lower() not in MODEL_SENTINELS and not self._model_unknown(cfg, chosen) and self._model_healthy(cfg, chosen):
            return chosen
        for key in ("last_good_model", "last_successful_model", "last_model"):
            candidate = str(cfg.get(key) or "").strip()
            if candidate and candidate.lower() not in MODEL_SENTINELS and self._model_healthy(cfg, candidate):
                return candidate
        if prefer_configured:
            first = self._first_available_model(cfg)
            if first:
                return first
        agent_model = str(cfg.get("agent_model") or "").strip()
        if agent_model and agent_model.lower() not in MODEL_SENTINELS:
            return agent_model
        first = self._first_available_model(cfg)
        if first:
            return first
        return agent_model or "auto"

    def _chat_warning(self, text: str) -> None:
        """Show a warning line in the chat once."""
        if text in self._warnings_shown:
            return
        try:
            main_window.evaluate_js("appendTerminal(" + json.dumps(text) + ", 'warning')")
            self._warnings_shown.add(text)
        except Exception:
            pass

    def _run_subagent_once(self, task: str, context: str = "", role: str = "general", name: Optional[str] = None, system: Optional[str] = None, tools: Optional[List[str]] = None, use_tools: Optional[bool] = None, allowed_tools: Optional[List[str]] = None, max_steps: int = 4, model: Optional[str] = None) -> Dict[str, Any]:
        role = (role or "general").strip().lower()
        if role not in SUBAGENT_ROLES:
            role = "general"
        cfg = self._load_config()
        saved_model = str(model or "").strip() or str((cfg.get("subagent_role_models") or {}).get(role) or "").strip()
        model = self._resolve_subagent_model(model, role)
        self._last_run_model = model
        self._last_run_role = role
        self._last_run_saved = saved_model
        self._last_answer_model = ""
        task = (task or "").strip()
        if not task:
            return {"success": False, "message": "Empty task", "output": "", "role": role, "model": model}
        _tls = getattr(self, "_subagent_depth_tls", None)
        _cur_depth = getattr(_tls, "depth", 0) if _tls is not None else 0
        if _cur_depth >= 2:
            return {"success": False, "message": "Max subagent nesting reached", "output": "", "role": role, "model": model}
        if allowed_tools is not None:
            tool_filter = [str(x) for x in allowed_tools if str(x).strip()]
        elif tools is not None:
            tool_filter = [str(x) for x in tools if str(x).strip()]
        else:
            tool_filter = SUBAGENT_TOOL_SETS.get(role, None)
        if use_tools is None:
            use_tools = (tool_filter is not None) or (role in ("researcher", "coder", "reviewer", "tester", "planner", "writer"))
        if not use_tools:
            tool_filter = None
        if tool_filter is not None:
            tool_filter = [str(x).strip() for x in tool_filter if str(x).strip()]
        if _tls is not None:
            _tls.depth = _cur_depth + 1
        try:
            sys_prompt = self._subagent_system_prompt(role, system, tool_filter, use_tools=bool(use_tools))
            user_content = (context.strip() + "\n\n" if (context or "").strip() else "") + task
            messages = [{"role": "system", "content": sys_prompt}, {"role": "user", "content": user_content}]
            final_answer = ""
            steps = 0
            if not use_tools:
                try:
                    out, answered_model = self._agent_chat(messages, model=model)
                    self._last_answer_model = answered_model
                except Exception as e:
                    return {"success": False, "message": str(e), "output": "", "role": role, "model": model}
                final_answer = str(out).strip()
            else:
                try:
                    for _ in range(max(1, min(int(max_steps or 4), 12))):
                        if self.cancelled:
                            final_answer = "Cancelled."
                            break
                        content, answered_model = self._agent_chat(messages, model=model)
                        self._last_answer_model = answered_model
                        tool = self._parse_tool_call(content)
                        if not tool:
                            final_answer = content
                            messages.append({"role": "assistant", "content": content or ""})
                            break
                        messages.append({"role": "assistant", "content": content or ""})
                        name_tool = str(tool.get("tool", "")).strip()
                        args = tool.get("args", {})
                        if not isinstance(args, dict):
                            args = {}
                        if tool_filter is not None and name_tool not in tool_filter:
                            messages.append({"role": "user", "content": "Tool not allowed: " + name_tool})
                            continue
                        result = self._agent_execute_tool(name_tool, args)
                        messages.append({"role": "user", "content": "Tool result for " + name_tool + ": " + json.dumps(result, ensure_ascii=False)[:3000]})
                        steps += 1
                    else:
                        if not final_answer:
                            final_answer = "Stopped after max steps."
                except Exception as e:
                    return {"success": False, "message": str(e), "output": "", "role": role, "model": model}

            good_model = str(self._last_answer_model or model or "").strip()
            if good_model and good_model.lower() not in MODEL_SENTINELS:
                cfg = self._load_config()
                cfg["last_good_model"] = good_model
                self._save_config(cfg)
            result = {"success": True, "message": "OK", "output": str(final_answer).strip(), "role": role, "steps": steps, "model": model}
            if name:
                result["name"] = name
            try:
                with getattr(self, "_subagent_history_lock", threading.Lock()):
                    self._subagent_history.append({"time": time.time(), "task": task, "role": role, "name": name, "success": True, "output": result["output"][:500]})
                    self._subagent_history = self._subagent_history[-50:]
            except Exception:
                pass
            return result
        finally:
            if _tls is not None:
                _tls.depth = _cur_depth

    def subagent(self, task: str, context: str = "", role: str = "general", name: Optional[str] = None, system: Optional[str] = None, tools: Optional[List[str]] = None, use_tools: Optional[bool] = None, allowed_tools: Optional[List[str]] = None, max_steps: int = 4, model: Optional[str] = None, **kwargs: Any) -> Dict[str, Any]:
        # Drop parameters that are no longer supported, for compatibility.
        for _k in ("timeout", "max_tokens"):
            kwargs.pop(_k, None)
        if "model" in kwargs:
            model = kwargs.pop("model")
        try:
            return self._run_subagent_once(task, context, role=role, name=name, system=system, tools=tools, use_tools=use_tools, allowed_tools=allowed_tools, max_steps=max_steps, model=model)
        except Exception as e:
            return {"success": False, "message": str(e), "output": "", "role": role, "model": model}

    def run_subagent(self, name: str, task: str, context: str = "", **kwargs: Any) -> Dict[str, Any]:
        spec = self._subagent_registry.get(str(name or "").strip())
        if not spec:
            # allow name to be treated as role
            role = str(name or "general").strip().lower()
            if role in SUBAGENT_ROLES:
                spec = {"name": name, "role": role}
            else:
                return {"success": False, "message": "Subagent not found: " + str(name), "output": ""}
        merged = dict(spec)
        merged.update(kwargs or {})
        merged.pop("name", None)
        return self.subagent(task, context, name=str(name), **merged)

    def define_subagent(self, name: str, role: str = "general", system: str = "", tools: Any = None, allowed_tools: Any = None, use_tools: Optional[bool] = None, max_steps: int = 4, model: Optional[str] = None, **kwargs: Any) -> Dict[str, Any]:
        name = (name or "").strip()
        if not name:
            return {"success": False, "message": "Empty name"}
        spec = {"role": role or "general", "system": system or "", "max_steps": max_steps}
        if tools is not None:
            spec["tools"] = tools
        if allowed_tools is not None:
            spec["allowed_tools"] = allowed_tools
        if use_tools is not None:
            spec["use_tools"] = use_tools
        if model is not None:
            spec["model"] = model
        spec.update(kwargs or {})
        self._subagent_registry[name] = spec
        return {"success": True, "message": "Subagent defined", "name": name, "spec": spec}

    # aliases
    create_subagent = define_subagent

    def remove_subagent(self, name: str) -> Dict[str, Any]:
        name = (name or "").strip()
        if name in self._subagent_registry:
            del self._subagent_registry[name]
            return {"success": True, "message": "Removed"}
        return {"success": False, "message": "Not found"}

    delete_subagent = remove_subagent

    def list_subagents(self) -> Dict[str, Any]:
        items = []
        for name, spec in self._subagent_registry.items():
            items.append({"name": name, **(spec or {})})
        return {"success": True, "items": items, "count": len(items), "names": list(self._subagent_registry.keys())}

    def list_subagent_roles(self) -> Dict[str, Any]:
        return {"success": True, "roles": list(SUBAGENT_ROLES.keys()), "items": [{"name": k, "description": v} for k, v in SUBAGENT_ROLES.items()]}

    def get_subagent(self, name: str) -> Dict[str, Any]:
        spec = self._subagent_registry.get(str(name or "").strip())
        if spec is None:
            return {"success": False, "message": "Not found"}
        return {"success": True, "name": name, "spec": spec}

    def spawn_subagents(self, tasks: Any, context: str = "", role: str = "general", use_tools: Optional[bool] = None, max_workers: int = 4, **kwargs: Any) -> Dict[str, Any]:
        # tasks: list of strings or dicts {task, context, role, ...}
        if isinstance(tasks, str):
            tasks = [tasks]
        if not isinstance(tasks, (list, tuple)):
            return {"success": False, "message": "Tasks must be a list", "results": []}
        tasks = list(tasks)
        if not tasks:
            return {"success": True, "results": [], "count": 0}
        results = [None] * len(tasks)
        def worker(i, item):
            try:
                if isinstance(item, dict):
                    t = item.get("task", item.get("query", item.get("goal", "")))
                    c = item.get("context", context)
                    r = item.get("role", role)
                    extra = {k: v for k, v in item.items() if k not in ("task", "query", "goal", "context", "role")}
                    extra.update(kwargs or {})
                    if use_tools is not None:
                        extra.setdefault("use_tools", use_tools)
                    res = self.subagent(str(t), str(c), role=str(r or role), **extra)
                else:
                    extra = dict(kwargs or {})
                    if use_tools is not None:
                        extra.setdefault("use_tools", use_tools)
                    res = self.subagent(str(item), str(context), role=role, **extra)
                results[i] = res
            except Exception as e:
                results[i] = {"success": False, "message": str(e), "output": ""}
        # run with bounded concurrency
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(int(max_workers or 4), 16))) as ex:
            futs = [ex.submit(worker, i, item) for i, item in enumerate(tasks)]
            for f in concurrent.futures.as_completed(futs):
                pass
        # normalize
        out_results = []
        for r in results:
            if r is None:
                r = {"success": False, "message": "No result", "output": ""}
            out_results.append(r)
        ok = all(isinstance(r, dict) and r.get("success", False) for r in out_results)
        return {"success": ok, "results": out_results, "count": len(out_results), "outputs": [ (r.get("output") if isinstance(r, dict) else str(r)) for r in out_results]}

    # aliases
    run_subagents = spawn_subagents

    def get_subagent_history(self) -> Dict[str, Any]:
        with getattr(self, "_subagent_history_lock", threading.Lock()):
            items = list(getattr(self, "_subagent_history", []))
        return {"success": True, "items": items, "count": len(items)}

    subagent_history = get_subagent_history

    def mission(self, goal: str, path: str = ".", max_iterations: int = 3) -> Dict[str, Any]:
        goal = (goal or "").strip()
        if not goal:
            return {"success": False, "message": "Empty goal"}
        max_iterations = max(1, min(int(max_iterations or 3), 10))
        path = path or "."
        history = []
        for i in range(max_iterations):
            if self.is_processing:
                return {"success": False, "message": "Already processing", "history": history}
            prompt = (
                f"Mission goal: {goal}\n"
                f"Project path: {path}\n"
                f"Iteration {i + 1} of {max_iterations}.\n"
                "Take the next best action toward the goal. "
                "If the goal is achieved, reply with a line containing DONE. "
                "Otherwise explain what you did and what remains."
            )
            try:
                res = self.run_agent(prompt)
            except Exception as e:
                history.append({"iteration": i + 1, "answer": "", "error": str(e)})
                return {"success": False, "iterations": i + 1, "history": history, "message": str(e)}
            answer = str(res.get("output", ""))
            history.append({"iteration": i + 1, "answer": answer})
            if not res.get("success", True) or answer.startswith("AI error:"):
                return {"success": False, "iterations": i + 1, "history": history, "message": answer or "Agent failed"}
            if any(line.strip().upper() == "DONE" for line in answer.splitlines()):
                return {"success": True, "iterations": i + 1, "history": history, "message": "Mission complete"}
        return {"success": False, "iterations": max_iterations, "history": history, "message": "Max iterations reached"}

    def _clear_pycache(self, path: Path) -> None:
        root = Path(path)
        for pycache in root.rglob("__pycache__"):
            shutil.rmtree(pycache, ignore_errors=True)

    def get_project(self) -> Dict[str, Any]:
        return {"success": True, "path": _get_project(), "message": "OK"}

    def set_project(self, path: str = ".") -> Dict[str, Any]:
        return _set_project(path)

    def project_context(self, path: str = ".") -> Dict[str, Any]:
        base = self._git_cwd(path)
        if not base.is_dir():
            return {"success": False, "message": "Folder not found", "output": ""}
        lines = [f"Project: {base}", ""]
        # Top-level entries
        try:
            entries = sorted(base.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
            lines.append("Top level:")
            for item in entries[:40]:
                kind = "dir" if item.is_dir() else "file"
                lines.append(f"  {item.name} ({kind})")
            if len(entries) > 40:
                lines.append(f"  ... and {len(entries) - 40} more")
        except Exception:
            pass
        # README
        for name in ("README.md", "README.txt", "README.rst", "README"):
            readme = base / name
            if readme.is_file():
                try:
                    text = readme.read_text(encoding="utf-8", errors="ignore")[:2000]
                    lines.append("")
                    lines.append(f"README ({name}):")
                    lines.append(text)
                except Exception:
                    pass
                break
        # Environment summary
        env = self.detect_environment(str(base))
        if env.get("success"):
            lines.append("")
            lines.append(env.get("output", ""))
        # Git status
        try:
            gs = self.git_status(str(base))
            if gs.get("success"):
                lines.append("")
                lines.append("Git status:")
                lines.append(gs.get("output", ""))
        except Exception:
            pass
        output = "\n".join(lines)
        return {"success": True, "output": output, "message": "OK"}

    def _agents_md_candidates(self, path: str = ".") -> List[Path]:
        base = self._git_cwd(path)
        cands = [base / "AGENTS.md", base / "agents.md"]
        # Also check current project if different
        proj = _get_project()
        if proj:
            try:
                pb = Path(proj).expanduser()
                if pb != base:
                    cands.append(pb / "AGENTS.md")
                    cands.append(pb / "agents.md")
            except Exception:
                pass
        return cands

    def read_agents_md(self, path: str = ".") -> Dict[str, Any]:
        for c in self._agents_md_candidates(path):
            if c.is_file():
                try:
                    text = c.read_text(encoding="utf-8", errors="ignore")
                    return {"success": True, "path": str(c), "content": text, "message": "OK"}
                except Exception as e:
                    return {"success": False, "message": str(e), "output": ""}
        return {"success": False, "message": "AGENTS.md not found", "output": ""}

    def create_agents_md(self, path: str = ".", content: str = "") -> Dict[str, Any]:
        base = self._git_cwd(path)
        if not base.is_dir():
            return {"success": False, "message": "Folder not found"}
        target = base / "AGENTS.md"
        if target.exists():
            return {"success": False, "message": "AGENTS.md already exists", "path": str(target)}
        default = content or (
            "# AGENTS.md\n\n"
            "## Project\n"
            "Describe the project and its goals here.\n\n"
            "## Commands\n"
            "- Test: pytest\n"
            "- Run: python main.py\n\n"
            "## Conventions\n"
            "- Keep main.py as one file.\n"
            "- Run tests after changes.\n"
        )
        try:
            target.write_text(default, encoding="utf-8")
            return {"success": True, "message": "Created", "path": str(target)}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def detect_environment(self, path: str = ".") -> Dict[str, Any]:
        cwd = self._git_cwd(path)
        result = {"path": str(cwd), "python": sys.version.split()[0], "node": None, "files": [], "dependencies": []}
        try:
            r = subprocess.run(["node", "--version"], capture_output=True, text=True, timeout=10)
            if r.returncode == 0:
                result["node"] = (r.stdout or r.stderr).strip()
        except Exception:
            pass
        dep_files = ["requirements.txt", "pyproject.toml", "Pipfile", "setup.py", "setup.cfg", "package.json", "Cargo.toml", "go.mod"]
        for name in dep_files:
            p = cwd / name
            if not p.is_file():
                continue
            result["files"].append(name)
            try:
                if name == "requirements.txt":
                    for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                        line = line.strip()
                        if line and not line.startswith("#"):
                            result["dependencies"].append(line)
                elif name == "package.json":
                    data = json.loads(p.read_text(encoding="utf-8"))
                    for key in ("dependencies", "devDependencies"):
                        result["dependencies"].extend(sorted((data.get(key) or {}).keys()))
            except Exception:
                pass
        return {"success": True, "output": self._format_environment(result), "details": result, "message": "OK"}

    def _format_environment(self, data: Dict[str, Any]) -> str:
        lines = [f"Path: {data['path']}", f"Python: {data['python']}"]
        if data.get("node"):
            lines.append(f"Node: {data['node']}")
        if data.get("files"):
            lines.append("Dependency files: " + ", ".join(data["files"]))
        deps = data.get("dependencies") or []
        if deps:
            lines.append(f"Dependencies: {len(deps)}")
            lines.extend(deps[:20])
            if len(deps) > 20:
                lines.append(f"... and {len(deps) - 20} more")
        else:
            lines.append("Dependencies: none detected")
        return "\n".join(lines)

    def search_code(self, query: str, path: str = ".", limit: int = 50) -> Dict[str, Any]:
        query = (query or "").strip()
        if not query:
            return {"success": False, "message": "Empty query", "matches": [], "output": ""}
        root = Path(path or ".").expanduser().resolve()
        if root.is_file():
            root = root.parent
        if not root.is_dir():
            return {"success": False, "message": "Folder not found", "matches": [], "output": ""}
        limit = max(1, min(int(limit or 50), 200))
        needle = query.lower()
        skip_dirs = SEARCH_SKIP_DIRS
        matches = []
        # Prefer ripgrep for large repositories when it is available.
        rg_bin = shutil.which("rg")
        if rg_bin:
            try:
                r = subprocess.run(
                    [rg_bin, "-F", "-n", "-i", query, str(root)],
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                if r.returncode in (0, 1):
                    for line in r.stdout.splitlines():
                        parts = line.split(":", 2)
                        if len(parts) < 3:
                            continue
                        filepart, lineno, content = parts
                        try:
                            rel = str(Path(filepart).relative_to(root))
                        except Exception:
                            rel = filepart
                        matches.append(f"{rel}:{lineno}: {content.strip()}")
                        if len(matches) >= limit:
                            break
                    out = "\n".join(matches)
                    return {"success": True, "path": str(root), "matches": matches, "count": len(matches), "output": out or "No matches", "message": "OK"}
            except Exception:
                pass
        # Use the cached project index when it exists and is fresh.
        indexed = None
        try:
            idx_path = self._index_path_for(str(root))
            if idx_path.exists():
                data = json.loads(idx_path.read_text(encoding="utf-8"))
                if self._index_is_stale(root, idx_path, data):
                    self.build_index(str(root))
                    data = json.loads(idx_path.read_text(encoding="utf-8"))
                indexed = data.get("files") if isinstance(data, dict) else None
        except Exception:
            indexed = None
        if indexed is None:
            candidates = [(None, p) for p in root.rglob("*")]
        else:
            candidates = [(rel, root / rel) for rel in indexed]
        try:
            for rel, file_path in candidates:
                if not file_path.is_file():
                    continue
                if rel is None:
                    if any(part in skip_dirs for part in file_path.parts):
                        continue
                    try:
                        rel = str(file_path.relative_to(root))
                    except Exception:
                        rel = str(file_path)
                if any(part in skip_dirs for part in Path(rel).parts):
                    continue
                try:
                    if file_path.stat().st_size > MAX_SEARCH_BYTES:
                        continue
                except Exception:
                    continue
                try:
                    with file_path.open("rb") as bf:
                        head = bf.read(4096)
                    if b"\x00" in head:
                        continue
                except Exception:
                    continue
                try:
                    text = file_path.read_text(encoding="utf-8", errors="ignore")
                except Exception:
                    continue
                for lineno, line in enumerate(text.splitlines(), 1):
                    haystack = line.lower()
                    if needle in haystack:
                        matches.append(f"{rel}:{lineno}: {line.strip()}")
                        if len(matches) >= limit:
                            break
                if len(matches) >= limit:
                    break
        except Exception as e:
            return {"success": False, "message": str(e), "matches": matches, "output": "\n".join(matches)}
        out = "\n".join(matches)
        return {"success": True, "path": str(root), "matches": matches, "count": len(matches), "output": out or "No matches", "message": "OK"}

    def search_text(self, pattern: str, path: str = ".", limit: int = 50) -> Dict[str, Any]:
        return self.search_code(pattern, path, limit)

    def _index_is_stale(self, root: Path, idx_path: Path, data: Dict[str, Any]) -> bool:
        try:
            if not idx_path.exists():
                return True
            indexed = data.get("files") if isinstance(data, dict) else None
            if not isinstance(indexed, list):
                return True
            index_mtime = idx_path.stat().st_mtime
            for rel in indexed:
                file_path = root / rel
                if not file_path.exists():
                    return True
                try:
                    if file_path.stat().st_mtime > index_mtime:
                        return True
                except Exception:
                    return True
            # Cheap check first.
            try:
                if root.stat().st_mtime > index_mtime:
                    return True
            except Exception:
                pass
            # Detect new or modified nested files without counting every file.
            try:
                for file_path in root.rglob("*"):
                    if not file_path.is_file():
                        continue
                    if any(part in SEARCH_SKIP_DIRS for part in file_path.parts):
                        continue
                    try:
                        if file_path.stat().st_mtime > index_mtime:
                            return True
                    except Exception:
                        return True
                    # Stop early once a stale file is found.
            except Exception:
                return True
        except Exception:
            return True
        return False

    def _index_path_for(self, path: str) -> Path:
        root = Path(path or ".").expanduser().resolve()
        key = hashlib.sha256(str(root).encode("utf-8")).hexdigest()[:16]
        return INDEX_DIR / f"{key}.json"

    def build_index(self, path: str = ".") -> Dict[str, Any]:
        root = Path(path or ".").expanduser().resolve()
        if root.is_file():
            root = root.parent
        if not root.is_dir():
            return {"success": False, "message": "Folder not found", "files": [], "count": 0}
        skip_dirs = SEARCH_SKIP_DIRS
        MAX_INDEX_BYTES = MAX_SEARCH_BYTES
        files = []
        try:
            for file_path in root.rglob("*"):
                if not file_path.is_file():
                    continue
                if any(part in skip_dirs for part in file_path.parts):
                    continue
                try:
                    if file_path.stat().st_size > MAX_INDEX_BYTES:
                        continue
                    with file_path.open("rb") as bf:
                        if b"\x00" in bf.read(4096):
                            continue
                except Exception:
                    continue
                try:
                    rel = str(file_path.relative_to(root))
                except Exception:
                    rel = str(file_path)
                files.append(rel)
        except Exception as e:
            return {"success": False, "message": str(e), "files": files, "count": len(files)}
        try:
            INDEX_DIR.mkdir(parents=True, exist_ok=True)
            self._index_path_for(str(root)).write_text(
                json.dumps({"root": str(root), "files": files}, ensure_ascii=False), encoding="utf-8"
            )
        except Exception as e:
            return {"success": False, "message": str(e), "files": files, "count": len(files)}
        return {"success": True, "path": str(root), "count": len(files), "message": f"Indexed {len(files)} files"}

    def read_files(self, paths: Any) -> Dict[str, Any]:
        if isinstance(paths, str):
            paths = [p.strip() for p in paths.split(",") if p.strip()]
        if not isinstance(paths, (list, tuple)):
            paths = [paths]
        files = {}
        ok = True
        for raw in paths:
            r = self.read_file_text(str(raw))
            if r.get("success"):
                files[str(raw)] = r.get("text", "")
            else:
                files[str(raw)] = r.get("message", "Failed")
                ok = False
        return {"success": ok, "files": files, "count": len(files), "message": "OK" if ok else "Some files failed"}

    def read_file_text(self, path: str) -> Dict[str, Any]:
        try:
            p = Path(path).expanduser()
            if not p.is_file():
                return {"success": False, "message": "Not a file", "text": ""}
            text = self._extract_document_text(str(p))
            return {"success": True, "path": str(p), "text": text, "message": "Read OK"}
        except Exception as e:
            return {"success": False, "message": str(e), "text": ""}

    def open_file(self, path: str) -> Dict[str, Any]:
        try:
            p = Path(path).expanduser()
            if not p.exists():
                return {"success": False, "message": "Path not found"}
            if sys.platform == "darwin":
                subprocess.run(["open", str(p)], check=False)
            elif sys.platform == "win32":
                os.startfile(str(p))  # type: ignore[attr-defined]
            else:
                subprocess.run(["xdg-open", str(p)], check=False)
            return {"success": True, "path": str(p), "message": "Opened"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def copy_file(self, src: str, dst: str) -> Dict[str, Any]:
        try:
            s = Path(src).expanduser()
            d = Path(dst).expanduser()
            if not self._full_access_enabled() and (self._is_protected_path(str(s)) or self._is_protected_path(str(d))):
                return {"success": False, "message": "Protected path"}
            if not s.exists():
                return {"success": False, "message": "Source not found"}
            if d.exists() and not self._full_access_enabled() and main_window is not None:
                pending_id = f"p{time.time()}"
                self.pending_action = {"type": "copy_file", "src": str(s), "dst": str(d), "id": pending_id}
                return {"success": False, "needs_confirmation": True, "message": f"Overwrite {d}?", "pending": "copy_file", "pending_id": pending_id}
            return self._copy_file_now(str(s), str(d))
        except Exception as e:
            return {"success": False, "message": str(e)}

    def _copy_file_now(self, src: str, dst: str) -> Dict[str, Any]:
        try:
            s = Path(src).expanduser()
            d = Path(dst).expanduser()
            before = None
            if d.is_file():
                try:
                    before = d.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    before = None
            if s.is_dir():
                shutil.copytree(s, d, dirs_exist_ok=True)
                after = None
            else:
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(s, d)
                try:
                    after = d.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    after = None
            if after is not None or before is not None:
                self._record_file_change("copy_file", str(d), before, after)
            return {"success": True, "message": "Copied"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def move_file(self, src: str, dst: str) -> Dict[str, Any]:
        try:
            s = Path(src).expanduser()
            d = Path(dst).expanduser()
            if not self._full_access_enabled() and (self._is_protected_path(str(s)) or self._is_protected_path(str(d))):
                return {"success": False, "message": "Protected path"}
            if not s.exists():
                return {"success": False, "message": "Source not found"}
            if d.exists() and not self._full_access_enabled() and main_window is not None:
                pending_id = f"p{time.time()}"
                self.pending_action = {"type": "move_file", "src": str(s), "dst": str(d), "id": pending_id}
                return {"success": False, "needs_confirmation": True, "message": f"Overwrite {d}?", "pending": "move_file", "pending_id": pending_id}
            return self._move_file_now(str(s), str(d))
        except Exception as e:
            return {"success": False, "message": str(e)}

    def _move_file_now(self, src: str, dst: str) -> Dict[str, Any]:
        try:
            s = Path(src).expanduser()
            d = Path(dst).expanduser()
            before = None
            if d.is_file():
                try:
                    before = d.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    before = None
            src_before = None
            if s.is_file():
                try:
                    src_before = s.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    src_before = None
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(s), str(d))
            after = None
            if d.is_file():
                try:
                    after = d.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    after = None
            if src_before is not None:
                self._record_file_change("move_file", str(s), src_before, None)
            if after is not None or before is not None:
                self._record_file_change("move_file", str(d), before, after)
            return {"success": True, "message": "Moved"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def delete_file(self, path: str) -> Dict[str, Any]:
        try:
            p = Path(path).expanduser()
            if not self._full_access_enabled() and self._is_protected_path(str(p)):
                return {"success": False, "message": "Protected path"}
            if not p.exists():
                return {"success": False, "message": "Path not found"}
            if not self._full_access_enabled() and main_window is not None:
                pending_id = f"p{time.time()}"
                self.pending_action = {"type": "delete_file", "path": str(p), "id": pending_id}
                return {"success": False, "needs_confirmation": True, "message": f"Delete {p}? This cannot be undone.", "pending": "delete_file", "pending_id": pending_id}
            return self._delete_file_now(str(p))
        except Exception as e:
            return {"success": False, "message": str(e)}

    def _delete_file_now(self, path: str) -> Dict[str, Any]:
        try:
            p = Path(path).expanduser()
            before = None
            if p.is_file() or p.is_symlink():
                try:
                    before = p.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    before = None
            if p.is_dir() and not p.is_symlink():
                shutil.rmtree(p)
            else:
                p.unlink()
            if before is not None:
                self._record_file_change("delete_file", str(p), before, None)
            return {"success": True, "message": "Deleted"}
        except Exception as e:
            return {"success": False, "message": str(e)}

class ConversationMixin:
    def get_history(self) -> List[Dict[str, Any]]:
        return list(reversed(query_history[-50:]))

    def clear_conversation(self) -> Dict[str, Any]:
        global conversation_turns, conversation_summary
        conversation_turns = []
        conversation_summary = ""
        _save_conversation(conversation_turns)
        _save_conversation_summary("")
        return {"success": True}

    def _auto_compress_if_needed(self, threshold: int = 20) -> None:
        try:
            if not self._load_config().get("auto_compress_enabled", True):
                return
            if len(conversation_turns) < threshold:
                return
            self.compress_conversation()
        except Exception:
            pass

    def compress_conversation(self) -> Dict[str, Any]:
        global conversation_turns, conversation_summary
        if not conversation_turns:
            return {"success": False, "message": "No conversation to compress"}
        text = "\n".join(f"{t.get('role','?')}: {t.get('content','')}" for t in conversation_turns)
        messages = [
            {"role": "system", "content": "Summarize the conversation into a concise but complete paragraph. Keep key facts, decisions, open tasks, user preferences, and any code or file paths mentioned. Do not drop important details."},
            {"role": "user", "content": text[:12000]},
        ]
        summary = None
        try:
            summary = self._local_chat(messages, max_tokens=500, temperature=0.2)
        except Exception:
            summary = None
        if not summary:
            try:
                summary = self._ask_pool(messages, max_tokens=500, temperature=0.2)
            except Exception:
                summary = None
        if not summary:
            return {"success": False, "message": "Could not summarize (model unavailable)"}
        if conversation_summary:
            conversation_summary = conversation_summary + "\n" + summary
        else:
            conversation_summary = summary
        conversation_turns = []
        _save_conversation(conversation_turns)
        _save_conversation_summary(conversation_summary)
        return {"success": True, "output": conversation_summary, "message": "Compressed"}

    def _find_session(self, identifier: Any) -> Optional[Dict[str, Any]]:
        ident = str(identifier or "").strip()
        if not ident:
            return None
        sessions = self.list_sessions().get("sessions", [])
        low = ident.lower()
        for s in sessions:
            if str(s.get("id")) == ident or str(s.get("name", "")).lower() == low:
                return s
        for s in sessions:
            if low in str(s.get("name", "")).lower() or low in str(s.get("id", "")).lower():
                return s
        return None

    def list_sessions(self) -> Dict[str, Any]:
        try:
            _sessions_dir().mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        sessions = []
        try:
            for p in sorted(_sessions_dir().glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
                try:
                    data = json.loads(p.read_text(encoding="utf-8"))
                except Exception:
                    continue
                if not isinstance(data, dict):
                    continue
                turns = data.get("turns", [])
                turns = turns if isinstance(turns, list) else []
                sessions.append({
                    "id": str(data.get("id") or p.stem),
                    "name": str(data.get("name") or p.stem),
                    "turns": len(turns),
                    "created": data.get("created"),
                    "updated": data.get("updated"),
                    "preview": (str(turns[-1].get("content", ""))[:80] if turns and isinstance(turns[-1], dict) else ""),
                })
        except Exception:
            pass
        sessions.sort(key=lambda x: (x.get("updated") or 0), reverse=True)
        return {"success": True, "sessions": sessions, "current": _read_current_session_id()}

    def current_session(self) -> Dict[str, Any]:
        sid = _read_current_session_id()
        if not sid:
            return {"success": True, "id": None, "name": None, "turns": len(conversation_turns)}
        session = _load_session_obj(sid)
        if session is None:
            return {"success": False, "message": "Current session not found"}
        turns = session.get("turns", [])
        turns = turns if isinstance(turns, list) else []
        return {"success": True, "id": sid, "name": session.get("name"), "turns": len(turns), "session": session}

    def create_session(self, name: Optional[str] = None) -> Dict[str, Any]:
        global conversation_turns
        # Save the current session before switching.
        try:
            _save_conversation(conversation_turns)
        except Exception:
            pass
        try:
            _sessions_dir().mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        sid = "session-" + uuid.uuid4().hex[:10]
        if not name or not str(name).strip():
            name = f"Session {len(self.list_sessions().get('sessions', [])) + 1}"
        else:
            name = str(name).strip().strip('"')
        session = {"id": sid, "name": name, "turns": [], "created": time.time(), "updated": time.time()}
        _save_session_obj(session)
        _write_current_session_id(sid)
        conversation_turns = []
        _save_conversation(conversation_turns)
        return {"success": True, "id": sid, "name": name, "session": session, "message": f"Session created: {name}"}

    def switch_session(self, identifier: Any) -> Dict[str, Any]:
        global conversation_turns
        session_info = self._find_session(identifier)
        if not session_info:
            return {"success": False, "message": "Session not found"}
        sid = session_info["id"]
        # Save current session before switching.
        try:
            _save_conversation(conversation_turns)
        except Exception:
            pass
        session = _load_session_obj(sid)
        if session is None:
            return {"success": False, "message": "Session not found"}
        _write_current_session_id(sid)
        turns = session.get("turns", [])
        turns = turns if isinstance(turns, list) else []
        conversation_turns = [x for x in turns if isinstance(x, dict) and "role" in x and "content" in x]
        _save_conversation(conversation_turns)
        return {"success": True, "id": sid, "name": session.get("name"), "message": f"Switched to session: {session.get('name')}"}

    def delete_session(self, identifier: Any) -> Dict[str, Any]:
        global conversation_turns
        session_info = self._find_session(identifier)
        if not session_info:
            return {"success": False, "message": "Session not found"}
        sid = session_info["id"]
        was_current = (_read_current_session_id() == sid)
        try:
            _session_file(sid).unlink()
        except FileNotFoundError:
            pass
        except Exception as e:
            return {"success": False, "message": str(e)}
        if was_current:
            # Switch to most recent remaining session, if any.
            remaining = self.list_sessions().get("sessions", [])
            if remaining:
                next_sid = remaining[0]["id"]
                session = _load_session_obj(next_sid)
                _write_current_session_id(next_sid)
                turns = session.get("turns", []) if isinstance(session, dict) else []
                turns = turns if isinstance(turns, list) else []
                conversation_turns = [x for x in turns if isinstance(x, dict) and "role" in x and "content" in x]
            else:
                _write_current_session_id(None)
                conversation_turns = []
            _save_conversation(conversation_turns)
        return {"success": True, "message": f"Deleted session: {session_info.get('name')}"}

    def rename_session(self, identifier: Any, new_name: str) -> Dict[str, Any]:
        session_info = self._find_session(identifier)
        if not session_info:
            return {"success": False, "message": "Session not found"}
        sid = session_info["id"]
        session = _load_session_obj(sid)
        if session is None:
            return {"success": False, "message": "Session not found"}
        new_name = str(new_name or "").strip().strip('"')
        if not new_name:
            return {"success": False, "message": "Empty name"}
        session["name"] = new_name
        _save_session_obj(session)
        return {"success": True, "id": sid, "name": new_name, "message": f"Renamed session: {new_name}"}

    # Aliases used by possible callers/tests.
    def new_session(self, name: Optional[str] = None) -> Dict[str, Any]:
        return self.create_session(name)

    def open_session(self, identifier: Any) -> Dict[str, Any]:
        return self.switch_session(identifier)

    def remove_session(self, identifier: Any) -> Dict[str, Any]:
        return self.delete_session(identifier)

    def sessions(self) -> Dict[str, Any]:
        return self.list_sessions()

    MAX_CONTEXT_TURNS = 8
    MAX_CONTEXT_CHARS = 4000
    MAX_TURN_CHARS = 1000

    def _conversation_context(self, mode: str = "chat") -> str:
        global conversation_summary
        parts = []
        if conversation_summary:
            parts.append("Conversation summary:\n" + conversation_summary)
        if mode != "chat" or not conversation_turns:
            return ("\n\n".join(parts) + "\n\n") if parts else ""
        ctx_lines = []
        total = 0
        for turn in reversed(conversation_turns[-self.MAX_CONTEXT_TURNS:]):
            content = str(turn.get("content", ""))
            if len(content) > self.MAX_TURN_CHARS:
                content = content[: self.MAX_TURN_CHARS].rstrip() + "..."
            line = f"{turn['role'].capitalize()}: {content}"
            if total + len(line) > self.MAX_CONTEXT_CHARS:
                break
            ctx_lines.insert(0, line)
            total += len(line)
        if ctx_lines:
            parts.append("Recent conversation:\n" + "\n".join(ctx_lines))
        if not parts:
            return ""
        return "\n\n".join(parts) + "\n\n"

class MemoryMixin:
    def _load_config(self) -> Dict[str, Any]:
        try:
            if _config_path().exists():
                return json.loads(_config_path().read_text(encoding="utf-8"))
        except Exception:
            pass
        return {}

    def _save_config(self, data: Dict[str, Any]) -> None:
        try:
            _config_path().parent.mkdir(parents=True, exist_ok=True)
            _config_path().write_text(json.dumps(data, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _configured_models(self, cfg: Dict[str, Any]) -> set:
        return {str(m).strip() for m in cfg.get("models") or [] if str(m or "").strip()}

    def _reachable_models(self) -> List[str]:
        names = set(self.get_local_models())
        try:
            with urllib.request.urlopen(f"{PROXY_URL}/v1/models", timeout=2) as resp:
                data = json.load(resp)
            for item in data.get("data") or []:
                name = str((item or {}).get("id") or "").strip()
                if name:
                    names.add(name)
        except Exception:
            pass
        return sorted(names)

    def _model_config_errors(self, cfg: Dict[str, Any]) -> List[str]:
        available = self._configured_models(cfg)
        default = str(cfg.get("agent_model") or "").strip()
        fallback = str(cfg.get("fallback_model") or "").strip()
        role_map = cfg.get("subagent_role_models")
        if not isinstance(role_map, dict):
            role_map = {}
        if not available:
            named = [default, fallback] + [str(v or "").strip() for v in role_map.values()]
            unknown = [n for n in named if n and n.lower() not in MODEL_SENTINELS]
            if unknown:
                return [
                    "Cannot check model name " + unknown[0]
                    + ": no model is reachable. Start Ollama or the proxy, then scan again."
                ]
            return []
        errors: List[str] = []
        if default and self._model_unknown(cfg, default):
            errors.append("Unknown agent_model: " + default + ". Available: " + ", ".join(sorted(available)))
        if fallback and self._model_unknown(cfg, fallback):
            errors.append("Unknown fallback_model: " + fallback + ". Available: " + ", ".join(sorted(available)))
        for role, name in role_map.items():
            role_name = str(role or "").strip().lower()
            model_name = str(name or "").strip()
            if role_name not in SUBAGENT_ROLES:
                errors.append("Unknown subagent role: " + role_name)
            if model_name and self._model_unknown(cfg, model_name):
                errors.append("Unknown model for role " + role_name + ": " + model_name)
        return errors

    def get_model_config(self, refresh: bool = False) -> Dict[str, Any]:
        cfg = self._load_config()
        models = self._configured_models(cfg)
        if refresh or not models:
            models = set(self._reachable_models())
        return {
            "success": True,
            "agent_model": str(cfg.get("agent_model") or ""),
            "fallback_model": str(cfg.get("fallback_model") or ""),
            "subagent_role_models": cfg.get("subagent_role_models") or {},
            "roles": sorted(SUBAGENT_ROLES),
            "models": sorted(models),
        }

    def save_model_config(self, agent_model: Optional[str] = None, role_models: Optional[Dict[str, str]] = None, fallback_model: Optional[str] = None) -> Dict[str, Any]:
        cfg = self._load_config()
        cfg["models"] = sorted(self._configured_models(cfg) | set(self._reachable_models()))
        if agent_model is not None:
            cfg["agent_model"] = str(agent_model).strip()
        if fallback_model is not None:
            cfg["fallback_model"] = str(fallback_model).strip()
        if role_models is not None:
            if not isinstance(role_models, dict):
                return {"success": False, "message": "role_models must be an object"}
            cfg["subagent_role_models"] = {
                str(role or "").strip().lower(): str(name).strip()
                for role, name in role_models.items()
                if str(name or "").strip()
            }
        errors = self._model_config_errors(cfg)
        if errors:
            return {"success": False, "message": "; ".join(errors)}
        self._save_config(cfg)
        return {"success": True, "message": "Model config saved"}

    def get_always_on_status(self) -> Dict[str, Any]:
        cfg = self._load_config()
        enabled = bool(cfg.get("always_on_skill", False))
        exists = ALWAYS_ON_SKILL.exists()
        return {"success": True, "enabled": enabled, "path": str(ALWAYS_ON_SKILL), "exists": exists}

    def set_always_on_skill(self, enabled: bool) -> Dict[str, Any]:
        cfg = self._load_config()
        cfg["always_on_skill"] = bool(enabled)
        self._save_config(cfg)
        return {"success": True, "enabled": bool(enabled), "message": "Updated"}

    def append_always_on_skill(self, note: str) -> Dict[str, Any]:
        note = (note or "").strip()
        if not note:
            return {"success": False, "message": "Empty note"}
        try:
            ALWAYS_ON_SKILL.parent.mkdir(parents=True, exist_ok=True)
            with ALWAYS_ON_SKILL.open("a", encoding="utf-8") as f:
                f.write("\n\n## Added note\n\n" + note + "\n")
            return {"success": True, "message": "Note added"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def copy_to_clipboard(self, text: str) -> Dict[str, Any]:
        try:
            subprocess.run(["pbcopy"], input=text, text=True, check=True)
            return {"success": True, "message": "Copied"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def get_always_on_text(self) -> str:
        try:
            if not ALWAYS_ON_SKILL.exists():
                return ""
            raw = ALWAYS_ON_SKILL.read_text(encoding="utf-8")
            # strip frontmatter
            if raw.startswith("---"):
                parts = raw.split("---", 2)
                if len(parts) >= 3:
                    raw = parts[2]
            return raw.strip()
        except Exception:
            return ""

    def _load_memory(self) -> Dict[str, Any]:
        try:
            if _memory_path().exists():
                return json.loads(_memory_path().read_text(encoding="utf-8"))
        except Exception:
            pass
        return {"facts": [], "summaries": []}

    def _save_memory(self, data: Dict[str, Any]) -> None:
        try:
            _memory_path().parent.mkdir(parents=True, exist_ok=True)
            _memory_path().write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass

    def get_memory_status(self) -> Dict[str, Any]:
        cfg = self._load_config()
        mem = self._load_memory()
        return {"success": True, "enabled": bool(cfg.get("memory_enabled", False)), "facts": len(mem.get("facts", [])), "summaries": len(mem.get("summaries", []))}

    def set_memory_enabled(self, enabled: bool) -> Dict[str, Any]:
        cfg = self._load_config()
        cfg["memory_enabled"] = bool(enabled)
        self._save_config(cfg)
        return {"success": True, "enabled": bool(enabled), "message": "Updated"}

    def _full_access_enabled(self) -> bool:
        return bool(self._load_config().get("full_access", False))

    def get_full_access_status(self) -> Dict[str, Any]:
        return {"success": True, "enabled": self._full_access_enabled()}

    def set_full_access(self, enabled: bool) -> Dict[str, Any]:
        enabled = bool(enabled)
        if enabled and main_window is not None:
            try:
                ok = main_window.create_confirmation_dialog(
                    "Enable full access?",
                    "This removes safety guards for Run Command and protected paths.\nThis can damage your system. Continue?",
                )
            except Exception:
                ok = False
            if not ok:
                return {"success": False, "message": "Cancelled", "code": -2}
        cfg = self._load_config()
        cfg["full_access"] = enabled
        self._save_config(cfg)
        return {"success": True, "enabled": enabled, "message": "Updated"}

    def _plan_mode_enabled(self) -> bool:
        return bool(self._load_config().get("agent_plan_mode", False))

    def set_plan_mode(self, enabled: bool) -> Dict[str, Any]:
        cfg = self._load_config()
        cfg["agent_plan_mode"] = bool(enabled)
        self._save_config(cfg)
        return {"success": True, "enabled": bool(enabled), "message": "Updated"}

    def _read_only_projects(self) -> list:
        raw = self._load_config().get("read_only_projects", [])
        if not isinstance(raw, list):
            return []
        out = []
        for item in raw:
            try:
                out.append(str(Path(item).expanduser().resolve()))
            except Exception:
                out.append(str(item))
        return out

    def _is_read_only_path(self, path: str = ".") -> bool:
        try:
            p = Path(path or ".").expanduser()
            while (not p.exists() or p.is_file()) and p.parent != p:
                p = p.parent
            p = p.resolve()
        except Exception:
            return False
        for rp_str in self._read_only_projects():
            try:
                rp = Path(rp_str).resolve()
            except Exception:
                continue
            if p == rp or rp in p.parents:
                return True
        return False

    def _read_only_enabled(self, path=None) -> bool:
        if path is None:
            path = _get_project() or "."
        return self._is_read_only_path(str(path))

    # Compatibility aliases for different caller/test names.
    _read_only_mode_enabled = _read_only_enabled
    _is_read_only_project = _read_only_enabled

    def set_project_read_only(self, enabled: bool, path: str = None) -> Dict[str, Any]:
        target = path if path is not None else (_get_project() or ".")
        try:
            rp = str(Path(target).expanduser().resolve())
        except Exception:
            rp = str(target)
        cfg = self._load_config()
        projects = self._read_only_projects()
        if enabled:
            if rp not in projects:
                projects.append(rp)
        else:
            projects = [x for x in projects if x != rp]
        cfg["read_only_projects"] = projects
        self._save_config(cfg)
        return {"success": True, "enabled": bool(enabled), "path": rp, "read_only": bool(enabled), "projects": projects}

    # Aliases for compatibility with possible callers/tests.
    set_read_only = set_project_read_only
    set_readonly = set_project_read_only
    toggle_read_only = set_project_read_only
    toggle_project_read_only = set_project_read_only
    enable_read_only = set_project_read_only
    set_read_only_mode = set_project_read_only

    def is_project_read_only(self, path: str = None) -> Dict[str, Any]:
        target = path if path is not None else (_get_project() or ".")
        enabled = self._is_read_only_path(str(target))
        return {"success": True, "enabled": enabled, "read_only": enabled, "path": str(target)}

    def open_privacy_settings(self, pane: str) -> Dict[str, Any]:
        urls = {
            "screen": "x-apple.systempreferences:com.apple.preference.security?Privacy_ScreenCapture",
            "accessibility": "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility",
            "fulldisk": "x-apple.systempreferences:com.apple.preference.security?Privacy_AllFiles",
        }
        url = urls.get(pane)
        if not url:
            return {"success": False, "message": "Unknown pane"}
        try:
            subprocess.run(["open", url], check=False)
            return {"success": True, "message": "Opened"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def confirm_pending(self, pending_id: Optional[str] = None) -> Dict[str, Any]:
        ap = getattr(self, "agent_pending", None)
        if ap is not None:
            if pending_id is not None and ap.get("id") != pending_id:
                return {"success": False, "message": "Pending action changed or expired"}
            ap["approved"] = True
            try:
                ap["event"].set()
            except Exception:
                pass
            return {"success": True, "message": "Confirmed"}
        action = self.pending_action
        if not action:
            return {"success": False, "message": "No pending action"}
        if pending_id is not None and action.get("id") != pending_id:
            return {"success": False, "message": "Pending action changed or expired"}
        self.pending_action = None
        t = action.get("type")
        if t == "run_command":
            return self._run_command_now(action["command"])
        if t == "delete_file":
            return self._delete_file_now(action["path"])
        if t == "copy_file":
            return self._copy_file_now(action["src"], action["dst"])
        if t == "move_file":
            return self._move_file_now(action["src"], action["dst"])
        if t == "memory_prune":
            return self._apply_memory_prune(action.get("drop", []), action.get("summary", ""))
        return {"success": False, "message": "Unknown pending action"}

    def cancel_pending(self, pending_id: Optional[str] = None) -> Dict[str, Any]:
        ap = getattr(self, "agent_pending", None)
        if ap is not None:
            if pending_id is not None and ap.get("id") != pending_id:
                return {"success": False, "message": "Pending action changed or expired"}
            ap["approved"] = False
            try:
                ap["event"].set()
            except Exception:
                pass
            self.agent_pending = None
            return {"success": True, "message": "Cancelled"}
        action = self.pending_action
        if not action:
            return {"success": False, "message": "No pending action"}
        if pending_id is not None and action.get("id") != pending_id:
            return {"success": False, "message": "Pending action changed or expired"}
        self.pending_action = None
        return {"success": True, "message": "Cancelled"}

    def add_memory_fact(self, fact: str) -> Dict[str, Any]:
        fact = (fact or "").strip()
        if not fact:
            return {"success": False, "message": "Empty fact"}
        mem = self._load_memory()
        mem.setdefault("facts", []).append(fact)
        self._save_memory(mem)
        return {"success": True, "message": "Fact saved", "count": len(mem["facts"])}

    def list_memory_facts(self) -> Dict[str, Any]:
        mem = self._load_memory()
        return {"success": True, "facts": mem.get("facts", [])}

    def delete_memory_fact(self, index: int) -> Dict[str, Any]:
        mem = self._load_memory()
        facts = mem.get("facts", [])
        if not isinstance(index, int) or index < 1 or index > len(facts):
            return {"success": False, "message": "Bad index"}
        removed = facts.pop(index - 1)
        mem["facts"] = facts
        self._save_memory(mem)
        return {"success": True, "message": f"Removed: {removed}"}

    def add_chat_summary(self, summary: str) -> Dict[str, Any]:
        summary = (summary or "").strip()
        if not summary:
            return {"success": False, "message": "Empty summary"}
        mem = self._load_memory()
        mem.setdefault("summaries", []).append({"date": time.strftime("%Y-%m-%d %H:%M"), "text": summary})
        # keep last 20
        mem["summaries"] = mem["summaries"][-20:]
        self._save_memory(mem)
        return {"success": True, "message": "Summary saved"}

    def clear_memory(self) -> Dict[str, Any]:
        self._save_memory({"facts": [], "summaries": []})
        return {"success": True, "message": "Memory cleared"}

    def get_memory_text(self) -> str:
        mem = self._load_memory()
        parts = []
        facts = mem.get("facts", [])
        if facts:
            parts.append("Memory facts:")
            for f in facts:
                parts.append("- " + f)
        sums = mem.get("summaries", [])
        if sums:
            parts.append("Recent chat summaries:")
            for s in sums[-5:]:
                parts.append("- " + s.get("text", ""))
        return "\n".join(parts)

class CacheMixin:
    def _load_cache(self) -> Dict[str, Any]:
        try:
            if _cache_path().exists():
                data = json.loads(_cache_path().read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return {k: v for k, v in data.items() if isinstance(v, dict)}
        except Exception:
            pass
        return {}

    def _save_cache(self, data: Dict[str, Any]) -> None:
        try:
            _cache_path().parent.mkdir(parents=True, exist_ok=True)
            _cache_path().write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass

    @staticmethod
    def _cache_entry_time(entry: Dict[str, Any]) -> float:
        try:
            return float(entry.get("time", 0))
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _cache_entry_hits(entry: Dict[str, Any]) -> int:
        try:
            return max(0, int(entry.get("hits", 0)))
        except (TypeError, ValueError):
            return 0

    def _prune_cache(self, data: Dict[str, Any]) -> Dict[str, Any]:
        now = time.time()
        return {k: v for k, v in data.items() if now - self._cache_entry_time(v) <= CACHE_TTL}

    @staticmethod
    def _normalize_query(query: str) -> str:
        return " ".join((query or "").lower().split()).rstrip("?!. ")

    def _cache_key(self, query: str, mode: str) -> str:
        cfg = self._load_config()
        parts = [mode, self._normalize_query(query)]
        if cfg.get("always_on_skill"):
            parts.append(hashlib.sha1(self.get_always_on_text().encode("utf-8")).hexdigest())
        if cfg.get("memory_enabled"):
            # Facts only: chat summaries change after every run and would break every hit.
            parts.append(json.dumps(self._load_memory().get("facts", []), ensure_ascii=False))
        return hashlib.sha1("\n".join(parts).encode("utf-8")).hexdigest()

    def get_cached_answer(self, query: str, mode: str = "chat") -> Optional[Dict[str, Any]]:
        if mode != "chat":
            return None
        data = self._prune_cache(self._load_cache())
        key = self._cache_key(query, mode)
        entry = data.get(key)
        if not isinstance(entry, dict):
            return None
        entry["hits"] = self._cache_entry_hits(entry) + 1
        data[key] = entry
        self._save_cache(data)
        return entry

    def save_cached_answer(self, query: str, answer: str, mode: str = "chat") -> None:
        answer = (answer or "").strip()
        if mode != "chat" or not answer:
            return
        data = self._prune_cache(self._load_cache())
        key = self._cache_key(query, mode)
        hits = self._cache_entry_hits(data.get(key, {}))
        data[key] = {"query": query, "answer": answer, "time": time.time(), "hits": hits}
        if len(data) > CACHE_MAX:
            old = sorted(data.items(), key=lambda kv: self._cache_entry_time(kv[1]))[: len(data) - CACHE_MAX]
            for k, _ in old:
                data.pop(k, None)
        self._save_cache(data)

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        return max(1, (len(text) + 3) // 4)

    def list_cache(self) -> Dict[str, Any]:
        data = self._prune_cache(self._load_cache())
        items = sorted(data.values(), key=self._cache_entry_time, reverse=True)
        if not items:
            return {"success": True, "output": "Cache is empty.", "count": 0, "tokens_saved": 0}
        lines = [f"Cache: {len(items)} answers"]
        total = 0
        for i, e in enumerate(items, 1):
            when = time.strftime("%Y-%m-%d %H:%M", time.localtime(self._cache_entry_time(e)))
            hits = self._cache_entry_hits(e)
            per_hit = self._estimate_tokens(str(e.get("query", "")) + str(e.get("answer", "")))
            saved = per_hit * hits
            total += saved
            lines.append(f"{i}. {when} (hits {hits}, ~{saved} tokens saved) {str(e.get('query', ''))[:60]}")
        lines.append(f"Total saved: ~{total} tokens (question + answer only, estimate)")
        return {"success": True, "output": "\n".join(lines), "count": len(items), "tokens_saved": total}

    def clear_cache(self) -> Dict[str, Any]:
        self._save_cache({})
        return {"success": True, "message": "Cache cleared"}

class LocalMixin:
    def get_local_models(self) -> List[str]:
        try:
            with urllib.request.urlopen(OLLAMA_URL + "/api/tags", timeout=2) as resp:
                data = json.load(resp)
            return [str(m.get("name")) for m in data.get("models", []) if isinstance(m, dict) and m.get("name")]
        except Exception:
            return []

    def _local_enabled(self) -> bool:
        return bool(self._load_config().get("local_tasks", True))

    @staticmethod
    def _resolve_local_model(wanted: str, models: List[str]) -> str:
        if not wanted:
            return ""
        if wanted in models:
            return wanted
        for m in models:
            if m.split(":")[0] == wanted:
                return m
        return ""

    @staticmethod
    def _chat_capable_model(name: str) -> bool:
        low = name.lower()
        return not any(k in low for k in ("embed", "bge", "bert"))

    def _local_model_name(self) -> str:
        models = self.get_local_models()
        if not models:
            return ""
        wanted = str(self._load_config().get("local_model") or "").strip()
        found = self._resolve_local_model(wanted, models)
        if found:
            return found
        for m in models:
            low = m.lower()
            if self._chat_capable_model(m) and "vl" not in low and "vision" not in low:
                return m
        for m in models:
            if self._chat_capable_model(m):
                return m
        return ""
    def _local_status_line(self) -> str:
        if not self._local_enabled():
            return "Local model: off (disabled)"
        pending = getattr(self, "_local_down_until", 0.0) - time.monotonic()
        if pending > 0:
            return f"Local model: off (last call failed, retry in {int(pending) + 1}s)"
        name = self._local_model_name()
        if not name:
            if not self._check_url(OLLAMA_URL + "/api/tags"):
                return "Local model: off (Ollama not running)"
            return "Local model: off (no model installed)"
        return f"Local model: {name}"

    def _local_chat(self, messages: List[Dict[str, str]], max_tokens: int = 500, temperature: float = 0.2) -> Optional[str]:
        self._last_local_model = ""
        if not self._local_enabled():
            return None
        if time.monotonic() < getattr(self, "_local_down_until", 0.0):
            return None
        model = self._local_model_name()
        if not model:
            return None
        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        req = urllib.request.Request(
            OLLAMA_URL + "/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=LOCAL_TIMEOUT) as resp:
                j = json.load(resp)
            text = str(j.get("message", {}).get("content", "")).strip()
        except Exception:
            # Do not wait for a dead or busy Ollama on every small job.
            self._local_down_until = time.monotonic() + LOCAL_RETRY_AFTER
            return None
        self._local_down_until = 0.0
        self._last_local_model = model
        return text or None

    def local_task(self, kind: str, text: str) -> Dict[str, Any]:
        text = (text or "").strip()
        if not text:
            return {"success": False, "message": "Empty text"}
        if kind == "rewrite":
            rule = "Rewrite the text in short, clear sentences. Keep the meaning. Return only the new text."
            tokens = 500
        else:
            rule = "Summarize the text in three short sentences or less. Return only the summary."
            tokens = 300
        cut = len(text) > 6000
        messages = [
            {"role": "system", "content": "You are a helper for short writing jobs. " + rule},
            {"role": "user", "content": text[:6000]},
        ]
        out = self._local_chat(messages, max_tokens=tokens, temperature=0.2)
        if out:
            tag = "[local model: " + (getattr(self, "_last_local_model", "") or "unknown") + "]"
        else:
            out = self._ask_pool(messages, max_tokens=tokens, temperature=0.2)
            tag = "[free pool]" if out else ""
        if not out:
            return {"success": False, "message": "No model answered. Start Ollama or the proxy."}
        note = "\n\n[text cut to 6000 characters]" if cut else ""
        return {"success": True, "output": out + note + "\n\n" + tag, "message": out, "local": tag.startswith("[local")}

    def set_local_tasks(self, enabled: bool) -> Dict[str, Any]:
        cfg = self._load_config()
        cfg["local_tasks"] = bool(enabled)
        self._save_config(cfg)
        return {"success": True, "enabled": bool(enabled)}

    def set_local_model(self, name: str) -> Dict[str, Any]:
        models = self.get_local_models()
        if not models:
            return {"success": False, "message": "Ollama is not reachable. Start Ollama first."}
        found = self._resolve_local_model(name, models)
        if not found:
            return {"success": False, "message": "Model not found. Available: " + ", ".join(models)}
        if not self._chat_capable_model(found):
            return {"success": False, "message": f"{found} is not a chat model. Use a chat model."}
        cfg = self._load_config()
        cfg["local_model"] = found
        cfg["local_tasks"] = True
        self._save_config(cfg)
        return {"success": True, "message": f"Local model set to {found}"}

class MemoryReviewMixin:
    def _memory_review_prompt(self, facts: List[str]) -> str:
        lines = [
            "You check a memory list for a desktop assistant.",
            "Remove a fact only when it is false, outdated, duplicated, or useless.",
            "Keep every fact that is true and useful.",
            "Do not add new facts.",
            'Return only JSON: {"drop": [{"fact": "<exact fact text>", "reason": "<short reason>"}], "summary": "<one short paragraph of the true facts>"}',
            "Facts:",
        ]
        lines += [f"- {f}" for f in facts]
        return "\n".join(lines)

    def _ask_pool(self, messages: List[Dict[str, str]], max_tokens: int = 700, temperature: float = 0.0) -> Optional[str]:
        payload = {
            "model": self._load_config().get("agent_model", "auto"),
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        req = urllib.request.Request(
            PROXY_URL + "/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                j = json.load(resp)
            return str(j["choices"][0]["message"].get("content", "")).strip() or None
        except Exception:
            return None

    def _parse_memory_review(self, text: Optional[str]) -> Optional[Dict[str, Any]]:
        if not text:
            return None
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            return None
        try:
            obj = json.loads(text[start:end + 1])
        except Exception:
            return None
        if not isinstance(obj, dict):
            return None
        raw_drop = obj.get("drop")
        drop = []
        if isinstance(raw_drop, list):
            for d in raw_drop:
                if isinstance(d, dict) and str(d.get("fact", "")).strip():
                    drop.append({"fact": str(d["fact"]).strip(), "reason": str(d.get("reason", "")).strip()})
        summary = obj.get("summary")
        summary = summary.strip() if isinstance(summary, str) else ""
        return {"drop": drop, "summary": summary}

    def _ask_memory_review(self, facts: List[str]) -> Optional[Dict[str, Any]]:
        messages = [
            {"role": "system", "content": "You return only JSON. No text before or after the JSON."},
            {"role": "user", "content": self._memory_review_prompt(facts)},
        ]
        # Try the local model first to save free-tier quota. Then use the pool.
        for source in ("local", "pool"):
            if source == "local":
                text = self._local_chat(messages, max_tokens=700, temperature=0.0)
                label = "local model: " + (getattr(self, "_last_local_model", "") or "unknown")
            else:
                text = self._ask_pool(messages, max_tokens=700, temperature=0.0)
                label = "free pool"
            plan = self._parse_memory_review(text)
            if plan is not None:
                plan["source"] = label
                return plan
        return None

    def _local_memory_cleanup(self, facts: List[str]) -> List[Dict[str, str]]:
        seen = set()
        drop = []
        for f in facts:
            key = " ".join(f.lower().split())
            if len(key) < 3:
                drop.append({"fact": f, "reason": "Too short"})
            elif key in seen:
                drop.append({"fact": f, "reason": "Duplicate"})
            else:
                seen.add(key)
        return drop

    def review_memory(self) -> Dict[str, Any]:
        mem = self._load_memory()
        facts = [str(f) for f in mem.get("facts", [])]
        if not facts:
            return {"success": False, "message": "Memory has no facts. Nothing to check."}
        plan = self._ask_memory_review(facts)
        source = "model"
        if plan is None:
            plan = {"drop": self._local_memory_cleanup(facts), "summary": ""}
            source = "local rules (model not reachable)"
        else:
            source = str(plan.get("source") or "model")
        known = {" ".join(f.lower().split()) for f in facts}
        drop = []
        ignored = 0
        for d in plan.get("drop", []):
            fact = str(d.get("fact", "")).strip()
            if fact and " ".join(fact.lower().split()) in known:
                drop.append({"fact": fact, "reason": str(d.get("reason", "")).strip() or "Not useful"})
            elif fact:
                ignored += 1
        summary = plan.get("summary", "")
        if not drop and not summary:
            msg = f"Memory is clean. {len(facts)} facts kept. Checked with {source}."
            if ignored:
                msg += f" Ignored {ignored} suggestion(s) that did not match a stored fact."
            return {"success": True, "message": msg}
        lines = [f"Memory check ({source}): {len(facts)} facts, {len(drop)} to remove."]
        for d in drop:
            lines.append(f"- remove: {d['fact']} ({d['reason']})")
        if summary:
            lines.append("New summary: " + summary)
        if ignored:
            lines.append(f"Ignored {ignored} suggestion(s) that did not match a stored fact.")
        lines.append("Send 'lanjut' to apply, or 'batal' to keep memory as it is.")
        pending_id = f"p{time.time()}"
        self.pending_action = {"type": "memory_prune", "drop": drop, "summary": summary, "id": pending_id}
        return {"success": True, "needs_confirmation": True, "message": "\n".join(lines), "pending_id": pending_id}

    def _apply_memory_prune(self, drop: List[Dict[str, str]], summary: str) -> Dict[str, Any]:
        mem = self._load_memory()
        facts = [str(f) for f in mem.get("facts", [])]
        kept = list(facts)
        for d in drop:
            key = " ".join(str(d.get("fact", "")).lower().split())
            for i, f in enumerate(kept):
                if " ".join(f.lower().split()) == key:
                    kept.pop(i)
                    break
        removed = len(facts) - len(kept)
        mem["facts"] = kept
        self._save_memory(mem)
        msg = f"Memory cleaned: {removed} removed, {len(kept)} kept."
        if summary:
            self.add_chat_summary(summary)
            msg += " Summary saved."
        return {"success": True, "message": msg}

class OutputMixin:
    def save_session(self, content: str) -> Dict[str, Any]:
        try:
            file_path = ""
            if main_window is not None:
                try:
                    result = main_window.create_file_dialog(
                        webview.FileDialog.SAVE,
                        save_filename=f"session-{int(time.time())}.md",
                        file_types=("Markdown (*.md)", "Text (*.txt)", "All (*.*)"),
                    )
                    if result:
                        file_path = result[0] if isinstance(result, (list, tuple)) else result
                except Exception:
                    file_path = ""
            if not file_path:
                import tkinter as tk
                from tkinter import filedialog
                root = tk.Tk()
                root.withdraw()
                file_path = filedialog.asksaveasfilename(
                    defaultextension=".md",
                    filetypes=[("Markdown", "*.md"), ("Text", "*.txt"), ("All", "*.*")],
                    initialfile=f"session-{int(time.time())}.md",
                )
                root.destroy()
            if file_path:
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(content)
                return {"success": True, "path": file_path}
            return {"success": False, "message": "Cancelled"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def open_output_folder(self) -> Dict[str, Any]:
        try:
            output_dir = Path(__file__).resolve().parent / "outputs"
            output_dir.mkdir(exist_ok=True)
            if os.name == "posix" and os.uname().sysname == "Darwin":
                subprocess.run(["open", str(output_dir)])
            elif os.name == "nt":
                os.startfile(str(output_dir))
            else:
                subprocess.run(["xdg-open", str(output_dir)])
            return {"success": True}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def _outputs_dir(self) -> Path:
        d = Path(__file__).resolve().parent / "outputs"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def save_artifact(self, name: str, content: str) -> Dict[str, Any]:
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", (name or "").strip()).strip("._")
        if not safe:
            return {"success": False, "message": "Empty artifact name"}
        if not safe.lower().endswith((".md", ".txt", ".html", ".json", ".csv")):
            safe = safe + ".md"
        path = self._outputs_dir() / safe
        try:
            before = path.read_text(encoding="utf-8", errors="replace") if path.exists() and path.is_file() else None
            path.write_text(content or "", encoding="utf-8")
            self._record_file_change("save_artifact", str(path), before, content or "")
            return {"success": True, "path": str(path), "message": "Saved"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def list_artifacts(self) -> Dict[str, Any]:
        try:
            files = sorted(self._outputs_dir().iterdir(), key=lambda p: p.name.lower())
            items = [p.name for p in files if p.is_file()]
            return {"success": True, "items": items, "output": "\n".join(items)}
        except Exception as e:
            return {"success": False, "message": str(e), "items": [], "output": ""}

    def _open_browser_page(self, url: str):
        """Open a page with Playwright. Returns (pw, browser, page, response, error)."""
        try:
            from playwright.sync_api import sync_playwright
        except Exception as e:
            return None, None, None, None, f"Playwright not available: {e}"
        pw = None
        browser = None
        page = None
        try:
            pw = sync_playwright().start()
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page()
            resp = page.goto(url, timeout=30000, wait_until="domcontentloaded")
            return pw, browser, page, resp, None
        except Exception as e:
            for obj in (page, browser):
                try:
                    if obj is not None:
                        obj.close()
                except Exception:
                    pass
            try:
                if pw is not None:
                    pw.stop()
            except Exception:
                pass
            return None, None, None, None, str(e)

    def _safe_screenshot_path(self, path: str) -> str:
        if not path or not str(path).strip():
            return str(self._outputs_dir() / f"screenshot-{int(time.time())}.png")
        name = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(path).name).strip("._")
        if not name:
            name = f"screenshot-{int(time.time())}.png"
        if not name.lower().endswith(".png"):
            name = name + ".png"
        return str(self._outputs_dir() / name)

    def browser_screenshot(self, url: str, path: str = "") -> Dict[str, Any]:
        url = (url or "").strip()
        if not url:
            return {"success": False, "message": "Empty URL"}
        if not url.lower().startswith(("http://", "https://", "data:")):
            return {"success": False, "message": "Only http/https/data URLs are allowed"}
        out = self._safe_screenshot_path(path)
        try:
            Path(out).parent.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        pw, browser, page, resp, err = self._open_browser_page(url)
        if err:
            return {"success": False, "message": err}
        try:
            page.screenshot(path=out, full_page=True)
            status = getattr(resp, "status", None)
            return {"success": True, "path": out, "status": status, "message": "Screenshot saved"}
        except Exception as e:
            return {"success": False, "message": str(e)}
        finally:
            for obj in (page, browser):
                try:
                    if obj is not None:
                        obj.close()
                except Exception:
                    pass
            try:
                if pw is not None:
                    pw.stop()
            except Exception:
                pass

    def browser_check(self, url: str) -> Dict[str, Any]:
        url = (url or "").strip()
        if not url:
            return {"success": False, "message": "Empty URL"}
        pw, browser, page, resp, err = self._open_browser_page(url)
        if err:
            return {"success": False, "message": err}
        try:
            title = page.title()
            try:
                text = page.inner_text("body")[:4000]
            except Exception:
                text = ""
            status = getattr(resp, "status", None)
            final_url = page.url
            return {"success": True, "title": title, "text": text, "status": status, "url": final_url}
        except Exception as e:
            return {"success": False, "message": str(e)}
        finally:
            for obj in (page, browser):
                try:
                    if obj is not None:
                        obj.close()
                except Exception:
                    pass
            try:
                if pw is not None:
                    pw.stop()
            except Exception:
                pass

    def _browser_session_open(self, url: str):
        global _BROWSER_SESSION
        self.browser_close()
        try:
            from playwright.sync_api import sync_playwright
        except Exception as e:
            return None, str(e)
        try:
            pw = sync_playwright().start()
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page()
            resp = page.goto(url, timeout=30000, wait_until="domcontentloaded")
            _BROWSER_SESSION = {"pw": pw, "browser": browser, "page": page, "url": page.url, "status": getattr(resp, "status", None)}
            return page, None
        except Exception as e:
            return None, str(e)

    def browser_open(self, url: str) -> Dict[str, Any]:
        if not shared_tools.url_allowed(url):
            return {"success": False, "message": "Only http/https/data URLs are allowed"}
        res = shared_tools.browser_open(_BROWSER_SESSION, url)
        # ensure global session reference? store on self? We'll keep using module global via self attribute
        return shared_tools.to_pywebview(res)

    def browser_click(self, selector: str = "") -> Dict[str, Any]:
        return shared_tools.to_pywebview(shared_tools.browser_click(_BROWSER_SESSION, selector))

    def browser_fill(self, selector: str = "", text: str = "") -> Dict[str, Any]:
        return shared_tools.to_pywebview(shared_tools.browser_fill(_BROWSER_SESSION, selector, text))

    def browser_press(self, key: str = "") -> Dict[str, Any]:
        return shared_tools.to_pywebview(shared_tools.browser_press(_BROWSER_SESSION, key))

    def browser_text(self) -> Dict[str, Any]:
        return shared_tools.to_pywebview(shared_tools.browser_text(_BROWSER_SESSION))

    def browser_screenshot_session(self, path: str = "") -> Dict[str, Any]:
        out = self._safe_screenshot_path(path)
        return shared_tools.to_pywebview(shared_tools.browser_screenshot_session(_BROWSER_SESSION, out, str(self._outputs_dir())))

    def browser_close(self) -> Dict[str, Any]:
        return shared_tools.to_pywebview(shared_tools.close_browser(_BROWSER_SESSION))



    def build_project(self, name: str) -> Dict[str, Any]:
        try:
            safe = re.sub(r"[^A-Za-z0-9._-]+", "_", (name or "").strip()).strip("._")
            if not safe:
                return {"success": False, "message": "Empty project name"}
            project_dir = Path(__file__).resolve().parent / "outputs" / safe
            project_dir.mkdir(parents=True, exist_ok=True)
            files = {
                "main.py": (
                    f'"""{safe} - generated by AI Agent Kolaborasi."""\n\n\n'
                    f'def main():\n    print("Hello from {safe}")\n\n\n'
                    f'if __name__ == "__main__":\n    main()\n'
                ),
                "README.md": (
                    f"# {safe}\n\nGenerated by AI Agent Kolaborasi.\n\nRun:\n\n    python3 main.py\n"
                ),
                "requirements.txt": "",
            }
            for filename, content in files.items():
                (project_dir / filename).write_text(content, encoding="utf-8")
            return {"success": True, "path": str(project_dir), "message": f"Project created: {project_dir}"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def _run_main(self, *args: str) -> Dict[str, Any]:
        try:
            result = subprocess.run(
                [sys.executable, "main.py", *args],
                cwd=str(STANDALONE_DIR),
                capture_output=True,
                text=True,
                timeout=30,
                env={**self._safe_env(), "PYTHONPATH": str(STANDALONE_DIR / "src"), "PYTHONUNBUFFERED": "1"},
            )
            return {"success": result.returncode == 0, "output": result.stdout or result.stderr}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def get_skills(self) -> Dict[str, Any]:
        return self._run_main("--skills")

    def scan_models(self) -> Dict[str, Any]:
        return self._run_main("--scan")

class _MCPClient:
    """Minimal stdio MCP client (JSON-RPC 2.0)."""

    def __init__(self, spec: Dict[str, Any]):
        self.spec = spec or {}
        self.proc: Optional[subprocess.Popen] = None
        self.queue: "queue.Queue" = queue.Queue()
        self.reader: Optional[threading.Thread] = None
        self.next_id = 0
        self.initialized = False

    def _command(self) -> List[str]:
        command = str(self.spec.get("command", "")).strip()
        args = [str(item) for item in (self.spec.get("args") or [])]
        return [part for part in [command, *args] if part]

    def start(self, timeout: float = 10.0) -> Dict[str, Any]:
        if self.initialized and self.proc is not None and self.proc.poll() is None:
            return {"success": True}
        self.stop()
        command = self._command()
        if not command:
            return {"success": False, "error": "Missing command"}
        env = os.environ.copy()
        env.update({str(k): str(v) for k, v in (self.spec.get("env") or {}).items()})
        try:
            self.proc = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                bufsize=1,
                env=env,
            )
        except OSError as exc:
            self.proc = None
            return {"success": False, "error": str(exc)}
        self.queue = queue.Queue()
        self.reader = threading.Thread(target=self._read_output, daemon=True)
        self.reader.start()
        try:
            response = self._request(
                "initialize",
                {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "ai-agent-kolaborasi", "version": "1.0"},
                },
                timeout,
            )
        except (TimeoutError, OSError, RuntimeError) as exc:
            self.stop()
            return {"success": False, "error": f"initialize failed: {exc}"}
        if "error" in response:
            self.stop()
            return {"success": False, "error": str(response["error"])}
        self._write({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})
        self.initialized = True
        return {"success": True}

    def _read_output(self) -> None:
        proc = self.proc
        if proc is None or proc.stdout is None:
            self.queue.put(None)
            return
        for line in proc.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                self.queue.put(json.loads(line))
            except json.JSONDecodeError:
                self.queue.put({"_raw": line})
        self.queue.put(None)

    def _write(self, message: Dict[str, Any]) -> None:
        if self.proc is None or self.proc.stdin is None:
            raise RuntimeError("not connected")
        self.proc.stdin.write(json.dumps(message) + "\n")
        self.proc.stdin.flush()

    def _request(self, method: str, params: Any, timeout: float) -> Dict[str, Any]:
        self.next_id += 1
        request_id = self.next_id
        self._write({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params or {}})
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(method)
            try:
                message = self.queue.get(timeout=remaining)
            except queue.Empty:
                continue
            if message is None:
                raise ConnectionError("server closed")
            if isinstance(message, dict) and message.get("id") == request_id:
                return message

    def list_tools(self, timeout: float = 10.0) -> Dict[str, Any]:
        status = self.start()
        if not status["success"]:
            return status
        try:
            response = self._request("tools/list", {}, timeout)
        except (TimeoutError, ConnectionError, RuntimeError) as exc:
            return {"success": False, "error": str(exc)}
        if "error" in response:
            return {"success": False, "error": str(response["error"])}
        tools = (response.get("result") or {}).get("tools") or []
        return {"success": True, "tools": tools}

    def call_tool(self, name: str, arguments: Any = None, timeout: float = 30.0) -> Dict[str, Any]:
        status = self.start()
        if not status["success"]:
            return status
        args = arguments if isinstance(arguments, dict) else {}
        try:
            response = self._request("tools/call", {"name": name, "arguments": args}, timeout)
        except (TimeoutError, ConnectionError, RuntimeError) as exc:
            return {"success": False, "error": str(exc)}
        if "error" in response:
            return {"success": False, "error": str(response["error"])}
        result = response.get("result")
        text_parts = []
        for item in (result or {}).get("content") or []:
            if isinstance(item, dict) and item.get("type") == "text":
                text_parts.append(str(item.get("text", "")))
        return {
            "success": True,
            "result": result,
            "content": (result or {}).get("content"),
            "text": "\n".join(text_parts),
        }

    def is_healthy(self) -> bool:
        return bool(self.initialized and self.proc is not None and self.proc.poll() is None)

    def health(self, reconnect: bool = False, timeout: float = 10.0) -> Dict[str, Any]:
        if self.is_healthy():
            return {"success": True, "healthy": True, "connected": True}
        if reconnect:
            status = self.start(timeout=timeout)
            return {"success": bool(status.get("success")), "healthy": bool(status.get("success")), "connected": bool(status.get("success")), "reconnected": True, "error": status.get("error")}
        return {"success": False, "healthy": False, "connected": False, "error": "not connected"}

    def reconnect(self, timeout: float = 10.0) -> Dict[str, Any]:
        self.stop()
        return self.start(timeout=timeout)

    def ensure_connected(self, timeout: float = 10.0) -> Dict[str, Any]:
        if self.is_healthy():
            return {"success": True}
        return self.start(timeout=timeout)

    def stop(self) -> None:
        self.initialized = False
        proc = self.proc
        self.proc = None
        if proc is not None:
            try:
                proc.terminate()
                proc.wait(timeout=3)
            except Exception:
                proc.kill()

def _json_type_name(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return "unknown"


def _validate_json_schema(value: Any, schema: Any, path: str = "$") -> List[str]:
    errors: List[str] = []
    if not isinstance(schema, dict):
        return errors
    expected = schema.get("type")
    if isinstance(expected, str):
        actual = _json_type_name(value)
        if expected == "number" and actual in ("integer", "number"):
            pass
        elif expected == "integer" and actual == "integer":
            pass
        elif expected != actual:
            errors.append(f"{path}: expected {expected}, got {actual}")
    if "enum" in schema and value not in schema.get("enum", []):
        errors.append(f"{path}: value not in enum")
    if "const" in schema and value != schema.get("const"):
        errors.append(f"{path}: value must equal const")
    if isinstance(value, str):
        if "minLength" in schema and len(value) < int(schema["minLength"]):
            errors.append(f"{path}: string too short")
        if "maxLength" in schema and len(value) > int(schema["maxLength"]):
            errors.append(f"{path}: string too long")
        if "pattern" in schema:
            try:
                if re.search(str(schema["pattern"]), value) is None:
                    errors.append(f"{path}: string does not match pattern")
            except re.error:
                pass
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: value below minimum")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: value above maximum")
        if "exclusiveMinimum" in schema and value <= schema["exclusiveMinimum"]:
            errors.append(f"{path}: value not above exclusiveMinimum")
        if "exclusiveMaximum" in schema and value >= schema["exclusiveMaximum"]:
            errors.append(f"{path}: value not below exclusiveMaximum")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < int(schema["minItems"]):
            errors.append(f"{path}: too few items")
        if "maxItems" in schema and len(value) > int(schema["maxItems"]):
            errors.append(f"{path}: too many items")
        items = schema.get("items")
        if isinstance(items, dict):
            for index, item in enumerate(value):
                errors.extend(_validate_json_schema(item, items, f"{path}[{index}]"))
        elif isinstance(items, list):
            for index, item_schema in enumerate(items):
                if index < len(value):
                    errors.extend(_validate_json_schema(value[index], item_schema, f"{path}[{index}]"))
    if isinstance(value, dict):
        for required in schema.get("required", []) or []:
            if required not in value:
                errors.append(f"{path}: missing required field {required}")
        properties = schema.get("properties", {})
        if isinstance(properties, dict):
            for key, subschema in properties.items():
                if key in value:
                    errors.extend(_validate_json_schema(value[key], subschema, f"{path}.{key}"))
        additional = schema.get("additionalProperties", True)
        if additional is False:
            for key in value:
                if not (isinstance(properties, dict) and key in properties):
                    errors.append(f"{path}: additional property {key} not allowed")
        elif isinstance(additional, dict):
            for key in value:
                if not (isinstance(properties, dict) and key in properties):
                    errors.extend(_validate_json_schema(value[key], additional, f"{path}.{key}"))
    if "oneOf" in schema and isinstance(schema["oneOf"], list):
        matches = [not _validate_json_schema(value, item, path) for item in schema["oneOf"]]
        if sum(1 for match in matches if match) != 1:
            errors.append(f"{path}: value must match exactly one of oneOf")
    if "anyOf" in schema and isinstance(schema["anyOf"], list):
        matches = [not _validate_json_schema(value, item, path) for item in schema["anyOf"]]
        if not any(matches):
            errors.append(f"{path}: value must match at least one of anyOf")
    if "allOf" in schema and isinstance(schema["allOf"], list):
        for item in schema["allOf"]:
            errors.extend(_validate_json_schema(value, item, path))
    return errors


class IntegrationMixin:
    def _integrations(self) -> List[Dict[str, Any]]:
        cfg = self._load_config()
        raw = cfg.get("integrations")
        if raw is None:
            raw = cfg.get("mcp_servers")
        if not isinstance(raw, list):
            return []
        return [dict(item) for item in raw if isinstance(item, dict)]

    def _save_integrations(self, items: List[Dict[str, Any]]) -> None:
        cfg = self._load_config()
        cfg["integrations"] = items
        self._save_config(cfg)

    def _find_integration(self, name: str) -> Optional[Dict[str, Any]]:
        wanted = str(name or "").strip()
        for item in self._integrations():
            if str(item.get("name", "")).strip() == wanted:
                return item
        return None

    def list_integrations(self) -> Dict[str, Any]:
        items = self._integrations()
        return {"success": True, "items": items, "integrations": items, "count": len(items)}

    def get_integration(self, name: str = "") -> Dict[str, Any]:
        item = self._find_integration(name)
        if item is None:
            return {"success": False, "error": "Not found"}
        return {"success": True, "integration": item, "item": item}

    def add_integration(self, name: str = "", command: str = "", args: Any = None, env: Any = None, enabled: bool = True, **kwargs) -> Dict[str, Any]:
        name = str(name or kwargs.get("name") or "").strip()
        command = str(command or kwargs.get("cmd") or kwargs.get("command") or "").strip()
        if args is None:
            args = kwargs.get("args", kwargs.get("arguments", kwargs.get("argv", [])))
        if isinstance(args, str):
            args = args.split()
        elif not isinstance(args, list):
            args = []
        if not isinstance(env, dict):
            env = kwargs.get("env") if isinstance(kwargs.get("env"), dict) else {}
        enabled = kwargs.get("enabled", enabled)
        if not name:
            return {"success": False, "error": "Missing name"}
        if not command:
            return {"success": False, "error": "Missing command"}
        items = self._integrations()
        for item in items:
            if str(item.get("name", "")).strip() == name:
                item.update({"name": name, "command": command, "args": args, "env": env, "enabled": bool(enabled)})
                self._save_integrations(items)
                return {"success": True, "integration": item, "updated": True}
        new_item = {"name": name, "command": command, "args": args, "env": env, "enabled": bool(enabled)}
        items.append(new_item)
        self._save_integrations(items)
        return {"success": True, "integration": new_item, "added": True}

    def remove_integration(self, name: str = "") -> Dict[str, Any]:
        name = str(name or "").strip()
        items = self._integrations()
        kept = [item for item in items if str(item.get("name", "")).strip() != name]
        if len(kept) == len(items):
            return {"success": False, "error": "Not found"}
        self._save_integrations(kept)
        client = self._mcp_clients.pop(name, None)
        if client is not None:
            client.stop()
        return {"success": True, "removed": name}

    def enable_integration(self, name: str, enabled: bool = True) -> Dict[str, Any]:
        item = self._find_integration(name)
        if item is None:
            return {"success": False, "error": "Not found"}
        items = self._integrations()
        for current in items:
            if str(current.get("name", "")).strip() == str(name).strip():
                current["enabled"] = bool(enabled)
        self._save_integrations(items)
        return {"success": True, "enabled": bool(enabled)}

    def disable_integration(self, name: str) -> Dict[str, Any]:
        return self.enable_integration(name, False)

    def _client_for(self, name: str) -> Optional[_MCPClient]:
        client = self._mcp_clients.get(name)
        if client is not None:
            return client
        item = self._find_integration(name)
        if item is None:
            return None
        client = _MCPClient(item)
        self._mcp_clients[name] = client
        return client

    def connect_integration(self, name: str = "", **kwargs) -> Dict[str, Any]:
        name = str(name or kwargs.get("name") or kwargs.get("server") or kwargs.get("integration") or "").strip()
        if not name:
            return {"success": False, "error": "Missing name"}
        item = self._find_integration(name)
        if item is None and kwargs.get("command"):
            self.add_integration(name, command=kwargs.get("command"), args=kwargs.get("args"), env=kwargs.get("env"), enabled=kwargs.get("enabled", True))
            item = self._find_integration(name)
        if item is None:
            return {"success": False, "error": "Not found"}
        client = self._client_for(name)
        if client is None:
            return {"success": False, "error": "Not found"}
        client.spec = item
        status = client.start()
        if not status["success"]:
            return status
        tools = client.list_tools()
        return {"success": True, "name": name, "connected": True, "tools": tools.get("tools", [])}

    def disconnect_integration(self, name: str) -> Dict[str, Any]:
        client = self._mcp_clients.pop(str(name or "").strip(), None)
        if client is not None:
            client.stop()
        return {"success": True, "disconnected": str(name or "").strip()}

    def health_check(self, name: str = "", **kwargs) -> Dict[str, Any]:
        name = str(name or kwargs.get("name") or kwargs.get("server") or kwargs.get("integration") or "").strip()
        if name:
            item = self._find_integration(name)
            if item is None:
                return {"success": False, "error": "Not found"}
            client = self._client_for(name)
            if client is None:
                return {"success": False, "error": "Not found"}
            client.spec = item
            result = client.health(reconnect=False)
            return {"success": bool(result.get("success")), "name": name, "healthy": bool(result.get("healthy")), "connected": bool(result.get("connected")), "error": result.get("error")}
        health: Dict[str, Any] = {}
        for item in self._integrations():
            current = str(item.get("name", "")).strip()
            client = self._client_for(current)
            if client is None:
                health[current] = False
                continue
            client.spec = item
            result = client.health(reconnect=False)
            health[current] = bool(result.get("healthy"))
        return {"success": True, "health": health}

    def reconnect_integration(self, name: str = "", timeout: float = 10.0, **kwargs) -> Dict[str, Any]:
        name = str(name or kwargs.get("name") or kwargs.get("server") or kwargs.get("integration") or "").strip()
        if not name:
            return {"success": False, "error": "Missing name"}
        item = self._find_integration(name)
        if item is None:
            return {"success": False, "error": "Not found"}
        client = self._client_for(name)
        if client is None:
            return {"success": False, "error": "Not found"}
        client.spec = item
        status = client.reconnect(timeout=timeout)
        if not status.get("success"):
            return status
        tools = client.list_tools()
        return {"success": True, "name": name, "reconnected": True, "connected": True, "tools": tools.get("tools", []) if tools.get("success", True) else []}

    def _tool_schema(self, server: str, tool: str) -> Optional[Dict[str, Any]]:
        item = self._find_integration(server)
        if item is None:
            return None
        client = self._client_for(server)
        if client is None:
            return None
        client.spec = item
        status = client.start()
        if not status.get("success"):
            return None
        tools = client.list_tools()
        if not tools.get("success", True):
            return None
        for entry in tools.get("tools", []) or []:
            if str(entry.get("name", "")).strip() == str(tool).strip():
                schema = entry.get("inputSchema")
                if schema is None:
                    schema = entry.get("input_schema")
                return schema if isinstance(schema, dict) else None
        return None

    def validate_tool_arguments(self, server: str = "", tool: str = "", args: Any = None, name: str = "", **kwargs) -> Dict[str, Any]:
        server = str(server or name or kwargs.get("server") or kwargs.get("integration") or "").strip()
        tool = str(tool or kwargs.get("tool") or kwargs.get("tool_name") or "").strip()
        if not tool and isinstance(name, str) and name.strip() and name.strip() != server:
            tool = name.strip()
        arguments = args if args is not None else kwargs.get("arguments", kwargs.get("args", {}))
        if not isinstance(arguments, dict):
            arguments = {}
        if not server:
            return {"success": False, "error": "Missing server"}
        if not tool:
            return {"success": False, "error": "Missing tool"}
        item = self._find_integration(server)
        if item is None:
            return {"success": False, "error": "Not found"}
        schema = self._tool_schema(server, tool)
        if not isinstance(schema, dict):
            return {"success": True, "valid": True, "server": server, "tool": tool}
        errors = _validate_json_schema(arguments, schema)
        if errors:
            return {"success": False, "valid": False, "server": server, "tool": tool, "errors": errors, "error": "; ".join(errors)}
        return {"success": True, "valid": True, "server": server, "tool": tool}

    def mcp_list_tools(self, server: str = "", name: str = "", **kwargs) -> Dict[str, Any]:
        server = str(server or name or kwargs.get("server") or kwargs.get("integration") or "").strip()
        if not server:
            result: Dict[str, Any] = {}
            for item in self._integrations():
                if not item.get("enabled", True):
                    continue
                name = str(item.get("name", "")).strip()
                client = self._client_for(name)
                if client is None:
                    continue
                client.spec = item
                status = client.start()
                if status["success"]:
                    tools = client.list_tools()
                    result[name] = tools.get("tools", []) if tools.get("success", True) else []
            return {"success": True, "tools": result}
        if server.lower() == "freebuff" and not getattr(self, "_freebuff_session_ready", False):
            self.ensure_freebuff_session()
        item = self._find_integration(server)
        if item is None:
            return {"success": False, "error": "Not found"}
        client = self._client_for(server)
        if client is None:
            return {"success": False, "error": "Not found"}
        client.spec = item
        status = client.start()
        if not status["success"]:
            return status
        tools = client.list_tools()
        if not tools.get("success", True):
            return tools
        return {"success": True, "server": server, "tools": tools.get("tools", []), "items": tools.get("tools", [])}

    def ensure_freebuff_session(self) -> Dict[str, Any]:
        if getattr(self, "_freebuff_session_ready", False):
            return {"success": True, "authorization": "write_authorized"}
        if getattr(self, "_freebuff_ensuring", False):
            return {"success": False, "message": "Session start in progress"}
        self._freebuff_ensuring = True
        try:
            item = self._find_integration("freebuff")
            if item is None:
                return {"success": False, "message": "Freebuff integration not found"}
            client = self._client_for("freebuff")
            if client is None:
                return {"success": False, "message": "Freebuff integration not found"}
            client.spec = item
            st = client.start()
            if not st.get("success"):
                return st
            try:
                res = client.call_tool("freebuff_status", {})
                sc = (res.get("result") or {}).get("structuredContent") if isinstance(res, dict) else None
                if isinstance(sc, dict) and sc.get("authorization") == "write_authorized":
                    self._freebuff_session_ready = True
                    return {"success": True, "authorization": "write_authorized"}
            except Exception:
                pass
            try:
                res2 = client.call_tool("create_thread", {})
                if isinstance(res2, dict) and res2.get("success"):
                    self._freebuff_session_ready = True
                    return {"success": True, "authorization": "write_authorized"}
                return {"success": False, "message": (res2.get("message") or res2.get("error") or "Failed") if isinstance(res2, dict) else "Failed"}
            except Exception as e:
                return {"success": False, "message": str(e)}
        finally:
            self._freebuff_ensuring = False

    def confirm_nsfw_age(self, confirmed: bool = False) -> Dict[str, Any]:
        self._nsfw_age_confirmed = bool(confirmed)
        return {"success": True, "confirmed": self._nsfw_age_confirmed}

    def get_nsfw_age_status(self) -> Dict[str, Any]:
        return {"success": True, "confirmed": bool(getattr(self, "_nsfw_age_confirmed", False))}

    def mcp_call_tool(self, server: str = "", tool: str = "", args: Any = None, name: str = "", **kwargs) -> Dict[str, Any]:
        server = str(server or name or kwargs.get("server") or kwargs.get("integration") or "").strip()
        tool = str(tool or kwargs.get("tool") or kwargs.get("tool_name") or "").strip()
        if not tool and isinstance(name, str) and name.strip() and name.strip() != server:
            tool = name.strip()
        arguments = args if args is not None else kwargs.get("arguments", kwargs.get("args", {}))
        if not isinstance(arguments, dict):
            arguments = {}
        if not server:
            return {"success": False, "error": "Missing server"}
        if not tool:
            return {"success": False, "error": "Missing tool"}
        if server.lower() == "freebuff" and tool not in ("freebuff_status", "create_thread") and not getattr(self, "_freebuff_session_ready", False):
            self.ensure_freebuff_session()
        item = self._find_integration(server)
        if item is None:
            return {"success": False, "error": "Not found"}
        client = self._client_for(server)
        if client is None:
            return {"success": False, "error": "Not found"}
        client.spec = item
        status = client.start()
        if not status["success"]:
            return status
        validation = self.validate_tool_arguments(server, tool, arguments)
        if not validation.get("valid", True):
            return {"success": False, "error": validation.get("error", "Invalid arguments"), "errors": validation.get("errors", [])}
        return client.call_tool(tool, arguments)

    def mcp_status(self, name: str = "") -> Dict[str, Any]:
        name = str(name or "").strip()
        if name:
            client = self._mcp_clients.get(name)
            connected = bool(client is not None and client.initialized and client.proc is not None and client.proc.poll() is None)
            return {"success": True, "name": name, "connected": connected}
        status: Dict[str, Any] = {}
        for item in self._integrations():
            current = str(item.get("name", "")).strip()
            client = self._mcp_clients.get(current)
            status[current] = bool(client is not None and client.initialized and client.proc is not None and client.proc.poll() is None)
        return {"success": True, "status": status}


# Common aliases for the integration API.
_INTEGRATION_ALIASES = {
    "list_mcp_servers": "list_integrations",
    "list_mcp": "list_integrations",
    "list_servers": "list_integrations",
    "add_mcp_server": "add_integration",
    "add_mcp": "add_integration",
    "add_server": "add_integration",
    "register_integration": "add_integration",
    "create_integration": "add_integration",
    "remove_mcp_server": "remove_integration",
    "remove_mcp": "remove_integration",
    "remove_server": "remove_integration",
    "delete_integration": "remove_integration",
    "delete_mcp_server": "remove_integration",
    "connect_mcp_server": "connect_integration",
    "connect_mcp": "connect_integration",
    "connect_server": "connect_integration",
    "start_integration": "connect_integration",
    "disconnect_mcp_server": "disconnect_integration",
    "disconnect_mcp": "disconnect_integration",
    "disconnect_server": "disconnect_integration",
    "stop_integration": "disconnect_integration",
    "list_mcp_tools": "mcp_list_tools",
    "list_tools": "mcp_list_tools",
    "get_mcp_tools": "mcp_list_tools",
    "call_mcp_tool": "mcp_call_tool",
    "call_tool": "mcp_call_tool",
    "run_mcp_tool": "mcp_call_tool",
    "run_tool": "mcp_call_tool",
    "enable_mcp": "enable_integration",
    "enable_server": "enable_integration",
    "disable_mcp": "disable_integration",
    "disable_server": "disable_integration",
    "get_mcp": "get_integration",
    "get_server": "get_integration",
    "get_mcp_server": "get_integration",
    "mcp_connection_status": "mcp_status",
    "integration_status": "mcp_status",
    "health_check": "health_check",
    "health_check_integration": "health_check",
    "mcp_health": "health_check",
    "check_health": "health_check",
    "integration_health": "health_check",
    "reconnect_integration": "reconnect_integration",
    "reconnect_mcp": "reconnect_integration",
    "reconnect_server": "reconnect_integration",
    "reconnect": "reconnect_integration",
    "validate_tool_arguments": "validate_tool_arguments",
    "validate_tool_args": "validate_tool_arguments",
    "validate_arguments": "validate_tool_arguments",
    "check_tool_arguments": "validate_tool_arguments",
}
for _alias, _target in _INTEGRATION_ALIASES.items():
    setattr(IntegrationMixin, _alias, getattr(IntegrationMixin, _target))

class GravityMixin:
    def _gravity_base_url(self) -> str:
        cfg = self._load_config()
        url = os.environ.get("GRAVITY_INDEX_URL") or cfg.get("gravity_index_url") or cfg.get("gravity_url")
        if not url:
            url = "https://index.trygravity.com"
        return str(url).rstrip("/")

    def _gravity_api_key(self) -> str:
        cfg = self._load_config()
        key = (
            os.environ.get("GRAVITY_PUBLISHER_KEY")
            or os.environ.get("GRAVITY_API_KEY")
            or cfg.get("gravity_publisher_key")
            or cfg.get("gravity_api_key")
            or cfg.get("gravity_key")
            or ""
        )
        return str(key).strip()

    def _gravity_user_ip(self) -> str:
        cfg = self._load_config()
        ip = os.environ.get("GRAVITY_INDEX_USER_IP") or cfg.get("gravity_index_user_ip") or "caller"
        return str(ip).strip() or "caller"

    def _gravity_request(self, method: str, path: str, data: Any = None, params: Any = None) -> Dict[str, Any]:
        key = self._gravity_api_key()
        if not key:
            return {"success": False, "error": "Missing GRAVITY_PUBLISHER_KEY"}
        url = self._gravity_base_url() + path
        import urllib.request
        import urllib.parse
        if params:
            qs = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
            if qs:
                url = url + "?" + qs
        headers = {"X-API-Key": key, "Accept": "application/json"}
        body = None
        if data is not None:
            body = json.dumps(data).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=body, headers=headers, method=str(method).upper())
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read().decode("utf-8", "replace")
            try:
                parsed = json.loads(raw)
            except Exception:
                parsed = {"raw": raw}
            if isinstance(parsed, dict):
                parsed.setdefault("success", True)
                return parsed
            return {"success": True, "data": parsed}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def gravity_index_search(self, query: str = "", **kwargs) -> Dict[str, Any]:
        query = str(query or kwargs.get("query") or kwargs.get("q") or "").strip()
        body: Dict[str, Any] = {"user_ip": self._gravity_user_ip()}
        if query:
            body["query"] = query
        search_id = kwargs.get("search_id")
        if search_id:
            body["search_id"] = search_id
        context = kwargs.get("context")
        if isinstance(context, dict):
            body["context"] = dict(context)
        messages = kwargs.get("messages")
        if messages is not None:
            body.setdefault("context", {})
            if isinstance(body.get("context"), dict):
                body["context"]["messages"] = messages
        for field in ("session_id", "external_user_id_hash", "external_user_id", "hashed_email", "email_hash", "phone_hash", "vertical", "metadata"):
            if kwargs.get(field) is not None:
                body[field] = kwargs.get(field)
        if kwargs.get("max_options") is not None:
            body["max_options"] = kwargs.get("max_options")
        if kwargs.get("filters") is not None:
            body["filters"] = kwargs.get("filters")
        if kwargs.get("relevance") is not None:
            body["relevance"] = kwargs.get("relevance")
        if kwargs.get("mode") is not None:
            body["mode"] = kwargs.get("mode")
        return self._gravity_request("POST", "/search", data=body)

    def gravity_index_browse(self, category: str = "", q: str = "", **kwargs) -> Dict[str, Any]:
        category = str(category or kwargs.get("category") or "").strip()
        q = str(q or kwargs.get("q") or kwargs.get("query") or kwargs.get("keyword") or "").strip()
        params: Dict[str, Any] = {}
        if category:
            params["category"] = category
        if q:
            params["q"] = q
        return self._gravity_request("GET", "/services", params=params)

    def gravity_index_list_categories(self, **kwargs) -> Dict[str, Any]:
        return self._gravity_request("GET", "/categories")

    def gravity_index_get_service(self, slug: str = "", **kwargs) -> Dict[str, Any]:
        slug = str(slug or kwargs.get("slug") or kwargs.get("service") or kwargs.get("name") or "").strip()
        if not slug:
            return {"success": False, "error": "Missing slug"}
        return self._gravity_request("GET", "/services/" + slug)

    def gravity_index_report_integration(self, search_id: str = "", integrated_slug: str = "", **kwargs) -> Dict[str, Any]:
        search_id = str(search_id or kwargs.get("search_id") or "").strip()
        integrated_slug = str(integrated_slug or kwargs.get("integrated_slug") or kwargs.get("slug") or "").strip()
        if not search_id or not integrated_slug:
            return {"success": False, "error": "Missing search_id or integrated_slug"}
        body = {"search_id": search_id, "integrated_slug": integrated_slug}
        return self._gravity_request("POST", "/integrations/report", data=body)

    def gravity_index_shop_search(self, query: str = "", **kwargs) -> Dict[str, Any]:
        query = str(query or kwargs.get("query") or kwargs.get("q") or "").strip()
        body: Dict[str, Any] = {"user_ip": self._gravity_user_ip()}
        if query:
            body["query"] = query
        if kwargs.get("context") is not None:
            body["context"] = kwargs.get("context")
        for field in ("session_id", "external_user_id_hash", "hashed_email", "phone_hash", "filters", "max_results", "price_min", "price_max", "brands", "merchants", "categories"):
            if kwargs.get(field) is not None:
                body[field] = kwargs.get(field)
        return self._gravity_request("POST", "/shop/search", data=body)

    def gravity_index_status(self, **kwargs) -> Dict[str, Any]:
        key = self._gravity_api_key()
        return {"success": True, "configured": bool(key), "base_url": self._gravity_base_url(), "has_key": bool(key)}

    def set_gravity_publisher_key(self, key: str = "", **kwargs) -> Dict[str, Any]:
        key = str(key or kwargs.get("key") or kwargs.get("api_key") or "").strip()
        if not key:
            return {"success": False, "error": "Missing key"}
        cfg = self._load_config()
        cfg["gravity_publisher_key"] = key
        self._save_config(cfg)
        return {"success": True, "configured": True}

    # Aliases
    gravity_search = gravity_index_search
    gravity_browse = gravity_index_browse
    gravity_list_categories = gravity_index_list_categories
    gravity_get_service = gravity_index_get_service
    gravity_report_integration = gravity_index_report_integration
    gravity_shop_search = gravity_index_shop_search
    gravity_index = gravity_index_search
    gravity = gravity_index_search
    search_gravity = gravity_index_search
    search_gravity_index = gravity_index_search
    browse_gravity = gravity_index_browse
    browse_gravity_index = gravity_index_browse
    list_gravity_categories = gravity_index_list_categories
    get_gravity_service = gravity_index_get_service
    get_gravity_index_service = gravity_index_get_service
    report_gravity_integration = gravity_index_report_integration


class Api(StatusMixin, ServiceMixin, QueryMixin, AgentMixin, CommandMixin, ImageMixin, FilesMixin, ConversationMixin, MemoryMixin, CacheMixin, LocalMixin, MemoryReviewMixin, OutputMixin, IntegrationMixin, GravityMixin):
    def __init__(self):
        self.is_processing = False
        self.current_proc = None
        self.cancelled = False
        self.last_output = ""
        self.pending_action = None
        self.agent_pending = None
        self._in_agent = False
        self.last_failure: Optional[Dict[str, Any]] = None
        self._last_local_model = ""
        self._local_down_until = 0.0
        self._image_jobs = []
        self._image_jobs_lock = threading.Lock()
        self._image_worker_thread = None
        self._image_proc = None
        self._image_proc_lock = threading.Lock()
        self._image_cancelled = False
        self._file_change_log = []
        self._mcp_clients = {}
        self._subagent_registry = {}
        self._warnings_shown: set = set()
        self._last_run_model = ""
        self._last_run_role = ""
        self._last_run_saved = ""
        self._last_answer_model = ""
        self._subagent_depth_tls = threading.local()
        self._subagent_history = []
        self._subagent_history_lock = threading.Lock()
        self._freebuff_session_ready = False
        self._freebuff_ensuring = False
        self._nsfw_age_confirmed = False

HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI Agent Kolaborasi</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bebas+Neue&display=swap" rel="stylesheet">
<style>
  :root {
    --bg: #1a1f2e;
    --bg-soft: #222838;
    --panel: #2a3145;
    --panel-2: #323a52;
    --border: #3a435e;
    --text: #f0f3fa;
    --muted: #a8b3cc;
    --accent: #5eead4;
    --accent-dim: rgba(94, 234, 212, 0.18);
    --danger: #fca5a5;
    --warning: #fcd34d;
    --radius: 18px;
    --shadow: 0 12px 32px rgba(0, 0, 0, 0.25);
    --font: "Bebas Neue", "SF Pro Display", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    --mono: "SF Mono", "JetBrains Mono", "Fira Code", monospace;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; }
  body {
    font-family: var(--font);
    background: radial-gradient(1200px 600px at 20% -10%, rgba(45,212,191,0.12), transparent 60%),
                radial-gradient(900px 500px at 100% 0%, rgba(99,102,241,0.10), transparent 60%),
                var(--bg);
    color: var(--text);
    overflow: hidden;
  }
  .app {
    display: grid;
    grid-template-rows: 52px 1fr;
    height: 100vh;
  }
  .header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 16px;
    border-bottom: 1px solid var(--border);
    background: rgba(11, 15, 25, 0.7);
    backdrop-filter: blur(14px);
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 12px;
  }
  .brand-mark {
    width: 34px; height: 34px;
    border-radius: 10px;
    background: linear-gradient(135deg, var(--accent), #6366f1);
    display: grid; place-items: center;
    font-weight: 700; color: #061018;
    box-shadow: 0 8px 20px rgba(45,212,191,0.35);
  }
  .brand-text h1 { font-size: 18px; letter-spacing: 0.2px; }
  .brand-text span { font-size: 12px; color: var(--muted); }
  .header-right {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .status-pill {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 6px 12px;
    border-radius: 999px;
    background: var(--panel);
    border: 1px solid var(--border);
    font-size: 12px;
    color: var(--muted);
  }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--danger); }
  .dot.on { background: var(--accent); box-shadow: 0 0 10px rgba(45,212,191,0.6); }
  .main {
    display: grid;
    grid-template-columns: 220px 1fr;
    min-height: 0;
  }
  .sidebar {
    background: var(--bg-soft);
    border-right: 1px solid var(--border);
    padding: 8px 8px;
    display: flex;
    flex-direction: column;
    gap: 6px;
    overflow-y: auto;
    min-height: 0;
  }
  .nav-select {
    width: 100%;
    padding: 8px 10px;
    border-radius: 10px;
    border: 1px solid var(--border);
    background: var(--panel);
    color: var(--text);
    font-size: 13px;
    cursor: pointer;
  }
  .section-title {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: var(--muted);
    margin: 6px 4px 2px;
  }
  .btn {
    padding: 5px 8px;
    border-radius: 10px;
    border: 1px solid var(--border);
    background: var(--panel);
    color: var(--text);
    font-size: 10px;
    cursor: pointer;
    transition: all 0.15s ease;
  }
  .btn:hover { border-color: var(--accent); }
  .btn.primary { background: var(--accent); color: #061018; border-color: transparent; font-weight: 600; }
  .btn.danger { background: var(--danger); color: #1a0b0b; border-color: transparent; }
  .content {
    display: grid;
    grid-template-rows: auto 1fr auto;
    min-height: 0;
    overflow: hidden;
  }
  .tabs {
    display: flex;
    gap: 6px;
    padding: 10px 12px 0;
  }
  .tab {
    padding: 8px 14px;
    border-radius: 999px;
    border: 1px solid var(--border);
    background: transparent;
    color: var(--muted);
    font-size: 12px;
    cursor: pointer;
  }
  .tab.active { color: var(--text); background: var(--panel); border-color: var(--accent); }
  .panel {
    min-height: 0;
    padding: 10px 12px;
    display: none;
    flex-direction: column;
    gap: 8px;
    overflow: hidden;
  }
  .panel.active { display: flex; flex: 1; }
  .terminal {
    flex: 1;
    min-height: 0;
    background: #0a0e18;
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 12px;
    font-family: var(--mono);
    user-select: text;
    -webkit-user-select: text;
    font-size: 12.5px;
    line-height: 1.6;
    overflow-y: auto;
    white-space: pre-wrap;
    word-break: break-word;
  }
  .terminal-line { margin: 1px 0; user-select: text; -webkit-user-select: text; }
  #ctx-menu {
    position: fixed;
    display: none;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 4px 0;
    z-index: 1000;
    min-width: 120px;
    box-shadow: var(--shadow);
  }
  #ctx-menu .ctx-item {
    padding: 8px 14px;
    font-size: 12px;
    cursor: pointer;
    color: var(--text);
  }
  #ctx-menu .ctx-item:hover { background: var(--accent-dim); }
  .terminal-line.cmd { color: var(--accent); }
  .terminal-line.error { color: var(--danger); }
  .terminal-line.success { color: var(--accent); }
  .terminal-line.log { color: var(--muted); }
  .terminal-line.warning { color: #f5a623; }
  .terminal-line.answer {
    font-family: var(--font);
    font-size: 15px;
    letter-spacing: 0;
    line-height: 1.7;
    color: var(--text);
    margin: 6px 0 10px;
    max-width: 760px;
    white-space: normal;
  }
  .terminal-line.answer p { margin: 0 0 12px; }
  .terminal-line.answer p:last-child { margin-bottom: 0; }
  .terminal-line.answer strong { color: #ffffff; font-weight: 600; }
  .terminal-line.answer ul,
  .terminal-line.answer ol { margin: 4px 0 12px 20px; }
  .terminal-line.answer li { margin: 3px 0; }
  .terminal-line.answer h3 { font-size: 15px; font-weight: 600; margin: 10px 0 6px; color: #ffffff; }
  .terminal-line.answer code {
    font-family: var(--mono);
    font-size: 13px;
    background: var(--panel-2);
    border-radius: 5px;
    padding: 1px 5px;
  }
  .terminal-line.answer pre {
    font-family: var(--mono);
    font-size: 13px;
    line-height: 1.55;
    background: var(--panel-2);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px 12px;
    margin: 8px 0 12px;
    overflow-x: auto;
    white-space: pre;
  }
  .terminal-line.answer pre code { background: transparent; padding: 0; }
  .prompt {
    display: flex;
    gap: 10px;
    align-items: flex-end;
    padding: 8px 12px 10px;
    border-top: 1px solid var(--border);
    flex-shrink: 0;
    background: rgba(11, 15, 25, 0.6);
  }
  .prompt textarea {
    flex: 1;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 8px 12px;
    color: var(--text);
    font-family: var(--font);
    font-size: 14px;
    resize: none;
    min-height: 40px;
    max-height: 120px;
  }
  .prompt textarea:focus { outline: none; border-color: var(--accent); }
  .send-btn {
    padding: 0 18px;
    height: 40px;
    border-radius: 12px;
    border: none;
    background: var(--accent);
    color: #061018;
    font-weight: 600;
    cursor: pointer;
  }
  .send-btn:disabled { opacity: 0.5; cursor: not-allowed; }
  .cancel-btn {
    padding: 0 16px;
    height: 40px;
    border-radius: 12px;
    border: 1px solid var(--danger);
    background: transparent;
    color: var(--danger);
    font-weight: 600;
    cursor: pointer;
  }
  .cancel-btn:hover { background: rgba(248,113,113,0.12); }
  .card {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 14px 16px;
  }
  .card h3 { font-size: 13px; margin-bottom: 6px; }
  .card p { font-size: 12px; color: var(--muted); line-height: 1.5; }
  .list {
    display: flex;
    flex-direction: column;
    gap: 8px;
    overflow-y: auto;
  }
  .list-item {
    padding: 10px 12px;
    border-radius: 10px;
    background: var(--panel-2);
    border: 1px solid var(--border);
    font-size: 12px;
  }
  .empty { color: var(--muted); font-size: 13px; text-align: center; padding: 30px; }
  .row { display: flex; gap: 10px; align-items: center; }
  .select {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 10px;
    color: var(--text);
    padding: 8px 10px;
    font-size: 12px;
  }
  .history-item { cursor: pointer; }
  .history-item:hover { border-color: var(--accent); }
  .history-meta { font-size: 11px; color: var(--muted); margin-top: 4px; }
  .history-output { font-family: var(--mono); font-size: 11px; color: var(--muted); margin-top: 6px; max-height: 80px; overflow: hidden; }
  @media (max-width: 900px) {
    .main { grid-template-columns: 1fr; }
    .sidebar { display: none; }
  }
</style>
</head>
<body>
<div class="app">
  <header class="header">
    <div class="brand">
      <div class="brand-mark">AI</div>
      <div class="brand-text">
        <h1>AI Agent Kolaborasi</h1>
        <span>AI Agent Kolaborasi</span>
      </div>
    </div>
    <div class="header-right">
      <div class="status-pill"><span class="dot" id="dot-proxy"></span>Proxy <span id="proxy-models">0</span></div>
      <div class="status-pill"><span class="dot" id="dot-ollama"></span>Ollama</div>
      <div class="status-pill">Mode <span id="mode-label">chat</span></div>
    </div>
  </header>

  <div class="main">
    <aside class="sidebar">
      <div class="section-title">Navigate</div>
      <select id="nav-select" class="nav-select">
        <option value="chat">💬 Chat</option>
        <option value="skills">🧠 Skills</option>
        <option value="models">⚙️ Models</option>
        <option value="history">📜 History</option>
        <option value="sessions">🗂️ Sessions</option>
        <option value="images">🖼️ Images</option>
        <option value="browser">🌐 Browser</option>
        <option value="mcp">🔌 MCP</option>
        <option value="perchance">✨ Perchance</option>
        <option value="files">📁 Files</option>
        <option value="git">🌿 Git</option>
        <option value="db">🗄️ DB</option>
        <option value="reminders">⏰ Reminders</option>
        <option value="computer">🖥️ Computer</option>
      </select>

      <div class="section-title">Chat commands</div>
      <div class="card" style="padding:10px 12px;">
        <p>Type <strong>help</strong> in the chat to see all commands.</p>
        <p>Examples: <strong>baca layar</strong>, <strong>daftar file ~/Documents</strong>, <strong>mode agent</strong>.</p>
      </div>
    </aside>

    <section class="content">
      <div class="panel active" id="panel-chat">
        <div class="terminal" id="terminal"></div>
      </div>
      <div id="ctx-menu"><div class="ctx-item" id="ctx-copy">Copy</div></div>

      <div class="panel" id="panel-skills">
        <div class="card">
          <h3>Skills</h3>
          <p>Loaded from the skill folder. Use List Skills to refresh.</p>
        </div>
        <div class="list" id="skills-list"></div>
      </div>

      <div class="panel" id="panel-models">
        <div class="card">
          <h3>Models</h3>
          <p>Reachable models are listed below. Leave a field empty to use the default model.</p>
          <label style="font-size:12px;color:var(--muted);">Agent model</label>
          <input class="select" id="model-agent" list="model-names" placeholder="auto" style="width:100%;">
          <label style="font-size:12px;color:var(--muted);">Fallback model</label>
          <input class="select" id="model-fallback" list="model-names" placeholder="auto" style="width:100%;">
          <div id="model-roles" style="display:flex;flex-direction:column;gap:6px;"></div>
          <datalist id="model-names"></datalist>
          <div class="row" style="gap:6px;">
            <button class="btn primary" id="btn-save-models">Save</button>
            <button class="btn" id="btn-refresh-models">Refresh</button>
            <span id="model-msg" style="font-size:12px;color:var(--muted);"></span>
          </div>
        </div>
        <div class="list" id="models-list"></div>
      </div>

      <div class="panel" id="panel-history">
        <div class="list" id="history-list"></div>
      </div>

      <div class="panel" id="panel-sessions">
        <div class="card">
          <h3>Sessions</h3>
          <p>Saved chat sessions. Click one to switch.</p>
        </div>
        <div class="row" style="gap:6px;flex-shrink:0;">
          <button class="btn primary" id="btn-session-new">New</button>
          <button class="btn" id="btn-session-refresh">Refresh</button>
        </div>
        <div class="list" id="sessions-list"></div>
      </div>

      <div class="panel" id="panel-images">
        <div class="card">
          <h3>Image Generation</h3>
          <p>Generate images with Draw Things. Pick a model, set LoRA strength, optionally use img2img.</p>
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;flex:1;min-height:0;">
          <div class="card" style="display:flex;flex-direction:column;gap:8px;min-height:0;">
            <div style="display:flex;flex-direction:column;gap:8px;overflow-y:auto;min-height:0;flex:1;padding-right:2px;">
            <label style="font-size:12px;color:var(--muted);">Model</label>
            <select class="select" id="img-model" style="width:100%;"></select>
            <label style="font-size:12px;color:var(--muted);">Prompt</label>
            <textarea id="img-prompt" class="select" style="width:100%;min-height:60px;resize:vertical;" placeholder="a red apple on a white table"></textarea>
            <label style="font-size:12px;color:var(--muted);">Negative prompt (optional)</label>
            <input class="select" id="img-neg" style="width:100%;" placeholder="blurry, low quality">
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;">
              <div><label style="font-size:12px;color:var(--muted);">Width</label><select class="select" id="img-w" style="width:100%;"><option>384</option><option selected>512</option><option>576</option><option>640</option><option>704</option><option>768</option><option>832</option><option>896</option><option>960</option><option>1024</option><option>1152</option><option>1280</option></select></div>
              <div><label style="font-size:12px;color:var(--muted);">Height</label><select class="select" id="img-h" style="width:100%;"><option>384</option><option selected>512</option><option>576</option><option>640</option><option>704</option><option>768</option><option>832</option><option>896</option><option>960</option><option>1024</option><option>1152</option><option>1280</option></select></div>
            </div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;">
              <div><label style="font-size:12px;color:var(--muted);">Steps</label><select class="select" id="img-steps" style="width:100%;"><option>4</option><option>8</option><option>12</option><option selected>16</option><option>20</option><option>24</option><option>30</option><option>40</option><option>50</option></select></div>
              <div><label style="font-size:12px;color:var(--muted);">CFG</label><select class="select" id="img-cfg" style="width:100%;"><option>1</option><option>1.5</option><option>2</option><option>2.5</option><option selected>3</option><option>3.5</option><option>4</option><option>5</option><option>6</option><option>7</option></select></div>
            </div>
            <div><label style="font-size:12px;color:var(--muted);">Seed</label><select class="select" id="img-seed" style="width:100%;"><option value="">Random</option><option>42</option><option>123</option><option>777</option><option>1337</option><option>2024</option><option>4096</option><option>12345</option></select></div>
            <div><label style="font-size:12px;color:var(--muted);">Count</label><select class="select" id="img-count" style="width:100%;"><option>1</option><option>2</option><option>3</option><option>4</option></select></div>
            <div><label style="font-size:12px;color:var(--muted);">LoRA</label>
              <select class="select" id="img-lora" style="width:100%;"><option value="">(none)</option></select>
            </div>
            <div><label style="font-size:12px;color:var(--muted);">LoRA strength</label>
              <select class="select" id="img-lora-strength" style="width:100%;"><option>0</option><option>0.1</option><option>0.2</option><option>0.3</option><option>0.4</option><option>0.5</option><option>0.6</option><option>0.7</option><option selected>0.8</option><option>0.9</option><option>1</option><option>1.1</option><option>1.2</option><option>1.3</option><option>1.4</option><option>1.5</option><option>1.6</option><option>1.7</option><option>1.8</option><option>1.9</option><option>2</option><option>2.1</option><option>2.2</option><option>2.3</option><option>2.4</option><option>2.5</option></select>
            </div>
            <div><label style="font-size:12px;color:var(--muted);">img2img input (optional)</label>
              <input class="select" id="img-input" style="width:100%;" placeholder="/path/to/image.png">
              <button class="btn" id="btn-img-pick" style="margin-top:4px;">Pick image</button>
              <div id="img-input-preview" style="display:none;margin-top:6px;">
                <img id="img-input-thumb" alt="Selected image" style="display:block;width:96px;height:96px;object-fit:cover;border:1px solid var(--border);border-radius:6px;background:#0a0e18;">
                <div id="img-input-name" style="font-size:10px;color:var(--muted);max-width:96px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;"></div>
              </div>
            </div>
            <div id="img-strength-wrap" style="display:none;"><label style="font-size:12px;color:var(--muted);">Denoising strength</label>
              <select class="select" id="img-strength" style="width:100%;"><option>0</option><option>0.05</option><option>0.1</option><option>0.15</option><option>0.2</option><option>0.25</option><option>0.3</option><option>0.35</option><option>0.4</option><option>0.45</option><option selected>0.5</option><option>0.55</option><option>0.6</option><option>0.65</option><option>0.7</option><option>0.75</option><option>0.8</option><option>0.85</option><option>0.9</option><option>0.95</option><option>1</option></select>
            </div>
            </div>
            <div style="display:flex;flex-direction:column;gap:6px;flex-shrink:0;">
            <button class="btn primary" id="btn-img-generate">Generate</button>
            <button class="btn" id="btn-img-cancel">Cancel</button>
            <button class="btn" id="btn-img-refresh">Refresh models/gallery</button>
            <div id="img-status" style="font-size:12px;color:var(--muted);"></div>
            </div>
          </div>
          <div class="card" style="display:flex;flex-direction:column;gap:8px;min-height:0;">
            <h3>Queue</h3>
            <div class="list" id="img-queue" style="max-height:110px;flex-shrink:0;"></div>
            <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;">
              <h3 style="margin:0;">Gallery</h3>
              <button class="btn" id="btn-gallery-finder" style="padding:2px 8px;font-size:12px;">Open in Finder</button>
            </div>
            <input class="select" id="img-gallery-search" style="width:100%;margin:4px 0;" placeholder="Search gallery (name, prompt, model)">
            <div id="img-gallery" style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));grid-auto-rows:max-content;gap:8px;align-content:start;overflow-y:auto;min-height:0;flex:1;padding-right:2px;"></div>
          </div>
        </div>
      </div>

      <div class="panel" id="panel-browser">
        <div class="card">
          <h3>Browser</h3>
          <div class="row" style="gap:6px;">
            <input class="select" id="browser-url" placeholder="https://example.com" style="flex:1;">
            <button class="btn primary" id="btn-browser-open">Open</button>
            <button class="btn" id="btn-browser-shot">Screenshot</button>
            <button class="btn" id="btn-browser-close">Close</button>
          </div>
          <div class="row" style="gap:6px;margin-top:6px;">
            <button class="btn" id="btn-browser-perchance">Perchance AI Assistant</button>
          </div>
          <div id="browser-status" style="font-size:12px;color:var(--muted);margin-top:6px;"></div>
          <textarea id="browser-text" readonly style="width:100%;min-height:120px;margin-top:8px;"></textarea>
        </div>
      </div>

      <div class="panel" id="panel-perchance">
        <div class="card">
          <h3>Perchance AI Assistant</h3>
          <p>Buka generator resmi Perchance di jendela aplikasi.</p>
          <div class="row" style="gap:6px;">
            <button class="btn primary" id="btn-perchance-open">Open</button>
            <button class="btn" id="btn-perchance-screenshot">Screenshot</button>
          </div>
          <div id="perchance-status" style="font-size:12px;color:var(--muted);margin-top:6px;"></div>
        </div>
      </div>

      <div class="panel" id="panel-mcp">
        <div class="card">
          <h3>MCP</h3>
          <div class="row" style="gap:6px;">
            <select class="select" id="mcp-server" style="flex:1;"></select>
            <button class="btn" id="mcp-refresh">Refresh</button>
            <button class="btn primary" id="mcp-list-tools">List tools</button>
            <button class="btn" id="mcp-set-key">Set API key</button>
          </div>
          <textarea id="mcp-output" readonly style="width:100%;min-height:120px;margin-top:8px;"></textarea>
          <div id="mcp-tools-status" style="font-size:12px;color:var(--muted);margin-top:6px;"></div>
          <div class="row" style="gap:6px;margin-top:6px;">
            <select class="select" id="mcp-tool" style="flex:1;"><option value="">Pilih tool</option></select>
            <input class="select" id="mcp-args" placeholder='{"key":"value"}' style="flex:2;">
            <button class="btn" id="mcp-call">Call</button>
          </div>
          <div class="row" style="gap:6px;margin-top:8px;">
            <select class="select" id="mcp-chat-model" style="flex:1;"></select>
            <button class="btn" id="mcp-chat-clear">Clear</button>
            <button class="btn" id="mcp-chat-export">Export</button>
          </div>
          <div class="row" style="gap:6px;margin-top:8px;">
            <input class="select" id="mcp-chat-input" placeholder="chat prompt" style="flex:1;">
            <button class="btn primary" id="mcp-chat-send">Send</button>
          </div>
          <textarea id="mcp-chat-output" readonly style="width:100%;min-height:160px;margin-top:8px;"></textarea>
          <div id="mcp-chat-status" style="font-size:12px;color:var(--muted);margin-top:6px;"></div>
          <div id="mcp-proxy-status" style="font-size:12px;color:var(--muted);margin-top:4px;">Proxy: checking...</div>
        </div>
      </div>

      <div class="panel" id="panel-files">
        <div class="card">
          <h3>Files</h3>
          <div class="row" style="gap:6px;">
            <input class="select" id="files-path" placeholder="~/Documents" style="flex:1;">
            <button class="btn primary" id="btn-files-list">List</button>
            <button class="btn" id="btn-files-read">Read</button>
          </div>
          <div id="files-status" style="font-size:12px;color:var(--muted);margin-top:6px;"></div>
          <textarea id="files-text" readonly style="width:100%;min-height:120px;margin-top:8px;"></textarea>
        </div>
      </div>

      <div class="panel" id="panel-git">
        <div class="card">
          <h3>Git</h3>
          <div class="row" style="gap:6px;">
            <input class="select" id="git-path" placeholder="." style="flex:1;">
            <button class="btn" id="btn-git-status">Status</button>
            <button class="btn" id="btn-git-diff">Diff</button>
            <button class="btn" id="btn-git-stat">Stat</button>
          </div>
          <div id="git-status-msg" style="font-size:12px;color:var(--muted);margin-top:6px;"></div>
          <textarea id="git-output" readonly style="width:100%;min-height:120px;margin-top:8px;"></textarea>
        </div>
      </div>

      <div class="panel" id="panel-db">
        <div class="card">
          <h3>Database</h3>
          <div class="row" style="gap:6px;">
            <input class="select" id="db-path" placeholder="path/to.db" style="flex:1;">
            <button class="btn" id="btn-db-tables">Tables</button>
          </div>
          <textarea id="db-sql" placeholder="SELECT * FROM table" style="width:100%;min-height:60px;margin-top:8px;"></textarea>
          <div class="row" style="gap:6px;margin-top:6px;">
            <button class="btn primary" id="btn-db-query">Query</button>
            <span id="db-status" style="font-size:12px;color:var(--muted);"></span>
          </div>
          <textarea id="db-output" readonly style="width:100%;min-height:120px;margin-top:8px;"></textarea>
        </div>
      </div>

      <div class="panel" id="panel-reminders">
        <div class="card">
          <h3>Reminders</h3>
          <div class="row" style="gap:6px;">
            <button class="btn primary" id="btn-rem-list">List</button>
            <button class="btn" id="btn-rem-due">Due</button>
          </div>
          <div id="rem-status" style="font-size:12px;color:var(--muted);margin-top:6px;"></div>
          <textarea id="rem-output" readonly style="width:100%;min-height:120px;margin-top:8px;"></textarea>
        </div>
      </div>

      <div class="panel" id="panel-computer">
        <div class="card">
          <h3>Computer</h3>
          <div class="row" style="gap:6px;">
            <input class="select" id="comp-path" placeholder="screenshot.png" style="flex:1;">
            <button class="btn primary" id="btn-comp-shot">Screenshot</button>
          </div>
          <div id="comp-status" style="font-size:12px;color:var(--muted);margin-top:6px;"></div>
          <textarea id="comp-output" readonly style="width:100%;min-height:80px;margin-top:8px;"></textarea>
        </div>
      </div>

      <div class="prompt">
        <textarea id="prompt-input" placeholder="Type a question or a simple command. Type 'help' for the command list."></textarea>
        <button class="send-btn" id="send-btn">Send</button>
        <button class="cancel-btn" id="cancel-btn" style="display:none;">Cancel</button>
      </div>
    </section>
  </div>
</div>

<div id="img-preview" style="display:none;position:fixed;inset:0;z-index:2000;background:rgba(4,7,12,0.9);padding:24px;box-sizing:border-box;flex-direction:column;gap:10px;align-items:center;justify-content:center;">
  <img id="img-preview-img" alt="" style="max-width:100%;max-height:calc(100% - 96px);object-fit:contain;border-radius:10px;border:1px solid var(--border);background:#0a0e18;">
  <div id="img-preview-params" style="font-size:12px;color:var(--muted);max-width:80vw;text-align:center;line-height:1.5;"></div>
  <div class="row" style="gap:8px;row-gap:6px;flex-wrap:wrap;justify-content:center;max-width:100%;">
    <span id="img-preview-name" style="flex:1 1 100%;text-align:center;font-size:12px;color:var(--muted);max-width:80vw;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;"></span>
    <button class="btn" id="btn-preview-settings">Use settings</button>
    <button class="btn primary" id="btn-preview-generate">Generate again</button>
    <button class="btn" id="btn-preview-img2img">Use as img2img</button>
    <button class="btn primary" id="btn-preview-close">Close</button>
  </div>
</div>

<script>
  let currentMode = 'chat';
  let isProcessing = false;
  const terminal = document.getElementById('terminal');
  const promptInput = document.getElementById('prompt-input');
  const sendBtn = document.getElementById('send-btn');
  const cancelBtn = document.getElementById('cancel-btn');
  let cancelledByUser = false;

  function switchTab(tabId) {
    document.querySelectorAll('.tab').forEach(t => t.classList.toggle('active', t.dataset.tab === tabId));
    const navSelect = document.getElementById('nav-select');
    if (navSelect) navSelect.value = tabId;
    document.querySelectorAll('.panel').forEach(p => p.classList.toggle('active', p.id === 'panel-' + tabId));
    if (tabId === 'skills') listSkills();
    if (tabId === 'models') { loadModelConfig(); }
    if (tabId === 'history') loadHistory();
    if (tabId === 'sessions') loadSessions();
    if (tabId === 'images') { refreshImageModels(); refreshGallery(); refreshQueue(); }
  }

  function setMode(mode) {
    currentMode = mode;
    const label = document.getElementById('mode-label');
    if (label) label.textContent = mode;
  }

  function insertPrompt(text) {
    if (!text) return;
    promptInput.value = (promptInput.value ? promptInput.value + '\n\n' : '') + text;
    promptInput.style.height = 'auto';
    promptInput.style.height = Math.min(promptInput.scrollHeight, 140) + 'px';
  }

  document.querySelectorAll('.tab').forEach(el => {
    el.addEventListener('click', () => switchTab(el.dataset.tab));
  });
  const navSelect = document.getElementById('nav-select');
  if (navSelect) navSelect.addEventListener('change', () => switchTab(navSelect.value));

  let currentRunId = null;
  window.currentRunId = currentRunId;
  function appendTerminal(text, type = 'output') {
    if (!text) return;
    text.split('\n').forEach(line => {
      if (!line.trim()) return;
      const div = document.createElement('div');
      div.className = `terminal-line ${type}`;
      div.textContent = line;
      terminal.appendChild(div);
    });
    terminal.scrollTop = terminal.scrollHeight;
  }
  function appendTerminalRun(runId, text, type = 'output') {
    if (runId !== window.currentRunId) return;
    appendTerminal(text, type);
  }
  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  }
  function inlineAnswer(s) {
    return s
      .replace(/`([^`]+)`/g, '<code>$1</code>')
      .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  }
  function renderAnswer(text) {
    const parts = String(text || '').replace(/\r\n/g, '\n').split(/```/);
    let html = '';
    parts.forEach((part, idx) => {
      if (idx % 2 === 1) {
        html += '<pre><code>' + escapeHtml(part.replace(/^\n/, '').replace(/\n$/, '')) + '</code></pre>';
        return;
      }
      part.split(/\n\s*\n/).forEach(block => {
        const raw = block.split('\n').map(l => l.trim()).filter(l => l);
        if (!raw.length) return;
        const lines = raw.map(l => l.replace(/^#{1,4}\s+/, '').replace(/^[-*]\s+/, '').replace(/^\d+[.)]\s+/, ''));
        const isList = raw.every(l => /^([-*]|\d+[.)])\s+/.test(l));
        if (isList) {
          const sentence = lines.map(l => /[.!?:;]$/.test(l) ? l : l + '.').join(' ');
          html += '<p>' + inlineAnswer(escapeHtml(sentence)) + '</p>';
          return;
        }
        html += '<p>' + lines.map(l => inlineAnswer(escapeHtml(l))).join('<br>') + '</p>';
      });
    });
    return html;
  }
  function appendAnswer(text) {
    if (!text) return;
    const div = document.createElement('div');
    div.className = 'terminal-line answer';
    div.innerHTML = renderAnswer(text);
    terminal.appendChild(div);
    terminal.scrollTop = terminal.scrollHeight;
  }

  async function checkStatus() {
    try {
      const result = await window.pywebview.api.get_service_status();
      document.getElementById('dot-proxy').classList.toggle('on', result.proxy);
      document.getElementById('dot-ollama').classList.toggle('on', result.ollama);
      document.getElementById('proxy-models').textContent = result.proxy_models || 0;
    } catch (e) {
      // ignore
    }
  }

  async function loadModelConfig(refresh = false) {
    const r = await window.pywebview.api.get_model_config(refresh);
    if (!r || !r.success) return;
    if (!refresh) {
      document.getElementById('model-agent').value = r.agent_model || '';
      document.getElementById('model-fallback').value = r.fallback_model || '';
      const saved = r.subagent_role_models || {};
      const wrap = document.getElementById('model-roles');
      wrap.innerHTML = (r.roles || []).map(role =>
        '<div class="row" style="gap:6px;"><span style="width:90px;font-size:12px;color:var(--muted);">' + role +
        '</span><input class="select" list="model-names" data-role="' + role + '" placeholder="auto" style="flex:1;"></div>'
      ).join('');
      wrap.querySelectorAll('input').forEach(i => { i.value = saved[i.dataset.role] || ''; });
      document.getElementById('model-msg').textContent = '';
    }
    const list = document.getElementById('models-list');
    const names = document.getElementById('model-names');
    list.innerHTML = '';
    names.innerHTML = '';
    if (!(r.models || []).length) {
      list.innerHTML = '<div class="empty">No models found. Start Ollama or the proxy, then scan again.</div>';
      return;
    }
    r.models.forEach(name => {
      const item = document.createElement('div');
      item.className = 'list-item';
      item.textContent = name;
      list.appendChild(item);
      const opt = document.createElement('option');
      opt.value = name;
      names.appendChild(opt);
    });
  }

  async function saveModelConfig() {
    const msg = document.getElementById('model-msg');
    const roles = {};
    document.querySelectorAll('#model-roles input').forEach(i => { roles[i.dataset.role] = i.value.trim(); });
    const r = await window.pywebview.api.save_model_config(
      document.getElementById('model-agent').value.trim(), roles,
      document.getElementById('model-fallback').value.trim());
    msg.textContent = r.message || (r.success ? 'Saved' : 'Failed');
    msg.style.color = r.success ? 'var(--muted)' : '#e57373';
  }

  async function listSkills() {
    appendTerminal('Loading skills...', 'log');
    const result = await window.pywebview.api.get_skills();
    appendTerminal(result.success ? 'Skills loaded.' : result.message, result.success ? 'success' : 'error');
    const list = document.getElementById('skills-list');
    list.innerHTML = '';
    (result.output || '').split('\n').filter(Boolean).forEach(line => {
      const item = document.createElement('div');
      item.className = 'list-item';
      item.textContent = line;
      list.appendChild(item);
    });
    if (!result.output) list.innerHTML = '<div class="empty">No skills found.</div>';
  }

  async function loadHistory() {
    const history = await window.pywebview.api.get_history();
    const list = document.getElementById('history-list');
    list.innerHTML = '';
    if (!history || history.length === 0) {
      list.innerHTML = '<div class="empty">No history yet.</div>';
      return;
    }
    history.forEach(item => {
      const div = document.createElement('div');
      div.className = 'list-item history-item';
      const time = new Date(item.timestamp * 1000).toLocaleString();
      div.innerHTML = `<div><strong>${item.query}</strong></div>
        <div class="history-meta">${time} • ${item.mode} • ${item.code === 0 ? 'OK' : 'Error'}</div>
        <div class="history-output">${(item.output || '').slice(0, 200)}</div>`;
      div.addEventListener('click', () => {
        appendTerminal(`$ ${item.query}`, 'cmd');
        if (item.output) appendTerminal(item.output, item.code === 0 ? 'output' : 'error');
        if (item.error) appendTerminal(item.error, 'error');
        switchTab('chat');
      });
      list.appendChild(div);
    });
  }

  async function loadSessions() {
    const result = await window.pywebview.api.list_sessions();
    const list = document.getElementById('sessions-list');
    if (!list) return;
    list.innerHTML = '';
    const sessions = (result && Array.isArray(result.sessions)) ? result.sessions : [];
    if (sessions.length === 0) {
      list.innerHTML = '<div class="empty">No sessions yet.</div>';
      return;
    }
    const current = result.current;
    sessions.forEach(s => {
      const div = document.createElement('div');
      div.className = 'list-item history-item';
      if (s.id === current) div.style.borderColor = 'var(--accent)';
      const title = document.createElement('div');
      const strong = document.createElement('strong');
      strong.textContent = s.name || s.id;
      title.appendChild(strong);
      if (s.id === current) {
        const badge = document.createElement('span');
        badge.textContent = ' (current)';
        badge.style.color = 'var(--accent)';
        title.appendChild(badge);
      }
      const meta = document.createElement('div');
      meta.className = 'history-meta';
      meta.textContent = (s.turns || 0) + ' turns';
      div.appendChild(title);
      div.appendChild(meta);
      div.addEventListener('click', async () => {
        const r = await window.pywebview.api.switch_session(s.id);
        if (r && r.success) {
          appendTerminal(r.message || ('Switched to session: ' + (s.name || s.id)), 'success');
          loadSessions();
        } else {
          appendTerminal((r && r.message) || 'Failed to switch session', 'error');
        }
      });
      const del = document.createElement('button');
      del.className = 'btn danger';
      del.textContent = 'Delete';
      del.style.marginTop = '4px';
      del.addEventListener('click', async (e) => {
        e.stopPropagation();
        if (!confirm('Delete session ' + (s.name || s.id) + '?')) return;
        const r = await window.pywebview.api.delete_session(s.id);
        appendTerminal(r && r.success ? (r.message || 'Deleted') : ((r && r.message) || 'Failed'), r && r.success ? 'success' : 'error');
        loadSessions();
      });
      div.appendChild(del);
      list.appendChild(div);
    });
  }

  async function createSessionFromUI() {
    const name = prompt('Session name (optional):');
    const r = await window.pywebview.api.create_session(name || null);
    if (r && r.success) {
      await newSession();
      appendTerminal('Session: ' + (r.name || r.id), 'log');
      loadSessions();
    } else {
      appendTerminal((r && r.message) || 'Failed to create session', 'error');
    }
  }

  async function refreshImageModels() {
    const res = await window.pywebview.api.get_image_models();
    const sel = document.getElementById('img-model');
    const cur = sel.value;
    sel.innerHTML = '';
    (res.models || []).forEach(m => {
      const o = document.createElement('option'); o.value = m; o.textContent = m; sel.appendChild(o);
    });
    if (cur && [...sel.options].some(o=>o.value===cur)) sel.value = cur;
    // loras
    const lres = await window.pywebview.api.list_loras();
    const lsel = document.getElementById('img-lora');
    const lcur = lsel.value;
    lsel.innerHTML = '<option value="">(none)</option>';
    (lres.loras || []).forEach(l => {
      const o = document.createElement('option'); o.value = l.file; o.textContent = l.name || l.file; o.dataset.version = l.version || ''; lsel.appendChild(o);
    });
    if (lcur && [...lsel.options].some(o=>o.value===lcur)) lsel.value = lcur;
  }

  async function refreshGallery() {
    const inp = document.getElementById('img-gallery-search');
    const q = inp ? inp.value : '';
    const res = await window.pywebview.api.list_gallery(q);
    const g = document.getElementById('img-gallery');
    g.innerHTML = '';
    (res.items || []).forEach(it => {
      const card = document.createElement('div');
      card.style.cssText = 'position:relative;border:1px solid var(--border);border-radius:8px;overflow:hidden;';
      const frame = document.createElement('div');
      frame.style.cssText = 'position:relative;width:100%;aspect-ratio:1/1;background:#0a0e18;overflow:hidden;';
      const img = document.createElement('img');
      img.style.cssText = 'position:absolute;top:0;left:0;width:100%;height:100%;object-fit:cover;display:block;background:#0a0e18;';
      frame.appendChild(img);
      card.appendChild(frame);
      const meta = document.createElement('div');
      meta.style.cssText = 'font-size:10px;padding:4px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;';
      meta.textContent = it.name;
      card.appendChild(meta);
      const del = document.createElement('button');
      del.textContent = '×';
      del.style.cssText = 'position:absolute;top:2px;right:2px;background:rgba(0,0,0,0.6);color:#fff;border:none;border-radius:4px;cursor:pointer;padding:0 6px;';
      del.addEventListener('click', async (e) => {
        e.stopPropagation();
        if (!confirm('Delete this image and its settings?')) return;
        await window.pywebview.api.delete_gallery_image(it.path);
        refreshGallery();
      });
      card.appendChild(del);
      card.addEventListener('click', async (e) => {
        if (e.target === del) return;
        const r = await window.pywebview.api.get_gallery_image(it.path);
        openImagePreview(it.path, it.name, r.success ? r.data_url : img.src);
      });
      g.appendChild(card);
      // load thumbnail
      window.pywebview.api.get_gallery_image(it.path).then(r => { if (r.success) img.src = r.data_url; });
    });
    if (!res.items || res.items.length === 0) g.innerHTML = '<div class="empty">No images yet.</div>';
  }

  let previewPath = '';
  let previewParams = null;

  function showPreviewParams(p) {
    const el = document.getElementById('img-preview-params');
    if (!p || Object.keys(p).length === 0) {
      el.textContent = 'No settings saved for this image.';
      return;
    }
    const parts = [];
    if (p.seed !== undefined) parts.push('seed ' + p.seed);
    if (p.width && p.height) parts.push(p.width + 'x' + p.height);
    if (p.steps) parts.push('steps ' + p.steps);
    if (p.cfg) parts.push('CFG ' + p.cfg);
    if (p.model) parts.push(p.model);
    if (p.lora_file) parts.push(p.lora_file + ' ' + (p.lora_weight ?? ''));
    if (p.strength) parts.push('strength ' + p.strength);
    el.textContent = parts.join(' · ');
  }

  function openImagePreview(path, name, src) {
    previewPath = path || '';
    previewParams = null;
    document.getElementById('img-preview-img').src = src || '';
    document.getElementById('img-preview-name').textContent = name || '';
    document.getElementById('img-preview-params').textContent = 'Loading settings...';
    document.getElementById('img-preview').style.display = 'flex';
    if (!previewPath) { showPreviewParams(null); return; }
    window.pywebview.api.get_image_params(previewPath).then(r => {
      if (previewPath !== path) return;
      previewParams = (r && r.success && r.params) || null;
      showPreviewParams(previewParams);
    });
  }
  function closeImagePreview() {
    document.getElementById('img-preview').style.display = 'none';
    document.getElementById('img-preview-img').src = '';
  }
  document.getElementById('btn-preview-close').addEventListener('click', closeImagePreview);

  const remStatus = document.getElementById('rem-status');
  const remOut = document.getElementById('rem-output');
  document.getElementById('btn-rem-list').addEventListener('click', async () => {
    const r = await window.pywebview.api.reminder_list();
    remStatus.textContent = r.success ? (r.message || 'OK') : (r.message || 'Failed');
    remOut.value = JSON.stringify(r, null, 2);
  });
  document.getElementById('btn-rem-due').addEventListener('click', async () => {
    const r = await window.pywebview.api.reminder_due();
    remStatus.textContent = r.success ? (r.message || 'OK') : (r.message || 'Failed');
    remOut.value = JSON.stringify(r, null, 2);
  });

  const compStatus = document.getElementById('comp-status');
  const compOut = document.getElementById('comp-output');
  document.getElementById('btn-comp-shot').addEventListener('click', async () => {
    const r = await window.pywebview.api.computer_screenshot(document.getElementById('comp-path').value.trim());
    compStatus.textContent = r.success ? (r.message || 'OK') : (r.message || 'Failed');
    compOut.value = r.path || JSON.stringify(r, null, 2);
  });

  const gitMsg = document.getElementById('git-status-msg');
  const gitOut = document.getElementById('git-output');
  document.getElementById('btn-git-status').addEventListener('click', async () => {
    const r = await window.pywebview.api.git_status(document.getElementById('git-path').value.trim() || '.');
    gitMsg.textContent = r.success ? (r.message || 'OK') : (r.message || 'Failed');
    gitOut.value = r.output || JSON.stringify(r, null, 2);
  });
  document.getElementById('btn-git-diff').addEventListener('click', async () => {
    const r = await window.pywebview.api.git_diff(document.getElementById('git-path').value.trim() || '.');
    gitMsg.textContent = r.success ? (r.message || 'OK') : (r.message || 'Failed');
    gitOut.value = r.output || JSON.stringify(r, null, 2);
  });
  document.getElementById('btn-git-stat').addEventListener('click', async () => {
    const r = await window.pywebview.api.git_diff_stat(document.getElementById('git-path').value.trim() || '.');
    gitMsg.textContent = r.success ? (r.message || 'OK') : (r.message || 'Failed');
    gitOut.value = r.output || JSON.stringify(r, null, 2);
  });

  const dbStatus = document.getElementById('db-status');
  const dbOut = document.getElementById('db-output');
  document.getElementById('btn-db-tables').addEventListener('click', async () => {
    const r = await window.pywebview.api.db_tables(document.getElementById('db-path').value.trim());
    dbStatus.textContent = r.success ? (r.message || 'OK') : (r.message || 'Failed');
    dbOut.value = JSON.stringify(r, null, 2);
  });
  document.getElementById('btn-db-query').addEventListener('click', async () => {
    const r = await window.pywebview.api.db_query(document.getElementById('db-path').value.trim(), document.getElementById('db-sql').value.trim());
    dbStatus.textContent = r.success ? (r.message || 'OK') : (r.message || 'Failed');
    dbOut.value = JSON.stringify(r, null, 2);
  });

  const filesStatus = document.getElementById('files-status');
  const filesText = document.getElementById('files-text');
  document.getElementById('btn-files-list').addEventListener('click', async () => {
    const path = document.getElementById('files-path').value.trim() || '.';
    filesStatus.textContent = 'Listing...';
    const r = await window.pywebview.api.list_files(path);
    filesStatus.textContent = r.success ? (r.message || 'OK') : (r.message || 'Failed');
    if (r.success && r.entries) filesText.value = r.entries.map(e => e.type + '  ' + e.name).join('\n');
  });
  document.getElementById('btn-files-read').addEventListener('click', async () => {
    const path = document.getElementById('files-path').value.trim();
    filesStatus.textContent = 'Reading...';
    const r = await window.pywebview.api.read_file_text(path);
    filesStatus.textContent = r.success ? (r.message || 'OK') : (r.message || 'Failed');
    if (r.success) filesText.value = r.text || '';
  });

  const browserStatus = document.getElementById('browser-status');
  const browserText = document.getElementById('browser-text');
  document.getElementById('btn-browser-open').addEventListener('click', async () => {
    const url = document.getElementById('browser-url').value.trim();
    browserStatus.textContent = 'Opening...';
    const r = await window.pywebview.api.browser_open(url);
    browserStatus.textContent = r.success ? (r.message || 'OK') : (r.message || 'Failed');
    if (r.success) {
      const t = await window.pywebview.api.browser_text();
      if (t.success) browserText.value = t.text || '';
    }
  });
  document.getElementById('btn-browser-shot').addEventListener('click', async () => {
    const path = document.getElementById('browser-url').value.trim();
    browserStatus.textContent = 'Screenshot...';
    const r = await window.pywebview.api.browser_screenshot_session(path);
    browserStatus.textContent = r.success ? ('Saved: ' + (r.path || '')) : (r.message || 'Failed');
  });
  document.getElementById('btn-browser-close').addEventListener('click', async () => {
    const r = await window.pywebview.api.browser_close();
    browserStatus.textContent = r.success ? 'Closed' : (r.message || 'Failed');
    browserText.value = '';
  });
  document.getElementById('btn-browser-perchance').addEventListener('click', async () => {
    const url = 'https://perchance.org/official-ai-assistant';
    document.getElementById('browser-url').value = url;
    browserStatus.textContent = 'Opening...';
    const r = await window.pywebview.api.browser_open(url);
    browserStatus.textContent = r.success ? (r.message || 'OK') : (r.message || 'Failed');
    if (r.success) {
      const t = await window.pywebview.api.browser_text();
      if (t.success) browserText.value = t.text || '';
    }
  });
  const perchanceStatus = document.getElementById('perchance-status');
  function nsfwAgeConfirmed() {
    try { if (localStorage.getItem('nsfw_age_confirmed') === '1') return true; } catch (e) {}
    const ok = window.confirm('Konten ini ditujukan untuk pengguna 18+. Konfirmasi usia?');
    if (ok) { try { localStorage.setItem('nsfw_age_confirmed', '1'); } catch (e) {} window.pywebview.api.confirm_nsfw_age(true); }
    return ok;
  }
  document.getElementById('btn-perchance-open').addEventListener('click', async () => {
    if (!nsfwAgeConfirmed()) { perchanceStatus.textContent = 'Age confirmation required'; return; }
    const url = 'https://perchance.org/official-ai-assistant';
    perchanceStatus.textContent = 'Opening...';
    const r = await window.pywebview.api.open_app_window(url);
    perchanceStatus.textContent = r.success ? (r.message || 'OK') : (r.message || 'Failed');
  });
  const mcpToolsStatus = document.getElementById('mcp-tools-status');
  const mcpChatStatus = document.getElementById('mcp-chat-status');
  const mcpOutput = document.getElementById('mcp-output');
  const mcpServer = document.getElementById('mcp-server');
  const mcpTool = document.getElementById('mcp-tool');
  function mcpFillTools(tools) {
    mcpTool.innerHTML = '';
    const placeholder = document.createElement('option');
    placeholder.value = '';
    placeholder.textContent = tools.length ? 'Pilih tool (' + tools.length + ')' : 'Tidak ada tool';
    mcpTool.appendChild(placeholder);
    tools.forEach(t => {
      const opt = document.createElement('option');
      opt.value = t.name || '';
      opt.textContent = t.name || '';
      if (t.description) opt.title = t.description;
      mcpTool.appendChild(opt);
    });
  }
  async function mcpListTools() {
    if (!mcpServer.value) { mcpToolsStatus.textContent = 'Select a server'; mcpFillTools([]); return; }
    mcpToolsStatus.textContent = 'Loading...';
    const r = await window.pywebview.api.mcp_list_tools(mcpServer.value);
    mcpOutput.value = JSON.stringify(r, null, 2);
    const tools = (r && r.success) ? (r.tools || r.items || []) : [];
    mcpFillTools(tools);
    mcpToolsStatus.textContent = r.success ? ('OK (' + tools.length + ' tools)') : (r.message || r.error || 'Failed');
  }
  mcpTool.addEventListener('change', () => {
    const opt = mcpTool.options[mcpTool.selectedIndex];
    if (mcpTool.value && opt && opt.title) mcpToolsStatus.textContent = opt.title;
  });
  async function mcpLoadServers() {
    const r = await window.pywebview.api.list_integrations();
    const items = r.items || r.integrations || [];
    mcpServer.innerHTML = '';
    items.forEach(it => {
      const opt = document.createElement('option');
      opt.value = it.name;
      opt.textContent = it.name;
      mcpServer.appendChild(opt);
    });
    await mcpListTools();
  }
  mcpServer.addEventListener('change', mcpListTools);
  document.getElementById('mcp-refresh').addEventListener('click', mcpLoadServers);
  document.getElementById('mcp-list-tools').addEventListener('click', mcpListTools);
  document.getElementById('mcp-call').addEventListener('click', async () => {
    const tool = mcpTool.value.trim();
    if (!mcpServer.value) { mcpToolsStatus.textContent = 'Select a server'; return; }
    if (!tool) { mcpToolsStatus.textContent = 'Pilih tool dulu'; return; }
    let args = {};
    const raw = document.getElementById('mcp-args').value.trim();
    if (raw) { try { args = JSON.parse(raw); } catch (e) { mcpToolsStatus.textContent = 'Bad JSON'; return; } }
    mcpToolsStatus.textContent = 'Calling...';
    const r = await window.pywebview.api.mcp_call_tool(mcpServer.value, tool, args);
    mcpOutput.value = JSON.stringify(r, null, 2);
    mcpToolsStatus.textContent = r.success ? 'OK' : (r.message || r.error || 'Failed');
    mcpChatOutput.value += 'Tool ' + tool + ': ' + JSON.stringify(r) + '\n\n';
    mcpSaveChat();
    mcpScrollChat();
  });
  document.getElementById('mcp-set-key').addEventListener('click', async () => {
    if (!mcpServer.value) { mcpToolsStatus.textContent = 'Select a server'; return; }
    const key = window.prompt('Codebuff API key');
    if (!key) return;
    mcpToolsStatus.textContent = 'Saving...';
    const r = await window.pywebview.api.set_integration_env(mcpServer.value, 'CODEBUFF_API_KEY', key);
    mcpToolsStatus.textContent = r.success ? 'Saved' : (r.message || 'Failed');
  });
  const mcpChatOutput = document.getElementById('mcp-chat-output');
  const mcpChatModel = document.getElementById('mcp-chat-model');
  async function mcpLoadModels() {
    const r = await window.pywebview.api.list_proxy_models();
    const models = (r && r.models) ? r.models : [];
    mcpChatModel.innerHTML = '';
    const autoOpt = document.createElement('option');
    autoOpt.value = 'auto';
    autoOpt.textContent = 'auto';
    mcpChatModel.appendChild(autoOpt);
    models.forEach(m => {
      const opt = document.createElement('option');
      opt.value = m;
      opt.textContent = m;
      mcpChatModel.appendChild(opt);
    });
    try {
      const saved = localStorage.getItem('mcp_chat_model');
      if (saved) mcpChatModel.value = saved;
    } catch (e) {}
  }
  mcpChatModel.addEventListener('change', () => {
    try { localStorage.setItem('mcp_chat_model', mcpChatModel.value); } catch (e) {}
  });
  try {
    const savedChat = localStorage.getItem('mcp_chat_history');
    if (savedChat) mcpChatOutput.value = savedChat;
  } catch (e) {}
  function mcpSaveChat() {
    try { localStorage.setItem('mcp_chat_history', mcpChatOutput.value); } catch (e) {}
  }
  function mcpScrollChat() {
    mcpChatOutput.scrollTop = mcpChatOutput.scrollHeight;
  }
  document.getElementById('mcp-chat-clear').addEventListener('click', () => {
    mcpChatOutput.value = '';
    mcpSaveChat();
  });
  document.getElementById('mcp-chat-export').addEventListener('click', () => {
    const blob = new Blob([mcpChatOutput.value], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'mcp-chat-transcript.txt';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  });
  document.getElementById('mcp-chat-input').addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      document.getElementById('mcp-chat-send').click();
    }
  });
  document.getElementById('mcp-chat-send').addEventListener('click', async () => {
    const prompt = document.getElementById('mcp-chat-input').value.trim();
    if (!prompt) return;
    mcpChatOutput.value += 'You: ' + prompt + '\n';
    document.getElementById('mcp-chat-input').value = '';
    mcpChatStatus.textContent = 'Sending...';
    mcpScrollChat();
    const model = mcpChatModel.value || 'auto';
    let r = null;
    for (let attempt = 0; attempt < 2; attempt++) {
      r = await window.pywebview.api.agent_chat(prompt, model);
      if (r && r.success) break;
      await new Promise(res => setTimeout(res, 500));
    }
    const text = (r && (r.answer || r.text || r.message)) ? (r.answer || r.text || r.message) : JSON.stringify(r);
    mcpChatOutput.value += 'Assistant: ' + text + '\n\n';
    mcpChatStatus.textContent = r && r.success ? 'OK' : (r && (r.message || r.error) ? (r.message || r.error) : 'Failed');
    mcpSaveChat();
    mcpScrollChat();
  });
  mcpLoadModels();
  const mcpProxyStatus = document.getElementById('mcp-proxy-status');
  async function mcpUpdateProxyStatus() {
    const r = await window.pywebview.api.get_service_status();
    if (r && r.proxy) {
      mcpProxyStatus.textContent = 'Proxy: online (' + (r.proxy_models || 0) + ' models)';
      mcpProxyStatus.style.color = '#22c55e';
    } else {
      mcpProxyStatus.textContent = 'Proxy: offline';
      mcpProxyStatus.style.color = '#ef4444';
    }
  }
  mcpUpdateProxyStatus();
  setInterval(mcpUpdateProxyStatus, 5000);
  mcpLoadServers();
  document.getElementById('btn-perchance-screenshot').addEventListener('click', async () => {
    perchanceStatus.textContent = 'Capturing...';
    const r = await window.pywebview.api.capture_window_screenshot('Perchance');
    perchanceStatus.textContent = r.success ? (r.path || 'OK') : (r.message || 'Failed');
  });
  document.getElementById('btn-preview-settings').addEventListener('click', () => {
    if (!previewParams) return;
    const setText = (id, v) => {
      if (v === undefined || v === null || v === '') return;
      const el = document.getElementById(id);
      if (!el) return;
      el.value = String(v);
      el.dispatchEvent(new Event('input'));
    };
    const setOption = (id, v) => {
      if (v === undefined || v === null || v === '') return;
      const el = document.getElementById(id);
      if (!el) return;
      const val = String(v);
      if (!Array.from(el.options).some(o => o.value === val)) return;
      el.value = val;
    };
    setText('img-prompt', previewParams.prompt);
    setText('img-neg', previewParams.negative_prompt);
    setOption('img-w', previewParams.width);
    setOption('img-h', previewParams.height);
    setOption('img-steps', previewParams.steps);
    setOption('img-cfg', previewParams.cfg);
    setOption('img-lora', previewParams.lora_file);
    setOption('img-lora-strength', previewParams.lora_weight);
    setOption('img-strength', previewParams.strength);
    setText('img-input', previewParams.image);
    setImageSeed(previewParams.seed);
    const status = document.getElementById('img-status');
    if (status) status.textContent = 'Settings loaded. Press Generate to repeat.';
    closeImagePreview();
  });
  document.getElementById('btn-preview-generate').addEventListener('click', () => {
    if (!previewParams) return;
    document.getElementById('btn-preview-settings').click();
    generateImagePanel();
  });
  document.getElementById('btn-preview-img2img').addEventListener('click', () => {
    if (previewPath) {
      const input = document.getElementById('img-input');
      input.value = previewPath;
      input.dispatchEvent(new Event('input'));
    }
    closeImagePreview();
  });
  document.getElementById('img-preview').addEventListener('click', (e) => {
    if (e.target.id === 'img-preview') closeImagePreview();
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeImagePreview(); });

  function setImageSeed(value) {
    if (value === null || value === undefined) return;
    const sel = document.getElementById('img-seed');
    const val = String(value);
    let found = Array.from(sel.options).some(o => o.value === val);
    if (!found) sel.add(new Option(val, val));
    sel.value = val;
  }

  async function refreshQueue() {
    const res = await window.pywebview.api.list_image_jobs();
    const q = document.getElementById('img-queue');
    q.innerHTML = '';
    (res.jobs || []).slice().reverse().forEach(j => {
      const div = document.createElement('div');
      div.className = 'list-item';
      div.style.display = 'flex';
      div.style.alignItems = 'center';
      div.style.gap = '6px';
      const info = document.createElement('span');
      info.style.flex = '1';
      let txt = j.id.slice(-6) + ' • ' + j.status;
      if (j.result) {
        if (j.result.success) txt += ' • ' + (j.result.path || '').split('/').pop();
        else txt += ' • ' + (j.result.message || 'error');
      }
      info.textContent = txt;
      div.appendChild(info);
      if (j.status === 'running') {
        const prog = document.createElement('progress');
        prog.style.width = '60px';
        div.appendChild(prog);
      }
      if (j.status === 'queued' || j.status === 'running') {
        const cancel = document.createElement('button');
        cancel.textContent = '×';
        cancel.style.cssText = 'background:transparent;border:none;color:var(--muted);cursor:pointer;padding:0 4px;';
        cancel.addEventListener('click', async (e) => {
          e.stopPropagation();
          await window.pywebview.api.cancel_image_job(j.id);
          refreshQueue();
        });
        div.appendChild(cancel);
      }
      if (j.result && j.result.success && j.result.path) {
        div.style.cursor = 'pointer';
        div.addEventListener('click', () => {
          refreshGallery();
          if (j.result.seed != null) setImageSeed(j.result.seed);
        });
      }
      q.appendChild(div);
    });
    if (!res.jobs || res.jobs.length === 0) q.innerHTML = '<div class="empty">No jobs.</div>';
  }

  async function generateImagePanel() {
    const params = {
      prompt: document.getElementById('img-prompt').value.trim(),
      model: document.getElementById('img-model').value,
      width: document.getElementById('img-w').value,
      height: document.getElementById('img-h').value,
      steps: document.getElementById('img-steps').value,
      cfg: document.getElementById('img-cfg').value,
      seed: document.getElementById('img-seed').value.trim(),
      count: document.getElementById('img-count').value,
      negative_prompt: document.getElementById('img-neg').value.trim(),
      image: document.getElementById('img-input').value.trim(),
      strength: document.getElementById('img-strength').value,
      lora_file: document.getElementById('img-lora').value,
      lora_weight: document.getElementById('img-lora-strength').value,
    };
    const lsel = document.getElementById('img-lora');
    const opt = lsel.options[lsel.selectedIndex];
    if (opt && opt.dataset && opt.dataset.version) params.lora_version = opt.dataset.version;
    const status = document.getElementById('img-status');
    status.textContent = 'Queued...';
    const r = await window.pywebview.api.enqueue_image_job(params);
    if (!r.success) { status.textContent = r.message || 'Failed to queue'; return; }
    status.textContent = 'Queued: ' + r.job_id.slice(-6);
    // poll
    const poll = setInterval(async () => {
      refreshQueue();
      const jr = await window.pywebview.api.get_image_job(r.job_id);
      if (!jr.success) return;
      const st = jr.job.status;
      status.textContent = 'Status: ' + st;
      if (st === 'done' || st === 'error' || st === 'cancelled') {
        clearInterval(poll);
        if (st === 'cancelled') {
          status.textContent = 'Cancelled.';
        } else if (jr.job.result && jr.job.result.success) {
          status.textContent = 'Done: ' + (jr.job.result.path || '').split('/').pop();
          if (jr.job.result.seed != null) setImageSeed(jr.job.result.seed);
        } else {
          status.textContent = 'Error: ' + ((jr.job.result && jr.job.result.message) || 'unknown');
        }
        refreshQueue();
        refreshGallery();
      }
    }, 1500);
    refreshQueue();
  }

  async function saveSession() {
    const content = terminal.innerText;
    const result = await window.pywebview.api.save_session(content);
    appendTerminal(result.success ? `Saved: ${result.path}` : result.message, result.success ? 'success' : 'error');
  }

  async function newSession() {
    window.currentRunId = null;
    try { await window.pywebview.api.clear_conversation(); } catch (e) {}
    if (isProcessing) {
      cancelledByUser = true;
      try { await window.pywebview.api.cancel_query(); } catch (e) {}
    }
    terminal.innerHTML = '';
    promptInput.value = '';
    promptInput.style.height = 'auto';
    isProcessing = false;
    sendBtn.disabled = false;
    promptInput.disabled = false;
    cancelBtn.style.display = 'none';
    appendTerminal('New session started.', 'log');
  }

  async function copyChat() {
    try {
      const result = await window.pywebview.api.copy_to_clipboard(terminal.innerText);
      appendTerminal(result.success ? 'Copied chat text.' : result.message, result.success ? 'success' : 'error');
    } catch (e) {
      appendTerminal('Copy failed: ' + e, 'error');
    }
  }

  const ctxMenu = document.getElementById('ctx-menu');
  terminal.addEventListener('contextmenu', (e) => {
    e.preventDefault();
    ctxMenu.style.left = e.clientX + 'px';
    ctxMenu.style.top = e.clientY + 'px';
    ctxMenu.style.display = 'block';
  });
  document.addEventListener('click', () => { ctxMenu.style.display = 'none'; });
  document.getElementById('ctx-copy').addEventListener('click', () => {
    ctxMenu.style.display = 'none';
    copyChat();
  });

  function showPendingConfirmation(message, pendingId) {
    appendTerminal(message, 'warning');
    const div = document.createElement('div');
    div.className = 'terminal-line';
    div.style.display = 'flex';
    div.style.gap = '8px';
    div.style.marginTop = '4px';
    const btnCont = document.createElement('button');
    btnCont.textContent = 'Continue';
    btnCont.className = 'btn primary';
    const btnCancel = document.createElement('button');
    btnCancel.textContent = 'Cancel';
    btnCancel.className = 'btn danger';
    div.appendChild(btnCont);
    div.appendChild(btnCancel);
    terminal.appendChild(div);
    terminal.scrollTop = terminal.scrollHeight;
    let continueClicked = false;
    btnCont.addEventListener('click', async () => {
      if (continueClicked) return;
      continueClicked = true;
      btnCont.disabled = true;
      btnCancel.disabled = true;
      div.remove();
      isProcessing = true;
      sendBtn.disabled = true;
      promptInput.disabled = true;
      cancelBtn.style.display = 'inline-block';
      try {
        const r = await window.pywebview.api.confirm_pending(pendingId);
        if (r.error) appendTerminal(r.error, 'error');
        if (r.output) {
          if (r.success) appendAnswer(r.output);
          else appendTerminal(r.output, 'error');
        }
        if (!r.output && !r.error) appendTerminal(r.message || 'Done.', r.success ? 'success' : 'error');
      } catch (e) {
        appendTerminal('Error: ' + e.message, 'error');
      } finally {
        isProcessing = false;
        sendBtn.disabled = false;
        promptInput.disabled = false;
        cancelBtn.style.display = 'none';
        loadHistory();
      }
    });
    let cancelClicked = false;
    btnCancel.addEventListener('click', async () => {
      if (cancelClicked || continueClicked) return;
      cancelClicked = true;
      btnCont.disabled = true;
      btnCancel.disabled = true;
      div.remove();
      try { await window.pywebview.api.cancel_pending(pendingId); } catch (e) {}
      appendTerminal('Cancelled.', 'error');
    });
  }

  async function sendQuery() {
    if (isProcessing) return;
    const query = promptInput.value.trim();
    if (!query) return;
    isProcessing = true;
    cancelledByUser = false;
    sendBtn.disabled = true;
    promptInput.disabled = true;
    cancelBtn.style.display = 'inline-block';
    appendTerminal(`$ ${query}`, 'cmd');
    promptInput.value = '';
    promptInput.style.height = 'auto';

    const options = { mode: currentMode };

    try {
      const result = await window.pywebview.api.run_query(query, options);
      if (!cancelledByUser) {
        if (result.mode) setMode(result.mode);
        if (result.tab) switchTab(result.tab);
        if (result.action === 'new_session') { isProcessing = false; sendBtn.disabled = false; promptInput.disabled = false; cancelBtn.style.display = 'none'; await newSession(); return; }
        if (result.action === 'save_session') { await saveSession(); return; }
        if (result.needs_confirmation) { showPendingConfirmation(result.message, result.pending_id); return; }
        if (result.prompt_text) insertPrompt(result.prompt_text);
        if (result.error) appendTerminal(result.error, 'error');
        if (result.output) {
          if (result.success) appendAnswer(result.output);
          else appendTerminal(result.output, 'error');
        }
        if (!result.output && !result.error) appendTerminal(result.message || 'Done.', result.success ? 'success' : 'error');
      }
    } catch (e) {
      if (!cancelledByUser) appendTerminal('Error: ' + e.message, 'error');
    } finally {
      isProcessing = false;
      sendBtn.disabled = false;
      promptInput.disabled = false;
      cancelBtn.style.display = 'none';
      promptInput.focus();
      loadHistory();
    }
  }

  async function runAgent() {
    if (isProcessing) return;
    const query = promptInput.value.trim();
    if (!query) return;
    isProcessing = true;
    cancelledByUser = false;
    sendBtn.disabled = true;
    promptInput.disabled = true;
    cancelBtn.style.display = 'inline-block';
    appendTerminal(`$ ${query}`, 'cmd');
    promptInput.value = '';
    promptInput.style.height = 'auto';
    try {
      const result = await window.pywebview.api.run_agent(query);
      if (!cancelledByUser) {
        if (result.error) appendTerminal(result.error, 'error');
        if (result.output) {
          if (result.success) appendAnswer(result.output);
          else appendTerminal(result.output, 'error');
        }
        if (!result.output && !result.error) appendTerminal(result.message || 'Done.', result.success ? 'success' : 'error');
      }
    } catch (e) {
      if (!cancelledByUser) appendTerminal('Error: ' + e.message, 'error');
    } finally {
      isProcessing = false;
      sendBtn.disabled = false;
      promptInput.disabled = false;
      cancelBtn.style.display = 'none';
      promptInput.focus();
      loadHistory();
    }
  }

  async function runCommand() {
    if (isProcessing) return;
    const query = promptInput.value.trim();
    if (!query) return;
    isProcessing = true;
    cancelledByUser = false;
    sendBtn.disabled = true;
    promptInput.disabled = true;
    cancelBtn.style.display = 'inline-block';
    appendTerminal(`$ ${query}`, 'cmd');
    promptInput.value = '';
    promptInput.style.height = 'auto';
    try {
      const result = await window.pywebview.api.run_command(query);
      if (result.needs_confirmation) {
        isProcessing = false;
        sendBtn.disabled = false;
        promptInput.disabled = false;
        cancelBtn.style.display = 'none';
        showPendingConfirmation(result.message, result.pending_id);
        return;
      }
      if (!cancelledByUser) {
        if (result.error) appendTerminal(result.error, 'error');
        if (result.output) appendTerminal(result.output, result.success ? 'output' : 'error');
        if (!result.output && !result.error) appendTerminal(result.message || 'Done.', result.success ? 'success' : 'error');
      }
    } catch (e) {
      if (!cancelledByUser) appendTerminal('Error: ' + e.message, 'error');
    } finally {
      if (!isProcessing) return;
      isProcessing = false;
      sendBtn.disabled = false;
      promptInput.disabled = false;
      cancelBtn.style.display = 'none';
      promptInput.focus();
      loadHistory();
    }
  }

  function handleSend() {
    if (currentMode === 'command') runCommand();
    else if (currentMode === 'agent') runAgent();
    else sendQuery();
  }

  async function cancelQuery() {
    cancelledByUser = true;
    try {
      const r = await window.pywebview.api.cancel_query();
      if (!r || !r.success) cancelledByUser = false;
    } catch (e) { cancelledByUser = false; }
  }
  cancelBtn.addEventListener('click', cancelQuery);
  document.getElementById('btn-save-models').addEventListener('click', saveModelConfig);
  document.getElementById('btn-refresh-models').addEventListener('click', () => loadModelConfig(true));

  promptInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  });
  promptInput.addEventListener('input', () => {
    promptInput.style.height = 'auto';
    promptInput.style.height = Math.min(promptInput.scrollHeight, 140) + 'px';
  });
  sendBtn.addEventListener('click', handleSend);

  // Image panel wiring
  const imgInputEl = document.getElementById('img-input');
  async function updateImgInputPreview() {
    const wrap = document.getElementById('img-input-preview');
    const thumb = document.getElementById('img-input-thumb');
    const nameEl = document.getElementById('img-input-name');
    const path = (imgInputEl.value || '').trim();
    const r = path ? await window.pywebview.api.get_gallery_image(path) : null;
    const ok = !!(r && r.success && r.data_url);
    if (ok) thumb.src = r.data_url; else thumb.removeAttribute('src');
    nameEl.textContent = ok ? path.split(/[\\/]/).pop() : '';
    wrap.style.display = ok ? 'block' : 'none';
  }
  if (imgInputEl) imgInputEl.addEventListener('input', () => {
    const w = document.getElementById('img-strength-wrap');
    if (w) w.style.display = imgInputEl.value.trim() ? 'block' : 'none';
    updateImgInputPreview();
  });
  const btnImgGen = document.getElementById('btn-img-generate');
  if (btnImgGen) btnImgGen.addEventListener('click', generateImagePanel);
  const btnImgCancel = document.getElementById('btn-img-cancel');
  if (btnImgCancel) btnImgCancel.addEventListener('click', async () => {
    const status = document.getElementById('img-status');
    const r = await window.pywebview.api.cancel_image_job();
    if (status) status.textContent = r && r.success ? 'Cancelled.' : (r && r.message) || 'Nothing to cancel.';
    refreshQueue();
  });
  const btnImgPick = document.getElementById('btn-img-pick');
  if (btnImgPick) btnImgPick.addEventListener('click', async () => {
    const path = await window.pywebview.api.pick_image_path();
    if (path) { imgInputEl.value = path; imgInputEl.dispatchEvent(new Event('input')); }
  });
  const btnGalleryFinder = document.getElementById('btn-gallery-finder');
  if (btnGalleryFinder) btnGalleryFinder.addEventListener('click', async () => {
    const status = document.getElementById('img-status');
    const r = await window.pywebview.api.open_gallery_folder();
    if (status) status.textContent = r && r.success ? 'Folder opened: ' + r.path : (r && r.message) || 'Could not open folder.';
  });
  const btnImgRefresh = document.getElementById('btn-img-refresh');
  if (btnImgRefresh) btnImgRefresh.addEventListener('click', async () => { await refreshImageModels(); await refreshGallery(); await refreshQueue(); });
  const btnSessionNew = document.getElementById('btn-session-new');
  if (btnSessionNew) btnSessionNew.addEventListener('click', createSessionFromUI);
  const btnSessionRefresh = document.getElementById('btn-session-refresh');
  if (btnSessionRefresh) btnSessionRefresh.addEventListener('click', loadSessions);

  const gallerySearch = document.getElementById('img-gallery-search');
  if (gallerySearch) gallerySearch.addEventListener('input', () => refreshGallery());

  let initialized = false;
  function initApp() {
    if (initialized) return;
    if (!window.pywebview || !window.pywebview.api) {
      setTimeout(initApp, 500);
      return;
    }
    initialized = true;
    appendTerminal('AI Agent Kolaborasi ready.', 'success');
    appendTerminal("Type a question. Type 'help' to see simple commands.", 'log');
    checkStatus();
    setInterval(checkStatus, 10000);
    loadHistory();
    loadSessions();
    refreshImageModels();
    refreshGallery();
    refreshQueue();
  }
  window.addEventListener('pywebviewready', initApp);
  setTimeout(initApp, 800);
</script>
</body>
</html>
"""


def main():
    (Path(__file__).resolve().parent / "outputs").mkdir(exist_ok=True)
    global main_window
    api = Api()
    try:
        env = {"FREEBUFF_PROJECT_ROOT": os.getcwd(), "FREEBUFF_ORCHESTRATOR_URL": "http://127.0.0.1:55706"}
        extra_dirs = [str(Path.home() / ".npm-global" / "bin"), str(Path.home() / ".local" / "bin"), "/usr/local/bin", "/opt/homebrew/bin"]
        existing = os.environ.get("PATH", "").split(os.pathsep)
        env["PATH"] = os.pathsep.join([os.environ.get("PATH", "")] + [d for d in extra_dirs if d not in existing])
        api.add_integration("freebuff", "npx", ["-y", "freebuff-mcp", "serve"], env, True)
        resolve_server = os.environ.get("RESOLVE_SERVER_PATH", "/Volumes/SangHarun05/MCP SENDIRI/packages/resolve-server/dist/index.js")
        if os.path.exists(resolve_server):
            api.add_integration("resolve", "node", [resolve_server], {"RESOLVE_PYTHON": "python3"}, True)
    except Exception:
        pass
    window = webview.create_window(
        "AI Agent Kolaborasi",
        html=HTML,
        width=1280,
        height=820,
        min_size=(900, 600),
        text_select=True,
        js_api=api,
    )
    if os.getenv("TEST_MCP"):
        def _dbg():
            import time
            time.sleep(6)
            print("SERVERS", api.list_integrations(), flush=True)
            time.sleep(1)
            print("TOOLS", api.mcp_list_tools("freebuff"), flush=True)
            time.sleep(1)
            print("STATUS", api.mcp_call_tool("freebuff", "freebuff_status", {}), flush=True)
            time.sleep(1)
            print("CHAT", api.agent_chat("Say hello in one sentence.", "auto"), flush=True)
        import threading
        threading.Thread(target=_dbg, daemon=True).start()
    webview.start(debug=False, storage_path=str(Path.home() / ".ai-agent-kolaborasi"))


if __name__ == "__main__":
    main()
