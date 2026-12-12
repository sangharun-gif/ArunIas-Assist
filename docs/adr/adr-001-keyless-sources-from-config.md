# ADR-001: Derive keyless sources from config

- Status: Accepted
- Date: 2026-12-09

## Context

The fallback chain needs a list of sources that need no API key.
Keeping this list in code led to drift from `sources.json`.

## Decision

Keyless sources are entries with `key_env: null` in `sources.json`.
`sources.py` derives them in file order. There is one definition, in `sources.py`.

## Consequences

- Adding a keyless source means editing `sources.json` only.
- No provider code changes are needed for new keyless sources.