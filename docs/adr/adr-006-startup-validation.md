# ADR-006: Validate `sources.json` at startup

- Status: Accepted
- Date: 2026-12-09

## Context

Bad `sources.json` should fail early, not during a dispatch.

## Decision

`sources.py` validates schema and file. `load_sources()` validates on
every call. `main.py` validates once at startup. Importing `sources.py`
does not validate (no import-time side effect).

## Consequences

- Missing or invalid sources raise a clear error.
- Tests can import the module without a valid file.