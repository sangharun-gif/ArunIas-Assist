# ADR-004: Treat HTTP 429 as throttling, not failure

- Status: Accepted
- Date: 2026-12-09

## Context

A 429 means "try again later". It should not trip the circuit breaker.
`urllib` raises `HTTPError` with `.code`, not `.status_code`.

## Decision

- Do not trip the breaker on 429.
- Parse `Retry-After` (seconds or HTTP date) and hold the source for that
  wait time.
- Read status from `.status_code`, then `.code`, then `.response.status_code`.

## Consequences

- Throttled sources recover after the wait.
- Circuit breaker stays focused on real failures.