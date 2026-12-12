import os

import pytest

from ai_agent_kolaborasi.core import skills as skills_mod


def _make_skill(root, folder, name, description, tags=None):
    d = root / folder
    d.mkdir(parents=True, exist_ok=True)
    tags = tags or []
    (d / "SKILL.md").write_text(
        "---\n"
        f"name: {name}\n"
        f"description: {description}\n"
        f"tags: {tags}\n"
        "---\n\n# x\n",
        encoding="utf-8",
    )
    return folder


@pytest.fixture
def skills_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(skills_mod, "SKILLS_DIR", str(tmp_path))
    monkeypatch.setattr(skills_mod, "_cache", {"mtime": None, "built": 0, "skills": []})
    return tmp_path


def test_empty_task_returns_empty(skills_dir):
    _make_skill(skills_dir, "a", "alpha", "does alpha things")
    skills_mod.scan_skills(force=True)
    assert skills_mod.match_skills("") == []
    assert skills_mod.match_skills("   ") == []


def test_match_returns_expected_keys(skills_dir):
    _make_skill(skills_dir, "a", "alpha", "does alpha things", ["alpha"])
    skills_mod.scan_skills(force=True)
    res = skills_mod.match_skills("alpha", top=1)
    assert len(res) == 1
    assert set(res[0]) == {"dir", "name", "score", "path", "description", "method"}


def test_match_picks_relevant_skill(skills_dir):
    _make_skill(skills_dir, "alpha", "alpha-skill", "handles alpha data", ["alpha"])
    _make_skill(skills_dir, "beta", "beta-skill", "handles beta data", ["beta"])
    skills_mod.scan_skills(force=True)
    res = skills_mod.match_skills("alpha data", top=1)
    assert res and res[0]["dir"] == "alpha"


def test_top_limits_results(skills_dir):
    for i in range(5):
        _make_skill(skills_dir, f"s{i}", f"skill{i}", f"handles topic {i}", [f"topic{i}"])
    skills_mod.scan_skills(force=True)
    res = skills_mod.match_skills("topic 0", top=2)
    assert len(res) <= 2


def test_case_insensitive(skills_dir):
    _make_skill(skills_dir, "a", "alpha", "Handles Alpha Data", ["Alpha"])
    skills_mod.scan_skills(force=True)
    res = skills_mod.match_skills("ALPHA DATA", top=1)
    assert res and res[0]["dir"] == "a"


def test_phrase_matching_prefers_bigram(skills_dir):
    _make_skill(skills_dir, "phrase", "phrase-skill", "alpha beta gamma")
    _make_skill(skills_dir, "separate", "separate-skill", "alpha x beta")
    skills_mod.scan_skills(force=True)
    res = skills_mod.match_skills("alpha beta", top=1)
    assert res and res[0]["dir"] == "phrase"


def test_tie_break_prefers_higher_precision(skills_dir):
    _make_skill(skills_dir, "short", "short-skill", "alpha beta", ["alpha", "beta"])
    _make_skill(
        skills_dir, "long", "long-skill", "alpha beta extra more words", ["alpha", "beta"]
    )
    skills_mod.scan_skills(force=True)
    res = skills_mod.match_skills("alpha beta", top=1)
    assert res and res[0]["dir"] == "short"
