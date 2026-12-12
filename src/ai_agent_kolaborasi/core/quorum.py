"""Quorum multi-model: tanya beberapa model, pilih jawaban paling konsisten.

Sumber: freellmpool (banyak model) + Ollama lokal. Paralel.
"""

import re
from concurrent.futures import ThreadPoolExecutor

from . import adapters

_TOKEN = re.compile(r"\w+", re.UNICODE)


def _tokens(s: str) -> set[str]:
    return {t.lower() for t in _TOKEN.findall(s)}


def _jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _candidate_models(n: int, pool: list[str]) -> list[tuple[str, str]]:
    """Return list of (source_kind, model_id). Prioritas: freellmpool, lalu lokal."""
    out = []
    for m in pool[:n]:
        out.append(("freellmpool", m))
    if len(out) < n:
        try:
            for lm in adapters.registry_models():
                if len(out) >= n:
                    break
                out.append(("local", lm))
        except Exception:
            pass
    return out[:n]


def quorum(prompt: str, n: int = 3, pool: list[str] | None = None) -> dict:
    if pool is None:
        pool = adapters.freellmpool_models()
    cands = _candidate_models(n, pool)
    if not cands:
        return {"ok": False, "error": "tidak ada kandidat model"}

    def ask(c):
        kind, mid = c
        try:
            if kind == "local":
                return {
                    "kind": kind,
                    "model": mid,
                    "answer": adapters.ollama_generate(mid, prompt),
                }
            return {
                "kind": kind,
                "model": mid,
                "answer": adapters.freellmpool_generate(prompt, mid),
            }
        except Exception as e:
            return {"kind": kind, "model": mid, "error": str(e)}

    with ThreadPoolExecutor(max_workers=len(cands)) as ex:
        results = list(ex.map(ask, cands))

    valid = [r for r in results if r.get("answer")]
    if not valid:
        return {"ok": False, "error": "semua model gagal", "results": results}

    # skor konsistensi: rata-rata Jaccard ke jawaban lain
    toks = [_tokens(r["answer"]) for r in valid]
    for i, r in enumerate(valid):
        sims = [_jaccard(toks[i], toks[j]) for j in range(len(valid)) if j != i]
        r["consistency"] = round(sum(sims) / len(sims), 3) if sims else 1.0

    best = max(valid, key=lambda r: (r["consistency"], len(r["answer"])))
    return {
        "ok": True,
        "best": best,
        "results": results,
        "consistency": best["consistency"],
        "voters": len(valid),
    }


def quorum_text(prompt: str, n: int = 3, pool: list[str] | None = None) -> str:
    q = quorum(prompt, n, pool)
    if not q["ok"]:
        return f"[quorum gagal] {q['error']}"
    lines = [
        f"[quorum] {q['voters']} model → pilih {q['best']['model']} (konsistensi {q['consistency']})",
        "",
    ]
    lines.append(q["best"]["answer"])
    lines.append("\n--- semua jawaban ---")
    for r in q["results"]:
        if r.get("answer"):
            lines.append(
                f"\n[{r['model']}] (konsistensi {r.get('consistency')})\n{r['answer']}"
            )
        else:
            lines.append(f"\n[{r['model']}] ERROR: {r.get('error')}")
    return "\n".join(lines)
