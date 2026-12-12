"""Backward-compat shim: skill routing now lives in `skills`.

This module previously held a second, parallel router (embedding + token
overlap). Routing is unified into `skills.py`, which indexes the full body of
each SKILL.md and uses token/IDF scoring. Keep these helpers for old callers.
"""

from . import skills as _skills


def match_skills(query, top=5):
    return _skills.match_skills(query, top=top)


def load_skill_body(skill_dir, max_chars=8000):
    return _skills.load_skill_body(skill_dir, max_chars=max_chars)


def scan_skills(skill_dir=None):
    return _skills.scan_skills()


def skill_count(skill_dir=None):
    return _skills.skill_count()


# Legacy names kept for compatibility; embeddings are not used in the unified router.
ENABLE_EMBEDDINGS = False


def embed_text(text):
    return None


def embed_texts(texts):
    return None