#!/usr/bin/env python3
"""Labeled skill routing eval: Hit@1 against real queries."""

import json
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE_DIR, "src")
sys.path.insert(0, SRC_DIR)

from ai_agent_kolaborasi.core import skills as smod

SKILLS_DIR = os.environ.get("SKILLS_DIR", os.path.join(BASE_DIR, "skills"))
os.environ.setdefault("SKILLS_DIR", SKILLS_DIR)


def main():
    smod.scan_skills(force=True)
    with open(os.path.join(BASE_DIR, "eval_skill_routing.json"), encoding="utf-8") as f:
        cases = json.load(f)

    hits = 0
    misses = []
    for case in cases:
        res = smod.match_skills(case["query"], top=1)
        top_dir = res[0]["dir"] if res else None
        if top_dir == case["expected"]:
            hits += 1
        else:
            misses.append((case["query"], case["expected"], top_dir))

    total = len(cases)
    rate = hits / total if total else 0.0
    print(f"cases:  {total}")
    print(f"hits:   {hits}")
    print(f"Hit@1:  {rate:.4f} ({rate*100:.2f}%)")
    if misses:
        print(f"misses: {len(misses)}")
        for q, exp, got in misses:
            print(f"  {q!r} expected={exp} got={got}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
