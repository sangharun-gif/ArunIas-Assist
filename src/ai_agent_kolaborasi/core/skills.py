"""Skill router: auto-scan folder skill, pilih skill relevan per tugas, hot-reload.

Folder: skills/ di repo (bisa diubah via SKILLS_DIR env).
Tiap skill = <folder>/SKILL.md dengan frontmatter YAML (name, description, tags).
"""

import hashlib
import math
import os
import re
import threading
import time

import numpy as np

SKILLS_DIR = os.environ.get("SKILLS_DIR", os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "skills"))

# Embedding (Fase 2). Decision: off by default. Labeled eval: token-only Hit@1
# 1.0000 vs hybrid 0.9792. Hybrid also adds ~21.6s scan and needs
# sentence-transformers. Set ENABLE_EMBEDDINGS=1 to opt in.
ENABLE_EMBEDDINGS = os.environ.get("ENABLE_EMBEDDINGS", "0") == "1"
_EMBED_MODEL_NAME = os.environ.get("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
_embed_lock = threading.Lock()
_embed_model = None

# Disk cache for embeddings, keyed by skill folder mtime (+ model + path).
_EMBED_CACHE_DIR = os.environ.get(
    "EMBED_CACHE_DIR",
    os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".cache", "embeddings")
    ),
)

_cache = {"mtime": None, "built": 0, "skills": [], "idf": {}, "embeddings": None}
_TOK = re.compile(r"\w+", re.UNICODE)


def _safe_model_name(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]", "_", name)


def _embed_cache_path(skills_dir: str, mtime: float, model_name: str) -> str:
    key = hashlib.sha256(
        f"{os.path.abspath(skills_dir)}::{mtime}::{model_name}".encode()
    ).hexdigest()[:24]
    return os.path.join(
        _EMBED_CACHE_DIR, f"emb_{_safe_model_name(model_name)}_{key}.npz"
    )


def _load_cached_embeddings(path: str, n_skills: int):
    if not os.path.isfile(path):
        return None
    try:
        with np.load(path) as data:
            emb = data["embeddings"]
        if emb.shape[0] != n_skills:
            return None
        return emb
    except Exception:
        return None


def _save_cached_embeddings(path: str, embeddings) -> None:
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        np.savez_compressed(path, embeddings=np.asarray(embeddings))
    except Exception:
        pass


# Score minimum agar skill dianggap relevan. Di bawah ini task dijawab tanpa skill.
SKILL_MIN_SCORE = float(os.environ.get("SKILL_MIN_SCORE", "15"))


def _token_score(task: str, skill: dict, idf: dict) -> float:
    qseq = [t.lower() for t in _TOK.findall(task or "")]
    qset = set(qseq)
    sset = skill.get("_set", set())
    inter = qset & sset
    if not inter:
        return 0.0
    base = sum(idf.get(t, 1.0) for t in inter)
    qbig = [(qseq[i], qseq[i + 1]) for i in range(len(qseq) - 1)]
    sbig = skill.get("_bigrams", set())
    bonus = sum(
        idf.get(a, 1.0) + idf.get(b, 1.0) for a, b in qbig if (a, b) in sbig
    )
    precision = len(inter) / len(sset) if sset else 0.0
    return base + bonus + precision * 0.001


def _get_embed_model():
    global _embed_model
    if not ENABLE_EMBEDDINGS:
        return None
    if _embed_model is None:
        with _embed_lock:
            if _embed_model is None:
                try:
                    from sentence_transformers import SentenceTransformer

                    os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
                    _device = os.environ.get("EMBED_DEVICE", "cpu")
                    _dtype = os.environ.get("EMBED_DTYPE", "float32")
                    _embed_model = SentenceTransformer(
                        _EMBED_MODEL_NAME,
                        device=_device,
                        model_kwargs={"dtype": _dtype},
                    )
                except Exception:
                    _embed_model = False
    return _embed_model if _embed_model is not False else None


def _parse_frontmatter(text: str) -> dict:
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    fm = text[3:end].strip()
    out = {}
    key = None
    for line in fm.splitlines():
        if not line.strip():
            continue
        if line[0] not in (" ", "\t") and ":" in line:
            k, _, v = line.partition(":")
            key = k.strip()
            v = v.strip()
            if v.startswith(">") or v == "":
                out[key] = ""
            else:
                out[key] = v.strip().strip('"').strip("'")
        elif key and line.strip():
            out[key] = (out.get(key, "") + " " + line.strip()).strip()
    # tags: parse "[a, b]" atau "a, b"
    raw_tags = out.get("tags", "")
    tags = [
        t.strip().strip('"').strip("'")
        for t in raw_tags.strip("[]").split(",")
        if t.strip()
    ]
    out["tags"] = tags
    return out


def _folder_mtime() -> float:
    try:
        return os.path.getmtime(SKILLS_DIR)
    except Exception:
        return 0.0


def scan_skills(force: bool = False) -> list[dict]:
    """Scan folder; hot-reload bila mtime folder berubah. Return list skill dict."""
    m = _folder_mtime()
    if not force and _cache.get("skills") and _cache.get("mtime") == m:
        return _cache["skills"]

    skills = []
    try:
        for name in sorted(os.listdir(SKILLS_DIR)):
            if name.startswith(("._", ".")):
                continue
            p = os.path.join(SKILLS_DIR, name, "SKILL.md")
            if not os.path.isfile(p):
                continue
            try:
                with open(p, encoding="utf-8", errors="ignore") as f:
                    text = f.read()
            except Exception:
                continue
            fm = _parse_frontmatter(text)
            # Fase 2: indeks isi penuh SKILL.md (termasuk frontmatter).
            _seq = [t.lower() for t in _TOK.findall(text)]
            _embed_text = " ".join(
                [fm.get("name", name), fm.get("description", ""), text[:2000]]
            )
            skills.append(
                {
                    "dir": name,
                    "name": fm.get("name", name),
                    "description": fm.get("description", ""),
                    "tags": fm.get("tags", []),
                    "path": p,
                    "body": text,
                    "_seq": _seq,
                    "_set": set(_seq),
                    "_bigrams": {
                        (_seq[i], _seq[i + 1]) for i in range(len(_seq) - 1)
                    },
                    "_embed_text": _embed_text,
                }
            )
    except Exception:
        pass

    n = len(skills)
    df: dict[str, int] = {}
    for s in skills:
        for t in set(s.get("_seq", [])):
            df[t] = df.get(t, 0) + 1
    idf = {t: math.log((n + 1) / (c + 1)) + 1 for t, c in df.items()}

    embeddings = None
    model = _get_embed_model()
    if model is not None and skills:
        cache_path = _embed_cache_path(SKILLS_DIR, m, _EMBED_MODEL_NAME)
        cached = _load_cached_embeddings(cache_path, len(skills))
        if cached is not None:
            embeddings = cached
        else:
            try:
                texts = [s.get("_embed_text", "") for s in skills]
                embeddings = model.encode(
                    texts, convert_to_numpy=True, normalize_embeddings=True
                )
                _save_cached_embeddings(cache_path, embeddings)
            except Exception:
                embeddings = None

    _cache.clear()
    _cache.update(
        {"mtime": m, "built": time.time(), "skills": skills, "idf": idf, "embeddings": embeddings}
    )
    return skills


def match_skills(task: str, top: int = 3) -> list[dict]:
    """Skor relevansi tiap skill vs tugas. Embedding (jika aktif) lalu token/IDF."""
    if not (task or "").strip():
        return []
    skills = scan_skills()
    if not skills:
        return []

    idf = _cache.get("idf", {}) if isinstance(_cache, dict) else {}

    # 1) Embedding path (Fase 2)
    model = _get_embed_model()
    embeddings = _cache.get("embeddings") if isinstance(_cache, dict) else None
    if model is not None and embeddings is not None:
        try:
            q_emb = model.encode([task], convert_to_numpy=True, normalize_embeddings=True)[0]
            sims = embeddings @ q_emb
            ts = [_token_score(task, s, idf) for s in skills]
            emin, emax = float(sims.min()), float(sims.max())
            tmin, tmax = (min(ts), max(ts)) if ts else (0.0, 1.0)

            def _norm(v, mn, mx):
                return (v - mn) / (mx - mn) if mx > mn else 0.0

            combined = [
                0.5 * _norm(float(sims[i]), emin, emax)
                + 0.5 * _norm(ts[i], tmin, tmax)
                for i in range(len(skills))
            ]
            order = sorted(range(len(skills)), key=lambda i: -combined[i])
            out = []
            for i in order[:top]:
                if float(sims[i]) < 0.35:
                    continue
                s = skills[i]
                out.append(
                    {
                        "dir": s["dir"],
                        "name": s["name"],
                        "score": round(combined[i], 4),
                        "path": s["path"],
                        "description": s["description"][:120],
                        "method": "hybrid",
                    }
                )
            if out:
                return out
        except Exception:
            pass

    # 2) Token/IDF fallback (single source: _token_score)
    qseq = [t.lower() for t in _TOK.findall(task or "")]
    if not qseq:
        return []
    scored: list[tuple[float, dict]] = []
    for s in skills:
        score = _token_score(task, s, idf)
        if score <= 0:
            continue
        if len(skills) >= 10 and score < SKILL_MIN_SCORE:
            continue
        scored.append(
            (
                score,
                {
                    "dir": s["dir"],
                    "name": s["name"],
                    "score": round(score, 3),
                    "path": s["path"],
                    "description": s["description"][:120],
                    "method": "token_overlap",
                },
            )
        )
    scored.sort(key=lambda x: -x[0])
    return [item[1] for item in scored[:top]]


def load_skill_body(name_or_dir: str, max_chars: int | None = None) -> str | None:
    for s in scan_skills():
        if s["dir"] == name_or_dir or s["name"] == name_or_dir:
            body = s["body"]
            if max_chars and len(body) > max_chars:
                return (
                    body[:max_chars] + f"\n\n[TRUNCATED {len(body) - max_chars} chars]"
                )
            return body
    return None


def skill_count() -> int:
    return len(scan_skills())


def index_table() -> str:
    sk = scan_skills()
    lines = [f"{len(sk)} skill di {SKILLS_DIR}", ""]
    for s in sk[:30]:
        lines.append(f"- {s['name']} ({s['dir']}): {s['description'][:70]}")
    if len(sk) > 30:
        lines.append(f"... +{len(sk)-30} lain")
    return "\n".join(lines)
