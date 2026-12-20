"""Provider implementations: Ollama (local), freellmpool, OpenAI-compatible."""

import json
import os
import urllib.request

from .config import FREELLMPOOL_URL
from .ssl_utils import _SSL
from .registry import scan_ollama


def _post_json(
    url: str, body: dict, headers: dict | None = None, timeout: int = 120
) -> dict:
    data = json.dumps(body).encode()
    h = {"Content-Type": "application/json"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=data, headers=h)
    with urllib.request.urlopen(req, timeout=timeout, context=_SSL) as r:
        return json.load(r)


def _answer_text(msg: dict) -> str:
    """Reply text from an OpenAI-style message; blank replies are a failure."""
    answer = (msg.get("content") or "").strip()
    if not answer:
        # An empty reply is useless; raise so the fallback chain moves on.
        raise RuntimeError("empty content reply")
    return answer


def ollama_generate(
    model: str, prompt: str, host: str = "http://127.0.0.1:11434", timeout: int = 120
) -> str:
    d = _post_json(
        f"{host}/api/generate",
        {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.7},
        },
        timeout=timeout,
    )
    answer = (d.get("response") or "").strip()
    if not answer:
        raise RuntimeError("empty response")
    return answer


def perchance_generate(prompt: str, timeout: int = 45) -> str:
    """Generate text via perchance-python (browser-based, Cloudflare-protected)."""
    import asyncio
    import os

    os.environ.setdefault("PERCHANCE_HEADLESS", "1")

    from perchance import TextGenerator

    async def _run() -> str:
        async with TextGenerator() as gen:
            return await gen.text(prompt, timeout=timeout)

    answer = asyncio.run(_run())
    answer = (answer or "").strip()
    if not answer:
        raise RuntimeError("empty response")
    return answer


def freellmpool_generate(prompt: str, model: str | None = None, timeout: int = 120) -> str:
    if not model:
        model = os.environ.get("FREELLMPOOL_MODEL", "agent")
    d = _post_json(
        f"{FREELLMPOOL_URL}/v1/chat/completions",
        {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=timeout,
    )
    return _answer_text(d["choices"][0]["message"])


def freellmpool_models() -> list[str]:
    try:
        with urllib.request.urlopen(f"{FREELLMPOOL_URL}/v1/models", timeout=10) as r:
            return [m["id"] for m in json.load(r).get("data", [])]
    except Exception:
        return []


def registry_models(host: str = "http://127.0.0.1:11434") -> list[str]:
    try:
        return [m.name for m in scan_ollama(host)]
    except Exception:
        return []


def openai_compatible(
    base_url: str, key: str, model: str, prompt: str, timeout: int = 120
) -> str:
    # Keyless endpoints reject an empty "Authorization: Bearer " header (401),
    # so only send it when a key/anon key is present.
    headers = {"Authorization": f"Bearer {key}"} if key else None
    d = _post_json(
        f"{base_url.rstrip('/')}/chat/completions",
        {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
        },
        headers=headers,
        timeout=timeout,
    )
    return _answer_text(d["choices"][0]["message"])