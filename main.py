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
import os
import sys

# Ensure we can find our modules regardless of working directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE_DIR, "src")
sys.path.insert(0, SRC_DIR)

from ai_agent_kolaborasi.core import adapters, cache, skills as smod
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


def _save(task: str, answer: str, model: str) -> str:
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    p = os.path.join(OUT_DIR, f"out-{ts}.txt")
    with open(p, "w", encoding="utf-8") as f:
        f.write(f"task: {task}\nmodel: {model}\n\n{answer}\n")
    return p


def run(task: str) -> int:
    # Skill router v2: embedding-based semantic similarity
    matches = smod.match_skills(task, top=1)
    skill_body = None
    if matches:
        skill_body = smod.load_skill_body(matches[0]["dir"], max_chars=8000)
        print(
            f"[skill] {matches[0]['name']} (skor {matches[0]['score']:.2f}, {matches[0]['method']}) → dipakai sebagai konteks."
        )

    prompt = task if skill_body is None else f"{skill_body}\n\n---\nTugas: {task}"

    cache_source = "auto"
    hit = cache.get(prompt, "freellmpool", cache_source)
    if hit:
        print("[cache] HIT (hemat panggilan).")
        print("\n=== JAWABAN ===\n" + hit)
        _save(task, hit, "freellmpool (cache)")
        return 0

    print("[adapter] menjalankan fallback chain ...")
    try:
        answer, source = adapters.dispatch_with_fallback(
            "auto", prompt, interactive=False
        )
    except Exception as e:
        print(f"[error] {e}")
        return 1
    if source == "gagal" or not answer:
        print(answer)
        return 1
    cache.put(prompt, "freellmpool", answer, cache_source)
    p = _save(task, answer, source)
    print(f"[sumber] {source}")
    print("\n=== JAWABAN ===\n" + answer)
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