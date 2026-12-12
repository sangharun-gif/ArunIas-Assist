"""Circuit Breaker — prevent cascade failures in fallback chain (per-source, injectable).

ADR-001:
- Half-open allows exactly ONE probe (not all traffic).
- Error classification: only 5xx, timeouts, connection errors trip the breaker.
  4xx (client errors) are neutral; 429 (throttling) is handled separately and
  holds the source for the Retry-After time.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import timezone
from email.utils import parsedate_to_datetime
from threading import Lock
from typing import Any


def _status_of(exc: BaseException) -> int | None:
    """HTTP status from an exception.

    urllib.error.HTTPError carries only `.code`; requests-style errors use
    `.status_code` or `.response.status_code`.
    """
    for attr in ("status_code", "code"):
        status = getattr(exc, attr, None)
        if isinstance(status, int):
            return status
    status = getattr(getattr(exc, "response", None), "status_code", None)
    return status if isinstance(status, int) else None


def retry_after_seconds(exc: BaseException) -> float | None:
    """Seconds to wait from a Retry-After header, or None when absent/invalid.

    The header is either a number of seconds or an HTTP date.
    """
    headers = getattr(exc, "headers", None)
    raw = headers.get("Retry-After") if headers is not None else None
    if not raw:
        return None
    raw = str(raw).strip()
    try:
        return max(0.0, float(raw))
    except ValueError:
        pass
    try:
        when = parsedate_to_datetime(raw)
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        return max(0.0, when.timestamp() - time.time())
    except (TypeError, ValueError):
        return None


def _classify_exception(exc: BaseException) -> bool:
    """Return True if `exc` should trip the availability breaker.

    Rules (cdnping/Prismatic):
      - timeout / connection / DNS -> failure
      - 5xx                       -> failure
      - 429                       -> NOT a failure (throttling)
      - other 4xx                 -> NOT a failure (client error)
      - unknown                   -> failure (conservative)
    """
    status = _status_of(exc)

    if status is not None:
        if status >= 500:
            return True
        if 400 <= status < 500:
            return False

    name = type(exc).__name__.lower()
    if "timeout" in name or "connection" in name or "dns" in name:
        return True

    # conservative default
    return True



@dataclass
class CircuitBreaker:
    """Per-source circuit breaker with single-probe half-open and error classification."""

    name: str
    failure_threshold: int = 3
    recovery_timeout: int = 60  # seconds
    is_failure: Callable[[BaseException], bool] | None = None

    _failures: int = field(default=0, init=False)
    _last_failure_time: float = field(default=0.0, init=False)
    _state: str = field(default="closed", init=False)  # closed, open, half-open
    _probe_in_flight: bool = field(default=False, init=False)
    _throttled_until: float = field(default=0.0, init=False)
    _lock: Lock = field(default_factory=Lock, init=False)

    def _classify(self, exc: BaseException) -> bool:
        if self.is_failure is not None:
            try:
                return bool(self.is_failure(exc))
            except Exception:  # noqa: BLE001 - user-supplied classifier may raise
                return True
        return _classify_exception(exc)

    def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute func with circuit breaker protection."""
        with self._lock:
            now = time.time()
            if now < self._throttled_until:
                raise RuntimeError(
                    f"Circuit breaker '{self.name}' THROTTLED — retry in "
                    f"{self._throttled_until - now:.0f}s"
                )
            if self._state == "open":
                if now - self._last_failure_time > self.recovery_timeout:
                    self._state = "half-open"
                    self._probe_in_flight = False
                else:
                    raise RuntimeError(
                        f"Circuit breaker '{self.name}' OPEN — skipping"
                    )

            if self._state == "half-open":
                if self._probe_in_flight:
                    raise RuntimeError(
                        f"Circuit breaker '{self.name}' HALF-OPEN — probe in flight"
                    )
                self._probe_in_flight = True

        try:
            result = func(*args, **kwargs)
        except Exception as exc:
            failure = self._classify(exc)
            status = _status_of(exc)
            wait = retry_after_seconds(exc) if status == 429 else None
            with self._lock:
                self._probe_in_flight = False
                if wait:
                    self._throttled_until = time.time() + wait
                if failure:
                    self._failures += 1
                    self._last_failure_time = time.time()
                    if self._state == "half-open" or self._failures >= self.failure_threshold:
                        self._state = "open"
                elif self._state == "half-open":
                    # neutral (client error / throttling): service responded -> recover
                    self._failures = 0
                    self._state = "closed"
            raise
        else:
            with self._lock:
                self._probe_in_flight = False
                self._failures = 0
                self._state = "closed"
                self._throttled_until = 0.0
            return result

    @property
    def state(self) -> str:
        with self._lock:
            return self._state

    def reset(self) -> None:
        with self._lock:
            self._failures = 0
            self._state = "closed"
            self._last_failure_time = 0.0
            self._probe_in_flight = False
            self._throttled_until = 0.0

    def stats(self) -> dict:
        with self._lock:
            return {
                "name": self.name,
                "state": self._state,
                "failures": self._failures,
                "failure_threshold": self.failure_threshold,
                "recovery_timeout": self.recovery_timeout,
                "probe_in_flight": self._probe_in_flight,
                "last_failure_time": self._last_failure_time,
                "throttled_until": self._throttled_until,
            }


class BreakerRegistry:
    """Registry of circuit breakers — one per source."""

    def __init__(self, default_threshold: int = 3, default_timeout: int = 60):
        self._breakers: dict[str, CircuitBreaker] = {}
        self._default_threshold = default_threshold
        self._default_timeout = default_timeout
        self._lock = Lock()

    def get(self, name: str) -> CircuitBreaker:
        with self._lock:
            if name not in self._breakers:
                self._breakers[name] = CircuitBreaker(
                    name=name,
                    failure_threshold=self._default_threshold,
                    recovery_timeout=self._default_timeout,
                )
            return self._breakers[name]

    def get_or_create(
        self, name: str, threshold: int | None = None, timeout: int | None = None,
    ) -> CircuitBreaker:
        with self._lock:
            if name not in self._breakers:
                self._breakers[name] = CircuitBreaker(
                    name=name,
                    failure_threshold=threshold or self._default_threshold,
                    recovery_timeout=timeout or self._default_timeout,
                )
            return self._breakers[name]

    def all_stats(self) -> dict[str, dict]:
        with self._lock:
            return {name: b.stats() for name, b in self._breakers.items()}

    def reset_all(self) -> None:
        with self._lock:
            for b in self._breakers.values():
                b.reset()

    def reset(self, name: str) -> bool:
        with self._lock:
            if name in self._breakers:
                self._breakers[name].reset()
                return True
            return False


default_breakers = BreakerRegistry()
