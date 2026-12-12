"""Source ranking & fallback options — smart ordering of online sources."""

import yaml

from .config import DEFAULT_SOURCE_PRIORITY, FALLBACK_FILE
from .providers import freellmpool_models
from .sources import available_sources, keyless_names


def _load_source_priority() -> dict[str, tuple[float, int, int]]:
    """Load SOURCE_PRIORITY from fallback.yaml"""
    try:
        with open(FALLBACK_FILE) as f:
            data = yaml.safe_load(f)
            return {k: tuple(v) for k, v in data.items()}
    except Exception:
        return DEFAULT_SOURCE_PRIORITY


SOURCE_PRIORITY = _load_source_priority()


def rank_online_sources(task: str = "") -> list[dict]:
    """Return available online sources ranked by relevance (free + capability first)."""
    sources = available_sources()
    ranked = []

    # freellmpool always first (pooled, 40+ models, free)
    try:
        models = freellmpool_models()
        if models:
            ranked.append(
                {
                    "name": "freellmpool",
                    "display": "freellmpool (40+ models, gratis, pooled)",
                    "cost": 0.0,
                    "capability": 9,
                    "speed": 8,
                    "models": models[:10],
                    "has_key": True,
                    "auto": True,
                }
            )
    except Exception:
        pass

    # Keyed sources (excluding keyless group)
    keyless = keyless_names()
    for s in sources:
        name = s["name"]
        if name in keyless:
            continue
        priority = SOURCE_PRIORITY.get(name, (0.001, 5, 5))
        cost, cap, speed = priority
        key_env = s.get("key_env")
        has_key = key_env is None or bool(__import__("os").environ.get(key_env))
        ranked.append(
            {
                "name": name,
                "display": f"{name} ({'gratis' if cost == 0 else f'~${cost}/1k'})",
                "cost": cost,
                "capability": cap,
                "speed": speed,
                "has_key": has_key,
                "model": s.get("model", "default"),
                "auto": has_key,
            }
        )

    # Keyless sources at end
    for s in sources:
        if s["name"] not in keyless:
            continue
        priority = SOURCE_PRIORITY.get(s["name"], (0.0, 4, 2))
        cost, cap, speed = priority
        ranked.append(
            {
                "name": s["name"],
                "display": f"{s['name']} (keyless, {'gratis' if cost == 0 else f'~${cost}/1k'})",
                "cost": cost,
                "capability": cap,
                "speed": speed,
                "has_key": True,
                "model": s.get("model", "default"),
                "auto": True,
            }
        )

    # Sort: free first, then by capability, then speed
    ranked.sort(key=lambda x: (x["cost"], -x["capability"], -x["speed"]))
    return ranked


def get_fallback_options(task: str = "") -> dict:
    """Return structured fallback options for user choice."""
    ranked = rank_online_sources(task)
    free_options = [r for r in ranked if r["cost"] == 0.0 and r["has_key"]]
    paid_options = [r for r in ranked if r["cost"] > 0.0 and r["has_key"]]
    keyless = keyless_names()
    keyless_options = [
        r for r in ranked if not r.get("auto", True) or r["name"] in keyless
    ]

    return {
        "recommended": free_options[0] if free_options else None,
        "free_options": free_options[:5],
        "paid_options": paid_options[:3],
        "keyless_options": keyless_options,
        "all_ranked": ranked,
    }