import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_labeled_skill_routing_hit_at_1():
    result = subprocess.run(
        [sys.executable, str(ROOT / "eval_skill_routing.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert result.returncode == 0, result.stderr
    match = re.search(r"Hit@1:\s+([0-9.]+)", result.stdout)
    assert match, result.stdout
    hit_at_1 = float(match.group(1))
    assert hit_at_1 >= 0.95, f"Hit@1 {hit_at_1:.4f} below 0.95"