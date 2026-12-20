import os
import re
import time
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional


def artifact_path(path: str, default_name: str, out_dir: str) -> Optional[str]:
    path = (path or "").strip() or default_name
    if ".." in path.replace("\\", "/").split("/"):
        return None
    if not os.path.isabs(path):
        path = os.path.join(out_dir, path)
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    return path


def create_document(path: str, title: str, content: Any, out_dir: str) -> Dict[str, Any]:
    path = artifact_path(path, "document.docx", out_dir)
    if path is None:
        return {"ok": False, "error": "Path traversal not allowed"}
    if not path.lower().endswith(".docx"):
        path += ".docx"
    try:
        import docx
        doc = docx.Document()
        if title:
            doc.add_heading(title, level=1)
        for para in str(content or "").split("\n\n"):
            if para.strip():
                doc.add_paragraph(para.strip())
        doc.save(path)
        return {"ok": True, "path": path}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def create_presentation(path: str, title: str, slides: Any, out_dir: str) -> Dict[str, Any]:
    path = artifact_path(path, "presentation.pptx", out_dir)
    if path is None:
        return {"ok": False, "error": "Path traversal not allowed"}
    if not path.lower().endswith(".pptx"):
        path += ".pptx"
    try:
        import pptx
        prs = pptx.Presentation()
        if title:
            s = prs.slides.add_slide(prs.slide_layouts[0])
            s.shapes.title.text = title
        items = slides if isinstance(slides, list) else [str(slides or "")]
        for s in items:
            slide = prs.slides.add_slide(prs.slide_layouts[1])
            if isinstance(s, dict):
                if slide.shapes.title is not None:
                    slide.shapes.title.text = str(s.get("title", ""))
                slide.placeholders[1].text = str(s.get("body", s.get("content", "")))
            else:
                if slide.shapes.title is not None:
                    slide.shapes.title.text = str(s)[:60]
                slide.placeholders[1].text = str(s)
        prs.save(path)
        return {"ok": True, "path": path, "slides": len(items)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def create_spreadsheet(path: str, rows: Any, out_dir: str, sheet: str = "Sheet1") -> Dict[str, Any]:
    path = artifact_path(path, "spreadsheet.xlsx", out_dir)
    if path is None:
        return {"ok": False, "error": "Path traversal not allowed"}
    if not path.lower().endswith(".xlsx"):
        path += ".xlsx"
    try:
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = sheet or "Sheet1"
        data = rows if isinstance(rows, list) else []
        for r in data:
            if isinstance(r, list):
                ws.append(r)
            elif isinstance(r, dict):
                ws.append(list(r.values()))
            else:
                ws.append([r])
        wb.save(path)
        return {"ok": True, "path": path, "rows": len(data)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def create_site(path: str, title: str, content: Any, out_dir: str) -> Dict[str, Any]:
    path = artifact_path(path, "site/index.html", out_dir)
    if path is None:
        return {"ok": False, "error": "Path traversal not allowed"}
    if os.path.isdir(path) or not path.lower().endswith(".html"):
        path = os.path.join(path, "index.html")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        html = "<!doctype html>\n<html><head><meta charset='utf-8'><title>" + (title or "Site") + "</title></head><body>\n"
        html += (content or "") + "\n</body></html>\n"
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        return {"ok": True, "path": path}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def db_tables(path: str) -> Dict[str, Any]:
    path = (path or "").strip()
    if not path:
        return {"ok": False, "error": "Empty database path"}
    try:
        import sqlite3
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        cur = conn.execute("SELECT name, type FROM sqlite_master WHERE type IN ('table','view') ORDER BY name")
        rows = [{"name": r[0], "type": r[1]} for r in cur.fetchall()]
        conn.close()
        return {"ok": True, "tables": rows, "count": len(rows)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def db_query(path: str, sql: str) -> Dict[str, Any]:
    path = (path or "").strip()
    sql = (sql or "").strip()
    if not path or not sql:
        return {"ok": False, "error": "Missing database path or SQL"}
    if not sql.lower().lstrip().startswith(("select", "with", "pragma", "explain")):
        return {"ok": False, "error": "Only read-only SELECT queries are allowed"}
    try:
        import sqlite3
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        cur = conn.execute(sql)
        cols = [d[0] for d in cur.description] if cur.description else []
        rows = [dict(zip(cols, r)) for r in cur.fetchall()[:200]]
        conn.close()
        return {"ok": True, "columns": cols, "rows": rows, "count": len(rows)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def computer_screenshot(path: str, out_dir: str) -> Dict[str, Any]:
    path = artifact_path(path, f"screen-{int(time.time())}.png", out_dir)
    if path is None:
        return {"ok": False, "error": "Path traversal not allowed"}
    try:
        r = subprocess.run(["screencapture", "-x", path], capture_output=True, text=True, timeout=30)
        if r.returncode != 0:
            return {"ok": False, "error": (r.stderr or "screencapture failed").strip()}
        return {"ok": True, "path": path}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def url_allowed(url: str) -> bool:
    return str(url or "").lower().startswith(("http://", "https://", "data:"))


def browser_open(session: Dict[str, Any], url: str) -> Dict[str, Any]:
    if not url_allowed(url):
        return {"ok": False, "error": "Only http/https/data URLs are allowed"}
    # close existing
    try:
        close_browser(session)
    except Exception:
        pass
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        return {"ok": False, "error": f"Playwright not available: {e}"}
    try:
        pw = sync_playwright().start()
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page()
        resp = page.goto(url, timeout=30000, wait_until="domcontentloaded")
        session.clear()
        session.update({"pw": pw, "browser": browser, "page": page})
        title = page.title()
        text = page.inner_text("body")[:4000]
        return {"ok": True, "url": page.url, "title": title, "text": text, "status": getattr(resp, "status", None)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def browser_click(session: Dict[str, Any], selector: str) -> Dict[str, Any]:
    page = (session or {}).get("page")
    if page is None:
        return {"ok": False, "error": "No browser session; call browser_open first"}
    try:
        page.click(selector, timeout=10000)
        page.wait_for_load_state("domcontentloaded", timeout=10000)
        return {"ok": True, "url": page.url, "title": page.title(), "text": page.inner_text("body")[:4000]}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def browser_fill(session: Dict[str, Any], selector: str, text: str) -> Dict[str, Any]:
    page = (session or {}).get("page")
    if page is None:
        return {"ok": False, "error": "No browser session; call browser_open first"}
    try:
        page.fill(selector, text, timeout=10000)
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def browser_press(session: Dict[str, Any], key: str) -> Dict[str, Any]:
    page = (session or {}).get("page")
    if page is None:
        return {"ok": False, "error": "No browser session; call browser_open first"}
    try:
        page.keyboard.press(key)
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def browser_text(session: Dict[str, Any]) -> Dict[str, Any]:
    page = (session or {}).get("page")
    if page is None:
        return {"ok": False, "error": "No browser session; call browser_open first"}
    try:
        return {"ok": True, "url": page.url, "title": page.title(), "text": page.inner_text("body")[:4000]}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def browser_screenshot_session(session: Dict[str, Any], path: str, out_dir: str) -> Dict[str, Any]:
    page = (session or {}).get("page")
    if page is None:
        return {"ok": False, "error": "No browser session; call browser_open first"}
    path = artifact_path(path, f"screenshot-{int(time.time())}.png", out_dir)
    if path is None:
        return {"ok": False, "error": "Path traversal not allowed"}
    try:
        page.screenshot(path=path, full_page=True)
        return {"ok": True, "path": path}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def close_browser(session: Dict[str, Any]) -> Dict[str, Any]:
    sess = session or {}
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
    session.clear()
    return {"ok": True}


def to_pywebview(res: Any) -> Dict[str, Any]:
    if not isinstance(res, dict):
        return {"success": False, "message": str(res)}
    out = {}
    if "error" in res:
        out["success"] = False
    elif "ok" in res:
        out["success"] = bool(res.get("ok"))
    elif "success" in res:
        out["success"] = bool(res.get("success"))
    else:
        out["success"] = True
    if "error" in res:
        out["message"] = res.get("error")
    elif "message" in res:
        out["message"] = res.get("message")
    else:
        out["message"] = "OK"
    for k, v in res.items():
        if k not in ("ok", "success", "error", "message"):
            out[k] = v
    return out


DANGEROUS_PATTERNS = [
    r"\brm\b[^|;]*-r[^|;]*f",
    r"\brm\b[^|;]*-f[^|;]*r",
    r"\brm\b[^|;]*--recursive",
    r"\bsudo\b",
]

DANGEROUS_LITERALS = ["rm -rf", "sudo", "mkfs", "dd if=", "shutdown", "reboot", "halt", "poweroff", "chmod -r 777", "chown -r root", "mv /", "format c:", "del /f", "reg delete", "pkill", "killall", "nc -l", "osascript"]


def check_command_safety(command: Optional[str]) -> Optional[str]:
    if command is None:
        return "Empty command"
    command = command.strip()
    if not command:
        return "Empty command"
    if len(command) > 4000:
        return "Command too long"
    if "\n" in command or "\r" in command:
        return "Blocked: multiline command"
    if "`" in command:
        return "Blocked: command substitution (backticks)"
    if "$(" in command or "${" in command:
        return "Blocked: command substitution"
    normalized = " ".join(command.lower().split())
    for pat in DANGEROUS_PATTERNS:
        try:
            if re.search(pat, normalized):
                return "Blocked dangerous command pattern"
        except re.error:
            pass
    for literal in DANGEROUS_LITERALS:
        if literal in normalized:
            return f"Blocked dangerous command: {literal}"
    _re = re
    if _re.search(r">\s*/", command):
        return "Blocked: redirect to absolute path"
    if "|" in normalized and _re.search(r"\b(sh|bash|zsh)\b", normalized.split("|")[-1]):
        return "Blocked dangerous command: pipe to shell"
    if _re.search(r"\b(curl|wget)\b", normalized) and "|" in normalized:
        return "Blocked dangerous command: download and execute"
    if _re.search(r"\b(bash|sh|zsh)\s+-c\b", normalized):
        return "Blocked dangerous command: shell -c"
    if _re.search(r"\b(python\d?|perl|ruby)\s+-(c|e)\b", normalized):
        return "Blocked dangerous command: inline script"
    if "osascript" in normalized:
        return "Blocked dangerous command: osascript"
    if _re.search(r"\b(pkill|killall)\b", normalized):
        return "Blocked dangerous command: process kill"
    if "nc -l" in normalized:
        return "Blocked dangerous command: netcat listener"
    if "mkfs" in normalized:
        return "Blocked dangerous command: mkfs"
    if _re.search(r"\bdd\s+if=", normalized):
        return "Blocked dangerous command: dd"
    if _re.search(r"\b(shutdown|reboot|halt|poweroff)\b", normalized):
        return "Blocked dangerous command: power control"
    if "chmod -r 777" in normalized:
        return "Blocked dangerous command: chmod 777"
    if "chown -r root" in normalized:
        return "Blocked dangerous command: chown root"
    if _re.search(r"\bmv\s+/\s", normalized):
        return "Blocked dangerous command: move root"
    if "format c:" in normalized:
        return "Blocked dangerous command: format"
    if "del /f" in normalized:
        return "Blocked dangerous command: del"
    if "reg delete" in normalized:
        return "Blocked dangerous command: reg delete"
    if ":(){" in normalized or ":(){:|:&};:" in normalized:
        return "Blocked dangerous command: fork bomb"
    return None
