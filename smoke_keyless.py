#!/usr/bin/env python3
"""Keyless smoke test: only the keyless sources in sources.json may answer.

Usage:
    python3 smoke_keyless.py
    python3 smoke_keyless.py --skip ai-horde --skip kilo-gateway
    python3 smoke_keyless.py --skip ai-horde --skip kilo-gateway \
        --local-model qwen3:4b-instruct   # reach the local step

Exit code is 0 when a source answered, 1 when the chain ended as gagal.
"""

import argparse
import os
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "src"))

# Set before importing config: a dead pool keeps the local pool out of the run.
os.environ["FREELLMPOOL_URL"] = "http://127.0.0.1:9"

import ai_agent_kolaborasi.core.fallback_chain as fc
from ai_agent_kolaborasi.core.circuit_breaker import BreakerRegistry
from ai_agent_kolaborasi.core.providers import openai_compatible as real_call
from ai_agent_kolaborasi.core.sources import load_sources

PROMPT = "Reply with exactly: OK"
# Invalid on purpose: a run where every keyless source fails must end as gagal
# instead of being masked by a local model answering.
LOCAL_MODEL = "none"


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Run the fallback chain with only keyless sources available."
    )
    ap.add_argument(
        "--local-model",
        default=LOCAL_MODEL,
        metavar="MODEL",
        help=f"Ollama model for the last step (default: {LOCAL_MODEL}, invalid on "
        "purpose so an all-fail run ends as gagal)",
    )
    ap.add_argument(
        "--skip",
        action="append",
        default=[],
        metavar="SOURCE",
        help="force this source to fail so the chain moves on (repeatable), "
        "e.g. ai-horde or kilo-gateway",
    )
    args = ap.parse_args()
    skipped = set(args.skip)

    # No API keys and no local pool: only keyless sources stay available.
    sources = load_sources()
    names = {s["base_url"].rstrip("/"): s["name"] for s in sources}
    for src in sources:
        if src.get("key_env"):
            os.environ.pop(src["key_env"], None)
    os.environ.pop("OPENAI_API_KEY", None)

    print(f"keyless smoke: no API keys, pool disabled, skipping {sorted(skipped) or '-'}")

    def logged(base_url: str, key: str, model: str, prompt: str) -> str:
        name = names.get(base_url.rstrip("/"), base_url)
        if name in skipped:
            print(f"  skip  {name} model={model} (forced)")
            raise RuntimeError(f"skipped: {name}")
        t0 = time.time()
        try:
            out = real_call(base_url, key, model, prompt)
        except Exception as e:
            print(
                f"  fail  {name} model={model} -> "
                f"{type(e).__name__}: {e} ({time.time() - t0:.1f}s)"
            )
            raise
        print(
            f"  ok    {name} model={model} -> "
            f"{out[:60]!r} ({time.time() - t0:.1f}s)"
        )
        return out

    fc.openai_compatible = logged

    result = fc.FallbackChain(breakers=BreakerRegistry()).dispatch(
        PROMPT, args.local_model
    )
    print(f"\nSOURCE: {result.source}")
    print(f"ANSWER: {result.answer[:400]}")
    return 0 if result.source != "gagal" else 1


if __name__ == "__main__":
    raise SystemExit(main())
