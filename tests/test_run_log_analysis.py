"""Tests for run log analysis."""

import json

from ai_agent_kolaborasi.core import run_log as rmod


def _write(path, records):
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")


def test_missing_file_returns_empty(tmp_path):
    out = rmod.analyze_run_log(tmp_path / "nope.jsonl")
    assert out["dispatches"] == 0
    assert out["success_by_source"] == {}
    assert out["failure_by_source"] == {}


def test_analyze_counts_success_and_failures(tmp_path):
    p = tmp_path / "run_log.jsonl"
    records = [
        {
            "time": "2026-12-09T00:00:00+00:00",
            "source": "groq",
            "duration": 1.0,
            "steps": [{"source": "freellmpool", "ok": False, "error": "boom"}],
        },
        {
            "time": "2026-12-09T00:00:01+00:00",
            "source": "lokal",
            "duration": 2.0,
            "steps": [{"source": "lokal", "ok": True}],
        },
    ]
    _write(p, records)
    out = rmod.analyze_run_log(p)
    assert out["dispatches"] == 2
    assert out["success_by_source"] == {"groq": 1, "lokal": 1}
    assert out["failure_by_source"] == {"freellmpool": 1}
    assert out["total_duration"] == 3.0
    assert out["avg_duration"] == 1.5


def test_skips_blank_and_bad_lines(tmp_path):
    p = tmp_path / "run_log.jsonl"
    p.write_text("\n{bad json}\n" + json.dumps({"source": "x", "duration": 0.5, "steps": []}) + "\n")
    out = rmod.analyze_run_log(p)
    assert out["dispatches"] == 1
    assert out["success_by_source"] == {"x": 1}
