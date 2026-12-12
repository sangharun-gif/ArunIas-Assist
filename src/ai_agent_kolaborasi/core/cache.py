"""Cache sederhana berbasis hash permintaan+model+source."""

import hashlib
import json
import os

CACHE_DIR = os.path.join(os.path.dirname(__file__), "memory", "cache")
os.makedirs(CACHE_DIR, exist_ok=True)


def _key(task: str, model: str, source: str | None = None) -> str:
    h = hashlib.sha256(f"{model}::{source or 'auto'}::{task}".encode()).hexdigest()[:16]
    return h


def get(task: str, model: str, source: str | None = None) -> str | None:
    p = os.path.join(CACHE_DIR, f"{_key(task, model, source)}.json")
    if os.path.exists(p):
        try:
            with open(p) as f:
                return json.load(f).get("response")
        except Exception:
            return None
    return None


def put(task: str, model: str, response: str, source: str | None = None) -> None:
    p = os.path.join(CACHE_DIR, f"{_key(task, model, source)}.json")
    with open(p, "w") as f:
        json.dump(
            {"task": task, "model": model, "source": source, "response": response}, f
        )
