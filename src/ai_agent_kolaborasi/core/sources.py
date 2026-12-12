"""Source utilities — load & filter sources.json (no circular deps)."""

import json
import os
from pathlib import Path

from .config import SOURCES_FILE as _DEFAULT_SOURCES_FILE

SOURCES_FILE = _DEFAULT_SOURCES_FILE


def _sources_file():
    env = os.environ.get("SOURCES_FILE")
    if env:
        return Path(env)
    return Path(SOURCES_FILE)
_REQUIRED_FIELDS = ("name", "base_url")


class SourcesValidationError(ValueError):
    """Raised when sources.json is invalid."""


class SourcesFileNotFoundError(SourcesValidationError, FileNotFoundError):
    """Raised when sources.json is missing."""


def validate_source(source) -> dict:
    """Validate one source entry. Raise ValueError on bad data."""
    if not isinstance(source, dict):
        raise SourcesValidationError("each source must be an object")
    for field in _REQUIRED_FIELDS:
        value = source.get(field)
        if not isinstance(value, str) or not value.strip():
            raise SourcesValidationError(f"source missing required field '{field}'")
    ke = source.get("key_env")
    if ke is not None and (not isinstance(ke, str) or not ke.strip()):
        raise SourcesValidationError("key_env must be null or a non-empty string")
    if "enabled" in source and not isinstance(source["enabled"], bool):
        raise SourcesValidationError("enabled must be a boolean")
    if "model" in source and source["model"] is not None and not isinstance(source["model"], str):
        raise SourcesValidationError("model must be a string or null")
    if "anon_key" in source and source["anon_key"] is not None and not isinstance(source["anon_key"], str):
        raise SourcesValidationError("anon_key must be a string or null")
    return source


def validate_sources(sources) -> list[dict]:
    """Validate a list of source entries."""
    if not isinstance(sources, list):
        raise SourcesValidationError("sources must be a list")
    out = []
    seen = set()
    for s in sources:
        validate_source(s)
        name = s["name"]
        if name in seen:
            raise SourcesValidationError(f"duplicate source name: {name}")
        seen.add(name)
        out.append(s)
    return out


def validate_sources_file(path=None) -> list[dict]:
    """Read and validate sources.json at `path` (default SOURCES_FILE)."""
    target = path if path is not None else _sources_file()
    try:
        with open(target) as f:
            data = json.load(f)
    except FileNotFoundError as e:
        raise SourcesFileNotFoundError(f"sources file not found: {target}") from e
    except json.JSONDecodeError as e:
        raise SourcesValidationError(f"invalid JSON in sources file: {e}") from e
    except OSError as e:
        raise SourcesValidationError(f"cannot read sources file: {e}") from e
    if not isinstance(data, dict):
        raise SourcesValidationError("sources file must contain a JSON object")
    if "sources" not in data:
        raise SourcesValidationError("sources file must contain 'sources'")
    return validate_sources(data["sources"])


def load_sources() -> list[dict]:
    return validate_sources_file()





def is_enabled(s: dict) -> bool:
    """A source is on unless sources.json sets "enabled": false."""
    return s.get("enabled", True) is not False


def available_sources() -> list[dict]:
    """Sumber yang siap dipakai: aktif, dan keyless atau key_env sudah diset."""
    out = []
    for s in load_sources():
        if not is_enabled(s):
            continue
        ke = s.get("key_env")
        if ke is None or os.environ.get(ke):
            out.append(s)
    return out


def keyless_sources() -> list[dict]:
    """Sumber aktif tanpa key sama sekali (key_env null), urut sources.json."""
    return [
        s for s in load_sources() if is_enabled(s) and s.get("key_env") is None
    ]


def keyless_names() -> set[str]:
    return {s["name"] for s in keyless_sources()}


def source_key(s: dict) -> str:
    if s.get("anon_key"):
        return s["anon_key"]
    ke = s.get("key_env")
    return os.environ.get(ke, "") if ke else ""


def source_model(s: dict) -> str:
    return s.get("model") or "gpt-4o-mini"


# Short alias for the most common call
validate = validate_sourcesvalidate = validate_sources