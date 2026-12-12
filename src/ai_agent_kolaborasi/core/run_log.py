"""Run log analysis — read run_log.jsonl and summarize dispatches."""

import json
from collections import Counter
from pathlib import Path

from .config import RUN_LOG_FILE


def _log_path(path):
    if path is not None:
        return Path(path)
    if RUN_LOG_FILE:
        return Path(RUN_LOG_FILE)
    return Path("run_log.jsonl")


def analyze_run_log(path=None):
    """Summarize a run log file. A missing file yields an empty summary."""
    p = _log_path(path)
    summary = {
        "dispatches": 0,
        "success_by_source": {},
        "failure_by_source": {},
        "total_duration": 0.0,
        "avg_duration": 0.0,
    }
    if not p.exists():
        return summary

    successes = Counter()
    failures = Counter()
    durations = []

    with p.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except (json.JSONDecodeError, ValueError):
                continue
            summary["dispatches"] += 1
            source = rec.get("source")
            if source and source != "gagal":
                successes[source] += 1
            duration = rec.get("duration")
            if isinstance(duration, (int, float)):
                durations.append(float(duration))
            for step in rec.get("steps") or []:
                if not step.get("ok", False):
                    failures[step.get("source", "unknown")] += 1

    summary["success_by_source"] = dict(successes)
    summary["failure_by_source"] = dict(failures)
    if durations:
        summary["total_duration"] = round(sum(durations), 3)
        summary["avg_duration"] = round(sum(durations) / len(durations), 3)
    return summary
