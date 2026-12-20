"""Configuration constants for the AI Agent Kolaborasi desktop app."""

import os
from pathlib import Path

STANDALONE_DIR = Path(
    os.environ.get(
        "STANDALONE_DIR",
        Path(__file__).resolve().parent.parent,
    )
)
SKILL_DIR = Path(os.environ.get("SKILLS_DIR", STANDALONE_DIR / "skills"))
ALWAYS_ON_SKILL = SKILL_DIR / "always-on-reasoning" / "SKILL.md"
CONFIG_PATH = Path.home() / ".ai-agent-kolaborasi" / "config.json"
MEMORY_PATH = Path.home() / ".ai-agent-kolaborasi" / "memory.json"
CACHE_PATH = Path.home() / ".ai-agent-kolaborasi" / "cache.json"
CACHE_MAX = 200
CACHE_TTL = 7 * 24 * 3600
CONVERSATION_PATH = Path.home() / ".ai-agent-kolaborasi" / "conversation.json"
AUDIT_LOG_PATH = Path.home() / ".ai-agent-kolaborasi" / "audit.log"
SESSIONS_DIR = Path.home() / ".ai-agent-kolaborasi" / "sessions"
INDEX_DIR = Path.home() / ".ai-agent-kolaborasi" / "indexes"
CURRENT_SESSION_PATH = Path.home() / ".ai-agent-kolaborasi" / "current_session.json"
CURRENT_PROJECT_PATH = Path.home() / ".ai-agent-kolaborasi" / "current_project.json"
PROXY_PORT = 8080
PROXY_URL = f"http://127.0.0.1:{PROXY_PORT}"
OLLAMA_URL = "http://127.0.0.1:11434"
LOCAL_TIMEOUT = 20
LOCAL_RETRY_AFTER = 30
VISION_MODEL = "qwen3-vl:4b"
VISION_TIMEOUT = 180
VISION_MAX_BYTES = 20 * 1024 * 1024
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff")
DRAW_THINGS_DIR = Path(os.environ.get("DRAW_THINGS_DIR", "/Volumes/SangHarun05/drawthings"))
DRAW_THINGS_PATHS = (
    str(DRAW_THINGS_DIR / "draw-things-cli"),
    "/usr/local/bin/draw-things-cli",
    "/opt/homebrew/bin/draw-things-cli",
)
DRAW_THINGS_MODELS_DIR = Path(os.environ.get("DRAW_THINGS_MODELS_DIR", str(DRAW_THINGS_DIR / "models")))
IMAGE_MODEL = "sd_xl_base_1.0_q6p_q8p.ckpt"
IMAGE_OUTPUT_DIR = Path(os.environ.get("DRAW_THINGS_OUTPUT_DIR", str(DRAW_THINGS_DIR / "images")))
LORA_CONFIG_PATH = Path.home() / "Library" / "Containers" / "com.liuliu.draw-things" / "Data" / "Documents" / "Models" / "models" / "custom_lora.json"
IMAGE_TIMEOUT = 900

# FREELLMPOOL_CMD needs sys.executable; set in main.py at runtime.
FREELLMPOOL_CMD = None