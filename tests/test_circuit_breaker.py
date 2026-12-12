"""Unit tests for the circuit breaker (ADR-001)."""

import time
import urllib.error
from email.message import Message

import pytest

from ai_agent_kolaborasi.core.circuit_breaker import CircuitBreaker


class Boom(Exception):
    """Generic exception carrying an HTTP-like status code."""

    def __init__(self, status_code=None, msg="boom"):
        super().__init__(msg)
        self.status_code = status_code


def _http_error(status: int, retry_after: str | None = None) -> urllib.error.HTTPError:
    """A real urllib error: only `.code` carries the status."""
    headers = Message()
    if retry_after is not None:
        headers["Retry-After"] = retry_after
    return urllib.error.HTTPError("https://x.test/v1", status, "err", headers, None)


def _open(breaker, n=3):
    for _ in range(n):
        try:
            breaker.call(lambda: (_ for _ in ()).throw(Boom(500)))
        except Boom:
            pass
    assert breaker.state == "open"


def test_half_open_single_probe_closes_on_success():
    b = CircuitBreaker(name="t", failure_threshold=2, recovery_timeout=0)
    _open(b, 2)
    assert b.call(lambda: "ok") == "ok"
    assert b.state == "closed"


def test_half_open_reopens_on_failure():
    b = CircuitBreaker(name="t", failure_threshold=2, recovery_timeout=0)
    _open(b, 2)
    with pytest.raises(Boom):
        b.call(lambda: (_ for _ in ()).throw(Boom(503)))
    assert b.state == "open"


def test_half_open_rejects_second_probe_while_in_flight():
    b = CircuitBreaker(name="t", failure_threshold=2, recovery_timeout=0)
    _open(b, 2)
    # simulate a probe already in flight
    with b._lock:
        b._state = "half-open"
        b._probe_in_flight = True
    with pytest.raises(RuntimeError, match="HALF-OPEN"):
        b.call(lambda: "ok")
    # clearing the slot lets the next call through
    with b._lock:
        b._probe_in_flight = False
    assert b.call(lambda: "ok") == "ok"
    assert b.state == "closed"


def test_error_classification():
    b = CircuitBreaker(name="t", failure_threshold=1, recovery_timeout=10)

    # 5xx trips
    try:
        b.call(lambda: (_ for _ in ()).throw(Boom(500)))
    except Boom:
        pass
    assert b.state == "open"
    b.reset()

    # 4xx (client error) does NOT trip
    for code in (400, 401, 403, 404, 422):
        try:
            b.call(lambda c=code: (_ for _ in ()).throw(Boom(c)))
        except Boom:
            pass
        assert b.state == "closed", f"4xx {code} tripped breaker"

    # 429 (throttling) does NOT trip
    try:
        b.call(lambda: (_ for _ in ()).throw(Boom(429)))
    except Boom:
        pass
    assert b.state == "closed"

    # timeout-like exception trips
    class TimeoutErr(Exception):
        pass
    b2 = CircuitBreaker(name="t2", failure_threshold=1, recovery_timeout=10)
    try:
        b2.call(lambda: (_ for _ in ()).throw(TimeoutErr()))
    except TimeoutErr:
        pass
    assert b2.state == "open"


def test_urllib_429_is_throttling_not_failure():
    """urllib's HTTPError has .code, so a 429 must not trip the breaker."""
    b = CircuitBreaker(name="t", failure_threshold=1, recovery_timeout=10)

    with pytest.raises(urllib.error.HTTPError):
        b.call(lambda: (_ for _ in ()).throw(_http_error(429)))

    assert b.state == "closed"
    assert b.stats()["failures"] == 0


def test_retry_after_holds_calls_until_it_elapses():
    """A 429 with Retry-After skips that source until the wait time is over."""
    b = CircuitBreaker(name="t", failure_threshold=1, recovery_timeout=10)

    with pytest.raises(urllib.error.HTTPError):
        b.call(lambda: (_ for _ in ()).throw(_http_error(429, retry_after="30")))

    # The source answered (throttled), so the breaker stays closed.
    assert b.state == "closed"
    with pytest.raises(RuntimeError, match="THROTTLED — retry in 30s"):
        b.call(lambda: "ok")

    # Clear the deadline: the next call goes through again.
    with b._lock:
        b._throttled_until = time.time() - 1
    assert b.call(lambda: "ok") == "ok"


def test_retry_after_http_date_in_the_past_does_not_hold():
    b = CircuitBreaker(name="t", failure_threshold=1, recovery_timeout=10)

    with pytest.raises(urllib.error.HTTPError):
        b.call(
            lambda: (_ for _ in ()).throw(
                _http_error(429, retry_after="Wed, 21 Oct 2015 07:28:00 GMT")
            )
        )

    assert b.call(lambda: "ok") == "ok"
