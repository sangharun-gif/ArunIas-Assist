#!/usr/bin/env python3
"""Baseline Hit@1 eval for the skill router (token-overlap matcher)."""

import sys
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE_DIR, "src")
sys.path.insert(0, SRC_DIR)

from ai_agent_kolaborasi.core import skills as smod

SKILLS_DIR = os.environ.get("SKILLS_DIR", os.path.join(BASE_DIR, "skills"))
os.environ.setdefault("SKILLS_DIR", SKILLS_DIR)


def main():
    smod.scan_skills(force=True)
    skills = smod.scan_skills()
    total = len(skills)
    hits = 0
    misses = []
    for s in skills:
        # Query from the skill's own name + first line of description.
        query = s["name"].replace("-", " ")
        res = smod.match_skills(query, top=1)
        top_dir = res[0]["dir"] if res else None
        if top_dir == s["dir"]:
            hits += 1
        else:
            misses.append((s["dir"], top_dir))

    rate = hits / total if total else 0.0
    print(f"skills: {total}")
    print(f"hits:   {hits}")
    print(f"Hit@1:  {rate:.4f} ({rate*100:.2f}%)")
    if misses:
        print(f"misses: {len(misses)} (showing first 10)")
        for m in misses[:10]:
            print(f"  {m[0]} -> {m[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
