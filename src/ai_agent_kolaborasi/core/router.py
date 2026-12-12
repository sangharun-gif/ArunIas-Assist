"""Router heuristik: pilih model terbaik untuk sebuah tugas."""

from .registry import Model


def needs_vision(task: str) -> bool:
    t = task.lower()
    keys = [
        "gambar",
        "image",
        "foto",
        "picture",
        "lihat",
        "baca gambar",
        "ocr",
        "caption gambar",
    ]
    return any(k in t for k in keys)


def choose_model(task: str, models: list[Model]) -> Model:
    if not models:
        raise RuntimeError("Tidak ada model tersedia.")
    want = "vision" if needs_vision(task) else "text"
    candidates = [m for m in models if m.kind == want] or models
    # pilih skor tertinggi (kualitas) — semua lokal, jadi privasi & biaya netral
    return max(candidates, key=lambda m: m.score())


def explain(task: str, models: list[Model]) -> str:
    m = choose_model(task, models)
    mode = "vision" if m.kind == "vision" else "text"
    return f"tugas='{task[:40]}...' -> model={m.name} (mode={mode}, skor={m.score()})"
