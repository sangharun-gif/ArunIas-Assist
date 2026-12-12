"""Registry & health-check AI lokal (Ollama)."""

import json
import urllib.request
from dataclasses import dataclass


@dataclass
class Model:
    name: str
    size: int
    family: str
    kind: str  # "vision" | "text"
    source: str = "ollama"

    def score(self) -> float:
        # skor kualitas kasar: model lebih besar sedikit lebih baik
        gb = self.size / 1e9
        base = 6.0 + min(gb, 8) * 0.4
        if self.kind == "vision":
            base += 0.3
        return round(base, 2)


def scan_ollama(host: str = "http://127.0.0.1:11434") -> list[Model]:
    try:
        with urllib.request.urlopen(f"{host}/api/tags", timeout=5) as r:
            data = json.load(r)
    except Exception as e:
        raise RuntimeError(f"Ollama tidak terjangkau di {host}: {e}")

    models: list[Model] = []
    for m in data.get("models", []):
        name = m.get("name", "")
        details = m.get("details", {})
        fam = details.get("family", "")
        kind = "vision" if ("vl" in name.lower() or "vision" in fam.lower()) else "text"
        models.append(Model(name=name, size=m.get("size", 0), family=fam, kind=kind))
    return models


def registry_table(models: list[Model]) -> str:
    if not models:
        return "(kosong)"
    rows = ["name | kind | size(GB) | skor"]
    for m in sorted(models, key=lambda x: -x.score()):
        rows.append(f"{m.name} | {m.kind} | {m.size/1e9:.1f} | {m.score()}")
    return "\n".join(rows)
