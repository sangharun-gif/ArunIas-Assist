"""Cost Tracker — per-source counters + monthly budget enforcement (injectable, no singleton)."""

import time
from dataclasses import dataclass
from threading import Lock

from .config import EST_COST_PER_1K, MAX_CALLS_PER_MIN, MONTHLY_BUDGET_USD


@dataclass
class CostEntry:
    source: str
    timestamp: float
    est_cost_usd: float
    success: bool


class CostTracker:
    """Thread-safe cost tracking with monthly budget enforcement.
    
    No singleton — instantiate per app (CLI, web dashboard, tests).
    """

    def __init__(
        self,
        monthly_budget_usd: float = MONTHLY_BUDGET_USD,
        max_calls_per_min: int = MAX_CALLS_PER_MIN,
    ):
        self._entries: list[CostEntry] = []
        self._monthly_budget = monthly_budget_usd
        self._max_calls_per_min = max_calls_per_min
        self._call_timestamps: list[float] = []
        self._lock = Lock()

    def record(self, source: str, est_cost_usd: float, success: bool = True) -> None:
        with self._lock:
            now = time.time()
            self._entries.append(CostEntry(source, now, est_cost_usd, success))
            self._call_timestamps.append(now)
            self._prune_old(now)

    def _prune_old(self, now: float) -> None:
        month_ago = now - 30 * 86400
        minute_ago = now - 60
        self._entries = [e for e in self._entries if e.timestamp > month_ago]
        self._call_timestamps = [ts for ts in self._call_timestamps if ts > minute_ago]

    def _monthly_spent_unlocked(self) -> float:
        return sum(e.est_cost_usd for e in self._entries if e.success)

    def _calls_this_minute_unlocked(self) -> int:
        return len(self._call_timestamps)

    def monthly_spent(self) -> float:
        with self._lock:
            return self._monthly_spent_unlocked()

    def calls_this_minute(self) -> int:
        with self._lock:
            return self._calls_this_minute_unlocked()

    def can_afford(self, est_cost_usd: float) -> bool:
        with self._lock:
            return (self._monthly_spent_unlocked() + est_cost_usd) <= self._monthly_budget

    def rate_limit_ok(self) -> bool:
        with self._lock:
            return self._calls_this_minute_unlocked() < self._max_calls_per_min

    def status(self) -> dict:
        with self._lock:
            by_source = {}
            for e in self._entries:
                if e.success:
                    by_source[e.source] = by_source.get(e.source, 0.0) + e.est_cost_usd
            return {
                "monthly_budget_usd": self._monthly_budget,
                "spent_usd": round(self._monthly_spent_unlocked(), 4),
                "remaining_usd": round(
                    self._monthly_budget - self._monthly_spent_unlocked(), 4
                ),
                "calls_this_minute": self._calls_this_minute_unlocked(),
                "max_calls_per_min": self._max_calls_per_min,
                "by_source": {k: round(v, 4) for k, v in by_source.items()},
            }


def estimate_cost(source: str, prompt: str, response: str) -> float:
    """Estimate cost from prompt+response length."""
    total_chars = len(prompt) + len(response)
    est_tokens = max(1, total_chars // 4)
    per_1k = EST_COST_PER_1K.get(source.lower(), 0.001)
    return (est_tokens / 1000) * per_1k