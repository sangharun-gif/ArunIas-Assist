# ADR-003: Add providers through config only

- Status: Accepted
- Date: 2026-12-09

## Context

New providers (Groq, Gemini, OpenRouter) should not require new adapter code.

## Decision

Add providers in `sources.json` and `fallback.yaml` (and env keys in
`config.py`). Do not add provider-specific code.

## Consequences

- Free resources stay the only cost.
- Provider order is controlled by file order and config.