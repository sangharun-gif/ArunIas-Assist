"""Shared configuration constants - breaks circular import between adapters & providers."""

import os
from pathlib import Path

from dotenv import load_dotenv


def _find_project_root(start: Path) -> Path:
    """Walk up until a folder containing sources.json + fallback.yaml is found."""
    for p in [start, *start.parents]:
        if (p / "sources.json").exists() and (p / "fallback.yaml").exists():
            return p
    return start


_PROJECT_ROOT = _find_project_root(Path(__file__).resolve().parent)
load_dotenv(_PROJECT_ROOT / ".env")

# URLs
FREELLMPOOL_URL = os.environ.get("FREELLMPOOL_URL", "http://127.0.0.1:8080")
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")

# File paths (env override allowed; default = project root, not the package dir)
SOURCES_FILE = Path(os.environ.get("SOURCES_FILE", _PROJECT_ROOT / "sources.json"))
FALLBACK_FILE = Path(os.environ.get("FALLBACK_FILE", _PROJECT_ROOT / "fallback.yaml"))
_run_log = os.environ.get("RUN_LOG_FILE")
RUN_LOG_FILE = Path(_run_log) if _run_log else None

# Cost control
MONTHLY_BUDGET_USD = float(os.environ.get("MONTHLY_BUDGET_USD", "10.00"))
MAX_CALLS_PER_MIN = int(os.environ.get("MAX_INTERNET_CALLS_PER_MIN", "30"))

# Estimated cost per 1k tokens (rough averages for free tiers)
EST_COST_PER_1K = {
    "perchance": 0.0,
    "freellmpool": 0.0,
    "ai-horde": 0.0,
    "kilo-gateway": 0.0,
    "ovh": 0.0,
    "gemini": 0.0,
    "groq": 0.0,
    "openrouter": 0.0,
    "nvidia": 0.0,
    "cloudflare": 0.0,
    "cohere": 0.001,
    "zhipu": 0.0,
    "siliconflow": 0.0005,
    "novita": 0.0005,
    "deepinfra": 0.0005,
    "hyperbolic": 0.0005,
    "sambanova": 0.0,
    "together": 0.0005,
    "fireworks": 0.0005,
    "mistral": 0.001,
    "scaleway": 0.0,
    "lightning": 0.0,
    "aihubmix": 0.0,
    "nous": 0.0,
    "requesty": 0.0,
    "cloud": 0.002,
}

# Default SOURCE_PRIORITY (cost_usd_per_1k, capability_1_10, speed_1_10)
DEFAULT_SOURCE_PRIORITY = {
    "perchance": (0.0, 9, 8),
    "freellmpool": (0.0, 9, 8),
    "groq": (0.0, 10, 10),
    "openrouter": (0.0, 10, 7),
    "gemini": (0.0, 8, 6),
    "nvidia": (0.0, 7, 5),
    "cloudflare": (0.0, 6, 5),
    "cohere": (0.001, 5, 4),
    "scaleway": (0.0, 5, 5),
    "ai-horde": (0.0, 4, 2),
    "kilo-gateway": (0.0, 5, 6),
    "ovh": (0.0, 5, 5),
    "zhipu": (0.0, 6, 4),
    "lightning": (0.0, 5, 5),
    "aihubmix": (0.0, 7, 5),
    "nous": (0.0, 5, 4),
    "requesty": (0.0, 4, 3),
    "siliconflow": (0.0005, 7, 6),
    "novita": (0.0005, 6, 6),
    "deepinfra": (0.0005, 6, 6),
    "hyperbolic": (0.0005, 6, 6),
    "sambanova": (0.0, 6, 5),
    "together": (0.0005, 7, 6),
    "fireworks": (0.0005, 7, 6),
    "mistral": (0.001, 7, 6),
    "cloud": (0.002, 10, 8),
}

# Timeout defaults (seconds)
DEFAULT_TIMEOUT = 120
QUICK_TIMEOUT = 10
HEALTH_CHECK_TIMEOUT = 5

# Free provider keys wired up by default (optional; loaded from .env)
FREE_PROVIDER_KEYS = ["GROQ_API_KEY", "OPENROUTER_API_KEY", "GEMINI_API_KEY"]
FREE_PROVIDERS = ["groq", "openrouter", "gemini"]


def _lazy_sources():
    from . import sources as _s

    return _s


def validate_sources(*a, **k):
    return _lazy_sources().validate_sources(*a, **k)


def validate_source(*a, **k):
    return _lazy_sources().validate_source(*a, **k)


def validate_sources_file(*a, **k):
    return _lazy_sources().validate_sources_file(*a, **k)


def validate(*a, **k):
    return _lazy_sources().validate(*a, **k)