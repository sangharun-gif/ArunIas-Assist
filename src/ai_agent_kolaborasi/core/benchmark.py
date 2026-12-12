"""Benchmark kualitas sederhana: jalankan set tugas kecil per model, catat latensi & hasil."""

import time

from . import registry
from . import adapters

TASKS = [
    "Jelaskan apa itu fotosintesis dalam 1 kalimat.",
    "Sebutkan 3 bahasa pemrograman populer.",
    "Apa ibu kota Indonesia?",
]


def benchmark(models: list[str] | None = None, tasks: list[str] | None = None) -> dict:
    if tasks is None:
        tasks = TASKS
    if models is None:
        models = [m.name for m in registry.scan_ollama()]
    rows = []
    for m in models:
        ok = 0
        total_t = 0.0
        chars = 0
        for t in tasks:
            t0 = time.time()
            try:
                ans = adapters.ollama_generate(m, t, timeout=90)
                ok += 1
                chars += len(ans)
            except Exception:
                pass
            total_t += time.time() - t0
        rows.append(
            {
                "model": m,
                "success": f"{ok}/{len(tasks)}",
                "avg_s": round(total_t / len(tasks), 1),
                "avg_chars": chars // max(ok, 1),
            }
        )
    rows.sort(key=lambda r: (-int(r["success"].split("/")[0]), r["avg_s"]))
    return {"ok": True, "tasks": len(tasks), "rows": rows}


def benchmark_text(models: list[str] | None = None) -> str:
    b = benchmark(models)
    lines = [f"[benchmark] {b['tasks']} tugas", ""]
    lines.append("model | sukses | rata2 s | rata2 char")
    for r in b["rows"]:
        lines.append(f"{r['model']} | {r['success']} | {r['avg_s']} | {r['avg_chars']}")
    return "\n".join(lines)
