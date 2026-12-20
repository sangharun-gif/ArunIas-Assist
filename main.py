#!/usr/bin/env python3
"""AI Agent Kolaborasi — Standalone Portable Application.

A self-contained, portable AI agent orchestrator with:
- Skill routing (embedding + token overlap fallback)
- Fallback chain (freellmpool → OpenRouter → keyless → cloud → local)
- Cost tracking with monthly budget enforcement
- Circuit breakers per source
- Semantic skill matching (sentence-transformers, CPU-only)
- SQLite chat history

Usage:
    python3 main.py "pertanyaan atau tugas"
    python3 main.py --scan
    python3 main.py --bench
    python3 main.py --skills
    python3 main.py --quorum "tugas"
"""

import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time

# Ensure we can find our modules regardless of working directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE_DIR, "src")
sys.path.insert(0, SRC_DIR)

from ai_agent_kolaborasi.core import adapters, cache, skills as smod
import shared_tools
from ai_agent_kolaborasi.core import run_log as rlog
from ai_agent_kolaborasi.core import benchmark as bmod
from ai_agent_kolaborasi.core import quorum as qmod
from ai_agent_kolaborasi.core.sources import validate_sources_file

# Validate sources.json at startup (fail fast on bad config)
validate_sources_file()

# Config paths relative to BASE_DIR
SOURCES_FILE = os.path.join(BASE_DIR, "sources.json")
FALLBACK_FILE = os.path.join(BASE_DIR, "fallback.yaml")
OUT_DIR = os.path.join(BASE_DIR, "outputs")
os.makedirs(OUT_DIR, exist_ok=True)
_BG_PROCS = {}


def _save(task: str, answer: str, model: str) -> str:
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    p = os.path.join(OUT_DIR, f"out-{ts}.txt")
    with open(p, "w", encoding="utf-8") as f:
        f.write(f"task: {task}\nmodel: {model}\n\n{answer}\n")
    return p


def _user_request(task: str) -> str:
    """Ambil hanya pertanyaan pengguna, tanpa instruksi pembungkus."""
    text = task or ""
    for marker in ("User request:\n", "User request:", "Pertanyaan atau permintaan pengguna:\n"):
        if marker in text:
            return text.split(marker)[-1].strip()
    return text.strip()


def _parse_tool_call(text: str):
    text = (text or "").strip()
    candidates = [text]
    m = re.search(r"\{.*\}", text, re.S)
    if m and m.group(0) != text:
        candidates.append(m.group(0))
    for c in candidates:
        try:
            obj = json.loads(c)
        except Exception:
            continue
        if isinstance(obj, dict) and "tool" in obj:
            return obj
    return None


def _confirm_command(cmd: str) -> bool:
    # Non-interactive (e.g. called from pywebview): auto-approve to avoid blocking.
    if not sys.stdin.isatty():
        return True
    print(f"Jalankan perintah ini? {cmd}")
    try:
        return input("[y/N]: ").strip().lower() in ("y", "yes", "ya")
    except EOFError:
        return False


def _is_dangerous_command(cmd: str) -> bool:
    return shared_tools.check_command_safety(cmd) is not None

def _ssl_context():
    try:
        import certifi
        import ssl
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return None


def _http_get(url, timeout=20, headers=None, max_bytes=None):
    import urllib.request
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "Arunias/1.0"})
    with urllib.request.urlopen(req, timeout=timeout, context=_ssl_context()) as r:
        if max_bytes:
            data = r.read(max_bytes)
        else:
            data = r.read()
        info = {}
        try:
            info = dict(r.headers)
        except Exception:
            info = {}
        status = getattr(r, "status", None)
        if status is None:
            try:
                status = r.getcode()
            except Exception:
                status = 200
    return data, info, (status or 200)


def _git_target(path):
    path = str(path or ".").strip() or "."
    if os.path.isfile(path):
        return os.path.dirname(path) or ".", os.path.basename(path)
    return path, None


def _search_files(pattern, path, regex=False, limit=50):
    pattern = str(pattern or "").strip()
    path = str(path or ".").strip() or "."
    if not pattern:
        return {"error": "Empty pattern"}
    try:
        rx = re.compile(pattern, re.I) if regex else None
    except Exception as e:
        return {"error": f"bad regex: {e}"}
    matches = []
    try:
        for fp in _walk_files(path):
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
    except Exception as e:
        return {"error": str(e)}
    return {"ok": True, "pattern": pattern, "path": path, "matches": matches, "count": len(matches)}


def _walk_files(path):
    skip = {".git", "node_modules", "__pycache__", ".venv", "venv"}
    if os.path.isfile(path):
        yield path
        return
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in skip]
        for fn in files:
            yield os.path.join(root, fn)


_BROWSER_SESSION = {}

def _close_browser_session():
    global _BROWSER_SESSION
    sess = _BROWSER_SESSION or {}
    for key in ("page", "browser"):
        obj = sess.get(key)
        try:
            if obj is not None:
                obj.close()
        except Exception:
            pass
    pw = sess.get("pw")
    try:
        if pw is not None:
            pw.stop()
    except Exception:
        pass
    _BROWSER_SESSION = {}

def _dispatch_new_tools(name, args):
    # Git summary tools
    if name in ("git_diff_stat",):
        cwd, _ = _git_target(args.get("path", "."))
        try:
            r = subprocess.run(["git", "diff", "--stat"], cwd=cwd, capture_output=True, text=True, timeout=60)
            if r.returncode != 0:
                return {"error": (r.stderr or "git diff stat failed").strip()}
            return {"ok": True, "path": cwd, "output": (r.stdout or "").strip() or "No changes"}
        except Exception as e:
            return {"error": str(e)}
    if name in ("git_summary",):
        cwd, _ = _git_target(args.get("path", "."))
        try:
            status = subprocess.run(["git", "status", "--short", "--branch"], cwd=cwd, capture_output=True, text=True, timeout=30)
            diff = subprocess.run(["git", "diff", "--stat"], cwd=cwd, capture_output=True, text=True, timeout=60)
            log = subprocess.run(["git", "log", "--oneline", "-n", "5"], cwd=cwd, capture_output=True, text=True, timeout=30)
            parts = []
            if (status.stdout or "").strip():
                parts.append("STATUS:\n" + status.stdout.strip())
            if (diff.stdout or "").strip():
                parts.append("DIFF STAT:\n" + diff.stdout.strip())
            if (log.stdout or "").strip():
                parts.append("RECENT COMMITS:\n" + log.stdout.strip())
            return {"ok": True, "path": cwd, "output": "\n\n".join(parts) or "Clean working tree"}
        except Exception as e:
            return {"error": str(e)}

    # Reminders
    if name == "reminder_add":
        text = str(args.get("text", args.get("reminder", ""))).strip()
        when = str(args.get("when", "")).strip()
        if not text:
            return {"error": "Empty reminder text"}
        try:
            rpath = os.path.join(OUT_DIR, "reminders.json")
            os.makedirs(OUT_DIR, exist_ok=True)
            items = []
            if os.path.exists(rpath):
                items = json.loads(open(rpath, encoding="utf-8").read() or "[]")
            rid = f"r{int(time.time() * 1000)}"
            items.append({"id": rid, "text": text, "when": when, "created": time.time()})
            with open(rpath, "w", encoding="utf-8") as f:
                json.dump(items, f, ensure_ascii=False, indent=2)
            return {"ok": True, "id": rid}
        except Exception as e:
            return {"error": str(e)}
    if name == "reminder_list":
        try:
            rpath = os.path.join(OUT_DIR, "reminders.json")
            items = json.loads(open(rpath, encoding="utf-8").read() or "[]") if os.path.exists(rpath) else []
            return {"ok": True, "items": items, "count": len(items)}
        except Exception as e:
            return {"error": str(e)}
    if name == "reminder_remove":
        rid = str(args.get("id", "")).strip()
        if not rid:
            return {"error": "Empty id"}
        try:
            rpath = os.path.join(OUT_DIR, "reminders.json")
            items = json.loads(open(rpath, encoding="utf-8").read() or "[]") if os.path.exists(rpath) else []
            new = [x for x in items if x.get("id") != rid]
            if len(new) == len(items):
                return {"error": "Reminder not found"}
            with open(rpath, "w", encoding="utf-8") as f:
                json.dump(new, f, ensure_ascii=False, indent=2)
            return {"ok": True}
        except Exception as e:
            return {"error": str(e)}
    if name == "reminder_due":
        try:
            rpath = os.path.join(OUT_DIR, "reminders.json")
            items = json.loads(open(rpath, encoding="utf-8").read() or "[]") if os.path.exists(rpath) else []
            now = time.time()
            due = []
            for x in items:
                when = x.get("when", "")
                try:
                    if when == "" or float(when) <= now:
                        due.append(x)
                except Exception:
                    due.append(x)
            return {"ok": True, "items": due, "count": len(due)}
        except Exception as e:
            return {"error": str(e)}

    # Documents / site / spreadsheet via shared module
    if name == "create_document":
        return shared_tools.create_document(str(args.get("path", "")).strip(), str(args.get("title", "")).strip(), str(args.get("content", args.get("text", ""))), OUT_DIR)
    if name == "create_presentation":
        return shared_tools.create_presentation(str(args.get("path", "")).strip(), str(args.get("title", "")).strip(), args.get("slides", args.get("content", [])), OUT_DIR)
    if name == "create_spreadsheet":
        return shared_tools.create_spreadsheet(str(args.get("path", "")).strip(), args.get("rows", args.get("data", [])), OUT_DIR, str(args.get("sheet", "Sheet1") or "Sheet1"))
    if name == "create_site":
        return shared_tools.create_site(str(args.get("path", "")).strip(), str(args.get("title", "")).strip(), str(args.get("content", args.get("html", ""))), OUT_DIR)

    # Database read-only
    if name == "db_tables":
        return shared_tools.db_tables(str(args.get("path", args.get("db", ""))).strip())
    if name == "db_query":
        return shared_tools.db_query(str(args.get("path", args.get("db", ""))).strip(), str(args.get("sql", args.get("query", ""))).strip())

    # Browser interactive
    global _BROWSER_SESSION
    if name == "browser_open":
        url = str(args.get("url", "")).strip()
        if not url:
            return {"error": "Empty URL"}
        if not shared_tools.url_allowed(url):
            return {"error": "Only http/https/data URLs are allowed"}
        return shared_tools.browser_open(_BROWSER_SESSION, url)
    if name == "browser_click":
        return shared_tools.browser_click(_BROWSER_SESSION, str(args.get("selector", args.get("target", ""))).strip())
    if name == "browser_fill":
        return shared_tools.browser_fill(_BROWSER_SESSION, str(args.get("selector", "")).strip(), str(args.get("text", args.get("value", ""))))
    if name == "browser_press":
        return shared_tools.browser_press(_BROWSER_SESSION, str(args.get("key", "")))
    if name == "browser_text":
        return shared_tools.browser_text(_BROWSER_SESSION)
    if name in ("browser_screenshot_session", "browser_shot"):
        return shared_tools.browser_screenshot_session(_BROWSER_SESSION, str(args.get("path", "")).strip(), OUT_DIR)
    if name == "browser_close":
        return shared_tools.close_browser(_BROWSER_SESSION)

    # Computer tools
    if name == "computer_screenshot":
        return shared_tools.computer_screenshot(str(args.get("path", "")).strip(), OUT_DIR)
    if name in ("computer_click", "computer_type", "computer_key"):
        if os.environ.get("ARUNIAS_COMPUTER_CONTROL") != "1":
            return {"error": "Computer control disabled (set ARUNIAS_COMPUTER_CONTROL=1)"}
        if name == "computer_click":
            x = int(args.get("x", 0) or 0)
            y = int(args.get("y", 0) or 0)
            try:
                script = f'tell application "System Events" to click at {{{x}, {y}}}'
                r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=10)
                if r.returncode != 0:
                    return {"error": (r.stderr or "click failed").strip()}
                return {"ok": True}
            except Exception as e:
                return {"error": str(e)}
        if name == "computer_type":
            text = str(args.get("text", args.get("value", "")))
            try:
                script = 'tell application "System Events" to keystroke ' + json.dumps(text)
                r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=10)
                if r.returncode != 0:
                    return {"error": (r.stderr or "type failed").strip()}
                return {"ok": True}
            except Exception as e:
                return {"error": str(e)}
        if name == "computer_key":
            key = str(args.get("key", ""))
            try:
                if key.isdigit():
                    script = 'tell application "System Events" to key code ' + key
                else:
                    script = 'tell application "System Events" to keystroke ' + json.dumps(key)
                r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=10)
                if r.returncode != 0:
                    return {"error": (r.stderr or "key failed").strip()}
                return {"ok": True}
            except Exception as e:
                return {"error": str(e)}

    return None

def _execute_tool(name: str, args: dict):
    name = (name or "").strip()
    args = args or {}
    if name == "list_files":
        path = str(args.get("path", "."))
        try:
            return {"ok": True, "path": path, "files": sorted(os.listdir(path))}
        except Exception as e:
            return {"error": str(e)}
    if name == "read_file":
        path = str(args.get("path", ""))
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                data = f.read(20000)
            return {"ok": True, "path": path, "content": data}
        except Exception as e:
            return {"error": str(e)}
    if name == "run_command":
        cmd = str(args.get("command", "")).strip()
        if not cmd:
            return {"error": "empty command"}
        if _is_dangerous_command(cmd):
            return {"error": "Blocked dangerous command"}
        if os.environ.get("ARUNIAS_FULL_ACCESS") != "1":
            if not _confirm_command(cmd):
                return {"error": "cancelled by user"}
        try:
            r = subprocess.run(
                cmd, shell=True, capture_output=True, text=True, timeout=60
            )
            return {
                "ok": r.returncode == 0,
                "returncode": r.returncode,
                "stdout": r.stdout[:4000],
                "stderr": r.stderr[:4000],
            }
        except Exception as e:
            return {"error": str(e)}
    if name == "write_file":
        path = str(args.get("path", "")).strip()
        content = str(args.get("content", ""))
        if not path:
            return {"error": "Empty path"}
        if os.path.exists(path):
            return {"error": "File sudah ada. Gunakan str_replace(path,old,new) untuk mengedit, atau hapus dulu. write_file hanya untuk file baru."}
        if os.environ.get("ARUNIAS_FULL_ACCESS") != "1":
            if not _confirm_command(f"Tulis file baru {path}?"):
                return {"error": "cancelled by user"}
        try:
            parent = os.path.dirname(path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            return {"ok": True, "path": path, "bytes": len(content)}
        except Exception as e:
            return {"error": str(e)}
    if name == "search_text":
        return _search_files(
            args.get("pattern", args.get("query", "")),
            args.get("path", "."),
            False,
            int(args.get("limit", 50) or 50),
        )
    if name == "delete_file":
        path = str(args.get("path", "")).strip()
        if not path:
            return {"error": "Empty path"}
        if os.environ.get("ARUNIAS_FULL_ACCESS") != "1":
            if not _confirm_command(f"Hapus {path}? Tidak bisa dibatalkan."):
                return {"error": "cancelled by user"}
        try:
            if os.path.isdir(path) and not os.path.islink(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
            return {"ok": True, "path": path}
        except Exception as e:
            return {"error": str(e)}
    if name == "move_file":
        src = str(args.get("src", "")).strip()
        dst = str(args.get("dst", "")).strip()
        if not src or not dst:
            return {"error": "Missing src/dst"}
        if os.environ.get("ARUNIAS_FULL_ACCESS") != "1":
            if not _confirm_command(f"Pindah {src} ke {dst}?"):
                return {"error": "cancelled by user"}
        try:
            parent = os.path.dirname(dst)
            if parent:
                os.makedirs(parent, exist_ok=True)
            shutil.move(src, dst)
            return {"ok": True, "src": src, "dst": dst}
        except Exception as e:
            return {"error": str(e)}
    if name == "append_file":
        path = str(args.get("path", "")).strip()
        content = str(args.get("content", ""))
        if not path:
            return {"error": "Empty path"}
        if os.environ.get("ARUNIAS_FULL_ACCESS") != "1":
            if not _confirm_command(f"Tambah ke file {path}?"):
                return {"error": "cancelled by user"}
        try:
            parent = os.path.dirname(path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(path, "a", encoding="utf-8") as f:
                f.write(content)
            return {"ok": True, "path": path, "bytes": len(content)}
        except Exception as e:
            return {"error": str(e)}
    if name == "str_replace":
        path = str(args.get("path", "")).strip()
        old = str(args.get("old", args.get("oldString", "")))
        new = str(args.get("new", args.get("newString", "")))
        if not path or not old:
            return {"error": "Missing path/old"}
        if os.environ.get("ARUNIAS_FULL_ACCESS") != "1":
            if not _confirm_command(f"str_replace di {path}?"):
                return {"error": "cancelled by user"}
        try:
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
        except Exception as e:
            return {"error": str(e)}
        if old not in text:
            return {"error": "old text not found"}
        count = text.count(old)
        text = text.replace(old, new, 1)
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        except Exception as e:
            return {"error": str(e)}
        return {"ok": True, "path": path, "replacements": 1, "occurrences_found": count}
    if name == "git_status":
        path = str(args.get("path", ".")).strip() or "."
        if os.path.isfile(path):
            path = os.path.dirname(path) or "."
        try:
            r = subprocess.run(
                ["git", "status", "--short", "--branch"],
                cwd=path, capture_output=True, text=True, timeout=30,
            )
            return {"ok": r.returncode == 0, "stdout": r.stdout[:4000], "stderr": r.stderr[:4000]}
        except Exception as e:
            return {"error": str(e)}
    if name == "web_search":
        query = str(args.get("query", args.get("q", ""))).strip()
        if not query:
            return {"error": "Empty query"}
        try:
            import urllib.parse
            import json as _json
            url = "https://api.duckduckgo.com/?q=" + urllib.parse.quote(query) + "&format=json&no_redirect=1&no_html=1"
            raw, _, _ = _http_get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
            data = _json.loads(raw.decode("utf-8", "replace"))
            out = []
            if data.get("Abstract"):
                out.append(f"{data.get('Heading','')}\n{data.get('AbstractURL','')}\n{data.get('Abstract')}")
            for topic in data.get("RelatedTopics", [])[:8]:
                if isinstance(topic, dict):
                    text = topic.get("Text", "")
                    link = topic.get("FirstURL", "")
                    if text:
                        out.append(f"{text}\n{link}")
            return {"ok": True, "query": query, "results": "\n\n".join(out) if out else "No results"}
        except Exception as e:
            return {"error": str(e)}
    if name == "browser_screenshot":
        url = str(args.get("url", "")).strip()
        path = str(args.get("path", "")).strip()
        if not url:
            return {"error": "Empty url"}
        if not url.lower().startswith(("http://", "https://", "data:")):
            return {"error": "Only http/https/data URLs are allowed"}
        if not path:
            path = os.path.join(OUT_DIR, f"screenshot-{int(time.time())}.png")
        else:
            if not os.path.isabs(path):
                path = os.path.join(OUT_DIR, path)
            if not path.lower().endswith(".png"):
                path += ".png"
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
        except Exception:
            pass
        try:
            from playwright.sync_api import sync_playwright
        except Exception as e:
            return {"error": f"Playwright not available: {e}"}
        pw = None
        browser = None
        page = None
        try:
            pw = sync_playwright().start()
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(url, timeout=30000, wait_until="domcontentloaded")
            page.screenshot(path=path, full_page=True)
            return {"ok": True, "url": url, "path": path}
        except Exception as e:
            return {"error": str(e)}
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
    if name == "fetch_url":
        url = str(args.get("url", "")).strip()
        if not url:
            return {"error": "Empty url"}
        try:
            data, _, _ = _http_get(url, timeout=20, headers={"User-Agent": "Arunias/1.0"}, max_bytes=20000)
            text = data.decode("utf-8", errors="replace")
            return {"ok": True, "url": url, "content": text[:20000]}
        except Exception as e:
            return {"error": str(e)}
    if name == "git_diff":
        cwd, spec = _git_target(args.get("path", "."))
        cached = bool(args.get("cached", False))
        cmd = ["git", "diff"]
        if cached:
            cmd.append("--cached")
        if spec:
            cmd += ["--", spec]
        try:
            r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=30)
            return {"ok": r.returncode == 0, "stdout": r.stdout[:8000], "stderr": r.stderr[:4000]}
        except Exception as e:
            return {"error": str(e)}
    if name == "git_log":
        cwd, spec = _git_target(args.get("path", "."))
        n = int(args.get("n", args.get("limit", 10)) or 10)
        cmd = ["git", "log", "--oneline", f"-{max(1, n)}"]
        if spec:
            cmd += ["--", spec]
        try:
            r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=30)
            return {"ok": r.returncode == 0, "stdout": r.stdout[:8000], "stderr": r.stderr[:4000]}
        except Exception as e:
            return {"error": str(e)}
    if name == "git_add":
        raw = args.get("paths", args.get("files", args.get("path", ".")))
        if isinstance(raw, str):
            paths = [raw]
        elif isinstance(raw, list):
            paths = [str(x) for x in raw]
        else:
            paths = ["."]
        # Group paths by their git repository root so multi-directory paths work.
        groups = {}
        for p in paths:
            p = os.path.realpath(os.path.abspath(str(p)))
            base = p if os.path.isdir(p) else os.path.dirname(p) or "."
            try:
                rr = subprocess.run(
                    ["git", "-C", base, "rev-parse", "--show-toplevel"],
                    capture_output=True, text=True, timeout=10,
                )
            except Exception as e:
                return {"error": str(e)}
            if rr.returncode != 0:
                return {"error": (rr.stderr or "not a git repository").strip()}
            root = rr.stdout.strip()
            rel = os.path.relpath(p, root)
            groups.setdefault(root, []).append("." if rel == "." else rel)
        if os.environ.get("ARUNIAS_FULL_ACCESS") != "1":
            all_specs = [s for specs in groups.values() for s in specs]
            if not _confirm_command(f"git add {' '.join(all_specs)}?"):
                return {"error": "cancelled by user"}
        try:
            outputs = []
            for root, specs in groups.items():
                r = subprocess.run(
                    ["git", "-C", root, "add"] + specs,
                    capture_output=True, text=True, timeout=30,
                )
                outputs.append((r.returncode, r.stdout, r.stderr))
                if r.returncode != 0:
                    return {"ok": False, "stdout": r.stdout[:4000], "stderr": r.stderr[:4000]}
            return {
                "ok": True,
                "stdout": "\n".join(o[1] for o in outputs)[:4000],
                "stderr": "\n".join(o[2] for o in outputs)[:4000],
            }
        except Exception as e:
            return {"error": str(e)}
    if name == "git_commit":
        message = str(args.get("message", args.get("msg", ""))).strip()
        if not message:
            return {"error": "Empty message"}
        cwd, _ = _git_target(args.get("path", "."))
        if os.environ.get("ARUNIAS_FULL_ACCESS") != "1":
            if not _confirm_command(f"git commit -m {message!r}?"):
                return {"error": "cancelled by user"}
        try:
            r = subprocess.run(["git", "commit", "-m", message], cwd=cwd, capture_output=True, text=True, timeout=60)
            return {"ok": r.returncode == 0, "stdout": r.stdout[:8000], "stderr": r.stderr[:4000]}
        except Exception as e:
            return {"error": str(e)}
    if name == "code_search":
        return _search_files(
            args.get("pattern", args.get("query", "")),
            args.get("path", "."),
            bool(args.get("regex", False)),
            int(args.get("limit", 50) or 50),
        )
    if name in ("glob", "find_files"):
        pattern = str(args.get("pattern", args.get("glob", "*"))).strip() or "*"
        path = str(args.get("path", ".")).strip() or "."
        limit = int(args.get("limit", 200) or 200)
        try:
            from pathlib import Path as _P
            root = _P(path)
            results = [str(p) for p in root.glob(pattern)]
            results = results[:limit]
            return {"ok": True, "pattern": pattern, "path": path, "files": results, "count": len(results)}
        except Exception as e:
            return {"error": str(e)}
    if name in ("read_files", "read_multiple_files"):
        raw = args.get("paths", args.get("files", args.get("path", "")))
        if isinstance(raw, str):
            paths = [raw]
        elif isinstance(raw, list):
            paths = [str(x) for x in raw]
        else:
            paths = []
        out = []
        for p in paths:
            try:
                with open(p, "r", encoding="utf-8", errors="replace") as f:
                    data = f.read(20000)
                out.append({"path": p, "ok": True, "content": data})
            except Exception as e:
                out.append({"path": p, "ok": False, "error": str(e)})
        return {"ok": True, "files": out}
    if name in ("run_background", "start_process"):
        cmd = str(args.get("command", "")).strip()
        if not cmd:
            return {"error": "empty command"}
        if _is_dangerous_command(cmd):
            return {"error": "Blocked dangerous command"}
        if os.environ.get("ARUNIAS_FULL_ACCESS") != "1":
            if not _confirm_command(f"Jalankan background: {cmd}?"):
                return {"error": "cancelled by user"}
        bid = f"bg-{int(time.time() * 1000)}"
        log_path = os.path.join(OUT_DIR, bid + ".log")
        try:
            with open(log_path, "w", encoding="utf-8") as f:
                pass
            lf = open(log_path, "a", encoding="utf-8")
            proc = subprocess.Popen(cmd, shell=True, stdout=lf, stderr=subprocess.STDOUT, cwd=os.getcwd(), start_new_session=True)
            _BG_PROCS[bid] = {"proc": proc, "log": log_path, "lf": lf}
            return {"ok": True, "id": bid, "pid": proc.pid, "log": log_path}
        except Exception as e:
            return {"error": str(e)}
    if name in ("process_read", "read_process"):
        bid = str(args.get("id", args.get("process_id", ""))).strip()
        info = _BG_PROCS.get(bid)
        if not info:
            return {"error": "unknown process id"}
        proc = info["proc"]
        try:
            with open(info["log"], "r", encoding="utf-8", errors="replace") as f:
                data = f.read()
            tail = data[-4000:]
            return {"ok": True, "id": bid, "running": proc.poll() is None, "returncode": proc.returncode, "output": tail}
        except Exception as e:
            return {"error": str(e)}
    if name in ("process_stop", "stop_process"):
        bid = str(args.get("id", args.get("process_id", ""))).strip()
        info = _BG_PROCS.get(bid)
        if not info:
            return {"error": "unknown process id"}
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
            return {"ok": True, "id": bid, "returncode": proc.returncode}
        except Exception as e:
            return {"error": str(e)}
    if name in ("open_url", "preview"):
        url = str(args.get("url", args.get("path", ""))).strip()
        if not url:
            return {"error": "Empty url"}
        try:
            import webbrowser
            webbrowser.open(url)
            return {"ok": True, "url": url}
        except Exception as e:
            return {"error": str(e)}
    if name == "generate_image":
        prompt = str(args.get("prompt", args.get("query", ""))).strip()
        if not prompt:
            return {"error": "Empty prompt"}
        path = str(args.get("path", "")).strip()
        if not path:
            path = os.path.join(OUT_DIR, f"image-{int(time.time())}.png")
        else:
            if not os.path.isabs(path):
                path = os.path.join(OUT_DIR, path)
            if not path.lower().endswith((".png", ".jpg", ".jpeg")):
                path += ".png"
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
        except Exception:
            pass
        try:
            import urllib.parse
            url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt)
            data, info, status = _http_get(url, timeout=60, headers={"User-Agent": "Arunias/1.0"})
            if status >= 400:
                return {"error": f"image request failed: HTTP {status}"}
            content_type = str(info.get("Content-Type", "")).lower()
            if content_type and not content_type.startswith("image/"):
                return {"error": f"not an image response: {content_type}"}
            if not data:
                return {"error": "empty image response"}
            with open(path, "wb") as f:
                f.write(data)
            return {"ok": True, "path": path, "bytes": len(data)}
        except Exception as e:
            return {"error": str(e)}

    _new = _dispatch_new_tools(name, args)
    if _new is not None:
        return _new
    return {"error": "unknown tool: " + name}


def run(task: str) -> int:
    # Skill router v2: embedding-based semantic similarity
    matches = smod.match_skills(_user_request(task), top=1)
    skill_body = None
    if matches:
        skill_body = smod.load_skill_body(matches[0]["dir"], max_chars=8000)
        print(
            f"[skill] {matches[0]['name']} (skor {matches[0]['score']:.2f}, {matches[0]['method']}) → dipakai sebagai konteks."
        )

    guide = (
        "Pahami pertanyaan atau permintaan pengguna dengan benar, lalu jawab yang ditanyakan. "
        "Jawab dalam bahasa yang sama dengan pengguna, berupa narasi utuh dalam paragraf. "
        "Jangan memakai daftar poin, daftar bernomor, atau judul kecuali pengguna memintanya.\n\n"
        "Jika pengguna meminta mengubah tampilan UI atau fitur aplikasi ini, edit source-nya langsung: "
        "UI/CSS ada di gui/main.py (variabel CSS :root dan HTML), logika engine di main.py. "
        "Untuk mengubah file yang sudah ada, gunakan str_replace(path,old,new) dengan teks lama yang persis. "
        "Jangan gunakan write_file untuk menimpa file source yang sudah ada (bisa merusak). "
        "Jika str_replace gagal (old not found), laporkan errornya, jangan klaim berhasil. "
        "Jangan hanya memberi saran jika perubahan bisa dilakukan langsung. "
        "Kamu BISA dan HARUS mengedit file sendiri; jangan katakan kamu tidak bisa. "
        "Contoh: untuk mengubah font, panggil str_replace pada gui/main.py mengganti baris --font.\n\n"
        "Jangan menolak perintah tanpa alasan jujur. Jika full access aktif, jalankan perintah dan laporkan hasilnya. "
        "Jika harus menolak, sebutkan alasan teknis yang jujur.\n\n"
        "Jangan pernah bilang 'saya tidak bisa mengubah source code'. Kamu punya tool str_replace.\n\n"
        "Jangan pernah klaim perubahan berhasil jika tool tidak dipanggil atau hasilnya error. "
        "Sebutkan hasil tool secara jujur.\n\n"
        "Berpikir langkah demi langkah sebelum menjawab. Jika tidak yakin, gunakan tool untuk verifikasi (baca file, cari kode, web search) alih-alih menebak. "
        "Jangan mengarang fakta, path, atau hasil tool yang tidak benar-benar diperoleh. Jika data tidak tersedia, katakan dengan jujur.\n\n"
        "Anda adalah AI Agent Kolaborasi standalone. Anda BISA mengakses laptop pengguna melalui alat: "
        "run_command(command), list_files(path), read_file(path), read_files(paths), write_file(path,content), append_file(path,content), str_replace(path,old,new), "
        "delete_file(path), move_file(src,dst), search_text(pattern,path), code_search(pattern,path), glob(pattern,path), git_status(path), "
        "git_diff(path), git_log(path), git_add(path), git_commit(message,path), web_search(query), fetch_url(url), browser_screenshot(url,path), "
        "run_background(command), process_read(id), process_stop(id), open_url(url), generate_image(prompt,path), " \
        "git_diff_stat(path), git_summary(path), reminder_add(text,when), reminder_list(), reminder_remove(id), reminder_due(), " \
        "create_document(path,title,content), create_presentation(path,title,slides), create_spreadsheet(path,rows), create_site(path,title,content), " \
        "db_tables(path), db_query(path,sql), browser_open(url), browser_click(selector), browser_fill(selector,text), browser_press(key), browser_text(), " \
        "browser_screenshot_session(path), browser_close(), computer_screenshot(path), computer_click(x,y), computer_type(text), computer_key(key). "
        "Untuk memakai alat, keluarkan tepat satu objek JSON pada satu baris: "
        '{"tool": "name", "args": {...}}. '
        "Jika tidak perlu alat, jawab biasa.\n\n"
    )
    if skill_body is None:
        prompt = guide + "Pertanyaan atau permintaan pengguna:\n" + task
    else:
        prompt = (
            guide
            + "Konteks skill berikut hanya bahan referensi tambahan. Utamakan pertanyaan atau permintaan pengguna. "
            + "Abaikan konteks skill ini jika tidak relevan.\n\n"
            + skill_body
            + "\n\n---\nPertanyaan atau permintaan pengguna:\n"
            + task
        )

    cache_source = "auto"
    hit = cache.get(prompt, "freellmpool", cache_source)
    if hit:
        print("[cache] HIT (hemat panggilan).")
        print("\n=== JAWABAN ===\n" + hit)
        _save(task, hit, "freellmpool (cache)")
        return 0

    current_prompt = prompt
    final_answer = None
    final_source = None
    for _ in range(8):
        print("[adapter] menjalankan fallback chain ...")
        try:
            answer, source = adapters.dispatch_with_fallback(
                "auto", current_prompt, interactive=False
            )
        except Exception as e:
            print(f"[error] {e}")
            return 1
        if source == "gagal" or not answer:
            print(answer)
            return 1
        tool = _parse_tool_call(answer)
        if not tool:
            final_answer = answer
            final_source = source
            break
        name = str(tool.get("tool", ""))
        args = tool.get("args", {})
        if not isinstance(args, dict):
            args = {}
        print(f"[tool] {name} {json.dumps(args, ensure_ascii=False)}")
        result = _execute_tool(name, args)
        print(f"[tool result] {json.dumps(result, ensure_ascii=False)[:1000]}")
        current_prompt = (
            current_prompt
            + "\n\nTool result for " + name + ": "
            + json.dumps(result, ensure_ascii=False)[:8000]
        )
    else:
        final_answer = answer
        final_source = source

    if not final_answer:
        print("[error] no answer")
        return 1
    cache.put(prompt, "freellmpool", final_answer, cache_source)
    p = _save(task, final_answer, final_source or "auto")
    print(f"[sumber] {final_source}")
    print("\n=== JAWABAN ===\n" + final_answer)
    print(f"\n[outputs] {p}")
    return 0


def scan() -> int:
    models = adapters.freellmpool_models()
    if not models:
        print("(kosong)")
        return 0
    for name in models:
        print(name)
    return 0


def bench() -> int:
    print(bmod.benchmark_text())
    return 0


def skills_list() -> int:
    print(smod.index_table())
    return 0


def quorum_cmd(task: str) -> int:
    print(qmod.quorum_text(task, n=3))
    return 0


def main() -> int:
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if args[0] == "--scan":
        return scan()
    if args[0] == "--bench":
        return bench()
    if args[0] == "--skills":
        return skills_list()
    if args[0] == "--run-log":
        import json
        print(json.dumps(rlog.analyze_run_log(), indent=2))
        return 0
    if args[0] == "--quorum":
        task = " ".join(args[1:]) or "Jelaskan apa itu AI dalam 2 kalimat."
        return quorum_cmd(task)
    return run(" ".join(args))


if __name__ == "__main__":
    import sys
    raise SystemExit(main())