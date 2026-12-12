# ADR-005: One JSON line per dispatch in a run log

- Status: Accepted
- Date: 2026-12-09

## Context

Debugging fallback dispatch needs a simple record of time, source,
duration, and error per failed step.

## Decision

Append one JSON line per dispatch to `RUN_LOG_FILE` (`run_log.jsonl` by
default). The default is `None`, so tests do not write the file.
Logging is best-effort and never breaks a dispatch.

## Consequences

- Plain file, easy to analyze later.
- No test side effects.